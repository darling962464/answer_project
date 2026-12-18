package com.fast.statistics.service;

import com.fast.statistics.domain.DashboardStats;

/**
 * 统计看板 业务接口
 */
public interface IStatisticsService {

    /**
     * 查询管理端首页看板数据
     * 包含会话指标、AI 解决率与兜底率、近 7 日趋势、意图分布与知识库概览
     * @return 看板数据
     */
    DashboardStats getDashboardData();
}
