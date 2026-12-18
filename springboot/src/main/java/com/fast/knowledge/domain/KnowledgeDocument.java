package com.fast.knowledge.domain;

import com.baomidou.mybatisplus.annotation.IdType;
import com.baomidou.mybatisplus.annotation.TableField;
import com.baomidou.mybatisplus.annotation.TableId;
import com.baomidou.mybatisplus.annotation.TableName;
import com.fasterxml.jackson.annotation.JsonFormat;
import lombok.Data;

import java.util.Date;

/**
 * 知识文档对象 knowledge_document
 */
@Data
@TableName("knowledge_document")
public class KnowledgeDocument {
    //文档ID
    @TableId(value = "doc_id", type = IdType.AUTO)
    private Long docId;
    //分类ID
    @TableField("category_id")
    private Long categoryId;
    //文档名称
    @TableField("doc_name")
    private String docName;
    //存储文件名
    @TableField("file_name")
    private String fileName;
    //文件访问路径
    @TableField("file_url")
    private String fileUrl;
    //文件类型(pdf/docx/txt/md)
    @TableField("file_type")
    private String fileType;
    //文件大小(字节)
    @TableField("file_size")
    private Long fileSize;
    //解析状态(0待解析 1解析中 2解析成功 3解析失败)
    @TableField("parse_status")
    private Integer parseStatus;
    //切分块数
    @TableField("chunk_count")
    private Integer chunkCount;
    //解析失败原因
    @TableField("error_msg")
    private String errorMsg;
    //创建时间
    @JsonFormat(pattern = "yyyy-MM-dd HH:mm:ss")
    @TableField("create_time")
    private Date createTime;
    //更新时间
    @JsonFormat(pattern = "yyyy-MM-dd HH:mm:ss")
    @TableField("update_time")
    private Date updateTime;
}
