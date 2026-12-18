package com.fast.statistics.domain;

import lombok.Data;

import java.util.List;

/**
 * 管理端首页统计看板数据对象
 * 同时作为会话统计与 AI 消息统计两个聚合查询的承接对象, 未查询的字段保持为空
 */
@Data
public class DashboardStats {
    //会话总数
    private Long sessionTotal;
    //今日新增会话数
    private Long todaySessionCount;
    //AI 回复消息数
    private Long aiMessageCount;
    //AI 解决率(0-1 小数, 命中消息数 / AI 回复消息数)
    private Double resolveRate;
    //兜底率(0-1 小数, 降级消息数 / AI 回复消息数)
    private Double fallbackRate;
    //近 7 日趋势
    private List<TrendItem> trend;
    //意图分布
    private List<NameValue> intentDistribution;
    //知识库概览
    private KnowledgeOverview knowledge;
}
