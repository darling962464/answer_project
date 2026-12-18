package com.fast.knowledge.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.fast.knowledge.domain.DocumentParseResult;
import com.fast.knowledge.domain.KnowledgeDocument;
import com.fast.knowledge.domain.KnowledgeDocumentChunk;
import com.fast.knowledge.mapper.KnowledgeCategoryMapper;
import com.fast.knowledge.mapper.KnowledgeDocumentChunkMapper;
import com.fast.knowledge.mapper.KnowledgeDocumentMapper;
import com.fast.knowledge.service.AiKnowledgeClient;
import com.fast.knowledge.service.IKnowledgeDocumentService;
import com.fast.system.config.fastConfig;
import jakarta.annotation.Resource;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.util.StringUtils;
import org.springframework.web.multipart.MultipartFile;

import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.Arrays;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.UUID;

/**
 * 知识文档 业务处理类
 */
@Service
public class KnowledgeDocumentServiceImpl implements IKnowledgeDocumentService {
    //允许上传的文档后缀(不支持旧版 .doc)
    private static final Set<String> ALLOWED_FILE_TYPES = Set.of("pdf", "docx", "txt", "md");
    //单个文档大小上限: 20MB
    private static final long MAX_FILE_SIZE = 20L * 1024 * 1024;

    @Resource
    private KnowledgeDocumentMapper knowledgeDocumentMapper;
    @Resource
    private KnowledgeCategoryMapper knowledgeCategoryMapper;
    @Resource
    private KnowledgeDocumentChunkMapper knowledgeDocumentChunkMapper;
    @Resource
    private AiKnowledgeClient aiKnowledgeClient;

    /**
     * 分页查询文档列表
     * @param page 分页对象
     * @param document 查询参数
     * @return 分页结果
     */
    @Override
    public Page<KnowledgeDocument> selectDocumentList(Page<KnowledgeDocument> page, KnowledgeDocument document) {
        LambdaQueryWrapper<KnowledgeDocument> wrapper = new LambdaQueryWrapper<>();
        //文档名称模糊查询
        wrapper.like(StringUtils.hasText(document.getDocName()), KnowledgeDocument::getDocName, document.getDocName());
        //分类筛选
        wrapper.eq(document.getCategoryId() != null, KnowledgeDocument::getCategoryId, document.getCategoryId());
        //解析状态筛选
        wrapper.eq(document.getParseStatus() != null, KnowledgeDocument::getParseStatus, document.getParseStatus());
        //按ID降序, 最新上传的文档排在前面
        wrapper.orderByDesc(KnowledgeDocument::getDocId);
        return knowledgeDocumentMapper.selectPage(page, wrapper);
    }

    /**
     * 根据文档ID查询文档信息
     * @param docId 文档ID
     * @return 文档信息
     */
    @Override
    public KnowledgeDocument selectDocumentByDocId(Long docId) {
        return knowledgeDocumentMapper.selectById(docId);
    }

