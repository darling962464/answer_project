package com.fast.statistics.mapper;

import com.fast.statistics.domain.DashboardStats;
import com.fast.statistics.domain.KnowledgeOverview;
import com.fast.statistics.domain.NameValue;
import com.fast.statistics.domain.TrendItem;
import org.apache.ibatis.annotations.Mapper;

import java.util.List;

/**
 * 统计看板 Mapper
 * 仅包含聚合统计查询, 不继承 BaseMapper(统计数据无单一对应实体)
 */
@Mapper
public interface StatisticsMapper {

    /**
     * 统计会话总量与今日新增会话数
     * @return 仅填充 sessionTotal、todaySessionCount 两个字段
     */
    DashboardStats selectSessionStats();

    /**
     * 统计 AI 回复消息的解决率与兜底率
     * 解决率 = 命中消息数 / AI 回复消息数, 兜底率 = 降级消息数 / AI 回复消息数
     * @return 仅填充 aiMessageCount、resolveRate、fallbackRate 三个字段
     */
    DashboardStats selectAiMessageStats();

    /**
     * 统计近 7 日每日会话数
     * @return 日期与当日会话数列表(仅包含有数据的日期)
     */
    List<TrendItem> selectSessionTrend();

    /**
     * 统计近 7 日每日消息数
     * @return 日期与当日消息数列表(仅包含有数据的日期)
     */
    List<TrendItem> selectMessageTrend();

    /**
     * 统计 AI 回复消息的意图分布
     * @return 意图名称与消息数量列表(按数量降序)
     */
    List<NameValue> selectIntentDistribution();

    /**
     * 统计知识库概览
     * @return 文档数、FAQ 数、切分块数与异常数
     */
    KnowledgeOverview selectKnowledgeOverview();
}
