package com.fast.knowledge.domain;

import com.baomidou.mybatisplus.annotation.IdType;
import com.baomidou.mybatisplus.annotation.TableField;
import com.baomidou.mybatisplus.annotation.TableId;
import com.baomidou.mybatisplus.annotation.TableName;
import com.fasterxml.jackson.annotation.JsonFormat;
import lombok.Data;

import java.util.Date;

/**
 * 知识同步记录对象 knowledge_sync
 */
@Data
@TableName("knowledge_sync")
public class KnowledgeSync {
    //同步记录ID
    @TableId(value = "sync_id", type = IdType.AUTO)
    private Long syncId;
    //同步结果(1已同步 2失败)
    @TableField("sync_status")
    private Integer syncStatus;
    //索引条数
    @TableField("item_count")
    private Integer itemCount;
    //FAQ条数
    @TableField("faq_count")
    private Integer faqCount;
    //文档块数
    @TableField("chunk_count")
    private Integer chunkCount;
    //同步耗时(毫秒)
    @TableField("elapsed_ms")
    private Integer elapsedMs;
    //失败原因
    @TableField("error_msg")
    private String errorMsg;
    //操作人
    @TableField("operator")
    private String operator;
    //同步时间
    @JsonFormat(pattern = "yyyy-MM-dd HH:mm:ss")
    @TableField("create_time")
    private Date createTime;
}
