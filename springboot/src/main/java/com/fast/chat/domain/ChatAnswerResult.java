package com.fast.chat.domain;

import lombok.Data;

import java.math.BigDecimal;
import java.util.List;

/**
 * FastAPI 多轮问答接口的响应结构
 *
 * 对应 POST /ai/chat 返回的 {code, msg, data}
 */
@Data
public class ChatAnswerResult {
    //业务状态码(200成功)
    private Integer code;
    //提示消息
    private String msg;
    //问答结果数据
    private ChatAnswer data;

    /**
     * 问答结果数据
     */
    @Data
    public static class ChatAnswer {
        //答案内容
        private String answer;
        //是否命中知识库
        private Boolean hit;
        //被引用的来源列表
        private List<Source> sources;
        //意图元数据
        private Intent intent;
        //召回条数
        private Integer retrievalTotal;
        //是否生成降级
        private Boolean fallback;
        //降级原因
        private String fallbackReason;
        //全流程耗时(毫秒)
        private Integer elapsedMs;
    }

    /**
     * 来源引用
     */
    @Data
    public static class Source {
        //来源编号(与答案中的 [编号] 对应)
        private Integer rank;
        //来源类型(faq/chunk)
        private String sourceType;
        //来源ID(FAQ 主键或切分块主键)
        private Long sourceId;
        //相似度(0~1)
        private Double score;
        //FAQ 标准问题
        private String question;
        //FAQ 标准答案
        private String answer;
        //知识正文
        private String content;
        //分类名
        private String categoryName;
        //文档名
        private String docName;
        //块序号
        private Integer chunkIndex;
        //实际命中的文本
        private String matchedText;
    }

    /**
     * 意图元数据
     */
    @Data
    public static class Intent {
        //意图编码
        private String intentCode;
        //意图名称
        private String intentName;
        //置信度(0~1)
        private BigDecimal confidence;
        //情绪(positive/neutral/negative)
        private String emotion;
        //紧急度(high/medium/low)
        private String urgency;
        //判断依据
        private String reason;
        //是否意图识别降级
        private Boolean fallback;
    }
}