    /**
     * 上传文档: 校验文件后存盘并建档, 随后调用 AI 服务解析切分落库
     * @param file 上传的文件
     * @param categoryId 分类ID
     * @param docName 文档名称(为空时取原始文件名)
     * @return 是否建档成功
     */
    @Override
    @Transactional(rollbackFor = Exception.class)
    public int uploadDocument(MultipartFile file, Long categoryId, String docName) {
        //分类必须存在
        if (knowledgeCategoryMapper.selectById(categoryId) == null) {
            throw new RuntimeException("所选分类不存在");
        }
        //净化原始文件名(去掉可能携带的路径), 并取出小写后缀
        String rawFilename = file.getOriginalFilename();
        if (!StringUtils.hasText(rawFilename)) {
            throw new RuntimeException("无法获取文件名，请重新选择文件");
        }
        String originalFilename = Paths.get(rawFilename).getFileName().toString();
        String extension = "";
        if (originalFilename.contains(".")) {
            extension = originalFilename.substring(originalFilename.lastIndexOf(".") + 1).toLowerCase();
        }
        //后缀白名单校验(明确不支持旧版 .doc)
        if (!ALLOWED_FILE_TYPES.contains(extension)) {
            throw new RuntimeException("不支持的文件格式，仅支持 pdf、docx、txt、md");
        }
        //大小上限校验
        if (file.getSize() > MAX_FILE_SIZE) {
            throw new RuntimeException("文件大小不能超过20MB");
        }
        //文档名称未填写时默认取文件名(去掉扩展名)
        if (!StringUtils.hasText(docName)) {
            docName = originalFilename.substring(0, originalFilename.length() - extension.length() - 1);
        }
        //存盘: 目录不存在则创建, 文件名用 UUID去横线 + 原文件名, 防止重名覆盖
        String uploadDir = fastConfig.getProfile() + "/knowledge";
        File dir = new File(uploadDir);
        if (!dir.exists()) {
            dir.mkdirs();
        }
        String fileName = UUID.randomUUID().toString().replaceAll("-", "") + "_" + originalFilename;
        Path filePath = Paths.get(uploadDir, fileName);
        try {
            Files.write(filePath, file.getBytes());
        } catch (IOException e) {
            throw new RuntimeException("文件保存失败: " + e.getMessage());
        }
        //建档: 待解析状态, 切分块数为0(建档后立即触发 AI 解析切分)
        KnowledgeDocument document = new KnowledgeDocument();
        document.setCategoryId(categoryId);
        document.setDocName(docName.trim());
        document.setFileName(fileName);
        document.setFileUrl("/profile/knowledge/" + fileName);
        document.setFileType(extension);
        document.setFileSize(file.getSize());
        document.setParseStatus(0);
        document.setChunkCount(0);
        int rows;
        try {
            rows = knowledgeDocumentMapper.insert(document);
        } catch (RuntimeException e) {
            //建档失败时清理已写入的文件, 避免磁盘留下孤儿文件
            deleteQuietly(filePath);
            throw new RuntimeException("文档保存失败");
        }
        if (rows <= 0) {
            deleteQuietly(filePath);
            throw new RuntimeException("文档保存失败");
        }
        //解析编排: 置解析中 -> 调 FastAPI -> 成功落块/回填, 失败记录原因供重新解析
        parseAndSaveChunks(document, filePath.toFile());
        return rows;
    }

    /**
     * 重新解析文档: 读取已存文件重新调用 AI 服务, 先删旧块再写新块
     * @param docId 文档ID
     * @return 解析后的文档信息(解析状态与失败原因)
     */
    @Override //实现接口中定义的方法
    @Transactional(rollbackFor = Exception.class) //开启事务: 删旧块/写新块/回填状态要么全部成功, 要么全部回滚
    public KnowledgeDocument reparseDocument(Long docId) {
        //按ID查询文档记录: 记录中保存着存储文件名与文件类型
        KnowledgeDocument document = knowledgeDocumentMapper.selectById(docId);
        //文档不存在时无法重新解析, 直接抛业务异常提示用户
        if (document == null) {
            throw new RuntimeException("文档不存在");
        }
        //按存储文件名定位磁盘文件: 上传目录下的 knowledge 子目录 + 数据库中的存储文件名
        File file = new File(fastConfig.getProfile() + "/knowledge", document.getFileName());
        //文件已被删除或丢失时无法调用 AI 解析, 抛出可读的失败原因
        if (!file.exists()) {
            throw new RuntimeException("文档文件不存在，无法重新解析");
        }
        //复用解析编排: 置解析中 -> 调 FastAPI -> 成功替换切分块/回填状态, 失败记录原因
        parseAndSaveChunks(document, file);
        //返回解析后的文档对象: Controller 据此判断成败并回传失败原因
        return document;
    }

