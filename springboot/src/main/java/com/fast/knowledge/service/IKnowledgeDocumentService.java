package com.fast.knowledge.service;

import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.fast.knowledge.domain.KnowledgeDocument;
import com.fast.knowledge.domain.KnowledgeDocumentChunk;
import org.springframework.web.multipart.MultipartFile;

/**
 * 知识文档 Service接口
 */
public interface IKnowledgeDocumentService {

    /**
     * 分页查询文档列表
     * @param page 分页对象
     * @param document 查询参数
     * @return 分页结果
     */
    Page<KnowledgeDocument> selectDocumentList(Page<KnowledgeDocument> page, KnowledgeDocument document);

    /**
     * 根据文档ID查询文档信息
     * @param docId 文档ID
     * @return 文档信息
     */
    KnowledgeDocument selectDocumentByDocId(Long docId);

    /**
     * 上传文档: 校验文件后存盘并建档
     * @param file 上传的文件
     * @param categoryId 分类ID
     * @param docName 文档名称(为空时取原始文件名)
     * @return 是否建档成功
     */
    int uploadDocument(MultipartFile file, Long categoryId, String docName);

    /**
     * 重新解析文档: 读取已存文件重新调用 AI 服务解析切分
     * @param docId 文档ID
     * @return 解析后的文档信息(解析状态与失败原因)
     */
    KnowledgeDocument reparseDocument(Long docId);

    /**
     * 分页查询指定文档的切分块列表(按块序号升序)
     * @param page 分页对象
     * @param docId 文档ID
     * @return 分页结果
     */
    Page<KnowledgeDocumentChunk> selectChunkList(Page<KnowledgeDocumentChunk> page, Long docId);

    /**
     * 根据切分块ID查询切分块
     * @param chunkId 切分块ID
     * @return 切分块信息
     */
    KnowledgeDocumentChunk selectChunkByChunkId(Long chunkId);

    /**
     * 修改切分块内容(重算字符数)
     * @param chunk 切分块信息(只需 chunkId 与 content)
     * @return 是否修改成功
     */
    int updateChunk(KnowledgeDocumentChunk chunk);

    /**
     * 批量删除切分块, 并按文档重算切分块数
     * @param chunkIds 切分块ID数组
     * @return 是否删除成功
     */
    int deleteChunkByChunkIds(Long[] chunkIds);

    /**
     * 批量删除文档, 先删切分块, 再删文档记录与磁盘文件
     * @param docIds 文档ID数组
     * @return 删除的文档数
     */
    int deleteDocumentByDocIds(Long[] docIds);
}
