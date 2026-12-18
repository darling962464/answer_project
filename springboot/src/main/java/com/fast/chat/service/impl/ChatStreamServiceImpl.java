package com.fast.chat.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import com.fast.chat.domain.ChatMessage;
import com.fast.chat.domain.ChatSession;
import com.fast.chat.mapper.ChatMessageMapper;
import com.fast.chat.mapper.ChatSessionMapper;
import com.fast.chat.service.AiChatStreamClient;
import com.fast.chat.service.IChatSessionService;
import com.fast.chat.service.IChatStreamService;
import jakarta.annotation.Resource;
import org.springframework.stereotype.Service;
import org.springframework.util.StringUtils;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;

import java.io.IOException;
import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.Date;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicReference;

/**
 * 客户会话消息流式发送 业务处理类
 *
 * 整体链路(与《智能客服流式输出实现方案》步骤五一一对应):
 * Vue(fetch) -> ChatStreamController(SseEmitter) -> 本类(工作线程)
 *   -> 落库客户消息 -> AiChatStreamClient(FastAPI /ai/chat/stream) -> 逐条事件透传
 *   -> 收到 done 后落库 AI 消息 -> 回写会话统计 -> 推送 done 收尾
 *
 * 与同步链路 ChatMessageServiceImpl.sendMessage 的差异:
 * 1. 事务: 不加 @Transactional。流式全程可能持续数十秒, 不能长期占用数据库事务与连接;
 *    客户消息先落库, AI 消息在收到 done 后单独落库, 放弃同步链路的"整轮回滚"语义。
 * 2. 推送: stage(工具调用步骤)/delta(增量文本) 由 FastAPI 产生, 本类只做原样透传,
 *    前端据此渲染工具调用卡片(工具名/状态/耗时/明细)与逐字输出, 不在 Java 侧二次加工。
 * 3. 收尾: FastAPI 的 done 事件只携带问答结果, 本类消费后自行组装落库对象,
 *    再向前端发出自己的 done 事件(带已落库的 userMessage/aiMessage/session)。
 *
 * 事件契约(每条 "data: {json}", type 字段区分种类):
 * - {"type":"user","userMessage":{...}}          客户消息落库后立即发出, 前端替换本地临时气泡
 * - {"type":"stage","stage":"...","state":"...","title/tool/detail/elapsedMs/meta":...}
 *                                                工具调用步骤, 字段由 FastAPI 定义, 整包原样透传
 * - {"type":"delta","text":"..."}                增量文本, 前端累加显示
 * - {"type":"done","userMessage":...,"aiMessage":...,"session":...}  最终事件, 由本类组装
 * - {"type":"error","msg":"..."}                 任一步失败, 前端提示并恢复输入
 *
 * 失败语义: 生成失败时保留客户消息、不写 AI 消息(与同步链路整轮回滚不同, 属于方案约定的预期行为);
 * 客户端断开(IOException)时静默结束, 不重复写消息。
 */
@Service
public class ChatStreamServiceImpl implements IChatStreamService {
    //消息角色: user客户 assistant AI(与 chat_message.role 字段取值一致)
    private static final String ROLE_USER = "user";
    private static final String ROLE_ASSISTANT = "assistant";
    //会话状态: 1已结束(0进行中), 与 chat_session.session_status 字段取值一致
    private static final int STATUS_ENDED = 1;
    //问题长度上限: 与 FastAPI 问答服务(_MAX_QUESTION_CHARS)的截断保持一致, 避免两侧长度判断不一致
    private static final int MAX_CONTENT_CHARS = 500;
    //首条消息生成会话标题的截取长度: 标题只需要能辨识, 不存整句问题
    private static final int MAX_TITLE_CHARS = 30;
    //降级原因截断长度: 防止异常堆栈撑大字段, 与同步链路、FastAPI 的 200 字上限同源
    private static final int MAX_FALLBACK_REASON_CHARS = 200;

    @Resource
    private ChatMessageMapper chatMessageMapper;
    @Resource
    private ChatSessionMapper chatSessionMapper;
    @Resource
    private IChatSessionService chatSessionService;
    @Resource
    private AiChatStreamClient aiChatStreamClient;
    @Resource
    private ObjectMapper objectMapper;

