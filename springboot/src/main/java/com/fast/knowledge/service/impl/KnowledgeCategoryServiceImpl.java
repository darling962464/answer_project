package com.fast.knowledge.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.fast.knowledge.domain.KnowledgeCategory;
import com.fast.knowledge.domain.KnowledgeDocument;
import com.fast.knowledge.domain.KnowledgeFaq;
import com.fast.knowledge.mapper.KnowledgeCategoryMapper;
import com.fast.knowledge.mapper.KnowledgeDocumentMapper;
import com.fast.knowledge.mapper.KnowledgeFaqMapper;
import com.fast.knowledge.service.IKnowledgeCategoryService;
import jakarta.annotation.Resource;
import org.springframework.stereotype.Service;
import org.springframework.util.StringUtils;

import java.util.Arrays;
import java.util.List;

/**
 * 知识分类 业务处理类
 */
@Service
public class KnowledgeCategoryServiceImpl implements IKnowledgeCategoryService {
    @Resource
    private KnowledgeCategoryMapper knowledgeCategoryMapper;
    @Resource
    private KnowledgeFaqMapper knowledgeFaqMapper;
    @Resource
    private KnowledgeDocumentMapper knowledgeDocumentMapper;

    /**
     * 分页查询知识分类列表
     * @param page 分页对象
     * @param category 查询参数
     * @return 分页结果
     */
    @Override
    public Page<KnowledgeCategory> selectCategoryList(Page<KnowledgeCategory> page, KnowledgeCategory category) {
        LambdaQueryWrapper<KnowledgeCategory> wrapper = new LambdaQueryWrapper<>();
        //分类名称模糊查询
        wrapper.like(StringUtils.hasText(category.getCategoryName()),
                KnowledgeCategory::getCategoryName, category.getCategoryName());
        //状态筛选
        wrapper.eq(category.getStatus() != null, KnowledgeCategory::getStatus, category.getStatus());
        //按排序号升序, 同序号按ID升序保证顺序稳定
        wrapper.orderByAsc(KnowledgeCategory::getSortNum)
                .orderByAsc(KnowledgeCategory::getCategoryId);
        return knowledgeCategoryMapper.selectPage(page, wrapper);
    }

    /**
     * 查询分类下拉选项
     * @return 分类列表(按排序号升序)
     */
    @Override
    public List<KnowledgeCategory> selectCategoryOptions() {
        //按排序号升序返回全部分类, 状态由前端按场景过滤(表单只展示启用分类)
        return knowledgeCategoryMapper.selectList(new LambdaQueryWrapper<KnowledgeCategory>()
                .orderByAsc(KnowledgeCategory::getSortNum)
                .orderByAsc(KnowledgeCategory::getCategoryId));
    }

    /**
     * 根据分类ID查询分类信息
     * @param categoryId 分类ID
     * @return 分类信息
     */
    @Override
    public KnowledgeCategory selectCategoryByCategoryId(Long categoryId) {
        return knowledgeCategoryMapper.selectById(categoryId);
    }

    /**
     * 新增知识分类
     * @param category 分类信息
     * @return 是否新增成功
     */
    @Override
    public int insertCategory(KnowledgeCategory category) {
        //分类名称非空校验
        if (!StringUtils.hasText(category.getCategoryName())) {
            throw new RuntimeException("分类名称不能为空");
        }
        //未指定状态时默认启用
        if (category.getStatus() == null) {
            category.setStatus(1);
        }
        //未指定排序号时, 取当前最大排序号+1, 追加到末尾
        if (category.getSortNum() == null) {
            KnowledgeCategory last = knowledgeCategoryMapper.selectOne(
                    new LambdaQueryWrapper<KnowledgeCategory>()
                            .orderByDesc(KnowledgeCategory::getSortNum)
                            .last("LIMIT 1"));
            category.setSortNum(last == null ? 1 : last.getSortNum() + 1);
        }
        //新增分类(主键自增回填, 创建/更新时间由数据库默认值填充)
        return knowledgeCategoryMapper.insert(category);
    }

    /**
     * 修改知识分类
     * @param category 分类信息
     * @return 是否修改成功
     */
    @Override
    public int updateCategory(KnowledgeCategory category) {
        //修改分类(动态更新, 排序号为空时保持原值, 更新时间由数据库自动维护)
        return knowledgeCategoryMapper.updateById(category);
    }

    /**
     * 删除知识分类
     * @param categoryIds 分类ID数组
     * @return 是否删除成功
     */
    @Override
    public int deleteCategoryByCategoryIds(Long[] categoryIds) {
        //删除前引用校验: 分类下存在FAQ或文档时禁止删除
        for (Long categoryId : categoryIds) {
            //先取分类名用于提示(分类已被删除时用ID兜底)
            KnowledgeCategory category = knowledgeCategoryMapper.selectById(categoryId);
            String categoryName = category == null ? String.valueOf(categoryId) : category.getCategoryName();
            //FAQ引用校验
            Long faqCount = knowledgeFaqMapper.selectCount(
                    new LambdaQueryWrapper<KnowledgeFaq>()
                            .eq(KnowledgeFaq::getCategoryId, categoryId));
            if (faqCount != null && faqCount > 0) {
                throw new RuntimeException("分类【" + categoryName + "】下存在FAQ，无法删除");
            }
            //文档引用校验
            Long documentCount = knowledgeDocumentMapper.selectCount(
                    new LambdaQueryWrapper<KnowledgeDocument>()
                            .eq(KnowledgeDocument::getCategoryId, categoryId));
            if (documentCount != null && documentCount > 0) {
                throw new RuntimeException("分类【" + categoryName + "】下存在文档，无法删除");
            }
        }
        //批量删除分类
        return knowledgeCategoryMapper.deleteBatchIds(Arrays.asList(categoryIds));
    }

    /**
     * 修改知识分类启停状态
     * @param category 分类信息(含分类ID与启停状态)
     * @return 是否修改成功
     */
    @Override
    public int changeStatus(KnowledgeCategory category) {
        //只更新状态字段, 更新时间由数据库自动维护
        LambdaUpdateWrapper<KnowledgeCategory> wrapper = new LambdaUpdateWrapper<>();
        wrapper.eq(KnowledgeCategory::getCategoryId, category.getCategoryId())
                .set(KnowledgeCategory::getStatus, category.getStatus());
        return knowledgeCategoryMapper.update(null, wrapper);
    }
}
