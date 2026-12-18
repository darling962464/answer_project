package com.fast.chat.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fast.chat.domain.ChatAnswerResult;
import com.fast.chat.domain.ChatMessage;
import com.fast.chat.domain.ChatSession;
import com.fast.chat.mapper.ChatMessageMapper;
import com.fast.chat.mapper.ChatSessionMapper;
import com.fast.chat.service.AiChatClient;
import com.fast.chat.service.IChatMessageService;
import com.fast.chat.service.IChatSessionService;
import com.fast.system.utils.SecurityUtils;
import jakarta.annotation.Resource;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.util.StringUtils;

import java.util.ArrayList;
import java.util.Date;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * 客户会话消息 业务处理类
 */
@Service
public class ChatMessageServiceImpl implements IChatMessageService {
    //消息角色: user客户 assistant AI
    private static final String ROLE_USER = "user";
    private static final String ROLE_ASSISTANT = "assistant";
    //会话状态: 1已结束
    private static final int STATUS_ENDED = 1;
    //问题长度上限: 与 FastAPI 问答服务的截断保持一致
    private static final int MAX_CONTENT_CHARS = 500;
    //首条消息生成会话标题的截取长度
    private static final int MAX_TITLE_CHARS = 30;
    //降级原因截断长度: 防止异常堆栈撑大字段
    private static final int MAX_FALLBACK_REASON_CHARS = 200;

    @Resource
    private ChatMessageMapper chatMessageMapper;
    @Resource
    private ChatSessionMapper chatSessionMapper;
    @Resource
    private IChatSessionService chatSessionService;
    @Resource
    private AiChatClient aiChatClient;
    @Resource
    private ObjectMapper objectMapper;

    /**
     * 查询指定会话的全部消息(校验归属当前登录客户, 按消息ID升序)
     * @param sessionId 会话ID
     * @return 消息列表
     */
    @Override
    public List<ChatMessage> selectMessagesBySessionId(Long sessionId) {
        //先校验归属: 不存在或非本人会话统一抛"会话不存在"
        chatSessionService.selectSessionBySessionId(sessionId);
        //按消息ID升序返回完整历史, 已结束会话同样可回看
        return chatMessageMapper.selectList(new LambdaQueryWrapper<ChatMessage>()
                .eq(ChatMessage::getSessionId, sessionId)
                .orderByAsc(ChatMessage::getMessageId));
    }

