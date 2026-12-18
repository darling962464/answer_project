package com.fast.knowledge.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.fast.knowledge.domain.KnowledgeSync;
import org.apache.ibatis.annotations.Mapper;

import java.util.Map;

/**
 * 知识同步记录 Mapper
 */
@Mapper
public interface KnowledgeSyncMapper extends BaseMapper<KnowledgeSync> {

    /**
     * 统计知识语料指纹
     * 返回 faqCount、faqMaxUpdateTime、chunkCount、chunkMaxUpdateTime、maxChunkId 五个标量
     */
    Map<String, Object> selectCorpusStats();
}
