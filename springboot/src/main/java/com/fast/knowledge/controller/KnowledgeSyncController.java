package com.fast.knowledge.controller;

import com.fast.knowledge.service.IKnowledgeSyncService;
import com.fast.system.controller.BaseController;
import com.fast.system.domain.AjaxResult;
import jakarta.annotation.Resource;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * 知识同步
 */
@RestController
@RequestMapping("/knowledge/sync")
public class KnowledgeSyncController extends BaseController {
    @Resource
    private IKnowledgeSyncService knowledgeSyncService;

    /**
     * 查询知识同步状态(MySQL 语料指纹与 FastAPI 索引指纹比对)
     */
    @GetMapping("/selectSyncStatus")
    public AjaxResult selectSyncStatus() {
        //AI 服务不可达时 Service 会降级返回 aiAvailable=false, 不会抛异常
        return success(knowledgeSyncService.selectSyncStatus());
    }
}
