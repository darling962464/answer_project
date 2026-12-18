package com.fast.knowledge.controller;

import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.fast.knowledge.domain.KnowledgeSync;
import com.fast.knowledge.service.IKnowledgeSyncTaskService;
import com.fast.system.controller.BaseController;
import com.fast.system.domain.AjaxResult;
import com.fast.system.domain.TableDataInfo;
import jakarta.annotation.Resource;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

/**
 * 知识同步任务(手动重建索引与同步历史)
 *
 * 与 KnowledgeSyncController(状态查询)共用 /knowledge/sync 前缀, 子路径互不重复;
 * 前端最终访问路径: /knowledge/sync/rebuildIndex、/knowledge/sync/selectSyncList
 */
@RestController
@RequestMapping("/knowledge/sync")
public class KnowledgeSyncTaskController extends BaseController {
    @Resource
    private IKnowledgeSyncTaskService knowledgeSyncTaskService;

    /**
     * 手动重建知识索引: 全量重新向量化, 并把本次结果写入同步记录
     */
    @PostMapping("/rebuildIndex")
    public AjaxResult rebuildIndex() {
        //调 FastAPI 强制重建: 失败由 Service 先写失败记录再抛 RuntimeException,
        //经 GlobalExceptionHandler 统一转成 {code:500, msg:失败原因} 供前端 toast 展示
        Map<String, Object> result = knowledgeSyncTaskService.rebuildIndex();
        //空库(没有任何 FAQ 与已解析文档块): 重建成功但提示暂无可同步内容
        if (result.get("itemCount") == null || Integer.valueOf(0).equals(result.get("itemCount"))) {
            return AjaxResult.success("知识库暂无可同步内容", result);
        }
        //正常重建: 返回统计结果供页面展示
        return AjaxResult.success("索引重建成功", result);
    }

    /**
     * 查询同步历史(分页, 可按同步结果筛选)
     */
    @GetMapping("/selectSyncList")
    public TableDataInfo selectSyncList(@RequestParam(value = "syncStatus", required = false) Integer syncStatus) {
        //从请求中取分页参数, 按同步ID降序, 可按同步结果筛选
        Page<KnowledgeSync> page = startPage();
        page = knowledgeSyncTaskService.selectSyncList(page, syncStatus);
        return getDataTable(page);
    }
}
