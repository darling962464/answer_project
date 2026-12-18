package com.fast.knowledge.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.fast.knowledge.domain.KnowledgeFaq;
import com.fast.knowledge.mapper.KnowledgeFaqMapper;
import com.fast.knowledge.service.IKnowledgeFaqService;
import jakarta.annotation.Resource;
import org.springframework.stereotype.Service;
import org.springframework.util.StringUtils;

import java.util.Arrays;

/**
 * 知识FAQ 业务处理类
 */
@Service
public class KnowledgeFaqServiceImpl implements IKnowledgeFaqService {
    @Resource
    private KnowledgeFaqMapper knowledgeFaqMapper;

    /**
     * 分页查询FAQ列表
     * @param page 分页对象
     * @param faq 查询参数
     * @return 分页结果
     */
    @Override
    public Page<KnowledgeFaq> selectFaqList(Page<KnowledgeFaq> page, KnowledgeFaq faq) {
        LambdaQueryWrapper<KnowledgeFaq> wrapper = new LambdaQueryWrapper<>();
        //问题或关键词模糊查询(问题参数复用入参的question字段)
        wrapper.and(StringUtils.hasText(faq.getQuestion()), w -> w
                .like(KnowledgeFaq::getQuestion, faq.getQuestion())
                .or()
                .like(KnowledgeFaq::getKeywords, faq.getQuestion()));
        //分类筛选
        wrapper.eq(faq.getCategoryId() != null, KnowledgeFaq::getCategoryId, faq.getCategoryId());
        //按ID降序, 最新录入的FAQ排在前面
        wrapper.orderByDesc(KnowledgeFaq::getFaqId);
        return knowledgeFaqMapper.selectPage(page, wrapper);
    }

    /**
     * 根据FAQ ID查询FAQ信息
     * @param faqId FAQ ID
     * @return FAQ信息
     */
    @Override
    public KnowledgeFaq selectFaqByFaqId(Long faqId) {
        return knowledgeFaqMapper.selectById(faqId);
    }

    /**
     * 新增FAQ
     * @param faq FAQ信息
     * @return 是否新增成功
     */
    @Override
    public int insertFaq(KnowledgeFaq faq) {
        //新增FAQ(主键自增回填, 创建/更新时间由数据库默认值填充)
        return knowledgeFaqMapper.insert(faq);
    }

    /**
     * 修改FAQ
     * @param faq FAQ信息
     * @return 是否修改成功
     */
    @Override
    public int updateFaq(KnowledgeFaq faq) {
        //修改FAQ(动态更新, 更新时间由数据库自动维护)
        return knowledgeFaqMapper.updateById(faq);
    }

    /**
     * 删除FAQ
     * @param faqIds FAQ ID数组
     * @return 是否删除成功
     */
    @Override
    public int deleteFaqByFaqIds(Long[] faqIds) {
        //批量删除FAQ(检索索引阶段再补同步清理)
        return knowledgeFaqMapper.deleteBatchIds(Arrays.asList(faqIds));
    }
}
