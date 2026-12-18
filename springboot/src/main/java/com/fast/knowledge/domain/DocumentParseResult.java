package com.fast.knowledge.domain;

import lombok.Data;

import java.util.List;

/**
 * FastAPI 文档解析切分接口的响应结构
 *
 * 对应 POST /ai/knowledge/document/parse 返回的 {code, msg, data}
 */
@Data
public class DocumentParseResult {
    //业务状态码(200成功)
    private Integer code;
    //提示消息
    private String msg;
    //解析结果
    private ParseData data;

    /**
     * 解析结果数据
     */
    @Data
    public static class ParseData {
        //切分块总数
        private Integer chunkCount;
        //切分块列表
        private List<Chunk> chunks;
        //解析切分耗时(毫秒)
        private Long parseTimeMs;
    }

    /**
     * 单个切分块
     */
    @Data
    public static class Chunk {
        //块序号(从1开始)
        private Integer chunkIndex;
        //块内容
        private String content;
        //字符数
        private Integer charCount;
    }
}