    /**
     * 调用 AI 服务解析切分并落库
     * AI 调用失败视为业务结果(写失败原因后正常返回, 事务照常提交);
     * 只有数据库异常才抛出并回滚, 保证失败记录与切分块数据一致。
     * @param document 文档记录
     * @param file 已存盘的文档文件
     */
    private void parseAndSaveChunks(KnowledgeDocument document, File file) {
        //第一步: 把文档状态改为"解析中", 让列表能反映正在处理
        document.setParseStatus(1);
        //清空上一次的失败原因, 避免旧提示残留
        document.setErrorMsg("");
        //把状态与失败原因写回数据库
        knowledgeDocumentMapper.updateById(document);

        //保存 AI 返回的解析结果(切分块列表)
        DocumentParseResult.ParseData data;
        try {
            //调用 FastAPI 解析切分: 传入磁盘文件、文档名称与文件类型
            data = aiKnowledgeClient.parseDocument(file, document.getDocName(), document.getFileType());
        } catch (RuntimeException e) {
            //连不上/解析失败: 记录失败原因, 保留文档记录供重新解析
            //状态改为"解析失败"
            document.setParseStatus(3);
            //失败原因截断到 500 字符, 与 error_msg 字段长度保持一致
            document.setErrorMsg(truncate(e.getMessage(), 500));
            //把失败状态写回数据库(方法正常返回, 事务提交, 记录保留可重试)
            knowledgeDocumentMapper.updateById(document);
            //失败分支到此结束, 不再往下写切分块
            return;
        }

        //成功: 先清旧块再写新块(重新解析场景), 再回填块数与解析状态
        //按文档ID删除旧的切分块: 重新解析时用新结果整体替换
        knowledgeDocumentChunkMapper.delete(new LambdaQueryWrapper<KnowledgeDocumentChunk>()
                .eq(KnowledgeDocumentChunk::getDocId, document.getDocId()));
        //取出 AI 返回的切分块列表
        List<DocumentParseResult.Chunk> chunks = data.getChunks();
        //逐个把切分块转换为数据库实体并插入
        for (DocumentParseResult.Chunk chunk : chunks) {
            //创建一条切分块记录
            KnowledgeDocumentChunk entity = new KnowledgeDocumentChunk();
            //归属文档ID: 关联到当前文档
            entity.setDocId(document.getDocId());
            //分类ID: 冗余保存, 便于后续按分类检索
            entity.setCategoryId(document.getCategoryId());
            //块序号: 从 1 开始, 由 AI 服务生成
            entity.setChunkIndex(chunk.getChunkIndex());
            //块内容
            entity.setContent(chunk.getContent());
            //字符数: AI 返回优先, 缺失时用内容长度兜底
            entity.setCharCount(chunk.getCharCount() != null ? chunk.getCharCount() : chunk.getContent().length());
            //插入切分块记录
            knowledgeDocumentChunkMapper.insert(entity);
        }
        //回填切分块总数, 列表页直接展示
        document.setChunkCount(chunks.size());
        //状态改为"解析成功"
        document.setParseStatus(2);
        //清空失败原因
        document.setErrorMsg("");
        //把块数、状态与失败原因写回数据库
        knowledgeDocumentMapper.updateById(document);
    }

    /**
     * 分页查询指定文档的切分块列表(按块序号升序)
     * @param page 分页对象
     * @param docId 文档ID
     * @return 分页结果
     */
    @Override //实现接口中定义的方法
    public Page<KnowledgeDocumentChunk> selectChunkList(Page<KnowledgeDocumentChunk> page, Long docId) {
        //文档ID必填: 切分块必须归属某个文档, 避免误查全量数据
        if (docId == null) {
            throw new RuntimeException("文档ID不能为空");
        }
        //构造切分块查询条件
        LambdaQueryWrapper<KnowledgeDocumentChunk> wrapper = new LambdaQueryWrapper<>();
        //按文档ID过滤
        wrapper.eq(KnowledgeDocumentChunk::getDocId, docId);
        //按块序号升序, 与文档阅读顺序一致
        wrapper.orderByAsc(KnowledgeDocumentChunk::getChunkIndex);
        //执行分页查询
        return knowledgeDocumentChunkMapper.selectPage(page, wrapper);
    }

