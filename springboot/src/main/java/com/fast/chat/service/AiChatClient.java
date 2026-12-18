package com.fast.chat.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fast.chat.domain.ChatAnswerResult;
import com.fast.system.config.AiConfig;
import jakarta.annotation.PostConstruct;
import jakarta.annotation.Resource;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpHeaders;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.stereotype.Component;
import org.springframework.util.StringUtils;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientResponseException;
import org.springframework.web.context.request.RequestContextHolder;
import org.springframework.web.context.request.ServletRequestAttributes;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * 智能问答 AI 客户端
 *
 * 用 RestClient 调用 FastAPI 的多轮问答接口(意图识别 + 知识召回 + 答案生成),
 * 并把当前请求的 Authorization 透传给 AI 服务(由 FastAPI 复用同一 JWT 完成登录校验)。
 */
@Component
public class AiChatClient {
    //请求头字段名, 与后端 token.header 配置保持一致(默认 Authorization)
    @Value("${token.header:Authorization}")
    private String tokenHeader;

    @Resource
    private AiConfig aiConfig;

    @Resource
    private ObjectMapper objectMapper;

    //调用 FastAPI 的 HTTP 客户端(AI 服务地址来自 ai.base-url)
    private RestClient restClient;

    /**
     * 初始化 RestClient: 连接超时5秒, 读取超时60秒(AI 含意图识别 + 召回 + 生成多次模型调用)
     */
    @PostConstruct
    public void init() {
        SimpleClientHttpRequestFactory requestFactory = new SimpleClientHttpRequestFactory();
        //连接超时 5 秒: AI 服务未启动时尽快失败, 不阻塞客户输入
        requestFactory.setConnectTimeout(5000);
        //读取超时 60 秒: 一次问答包含意图识别、召回与答案生成多次模型调用
        requestFactory.setReadTimeout(60000);
        restClient = RestClient.builder()
                .baseUrl(aiConfig.getBaseUrl()) //基础地址: 来自 application.yml 的 ai.base-url
                .requestFactory(requestFactory)
                .build();
    }

    /**
     * 多轮知识库问答
     * @param question 本轮问题
     * @param history 最近几轮历史消息([{role, content}]), 当前问题不在其中
     * @return 问答结果(答案/来源/意图/降级标记/耗时)
     */
    public ChatAnswerResult.ChatAnswer chat(String question, List<Map<String, String>> history) {
        //取出当前请求的 Authorization 头(用户登录后由前端携带), 非 Web 线程无请求上下文时给 null
        ServletRequestAttributes attributes = (ServletRequestAttributes) RequestContextHolder.getRequestAttributes();
        String authorization = attributes == null ? null : attributes.getRequest().getHeader(tokenHeader);
        //请求体: 问题 + 历史消息(history 为空时传空数组, 与不传等价)
        Map<String, Object> body = new HashMap<>();
        body.put("question", question);
        body.put("history", history);
        //声明结果变量: 用于保存 FastAPI 返回的问答结果
        ChatAnswerResult result;
        try {
            RestClient.RequestHeadersSpec<?> request = restClient.post()
                    .uri("/ai/chat") //完整路径 /ai/chat
                    .body(body);
            //透传登录凭证: FastAPI 端复用同一 JWT 校验, 缺少凭证会被拒绝
            if (StringUtils.hasText(authorization)) {
                request = request.header(HttpHeaders.AUTHORIZATION, authorization);
            }
            result = request.retrieve().body(ChatAnswerResult.class);
        } catch (RestClientResponseException e) {
            //FastAPI 返回 4xx/5xx: 先尝试从响应体取业务提示, 解析失败时用通用文案
            String errorMsg = "AI 问答服务调用失败";
            try {
                //按字节解析: 避免响应头未声明 charset 时中文乱码
                JsonNode node = objectMapper.readTree(e.getResponseBodyAsByteArray());
                if (node != null && node.hasNonNull("msg")) {
                    errorMsg = node.get("msg").asText();
                } else if (node != null && node.hasNonNull("detail")) {
                    //路由未注册等框架级错误只有 detail 字段, 同样透出便于定位
                    errorMsg = node.get("detail").asText();
                }
            } catch (Exception ignored) {
                //响应体不是合法 JSON 时忽略异常, 使用上面的通用文案
            }
            throw new RuntimeException("AI 问答失败(HTTP " + e.getStatusCode().value() + "): " + errorMsg);
        } catch (ResourceAccessException e) {
            //连接不上或读取超时: 给出明确的排查提示
            throw new RuntimeException("无法连接 AI 问答服务，请确认 FastAPI 已启动");
        }
        //防御性判断: 响应为空说明调用过程异常
        if (result == null) {
            throw new RuntimeException("AI 问答服务未返回结果");
        }
        //防御性判断: 业务状态码不是 200 一律视为失败
        if (result.getCode() == null || result.getCode() != 200) {
            throw new RuntimeException(StringUtils.hasText(result.getMsg()) ? result.getMsg() : "AI 问答失败");
        }
        //防御性判断: 没有问答数据同样视为失败
        if (result.getData() == null) {
            throw new RuntimeException("AI 问答服务未返回问答数据");
        }
        return result.getData();
    }
}
