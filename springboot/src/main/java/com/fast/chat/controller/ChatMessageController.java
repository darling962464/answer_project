package com.fast.chat.controller;

import com.fast.chat.domain.ChatMessage;
import com.fast.chat.service.IChatMessageService;
import com.fast.system.controller.BaseController;
import com.fast.system.domain.AjaxResult;
import jakarta.annotation.Resource;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * 客户会话消息
 */
@RestController
@RequestMapping("/chat/message")
public class ChatMessageController extends BaseController {
    @Resource
    private IChatMessageService chatMessageService;

    /**
     * 查询指定会话的全部消息(按消息ID升序)
     */
    @GetMapping("/selectMessagesBySessionId/{sessionId}")
    public AjaxResult selectMessagesBySessionId(@PathVariable Long sessionId) {
        return success(chatMessageService.selectMessagesBySessionId(sessionId));
    }

    /**
     * 发送消息并获取 AI 回答
     */
    @PostMapping("/sendMessage")
    public AjaxResult sendMessage(@RequestBody ChatMessage chatMessage) {
        //只取 sessionId 与 content, 客户ID与角色由 Service 内部决定
        return success(chatMessageService.sendMessage(chatMessage.getSessionId(), chatMessage.getContent()));
    }
}
