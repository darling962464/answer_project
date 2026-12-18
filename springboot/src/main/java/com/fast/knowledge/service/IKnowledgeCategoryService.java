package com.fast.knowledge.service;

import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.fast.knowledge.domain.KnowledgeCategory;

import java.util.List;

/**
 * 知识分类 Service接口
 */
public interface IKnowledgeCategoryService {

    /**
     * 分页查询知识分类列表
     * @param page 分页对象
     * @param category 查询参数
     * @return 分页结果
     */
    Page<KnowledgeCategory> selectCategoryList(Page<KnowledgeCategory> page, KnowledgeCategory category);

    /**
     * 查询分类下拉选项
     * @return 分类列表(按排序号升序)
     */
    List<KnowledgeCategory> selectCategoryOptions();

    /**
     * 根据分类ID查询分类信息
     * @param categoryId 分类ID
     * @return 分类信息
     */
    KnowledgeCategory selectCategoryByCategoryId(Long categoryId);

    /**
     * 新增知识分类
     * @param category 分类信息
     * @return 是否新增成功
     */
    int insertCategory(KnowledgeCategory category);

    /**
     * 修改知识分类
     * @param category 分类信息
     * @return 是否修改成功
     */
    int updateCategory(KnowledgeCategory category);

    /**
     * 删除知识分类
     * @param categoryIds 分类ID数组
     * @return 是否删除成功
     */
    int deleteCategoryByCategoryIds(Long[] categoryIds);

    /**
     * 修改知识分类启停状态
     * @param category 分类信息(含分类ID与启停状态)
     * @return 是否修改成功
     */
    int changeStatus(KnowledgeCategory category);
}
