package com.fast.chat.service;

import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.fast.chat.domain.ChatSession;

/**
 * 客户会话 Service接口
 */
public interface IChatSessionService {

    /**
     * 分页查询当前登录客户的会话列表
     * @param page 分页对象
     * @param sessionTitle 会话标题(模糊查询)
     * @return 分页结果
     */
    Page<ChatSession> selectSessionList(Page<ChatSession> page, String sessionTitle);

    /**
     * 根据会话 ID查询会话信息(校验归属当前登录客户)
     * @param sessionId 会话 ID
     * @return 会话信息
     */
    ChatSession selectSessionBySessionId(Long sessionId);

    /**
     * 新建会话: 复用当前用户已存在的空白进行中会话, 否则新建一条
     * @return 会话信息(含会话 ID)
     */
    ChatSession insertSession();

    /**
     * 结束会话(幂等): 已结束会话再次调用直接返回成功
     * @param sessionId 会话 ID
     * @return 是否结束成功
     */
    int endSession(Long sessionId);
}
