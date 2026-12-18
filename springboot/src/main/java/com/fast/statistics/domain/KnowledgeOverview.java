package com.fast.statistics.domain;

import lombok.Data;

/**
 * 知识库概览数据对象
 */
@Data
public class KnowledgeOverview {
    //文档数
    private Long docCount;
    //FAQ 数
    private Long faqCount;
    //文档切分块数
    private Long chunkCount;
    //异常数(解析失败文档数 + 同步失败记录数)
    private Long abnormalCount;
}
