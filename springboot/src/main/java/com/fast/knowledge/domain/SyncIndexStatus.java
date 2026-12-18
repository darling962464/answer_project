package com.fast.knowledge.domain;

import lombok.Data;

import java.util.Map;

/**
 * FastAPI 索引状态接口的响应结构
 *
 * 对应 GET /ai/knowledge/sync/status 返回的 {code, msg, data}
 */
@Data
public class SyncIndexStatus {
    //业务状态码(200成功)
    private Integer code;
    //提示消息
    private String msg;
    //索引状态数据
    private IndexData data;

    /**
     * 索引状态数据
     */
    @Data
    public static class IndexData {
        //索引是否已构建(空库构建成功同样为 true)
        private Boolean built;
        //索引内向量条数
        private Integer itemCount;
        //上次构建成功落库的语料指纹(构建中途失败时为空对象)
        private Map<String, Object> fingerprint;
    }
}
