package com.fast.knowledge.controller;

import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.fast.knowledge.domain.KnowledgeCategory;
import com.fast.knowledge.service.IKnowledgeCategoryService;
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
 * 知识分类
 */
@RestController
@RequestMapping("/knowledge/category")
public class KnowledgeCategoryController extends BaseController {
    @Resource
    private IKnowledgeCategoryService knowledgeCategoryService;

    /**
     * 查询知识分类列表
     */
    @GetMapping("/selectCategoryList")
    public TableDataInfo selectCategoryList(KnowledgeCategory category) {
        Page<KnowledgeCategory> page = startPage();
        page = knowledgeCategoryService.selectCategoryList(page, category);
        return getDataTable(page);
    }

    /**
     * 查询分类下拉选项(全部分类, 供FAQ筛选与表单下拉)
     */
    @GetMapping("/selectCategoryOptions")
    public AjaxResult selectCategoryOptions() {
        return success(knowledgeCategoryService.selectCategoryOptions());
    }

    /**
     * 根据分类ID查询分类信息
     */
    @GetMapping("/selectCategoryByCategoryId/{categoryId}")
    public AjaxResult selectCategoryByCategoryId(@PathVariable Long categoryId) {
        return success(knowledgeCategoryService.selectCategoryByCategoryId(categoryId));
    }

    /**
     * 新增知识分类
     */
    @PostMapping("/insertCategory")
    public AjaxResult insertCategory(@RequestBody KnowledgeCategory category) {
        return toAjax(knowledgeCategoryService.insertCategory(category));
    }

    /**
     * 修改知识分类
     */
    @PutMapping("/updateCategory")
    public AjaxResult updateCategory(@RequestBody KnowledgeCategory category) {
        return toAjax(knowledgeCategoryService.updateCategory(category));
    }

    /**
     * 删除知识分类
     */
    @DeleteMapping("/deleteCategoryByCategoryIds/{categoryIds}")
    public AjaxResult deleteCategoryByCategoryIds(@PathVariable Long[] categoryIds) {
        return toAjax(knowledgeCategoryService.deleteCategoryByCategoryIds(categoryIds));
    }

    /**
     * 修改知识分类启停状态
     */
    @PutMapping("/changeStatus")
    public AjaxResult changeStatus(@RequestBody KnowledgeCategory category) {
        return toAjax(knowledgeCategoryService.changeStatus(category));
    }
}
