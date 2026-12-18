package com.fast.knowledge.domain;

import com.baomidou.mybatisplus.annotation.IdType;
import com.baomidou.mybatisplus.annotation.TableField;
import com.baomidou.mybatisplus.annotation.TableId;
import com.baomidou.mybatisplus.annotation.TableName;
import com.fasterxml.jackson.annotation.JsonFormat;
import lombok.Data;

import java.util.Date;

/**
 * 知识分类对象 knowledge_category
 */
@Data
@TableName("knowledge_category")
public class KnowledgeCategory {
    //分类ID
    @TableId(value = "category_id", type = IdType.AUTO)
    private Long categoryId;
    //分类名称
    @TableField("category_name")
    private String categoryName;
    //分类描述
    @TableField("description")
    private String description;
    //排序号
    @TableField("sort_num")
    private Integer sortNum;
    //启停状态(1启用 0停用)
    @TableField("status")
    private Integer status;
    //创建时间
    @JsonFormat(pattern = "yyyy-MM-dd HH:mm:ss")
    @TableField("create_time")
    private Date createTime;
    //更新时间
    @JsonFormat(pattern = "yyyy-MM-dd HH:mm:ss")
    @TableField("update_time")
    private Date updateTime;
}