    /**
     * 流式发送消息: 落库客户消息 -> 调 FastAPI 流式问答 -> 透传事件 -> 落库 AI 消息 -> 回写会话
     *
     * 执行特性:
     * - 运行在 applicationTaskExecutor 的工作线程, 不占用 Tomcat 请求线程;
     * - 全程无事务: 每条写操作独立提交, 中途失败不回滚已落库的客户消息;
     * - 事件按 "user -> stage/delta... -> done" 的顺序单向推送, 最后统一 complete 收尾。
     *
     * 注意事项:
     * - userId 与 authorization 必须由控制器在请求线程取好传入: 工作线程没有 SecurityContext 与请求上下文;
     * - 本方法内部吞掉所有异常: 只以 error 事件反馈前端, 不再向线程池抛出, 避免线程池打出无主堆栈;
     * - emitter 的收尾固定放在 finally, 保证任何分支下连接都不会悬挂。
     *
     * @param sessionId 会话ID
     * @param content 客户问题
     * @param userId 当前登录客户ID(由控制器在请求线程取好传入)
     * @param authorization 当前请求的 Authorization 头(由控制器在请求线程取好传入)
     * @param emitter SSE 发射器
     */
    @Override
    public void sendMessageStream(Long sessionId, String content, Long userId,
                                  String authorization, SseEmitter emitter) {
        try {
            // ---------- 1. 内容校验: 去空白后为空不允许发送, 超长截断与 FastAPI 一致 ----------
            //content 允许为 null(前端异常时): 统一转空串再判断, 避免空指针;
            //纯空白(" ")trim 后为空, 视为未输入, 与同步链路的提示文案保持一致
            String text = content == null ? "" : content.trim();
            if (!StringUtils.hasText(text)) {
                throw new RuntimeException("请输入咨询内容");
            }
            //超过 500 字直接截断而非报错: 长文本仍可正常问答, 与 FastAPI /ai/chat/stream 的截断规则一致
            if (text.length() > MAX_CONTENT_CHARS) {
                text = text.substring(0, MAX_CONTENT_CHARS);
            }

            // ---------- 2. 会话校验: 归属当前客户, 已结束会话拒绝发送 ----------
            //selectSessionBySessionId 内部用 SecurityUtils 读登录用户做归属校验(不存在/非本人统一抛"会话不存在"),
            //而 SecurityContext 是线程绑定的: 由控制器在请求线程捕获后透传到本工作线程, 这里才能取到用户
            ChatSession session = chatSessionService.selectSessionBySessionId(sessionId);
            //已结束会话不允许继续发消息: 提示客户新建对话, 文案与同步链路一致
            if (Integer.valueOf(STATUS_ENDED).equals(session.getSessionStatus())) {
                throw new RuntimeException("该会话已结束，请新建对话");
            }

            // ---------- 3. 历史组装: 最近 10 条按时间倒序取出后再反转为升序, 本轮问题不入 history ----------
            //关键顺序: 必须在插入本轮客户消息之前查询, 否则刚插入的问题会混进 history 造成重复;
            //按 message_id 倒序取 10 条(主键自增等价于时间序), 再反向遍历还原为从旧到新的对话顺序
            List<ChatMessage> recentMessages = chatMessageMapper.selectList(new LambdaQueryWrapper<ChatMessage>()
                    .eq(ChatMessage::getSessionId, sessionId)
                    .orderByDesc(ChatMessage::getMessageId)
                    .last("limit 10"));
            List<Map<String, String>> history = new ArrayList<>();
            for (int i = recentMessages.size() - 1; i >= 0; i--) {
                ChatMessage item = recentMessages.get(i);
                //每条只放 role/content 两个字段: 与 FastAPI 的 normalize_history 清洗规则一致,
                //不传 sources/intent 等元数据, 减小请求体并避免模型被结构化字段干扰
                Map<String, String> historyItem = new LinkedHashMap<>();
                historyItem.put("role", item.getRole());
                historyItem.put("content", item.getContent());
                history.add(historyItem);
            }

            // ---------- 4. 落库客户消息, 随后立即推送 user 事件(前端用它替换本地临时气泡) ----------
            ChatMessage userMessage = new ChatMessage();
            userMessage.setSessionId(sessionId);
            //客户ID用入参而非 SecurityUtils: 工作线程取不到当前登录用户, 这里信任控制器透传的值
            userMessage.setUserId(userId);
            userMessage.setRole(ROLE_USER);
            userMessage.setContent(text);
            userMessage.setCreateTime(new Date());
            //insert 后自增主键回填到 userMessage.messageId, 事件里带真实 ID, 前端才能让本地气泡"转正"
            chatMessageMapper.insert(userMessage);
            //user 事件: 用 ObjectNode 手工拼装 {"type":"user","userMessage":{...}};
            //valueToTree 复用实体上的 @JsonFormat, 时间按 yyyy-MM-dd HH:mm:ss 输出, 与同步接口一致
            ObjectNode userEvent = objectMapper.createObjectNode();
            userEvent.put("type", "user");
            userEvent.set("userMessage", objectMapper.valueToTree(userMessage));
            //若此时客户端已断开, send 抛 IOException 由最外层 catch 静默处理(客户消息已落库, 不写 AI 消息)
            emitter.send(SseEmitter.event().data(userEvent.toString()));

            // ---------- 5. 调 FastAPI 流式问答: 回调内按事件类型分流 ----------
            //AiChatStreamClient 按行读取 FastAPI 的 SSE 响应, 每解析出一条 JSON 就回调一次(阻塞式读取);
            //done 事件暂存在原子引用里, 等整个流结束后统一落库; stage/delta 原样透传给前端
            AtomicReference<JsonNode> doneRef = new AtomicReference<>();
            //是否已向浏览器转发过 FastAPI 的 error 事件: 用于流结束后避免重复发 error、避免误落 AI 消息
            AtomicBoolean streamError = new AtomicBoolean(false);
            aiChatStreamClient.chatStream(text, history, authorization, node -> {
                String type = node.path("type").asText("");
                try {
                    if ("stage".equals(type) || "delta".equals(type)) {
                        //工具调用步骤(stage=rewrite/intent/retrieve/generate)与增量文本(delta): 原样透传,
                        //node.toString() 已是合法 JSON, 直接作为 data 载荷, 保证与 FastAPI 输出逐字节等价
                        emitter.send(SseEmitter.event().data(node.toString()));
                    } else if ("done".equals(type)) {
                        //最终结果: 只暂存不处理。落库与组装放在流结束后做, 避免在读取循环里做数据库写操作拖慢读取;
                        //lambda 要求变量 effectively final, 所以用 AtomicReference 承载
                        doneRef.set(node);
                    } else if ("error".equals(type)) {
                        //FastAPI 流内异常(如意图识别阶段抛错): 原样透传让前端立即提示,
                        //并标记失败: 流结束后不再落 AI 消息, 也不重复发送 error
                        streamError.set(true);
                        emitter.send(SseEmitter.event().data(node.toString()));
                    }
                } catch (IOException e) {
                    //客户端断开(浏览器关闭/网络中断)时 emitter.send 会抛 IOException;
                    //回调接口不允许抛受检异常, 这里包装为运行时异常向上抛,
                    //从而中断 AiChatStreamClient 的读取循环, 由最外层 catch 按"客户端断开"静默结束
                    throw new RuntimeException(e);
                }
            });

            // ---------- 6. 流结束但没有 done: 分两种情况收尾 ----------
            if (doneRef.get() == null) {
                if (streamError.get()) {
                    //FastAPI 已发出 error 事件且上面已原样透传: 直接收尾, 不落 AI 消息、不重复发 error
                    return;
                }
                //既无 done 也无 error(理论上不应出现): 按异常处理, 给前端一个可展示的失败原因,
                //避免前端占位气泡一直停留在生成态
                ObjectNode errorEvent = objectMapper.createObjectNode();
                errorEvent.put("type", "error");
                errorEvent.put("msg", "AI 问答服务未返回结果");
                emitter.send(SseEmitter.event().data(errorEvent.toString()));
                return;
            }

            // ---------- 7. 落库 AI 消息: 字段与同步链路 ChatMessageServiceImpl 完全一致 ----------
            JsonNode doneNode = doneRef.get();
            //来源直接用 done 里的 JSON 数组原文(如 [{"rank":1,"sourceType":"faq",...}]):
            //不经 Java 对象二次序列化, 保证 rank/score/matchedText 等字段原样入库, 前端按数组解析;
            //缺失或不是数组时写 "[]"——保证库里永远是 JSON 数组字符串, 前端无需兼容 null
            String sourcesJson = doneNode.has("sources") && doneNode.get("sources").isArray()
                    ? doneNode.get("sources").toString() : "[]";
            //降级原因可能携带上游异常长文本: 截断到 200 字, 防止撑大字段(与同步链路一致)
            String fallbackReason = doneNode.path("fallbackReason").asText("");
            if (fallbackReason.length() > MAX_FALLBACK_REASON_CHARS) {
                fallbackReason = fallbackReason.substring(0, MAX_FALLBACK_REASON_CHARS);
            }
            ChatMessage aiMessage = new ChatMessage();
            aiMessage.setSessionId(sessionId);
            aiMessage.setUserId(userId);
            aiMessage.setRole(ROLE_ASSISTANT);
            //answer 正常为模型生成文本; 生成降级时为 top1 原文; 未命中时为固定话术, 都由 FastAPI 归一化完毕
            aiMessage.setContent(doneNode.path("answer").asText(""));
            aiMessage.setSources(sourcesJson);
            //意图元数据: FastAPI 的 intent 为 camelCase 结构 {intentCode,intentName,confidence,emotion,urgency,...},
            //逐字段取值; 意图为 null(极端情况)时整体跳过, 各列保持 null 不影响主流程
            JsonNode intentNode = doneNode.get("intent");
            if (intentNode != null && !intentNode.isNull()) {
                aiMessage.setIntentCode(intentNode.path("intentCode").asText(null));
                aiMessage.setIntentName(intentNode.path("intentName").asText(null));
                //confidence 从文本转 BigDecimal: 避免 double 精度误差, 与实体字段类型对齐;
                //缺失或为 null 时不赋值, 库里留 null
                if (intentNode.hasNonNull("confidence")) {
                    aiMessage.setConfidence(new BigDecimal(intentNode.get("confidence").asText()));
                }
                aiMessage.setEmotion(intentNode.path("emotion").asText(null));
                aiMessage.setUrgency(intentNode.path("urgency").asText(null));
            }
            //布尔转 0/1 存库: 与 chat_message.hit / fallback 的 tinyint 语义一致;
            //缺失时按 false 兜底, 保证非空
            aiMessage.setHit(doneNode.path("hit").asBoolean(false) ? 1 : 0);
            aiMessage.setRetrievalTotal(doneNode.path("retrievalTotal").asInt(0));
            aiMessage.setFallback(doneNode.path("fallback").asBoolean(false) ? 1 : 0);
            aiMessage.setFallbackReason(fallbackReason);
            aiMessage.setAiElapsedMs(doneNode.path("elapsedMs").asInt(0));
            aiMessage.setCreateTime(new Date());
            //落库后 aiMessage.messageId 同样回填, 随后随 done 事件下发给前端
            chatMessageMapper.insert(aiMessage);

            // ---------- 8. 回写会话三列: 消息条数 +2、最后消息时间; 首条消息时用问题生成标题 ----------
            LambdaUpdateWrapper<ChatSession> updateWrapper = new LambdaUpdateWrapper<>();
            //message_count 用 SQL 表达式自增而不是"先查再写": 避免并发下读改写丢失计数(与同步链路一致)
            updateWrapper.eq(ChatSession::getSessionId, sessionId)
                    .setSql("message_count = message_count + 2") //本轮一问一答共 2 条
                    .set(ChatSession::getLastMessageTime, new Date());
            //首条消息(messageCount==0)才写标题: 用第一轮问题截 30 字, 后续轮次不再覆盖, 保持会话列表可辨识;
            //session 是步骤 2 查出的快照, 此处用它的 messageCount 判断是否首轮
            if (Integer.valueOf(0).equals(session.getMessageCount())) {
                String title = text.length() > MAX_TITLE_CHARS ? text.substring(0, MAX_TITLE_CHARS) : text;
                updateWrapper.set(ChatSession::getSessionTitle, title);
            }
            chatSessionMapper.update(null, updateWrapper);

            // ---------- 9. 推送 done: 回查更新后会话, 随两条已落库消息一起下发 ----------
            //session 必须回查而不是复用步骤 2 的快照: 前端要立即看到新的 messageCount/lastMessageTime/标题
            ObjectNode doneEvent = objectMapper.createObjectNode();
            doneEvent.put("type", "done");
            doneEvent.set("userMessage", objectMapper.valueToTree(userMessage));
            doneEvent.set("aiMessage", objectMapper.valueToTree(aiMessage));
            doneEvent.set("session", objectMapper.valueToTree(chatSessionMapper.selectById(sessionId)));
            emitter.send(SseEmitter.event().data(doneEvent.toString()));
        } catch (Exception e) {
            //客户端断开的两种形态(转换意图: 统一识别为"不必再向浏览器回话的断开"):
            //1. 本方法内 emitter.send 直接抛 IOException(如 user 事件时已断开);
            //2. 流读取回调内 send 抛 IOException 后被包装为 RuntimeException(cause 为 IOException);
            //该场景静默结束: 客户消息已落库, 不写 AI 消息, 也不再尝试发送(连接已断, 发送必然再次失败)
            if (e instanceof IOException || e.getCause() instanceof IOException) {
                return;
            }
            //其它异常(校验失败/会话已结束/FastAPI 不可用/数据库异常): 发 error 事件, 前端据此移除占位气泡、
            //恢复输入内容; 文案优先用异常消息, 为空时给兜底话术, 保证前端总能拿到可展示的原因
            try {
                ObjectNode errorEvent = objectMapper.createObjectNode();
                errorEvent.put("type", "error");
                errorEvent.put("msg", StringUtils.hasText(e.getMessage()) ? e.getMessage() : "问答失败, 请稍后重试");
                emitter.send(SseEmitter.event().data(errorEvent.toString()));
            } catch (Exception ignored) {
                //发送失败说明客户端已断开: 忽略即可, 无需再次尝试
            }
        } finally {
            //无论正常结束/中途异常/客户端断开, 都收尾释放连接:
            //complete() 通知容器本次异步请求结束, SSE 连接正常关闭, 前端的 ReadableStream 随之读到结束符
            try {
                emitter.complete();
            } catch (Exception ignored) {
                //容器超时回调或 onError 可能已提前 complete: 重复完成会抛异常, 忽略
            }
        }
    }
}