    /**
     * 根据切分块ID查询切分块
     * @param chunkId 切分块ID
     * @return 切分块信息
     */
    @Override //实现接口中定义的方法
    public KnowledgeDocumentChunk selectChunkByChunkId(Long chunkId) {
        //主键查询: 不存在时返回 null, 由前端提示
        return knowledgeDocumentChunkMapper.selectById(chunkId);
    }

    /**
     * 修改切分块内容(重算字符数)
     * @param chunk 切分块信息(只需 chunkId 与 content)
     * @return 是否修改成功
     */
    @Override //实现接口中定义的方法
    public int updateChunk(KnowledgeDocumentChunk chunk) {
        //入参与主键校验: 没有主键无法定位要修改的块
        if (chunk == null || chunk.getChunkId() == null) {
            throw new RuntimeException("切分块ID不能为空");
        }
        //内容必填: 内容为空会破坏后续检索
        if (!StringUtils.hasText(chunk.getContent())) {
            throw new RuntimeException("切分块内容不能为空");
        }
        //确认块存在: 避免修改到已被删除的数据
        if (knowledgeDocumentChunkMapper.selectById(chunk.getChunkId()) == null) {
            throw new RuntimeException("切分块不存在");
        }
        //只组装允许修改的字段: 归属文档/块序号/创建时间保持不变
        KnowledgeDocumentChunk entity = new KnowledgeDocumentChunk();
        //主键: 定位要更新的记录
        entity.setChunkId(chunk.getChunkId());
        //内容: 原样保存, 不裁剪, 保留用户编辑的排版
        entity.setContent(chunk.getContent());
        //字符数: 按新内容重新计算
        entity.setCharCount(chunk.getContent().length());
        //动态更新: 未赋值的字段不参与 SQL
        return knowledgeDocumentChunkMapper.updateById(entity);
    }

    /**
     * 批量删除切分块, 并按文档重算切分块数
     * @param chunkIds 切分块ID数组
     * @return 是否删除成功
     */
    @Override //实现接口中定义的方法
    @Transactional(rollbackFor = Exception.class) //删块与重算块数必须一起成功或一起回滚
    public int deleteChunkByChunkIds(Long[] chunkIds) {
        //入参校验: 未传ID时直接拒绝
        if (chunkIds == null || chunkIds.length == 0) {
            throw new RuntimeException("请选择要删除的切分块");
        }
        //先查出待删除的块: 记录所属文档, 删除后按文档重算块数
        List<KnowledgeDocumentChunk> chunks = knowledgeDocumentChunkMapper.selectBatchIds(Arrays.asList(chunkIds));
        //块已不存在时提示, 避免空删也返回成功
        if (chunks.isEmpty()) {
            throw new RuntimeException("切分块不存在或已删除");
        }
        //收集涉及的文档ID(去重): 删除切分块后文档本身仍保留
        Set<Long> docIds = new HashSet<>();
        for (KnowledgeDocumentChunk chunk : chunks) {
            docIds.add(chunk.getDocId());
        }
        //批量删除切分块
        int rows = knowledgeDocumentChunkMapper.deleteBatchIds(Arrays.asList(chunkIds));
        //逐个文档重算剩余块数: 块删空时归 0, 解析状态保持不变
        for (Long docId : docIds) {
            //统计该文档剩余的切分块数量
            Long count = knowledgeDocumentChunkMapper.selectCount(new LambdaQueryWrapper<KnowledgeDocumentChunk>()
                    .eq(KnowledgeDocumentChunk::getDocId, docId));
            //只组装块数字段, 其余字段不动
            KnowledgeDocument document = new KnowledgeDocument();
            //主键: 定位要更新的文档
            document.setDocId(docId);
            //块数: 以实际剩余块数为准
            document.setChunkCount(count.intValue());
            //写回数据库
            knowledgeDocumentMapper.updateById(document);
        }
        //返回删除的块数, 供 Controller 判断成功与否
        return rows;
    }

