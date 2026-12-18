package com.fast.knowledge.domain;

import com.baomidou.mybatisplus.annotation.IdType;
import com.baomidou.mybatisplus.annotation.TableField;
import com.baomidou.mybatisplus.annotation.TableId;
import com.baomidou.mybatisplus.annotation.TableName;
import com.fasterxml.jackson.annotation.JsonFormat;
import lombok.Data;

import java.util.Date;

/**
 * 知识文档切分块对象 knowledge_document_chunk
 */
@Data
@TableName("knowledge_document_chunk")
public class KnowledgeDocumentChunk {
    //切分块ID
    @TableId(value = "chunk_id", type = IdType.AUTO)
    private Long chunkId;
    //文档ID
    @TableField("doc_id")
    private Long docId;
    //分类ID
    @TableField("category_id")
    private Long categoryId;
    //块序号(从1开始)
    @TableField("chunk_index")
    private Integer chunkIndex;
    //块内容
    @TableField("content")
    private String content;
    //字符数
    @TableField("char_count")
    private Integer charCount;
    //创建时间
    @JsonFormat(pattern = "yyyy-MM-dd HH:mm:ss")
    @TableField("create_time")
    private Date createTime;
    //更新时间
    @JsonFormat(pattern = "yyyy-MM-dd HH:mm:ss")
    @TableField("update_time")
    private Date updateTime;
}
