package com.fast.knowledge.service;

import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.fast.knowledge.domain.KnowledgeFaq;

/**
 * 知识FAQ Service接口
 */
public interface IKnowledgeFaqService {

    /**
     * 分页查询FAQ列表
     * @param page 分页对象
     * @param faq 查询参数
     * @return 分页结果
     */
    Page<KnowledgeFaq> selectFaqList(Page<KnowledgeFaq> page, KnowledgeFaq faq);

    /**
     * 根据FAQ ID查询FAQ信息
     * @param faqId FAQ ID
     * @return FAQ信息
     */
    KnowledgeFaq selectFaqByFaqId(Long faqId);

    /**
     * 新增FAQ
     * @param faq FAQ信息
     * @return 是否新增成功
     */
    int insertFaq(KnowledgeFaq faq);

    /**
     * 修改FAQ
     * @param faq FAQ信息
     * @return 是否修改成功
     */
    int updateFaq(KnowledgeFaq faq);

    /**
     * 删除FAQ
     * @param faqIds FAQ ID数组
     * @return 是否删除成功
     */
    int deleteFaqByFaqIds(Long[] faqIds);
}
