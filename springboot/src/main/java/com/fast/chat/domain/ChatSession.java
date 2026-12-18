package com.fast.chat.domain;

import com.baomidou.mybatisplus.annotation.IdType;
import com.baomidou.mybatisplus.annotation.TableField;
import com.baomidou.mybatisplus.annotation.TableId;
import com.baomidou.mybatisplus.annotation.TableName;
import com.fasterxml.jackson.annotation.JsonFormat;
import lombok.Data;

import java.util.Date;

/**
 * 客户会话对象 chat_session
 */
@Data
@TableName("chat_session")
public class ChatSession {
    //会话ID
    @TableId(value = "session_id", type = IdType.AUTO)
    private Long sessionId;
    //客户ID
    @TableField("user_id")
    private Long userId;
    //会话标题
    @TableField("session_title")
    private String sessionTitle;
    //会话状态(0进行中 1已结束)
    @TableField("session_status")
    private Integer sessionStatus;
    //消息条数
    @TableField("message_count")
    private Integer messageCount;
    //最后消息时间
    @JsonFormat(pattern = "yyyy-MM-dd HH:mm:ss")
    @TableField("last_message_time")
    private Date lastMessageTime;
    //结束时间
    @JsonFormat(pattern = "yyyy-MM-dd HH:mm:ss")
    @TableField("end_time")
    private Date endTime;
    //创建时间
    @JsonFormat(pattern = "yyyy-MM-dd HH:mm:ss")
    @TableField("create_time")
    private Date createTime;
    //更新时间
    @JsonFormat(pattern = "yyyy-MM-dd HH:mm:ss")
    @TableField("update_time")
    private Date updateTime;
}
