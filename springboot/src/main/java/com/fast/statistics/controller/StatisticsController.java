package com.fast.statistics.controller;

import com.fast.statistics.service.IStatisticsService;
import com.fast.system.controller.BaseController;
import com.fast.system.domain.AjaxResult;
import jakarta.annotation.Resource;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * 统计看板
 */
@RestController
@RequestMapping("/statistics")
public class StatisticsController extends BaseController {
    @Resource
    private IStatisticsService statisticsService;

    /**
     * 查询管理端首页看板数据
     */
    @GetMapping("/getDashboardData")
    public AjaxResult getDashboardData() {
        return success(statisticsService.getDashboardData());
    }
}
