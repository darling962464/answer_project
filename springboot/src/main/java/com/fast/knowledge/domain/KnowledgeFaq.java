package com.fast.knowledge.domain;

import com.baomidou.mybatisplus.annotation.IdType;
import com.baomidou.mybatisplus.annotation.TableField;
import com.baomidou.mybatisplus.annotation.TableId;
import com.baomidou.mybatisplus.annotation.TableName;
import com.fasterxml.jackson.annotation.JsonFormat;
import lombok.Data;

import java.util.Date;

/**
 * 知识FAQ对象 knowledge_faq
 */
@Data
@TableName("knowledge_faq")
public class KnowledgeFaq {
    //FAQ ID
    @TableId(value = "faq_id", type = IdType.AUTO)
    private Long faqId;
    //分类ID
    @TableField("category_id")
    private Long categoryId;
    //问题
    @TableField("question")
    private String question;
    //标准答案
    @TableField("answer")
    private String answer;
    //相似问法(JSON数组字符串)
    @TableField("similar_questions")
    private String similarQuestions;
    //关键词(逗号分隔)
    @TableField("keywords")
    private String keywords;
    //创建时间
    @JsonFormat(pattern = "yyyy-MM-dd HH:mm:ss")
    @TableField("create_time")
    private Date createTime;
    //更新时间
    @JsonFormat(pattern = "yyyy-MM-dd HH:mm:ss")
    @TableField("update_time")
    private Date updateTime;
}
