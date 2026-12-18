package com.fast.chat.controller;

import com.fast.chat.domain.ChatMessage;
import com.fast.chat.service.IChatStreamService;
import com.fast.system.controller.BaseController;
import com.fast.system.utils.SecurityUtils;
import jakarta.annotation.Resource;
import jakarta.servlet.http.HttpServletRequest;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.task.AsyncTaskExecutor;
import org.springframework.security.core.context.SecurityContext;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;

/**
 * 客户会话消息流式发送(SSE 接口)
 *
 * 接口: POST /chat/message/sendMessageStream
 * - 请求体: {sessionId, content}, 与同步接口 /chat/message/sendMessage 相同;
 * - 响应: text/event-stream, 事件类型(user/stage/delta/done/error)见 ChatStreamServiceImpl 类注释;
 * - 登录: 该路径未在 SecurityConfig 放行, 默认需要登录; 未携带 token 由安全框架返回 401。
 *
 * 线程模型(为什么必须分成"请求线程 + 工作线程"两段):
 * 1. 请求线程: 只做三件事——创建发射器、取线程绑定的用户凭证、把阻塞式流式任务丢给线程池, 然后立即返回 emitter;
 *    这样 Tomcat 请求线程被尽快释放, 容器转入异步模式管理这条长连接。
 * 2. 工作线程: 由 applicationTaskExecutor 提供, 承担"读 FastAPI 流 + 落库 + 推送"的全部阻塞操作。
 *
 * 为什么不能在工作线程里直接取用户信息:
 * SecurityContext 与 RequestContextHolder 都是 ThreadLocal(线程绑定), 不会自动跨线程传递;
 * 因此 userId、Authorization 以及 SecurityContext 本身都必须在请求线程取好, 再显式传进工作线程。
 *
 * 与 ChatMessageController 的关系: 同名类前缀 /chat/message 不冲突(方法路径不同);
 * 旧同步接口保持原样, 流式接口并行存在, 互不影响。
 */
@RestController
@RequestMapping("/chat/message")
public class ChatStreamController extends BaseController {
    //SSE 超时时间(毫秒): 与方案约定一致(180 秒)。
    //超时后容器触发 onTimeout 回调并断开连接, 避免异常情况下连接永久悬挂占用资源
    private static final long SSE_TIMEOUT_MS = 180_000L;

    //请求头字段名, 与后端 token.header 配置保持一致(默认 Authorization);
    //读取到的值(形如 "Bearer xxx")会透传给 FastAPI 做同一套 JWT 校验
    @Value("${token.header:Authorization}")
    private String tokenHeader;

    @Resource
    private IChatStreamService chatStreamService;

    //Spring Boot 默认异步任务线程池(TaskExecutionAutoConfiguration 自动配置的 applicationTaskExecutor):
    //用于执行"读 FastAPI 流 + 落库 + 推送"的阻塞任务, 避免占用 Tomcat 请求线程
    @Resource(name = "applicationTaskExecutor")
    private AsyncTaskExecutor taskExecutor;

    /**
     * 流式发送消息并逐条推送 SSE 事件
     *
     * 方法本身不做任何耗时操作: 校验、落库、调 FastAPI 全部在工作线程完成;
     * 返回值交给 Spring MVC 的异步机制管理, 后续事件通过 emitter 陆续推送到浏览器。
     *
     * @param chatMessage 请求体(只取 sessionId 与 content, 客户ID与角色由服务层决定)
     * @param request 当前 HTTP 请求(用于在请求线程内读取 Authorization 头)
     * @return SSE 发射器(容器据此保持连接并输出 text/event-stream)
     */
    @PostMapping("/sendMessageStream")
    public SseEmitter sendMessageStream(@RequestBody ChatMessage chatMessage, HttpServletRequest request) {
        //1.创建发射器并注册收尾回调:
        //- 超时(180 秒): 容器线程执行 onTimeout, 直接 complete 关闭连接;
        //- 出错(连接异常等): onError 中同样 complete, 两种情况都不让连接悬挂;
        //注意回调运行在容器线程, 只做收尾, 不碰数据库
        SseEmitter emitter = new SseEmitter(SSE_TIMEOUT_MS);
        emitter.onTimeout(emitter::complete);
        emitter.onError(e -> emitter.complete());

        //2.以下三项必须在请求线程内取好, 工作线程拿不到这些线程绑定的上下文:
        //(1)客户ID: SecurityUtils 读取 SecurityContext, 而 SecurityContext 是 ThreadLocal;
        //(2)登录凭证: 异步线程没有 RequestContextHolder, 取不到当前请求的请求头;
        //(3)安全上下文本身: 服务层 selectSessionBySessionId 内部也会调用 SecurityUtils 校验会话归属,
        //   只传 userId 不够, 必须把整个 SecurityContext 带过去, 工作线程里才能正常取到登录用户
        Long userId = SecurityUtils.getUserId();
        String authorization = request.getHeader(tokenHeader);
        SecurityContext securityContext = SecurityContextHolder.getContext();

        //3.交给线程池执行: 透传安全上下文 -> 流式发送 -> 清理上下文(避免线程复用时身份串号):
        //- 进入工作线程先 setContext, 让服务层内部的 SecurityUtils 调用与请求线程行为一致;
        //- finally 中 clearContext: 线程池线程会被复用, 不清理会把上一个请求的身份泄漏给下一个任务;
        //- 服务层内部已捕获全部异常并转成 error 事件, 这里不需要再加 try/catch
        taskExecutor.execute(() -> {
            SecurityContextHolder.setContext(securityContext);
            try {
                chatStreamService.sendMessageStream(
                        chatMessage.getSessionId(), chatMessage.getContent(), userId, authorization, emitter);
            } finally {
                SecurityContextHolder.clearContext();
            }
        });

        //4.立即返回发射器: 由容器管理异步响应(响应头 Content-Type: text/event-stream;charset=UTF-8),
        //后续事件在工作线程中陆续推送, 全部推送完由服务层 complete 收尾
        return emitter;
    }
}
