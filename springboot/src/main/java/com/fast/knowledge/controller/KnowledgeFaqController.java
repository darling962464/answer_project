package com.fast.knowledge.controller;

import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.fast.knowledge.domain.KnowledgeFaq;
import com.fast.knowledge.service.IKnowledgeFaqService;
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
 * 知识FAQ
 */
@RestController
@RequestMapping("/knowledge/faq")
public class KnowledgeFaqController extends BaseController {
    @Resource
    private IKnowledgeFaqService knowledgeFaqService;

    /**
     * 查询FAQ列表
     */
    @GetMapping("/selectFaqList")
    public TableDataInfo selectFaqList(KnowledgeFaq faq) {
        Page<KnowledgeFaq> page = startPage();
        page = knowledgeFaqService.selectFaqList(page, faq);
        return getDataTable(page);
    }

    /**
     * 根据FAQ ID查询FAQ信息
     */
    @GetMapping("/selectFaqByFaqId/{faqId}")
    public AjaxResult selectFaqByFaqId(@PathVariable Long faqId) {
        return success(knowledgeFaqService.selectFaqByFaqId(faqId));
    }

    /**
     * 新增FAQ
     */
    @PostMapping("/insertFaq")
    public AjaxResult insertFaq(@RequestBody KnowledgeFaq faq) {
        return toAjax(knowledgeFaqService.insertFaq(faq));
    }

    /**
     * 修改FAQ
     */
    @PutMapping("/updateFaq")
    public AjaxResult updateFaq(@RequestBody KnowledgeFaq faq) {
        return toAjax(knowledgeFaqService.updateFaq(faq));
    }

    /**
     * 删除FAQ
     */
    @DeleteMapping("/deleteFaqByFaqIds/{faqIds}")
    public AjaxResult deleteFaqByFaqIds(@PathVariable Long[] faqIds) {
        return toAjax(knowledgeFaqService.deleteFaqByFaqIds(faqIds));
    }
}
