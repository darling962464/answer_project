package com.fast.knowledge.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.fast.knowledge.domain.KnowledgeCategory;
import org.apache.ibatis.annotations.Mapper;

/**
 * 知识分类 Mapper
 */
@Mapper
public interface KnowledgeCategoryMapper extends BaseMapper<KnowledgeCategory> {

}