    /**
     * 批量删除文档: 先删全部切分块, 再删文档记录与磁盘文件
     * @param docIds 文档ID数组
     * @return 删除的文档数
     */
    @Override //实现接口中定义的方法
    @Transactional(rollbackFor = Exception.class) //切分块、文档记录与磁盘文件清理放在同一事务内
    public int deleteDocumentByDocIds(Long[] docIds) {
        //入参校验: 未传ID时直接拒绝
        if (docIds == null || docIds.length == 0) {
            throw new RuntimeException("请选择要删除的文档");
        }
        //先查出实际存在的文档: 记录中保存着文件访问路径, 删除后据此清理磁盘文件
        List<KnowledgeDocument> documents = knowledgeDocumentMapper.selectBatchIds(Arrays.asList(docIds));
        //文档已不存在时提示, 避免空删也返回成功
        if (documents.isEmpty()) {
            throw new RuntimeException("文档不存在或已删除");
        }
        //收集实际存在的文档ID: 只清理这些文档名下的切分块
        Set<Long> existDocIds = new HashSet<>();
        for (KnowledgeDocument document : documents) {
            existDocIds.add(document.getDocId());
        }
        //第一步: 删除这些文档的全部切分块
        knowledgeDocumentChunkMapper.delete(new LambdaQueryWrapper<KnowledgeDocumentChunk>()
                .in(KnowledgeDocumentChunk::getDocId, existDocIds));
        //第二步: 批量删除文档记录
        int rows = knowledgeDocumentMapper.deleteBatchIds(existDocIds);
        //第三步: 清理磁盘文件(文件不存在或删除失败均忽略, 不影响业务结果)
        for (KnowledgeDocument document : documents) {
            deleteQuietly(resolveDocumentPath(document));
        }
        //返回删除的文档数, 供 Controller 判断成功与否
        return rows;
    }

    /**
     * 把文件访问路径转换为磁盘真实路径
     * @param document 文档记录
     * @return 磁盘文件路径
     */
    private Path resolveDocumentPath(KnowledgeDocument document) {
        //优先用 file_url 转换: /profile/knowledge/xxx -> 上传根目录/knowledge/xxx
        String fileUrl = document.getFileUrl();
        if (StringUtils.hasText(fileUrl) && fileUrl.startsWith("/profile/")) {
            return Paths.get(fastConfig.getProfile(), fileUrl.substring("/profile/".length()));
        }
        //兜底: 按存储文件名定位 knowledge 目录下的文件
        return Paths.get(fastConfig.getProfile(), "knowledge", document.getFileName());
    }

    /**
     * 截断失败原因, 避免超出 error_msg 字段长度
     * @param msg 失败原因
     * @param maxLength 最大长度
     * @return 截断后的文案
     */
    private String truncate(String msg, int maxLength) {
        //失败原因为空时给一个默认提示, 避免页面显示空白
        if (!StringUtils.hasText(msg)) {
            return "文档解析失败";
        }
        //未超长原样返回; 超长则截取前 maxLength 个字符
        return msg.length() <= maxLength ? msg : msg.substring(0, maxLength);
    }

    /**
     * 静默删除文件(清理失败不影响主流程)
     * @param filePath 文件路径
     */
    private void deleteQuietly(Path filePath) {
        try {
            Files.deleteIfExists(filePath);
        } catch (IOException ignored) {
            //文件删除失败不影响业务结果
        }
    }
}
