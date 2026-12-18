package com.fast.chat.service;

import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;

/**
 * 客户会话消息流式发送 Service接口
 *
 * 与 IChatMessageService.sendMessage 的关系: 同步接口一次性返回整轮结果, 保持原样不动;
 * 本接口通过 SseEmitter 把"客户消息、FastAPI 阶段进度、增量文本、最终落库结果"逐条推给前端,
 * 两条链路并行存在, 互不影响。
 */
public interface IChatStreamService {

    /**
     * 流式发送消息: 落库客户消息 -> 透传 FastAPI 事件 -> 落库 AI 消息 -> 回写会话 -> 推送 done
     * @param sessionId 会话ID
     * @param content 客户问题
     * @param userId 当前登录客户ID(必须在请求线程取好后传入, 工作线程没有 SecurityContext)
     * @param authorization 当前请求的 Authorization 头(必须在请求线程取好后传入, 工作线程没有请求上下文)
     * @param emitter SSE 发射器(由控制器创建并返回给容器, 推送与收尾由本方法负责)
     */
    void sendMessageStream(Long sessionId, String content, Long userId, String authorization, SseEmitter emitter);
}
