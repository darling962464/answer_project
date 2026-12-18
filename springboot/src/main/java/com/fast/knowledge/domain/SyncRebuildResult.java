package com.fast.knowledge.domain;

import lombok.Data;

/**
 * FastAPI 索引重建接口的响应结构
 *
 * 对应 POST /ai/knowledge/sync/rebuild 返回的 {code, msg, data}
 */
@Data
public class SyncRebuildResult {
    //业务状态码(200成功)
    private Integer code;
    //提示消息
    private String msg;
    //重建结果数据
    private RebuildData data;

    /**
     * 重建结果数据
     */
    @Data
    public static class RebuildData {
        //本次是否执行了整体重建(force=True 时恒为 true)
        private Boolean rebuilt;
        //写入索引的候选总数(FAQ 展开候选 + 已解析文档块)
        private Integer itemCount;
        //FAQ 条数(未展开候选)
        private Integer faqCount;
        //已解析文档块数
        private Integer chunkCount;
        //重建总耗时(毫秒, 含全部批次向量化)
        private Long elapsedMs;
    }
}
