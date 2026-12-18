package com.fast.chat.domain;

import com.baomidou.mybatisplus.annotation.IdType;
import com.baomidou.mybatisplus.annotation.TableField;
import com.baomidou.mybatisplus.annotation.TableId;
import com.baomidou.mybatisplus.annotation.TableName;
import com.fasterxml.jackson.annotation.JsonFormat;
import lombok.Data;

import java.math.BigDecimal;
import java.util.Date;

/**
 * 客户会话消息对象 chat_message
 */
@Data
@TableName("chat_message")
public class ChatMessage {
    //消息ID
    @TableId(value = "message_id", type = IdType.AUTO)
    private Long messageId;
    //会话ID
    @TableField("session_id")
    private Long sessionId;
    //客户ID
    @TableField("user_id")
    private Long userId;
    //角色(user客户 assistant AI)
    @TableField("role")
    private String role;
    //消息内容
    @TableField("content")
    private String content;
    //来源引用(JSON 数组字符串, 仅AI消息)
    @TableField("sources")
    private String sources;
    //意图编码
    @TableField("intent_code")
    private String intentCode;
    //意图名称
    @TableField("intent_name")
    private String intentName;
    //意图置信度
    @TableField("confidence")
    private BigDecimal confidence;
    //情绪(positive/neutral/negative)
    @TableField("emotion")
    private String emotion;
    //紧急度(high/medium/low)
    @TableField("urgency")
    private String urgency;
    //是否命中(0否 1是)
    @TableField("hit")
    private Integer hit;
    //召回条数
    @TableField("retrieval_total")
    private Integer retrievalTotal;
    //是否生成降级(0否 1是)
    @TableField("fallback")
    private Integer fallback;
    //降级原因
    @TableField("fallback_reason")
    private String fallbackReason;
    //AI耗时(毫秒)
    @TableField("ai_elapsed_ms")
    private Integer aiElapsedMs;
    //创建时间
    @JsonFormat(pattern = "yyyy-MM-dd HH:mm:ss")
    @TableField("create_time")
    private Date createTime;
}
