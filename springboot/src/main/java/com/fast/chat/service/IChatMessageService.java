package com.fast.chat.service;

import com.fast.chat.domain.ChatMessage;

import java.util.List;
import java.util.Map;

/**
 * 客户会话消息 Service接口
 */
public interface IChatMessageService {

    /**
     * 查询指定会话的全部消息(校验归属当前登录客户, 按消息ID升序)
     * @param sessionId 会话ID
     * @return 消息列表
     */
    List<ChatMessage> selectMessagesBySessionId(Long sessionId);

    /**
     * 发送消息: 落库客户消息 -> 调用 AI 问答 -> 落库 AI 消息 -> 回写会话统计
     * @param sessionId 会话ID
     * @param content 客户问题
     * @return 会话、客户消息与 AI 消息
     */
    Map<String, Object> sendMessage(Long sessionId, String content);
}
