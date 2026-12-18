package com.fast.statistics.service.impl;

import com.fast.statistics.domain.DashboardStats;
import com.fast.statistics.domain.TrendItem;
import com.fast.statistics.mapper.StatisticsMapper;
import com.fast.statistics.service.IStatisticsService;
import jakarta.annotation.Resource;
import org.springframework.stereotype.Service;

import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

/**
 * 统计看板 业务处理类
 */
@Service
public class StatisticsServiceImpl implements IStatisticsService {
    //趋势图统计天数(含今天)
    private static final int TREND_DAYS = 7;
    //趋势图日期格式, 与 SQL 中 date_format 的输出格式保持一致
    private static final DateTimeFormatter DATE_FORMATTER = DateTimeFormatter.ofPattern("yyyy-MM-dd");

    @Resource
    private StatisticsMapper statisticsMapper;

    /**
     * 查询管理端首页看板数据
     * 执行特性: 只读查询, 无写操作, 不需要事务; 共 5 次聚合查询, 数据量小, 一次性组装后返回首页
     * 注意事项: 趋势数据按天合并并在内存中补齐 7 天空档; 解决率/兜底率在 SQL 中完成除法与除零兜底
     * @return 看板数据
     */
    @Override
    public DashboardStats getDashboardData() {
        //步骤一: 会话指标
        //查询 chat_session 的会话总数与今日新增, 返回对象只填充这两个字段
        DashboardStats stats = statisticsMapper.selectSessionStats();
        //步骤二: AI 回复指标
        //单独查询 AI 消息汇总: 只统计 role='assistant' 的消息
        DashboardStats messageStats = statisticsMapper.selectAiMessageStats();
        //AI 回复消息总数
        stats.setAiMessageCount(messageStats.getAiMessageCount());
        //AI 解决率: 命中(hit=1)条数 / AI 消息数, 已在 SQL 中完成除法与除零处理
        stats.setResolveRate(messageStats.getResolveRate());
        //兜底率: 降级(fallback=1)条数 / AI 消息数, 已在 SQL 中完成除法与除零处理
        stats.setFallbackRate(messageStats.getFallbackRate());
        //步骤三: 近 7 日趋势
        //查询近 7 日每日会话数, 转成"日期 -> 会话数"映射, 便于按天对齐
        Map<String, Long> sessionMap = statisticsMapper.selectSessionTrend().stream()
                .collect(Collectors.toMap(TrendItem::getDate, TrendItem::getSessionCount));
        //查询近 7 日每日消息数, 转成"日期 -> 消息数"映射, 便于按天对齐
        Map<String, Long> messageMap = statisticsMapper.selectMessageTrend().stream()
                .collect(Collectors.toMap(TrendItem::getDate, TrendItem::getMessageCount));
        //趋势结果列表, 供前端折线图使用
        List<TrendItem> trend = new ArrayList<>();
        //从今天往前推 6 天(共 7 天)逐日组装, 保证横轴日期连续
        for (int i = TREND_DAYS - 1; i >= 0; i--) {
            //当前要组装的日期(yyyy-MM-dd)
            String date = LocalDate.now().minusDays(i).format(DATE_FORMATTER);
            //单日趋势对象
            TrendItem item = new TrendItem();
            //填入日期
            item.setDate(date);
            //填入当天会话数, 数据库没有该日期时补 0
            item.setSessionCount(sessionMap.getOrDefault(date, 0L));
            //填入当天消息数, 数据库没有该日期时补 0
            item.setMessageCount(messageMap.getOrDefault(date, 0L));
            //加入趋势列表
            trend.add(item);
        }
        //趋势数据写入看板对象
        stats.setTrend(trend);
        //步骤四: 意图分布
        //查询 AI 消息的意图分布, SQL 中已限定 role='assistant'、过滤空意图并按数量降序
        stats.setIntentDistribution(statisticsMapper.selectIntentDistribution());
        //步骤五: 知识库概览
        //查询文档数、FAQ 数、切分块数与异常数(解析失败文档 + 同步失败记录)
        stats.setKnowledge(statisticsMapper.selectKnowledgeOverview());
        //返回组装完成的看板数据
        return stats;
    }
}
