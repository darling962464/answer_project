package com.fast.chat.controller;

import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.fast.chat.domain.ChatSession;
import com.fast.chat.service.IChatSessionService;
import com.fast.system.controller.BaseController;
import com.fast.system.domain.AjaxResult;
import com.fast.system.domain.TableDataInfo;
import jakarta.annotation.Resource;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * 客户会话
 */
@RestController
@RequestMapping("/chat/session")
public class ChatSessionController extends BaseController {
    @Resource
    private IChatSessionService chatSessionService;

    /**
     * 查询当前登录客户的会话列表
     */
    @GetMapping("/selectSessionList")
    public TableDataInfo selectSessionList(ChatSession chatSession) {
        Page<ChatSession> page = startPage();
        //客户ID由 Service 从登录信息取, 前端只传标题筛选
        page = chatSessionService.selectSessionList(page, chatSession.getSessionTitle());
        return getDataTable(page);
    }

    /**
     * 根据会话 ID查询会话信息
     */
    @GetMapping("/selectSessionBySessionId/{sessionId}")
    public AjaxResult selectSessionBySessionId(@PathVariable Long sessionId) {
        return success(chatSessionService.selectSessionBySessionId(sessionId));
    }

    /**
     * 新建会话(复用已有空白会话)
     */
    @PostMapping("/insertSession")
    public AjaxResult insertSession() {
        return success(chatSessionService.insertSession());
    }

    /**
     * 结束会话
     */
    @PutMapping("/endSession/{sessionId}")
    public AjaxResult endSession(@PathVariable Long sessionId) {
        return toAjax(chatSessionService.endSession(sessionId));
    }
}
