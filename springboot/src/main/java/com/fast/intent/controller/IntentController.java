package com.fast.intent.controller;

import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.fast.intent.domain.Intent;
import com.fast.intent.service.IIntentService;
import com.fast.system.controller.BaseController;
import com.fast.system.domain.AjaxResult;
import com.fast.system.domain.TableDataInfo;
import jakarta.annotation.Resource;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * 意图配置
 */
@RestController
@RequestMapping("/intent")
public class IntentController extends BaseController {
    @Resource
    private IIntentService intentService;

    /**
     * 查询意图列表
     */
    @GetMapping("/selectIntentList")
    public TableDataInfo selectIntentList(Intent intent) {
        Page<Intent> page = startPage();
        page = intentService.selectIntentList(page, intent);
        return getDataTable(page);
    }

    /**
     * 根据意图 ID查询意图信息
     */
    @GetMapping("/selectIntentByIntentId/{intentId}")
    public AjaxResult selectIntentByIntentId(@PathVariable Long intentId) {
        return success(intentService.selectIntentByIntentId(intentId));
    }

    /**
     * 新增意图
     */
    @PostMapping("/insertIntent")
    public AjaxResult insertIntent(@RequestBody Intent intent) {
        return toAjax(intentService.insertIntent(intent));
    }

    /**
     * 修改意图
     */
    @PutMapping("/updateIntent")
    public AjaxResult updateIntent(@RequestBody Intent intent) {
        return toAjax(intentService.updateIntent(intent));
    }

    /**
     * 删除意图
     */
    @DeleteMapping("/deleteIntentByIntentIds/{intentIds}")
    public AjaxResult deleteIntentByIntentIds(@PathVariable Long[] intentIds) {
        return toAjax(intentService.deleteIntentByIntentIds(intentIds));
    }
}