    /**
     * 发送消息: 落库客户消息 -> 调用 AI 问答 -> 落库 AI 消息 -> 回写会话统计
     * @param sessionId 会话ID
     * @param content 客户问题
     * @return 会话、客户消息与 AI 消息
     */
    @Override
    @Transactional
    public Map<String, Object> sendMessage(Long sessionId, String content) {
        // ---------- 1. 内容校验: 去空白后为空不允许发送, 超长截断与 FastAPI 一致 ----------
        String text = content == null ? "" : content.trim();
        if (!StringUtils.hasText(text)) {
            throw new RuntimeException("请输入咨询内容");
        }
        if (text.length() > MAX_CONTENT_CHARS) {
            text = text.substring(0, MAX_CONTENT_CHARS);
        }

        // ---------- 2. 会话校验: 归属当前客户, 已结束会话拒绝发送 ----------
        ChatSession session = chatSessionService.selectSessionBySessionId(sessionId);
        if (Integer.valueOf(STATUS_ENDED).equals(session.getSessionStatus())) {
            throw new RuntimeException("该会话已结束，请新建对话");
        }

        // ---------- 3. 历史组装: 最近 10 条按时间倒序取出后再反转为升序, 本轮问题不入 history ----------
        List<ChatMessage> recentMessages = chatMessageMapper.selectList(new LambdaQueryWrapper<ChatMessage>()
                .eq(ChatMessage::getSessionId, sessionId)
                .orderByDesc(ChatMessage::getMessageId)
                .last("limit 10"));
        List<Map<String, String>> history = new ArrayList<>();
        for (int i = recentMessages.size() - 1; i >= 0; i--) {
            ChatMessage item = recentMessages.get(i);
            Map<String, String> historyItem = new LinkedHashMap<>();
            historyItem.put("role", item.getRole());
            historyItem.put("content", item.getContent());
            history.add(historyItem);
        }

        // ---------- 4. 落库客户消息(客户ID一律取当前登录用户) ----------
        Long userId = SecurityUtils.getUserId();
        ChatMessage userMessage = new ChatMessage();
        userMessage.setSessionId(sessionId);
        userMessage.setUserId(userId);
        userMessage.setRole(ROLE_USER);
        userMessage.setContent(text);
        userMessage.setCreateTime(new Date());
        chatMessageMapper.insert(userMessage);

        // ---------- 5. 调用 AI 问答: 异常直接向上抛, 整轮由事务回滚 ----------
        ChatAnswerResult.ChatAnswer answer = aiChatClient.chat(text, history);

        // ---------- 6. 落库 AI 消息: 答案 + 来源引用(JSON) + 意图元数据 ----------
        String sourcesJson;
        try {
            //无来源时序列化为空数组, 前端统一按数组解析
            sourcesJson = objectMapper.writeValueAsString(
                    answer.getSources() == null ? new ArrayList<>() : answer.getSources());
        } catch (JsonProcessingException e) {
            throw new RuntimeException("来源数据序列化失败");
        }
        String fallbackReason = answer.getFallbackReason();
        if (fallbackReason != null && fallbackReason.length() > MAX_FALLBACK_REASON_CHARS) {
            fallbackReason = fallbackReason.substring(0, MAX_FALLBACK_REASON_CHARS);
        }
        ChatMessage aiMessage = new ChatMessage();
        aiMessage.setSessionId(sessionId);
        aiMessage.setUserId(userId);
        aiMessage.setRole(ROLE_ASSISTANT);
        aiMessage.setContent(answer.getAnswer());
        aiMessage.setSources(sourcesJson);
        if (answer.getIntent() != null) {
            aiMessage.setIntentCode(answer.getIntent().getIntentCode());
            aiMessage.setIntentName(answer.getIntent().getIntentName());
            aiMessage.setConfidence(answer.getIntent().getConfidence());
            aiMessage.setEmotion(answer.getIntent().getEmotion());
            aiMessage.setUrgency(answer.getIntent().getUrgency());
        }
        aiMessage.setHit(Boolean.TRUE.equals(answer.getHit()) ? 1 : 0);
        aiMessage.setRetrievalTotal(answer.getRetrievalTotal());
        aiMessage.setFallback(Boolean.TRUE.equals(answer.getFallback()) ? 1 : 0);
        aiMessage.setFallbackReason(fallbackReason);
        aiMessage.setAiElapsedMs(answer.getElapsedMs());
        aiMessage.setCreateTime(new Date());
        chatMessageMapper.insert(aiMessage);

        // ---------- 7. 回写会话三列: 消息条数 +2、最后消息时间; 首条消息时用问题生成标题 ----------
        LambdaUpdateWrapper<ChatSession> updateWrapper = new LambdaUpdateWrapper<>();
        updateWrapper.eq(ChatSession::getSessionId, sessionId)
                .setSql("message_count = message_count + 2")
                .set(ChatSession::getLastMessageTime, new Date());
        if (Integer.valueOf(0).equals(session.getMessageCount())) {
            String title = text.length() > MAX_TITLE_CHARS ? text.substring(0, MAX_TITLE_CHARS) : text;
            updateWrapper.set(ChatSession::getSessionTitle, title);
        }
        chatSessionMapper.update(null, updateWrapper);

        // ---------- 8. 返回: 回查更新后会话 + 本轮两条消息, 供前端回填标题与追加气泡 ----------
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("session", chatSessionMapper.selectById(sessionId));
        result.put("userMessage", userMessage);
        result.put("aiMessage", aiMessage);
        return result;
    }
}
