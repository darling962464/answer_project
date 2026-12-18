package com.fast.knowledge.controller;

import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.fast.knowledge.domain.KnowledgeDocument;
import com.fast.knowledge.domain.KnowledgeDocumentChunk;
import com.fast.knowledge.service.IKnowledgeDocumentService;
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
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartFile;

/**
 * 知识文档
 */
@RestController
@RequestMapping("/knowledge/document")
public class KnowledgeDocumentController extends BaseController {
    @Resource
    private IKnowledgeDocumentService knowledgeDocumentService;

    /**
     * 查询文档列表
     */
    @GetMapping("/selectDocumentList")
    public TableDataInfo selectDocumentList(KnowledgeDocument document) {
        Page<KnowledgeDocument> page = startPage();
        page = knowledgeDocumentService.selectDocumentList(page, document);
        return getDataTable(page);
    }

    /**
     * 根据文档ID查询文档信息
     */
    @GetMapping("/selectDocumentByDocId/{docId}")
    public AjaxResult selectDocumentByDocId(@PathVariable Long docId) {
        return success(knowledgeDocumentService.selectDocumentByDocId(docId));
    }

    /**
     * 上传文档: 存盘并建档, 随后调用 AI 服务解析切分并落库
     */
    @PostMapping("/uploadDocument")
    public AjaxResult uploadDocument(@RequestParam("file") MultipartFile file,
                                     @RequestParam("categoryId") Long categoryId,
                                     @RequestParam("docName") String docName) {
        return toAjax(knowledgeDocumentService.uploadDocument(file, categoryId, docName));
    }

    /**
     * 重新解析文档: 读取已存文件重新调用 AI 服务解析切分
     */
    @PostMapping("/reparseDocument/{docId}")
    public AjaxResult reparseDocument(@PathVariable Long docId) {
        KnowledgeDocument document = knowledgeDocumentService.reparseDocument(docId);
        //解析成功返回成功提示, 失败时失败状态已落库, 直接回传失败原因
        if (Integer.valueOf(2).equals(document.getParseStatus())) {
            return success("重新解析成功");
        }
        return error("重新解析失败: " + document.getErrorMsg());
    }

    /**
     * 分页查询指定文档的切分块列表
     */
    @GetMapping("/selectChunkList")
    public TableDataInfo selectChunkList(@RequestParam("docId") Long docId) {
        //从请求中取分页参数, 按docId过滤并按块序号升序
        Page<KnowledgeDocumentChunk> page = startPage();
        page = knowledgeDocumentService.selectChunkList(page, docId);
        return getDataTable(page);
    }

    /**
     * 根据切分块ID查询切分块
     */
    @GetMapping("/selectChunkByChunkId/{chunkId}")
    public AjaxResult selectChunkByChunkId(@PathVariable Long chunkId) {
        return success(knowledgeDocumentService.selectChunkByChunkId(chunkId));
    }

    /**
     * 修改切分块内容(重算字符数)
     */
    @PutMapping("/updateChunk")
    public AjaxResult updateChunk(@RequestBody KnowledgeDocumentChunk chunk) {
        return toAjax(knowledgeDocumentService.updateChunk(chunk));
    }

    /**
     * 删除切分块(支持逗号分隔批量), 并重算所属文档的切分块数
     */
    @DeleteMapping("/deleteChunkByChunkIds/{chunkIds}")
    public AjaxResult deleteChunkByChunkIds(@PathVariable Long[] chunkIds) {
        return toAjax(knowledgeDocumentService.deleteChunkByChunkIds(chunkIds));
    }

    /**
     * 删除文档(支持逗号分隔批量), 同时清理切分块与磁盘文件
     */
    @DeleteMapping("/deleteDocumentByDocIds/{docIds}")
    public AjaxResult deleteDocumentByDocIds(@PathVariable Long[] docIds) {
        return toAjax(knowledgeDocumentService.deleteDocumentByDocIds(docIds));
    }
}
