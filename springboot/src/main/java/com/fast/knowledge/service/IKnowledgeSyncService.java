package com.fast.knowledge.service;

import java.util.Map;

/**
 * 知识同步 Service接口
 */
public interface IKnowledgeSyncService {

    /**
     * 查询知识同步状态: MySQL 语料指纹与 FastAPI 索引指纹逐键比对
     * @return 同步状态、状态名称、AI 可用性、语料/索引条数与最近一次同步记录信息
     */
    Map<String, Object> selectSyncStatus();
}
