package com.fast.chat.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fast.system.config.AiConfig;
import jakarta.annotation.PostConstruct;
import jakarta.annotation.Resource;
import org.springframework.http.HttpHeaders;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.stereotype.Component;
import org.springframework.util.StringUtils;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClient;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Consumer;

/**
 * 智能问答流式 AI 客户端
 *
 * 用 RestClient 流式调用 FastAPI 的 SSE 接口(/ai/chat/stream), 逐行解析 "data: {json}" 事件,
 * 并通过回调把 stage(阶段进度) / delta(增量文本) / done(最终结果) / error(流内异常) 原样交给调用方.
 *
 * 与 AiChatClient 同步调用的差异:
 * - 不做业务字段校验与结果封装: FastAPI 下发的 JSON 结构由调用方(Service)自行解释;
 * - Authorization 由入参显式传入: 本类工作在异步线程, 取不到 RequestContextHolder 的请求上下文;
 * - 全程不占用数据库事务: AI 消息落库由调用方在收到 done 事件后自行完成.
 */
@Component
public class AiChatStreamClient {

    //AI 服务基础地址配置(application.yml 的 ai.base-url)
    @Resource
    private AiConfig aiConfig;

    //JSON 解析器: 解析 SSE 事件与 FastAPI 错误响应体
    @Resource
    private ObjectMapper objectMapper;

    //调用 FastAPI 的 HTTP 客户端(AI 服务地址来自 ai.base-url)
    private RestClient restClient;

    /**
     * 初始化 RestClient: 连接超时 5 秒, 读取超时 60 秒
     */
    @PostConstruct
    public void init() {
        SimpleClientHttpRequestFactory requestFactory = new SimpleClientHttpRequestFactory();
        //连接超时 5 秒: AI 服务未启动时尽快失败, 不阻塞客户输入
        requestFactory.setConnectTimeout(5000);
        //读取超时 60 秒: 该超时是"每次读取"的等待上限, 不是整轮总时长;
        //流式问答在意图识别、召回与模型首字之间的停顿可能较长, 给足余量避免误断
        requestFactory.setReadTimeout(60000);
        restClient = RestClient.builder()
                .baseUrl(aiConfig.getBaseUrl()) //基础地址: 来自 application.yml 的 ai.base-url
                .requestFactory(requestFactory)
                .build();
    }

    /**
     * 发起流式问答并逐条回调事件
     * @param question 本轮问题
     * @param history 最近几轮历史消息([{role, content}]), 当前问题不在其中
     * @param authorization 当前请求的 Authorization 头(由调用方在请求线程取好后传入)
     * @param onEvent 事件回调: 参数为 FastAPI 下发的原始 JSON 节点(type=stage/delta/done/error)
     */
    public void chatStream(String question, List<Map<String, String>> history,
                           String authorization, Consumer<JsonNode> onEvent) {
        //请求体: 问题 + 历史消息(history 为空时传空数组, 与不传等价)
        Map<String, Object> body = new HashMap<>();
        body.put("question", question);
        body.put("history", history);

        //请求: POST /ai/chat/stream, 响应为 text/event-stream 流
        RestClient.RequestBodySpec spec = restClient.post()
                .uri("/ai/chat/stream"); //完整路径 /ai/chat/stream
        //透传登录凭证: FastAPI 端复用同一 JWT 校验, 缺少凭证会被拒绝
        if (StringUtils.hasText(authorization)) {
            spec = spec.header(HttpHeaders.AUTHORIZATION, authorization);
        }

        try {
            spec.body(body).exchange((request, response) -> {
                //---------- 1. 非 2xx: 解析 FastAPI 业务错误并抛出 ----------
                if (!response.getStatusCode().is2xxSuccessful()) {
                    //先尝试从响应体取业务提示(msg), 解析失败时回退通用文案
                    String errorMsg = "AI 问答服务调用失败";
                    try {
                        //按字节解析: 避免响应头未声明 charset 时中文乱码
                        JsonNode node = objectMapper.readTree(response.getBody().readAllBytes());
                        if (node != null && node.hasNonNull("msg")) {
                            errorMsg = node.get("msg").asText();
                        } else if (node != null && node.hasNonNull("detail")) {
                            //路由未注册等框架级错误只有 detail 字段, 同样透出便于定位
                            errorMsg = node.get("detail").asText();
                        }
                    } catch (Exception ignored) {
                        //响应体不是合法 JSON 时忽略异常, 使用上面的通用文案
                    }
                    throw new RuntimeException("AI 问答失败(HTTP " + response.getStatusCode().value() + "): " + errorMsg);
                }

                //---------- 2. 2xx: 逐行读取 SSE 事件 ----------
                //FastAPI 每条事件格式为 "data: {json}\n\n", 空行是事件分隔符;
                //用 BufferedReader 按行读取, 读到一行就处理一行, 保证增量文本实时回调
                try (BufferedReader reader = new BufferedReader(
                        new InputStreamReader(response.getBody(), StandardCharsets.UTF_8))) {
                    String line;
                    while ((line = reader.readLine()) != null) {
                        //只处理数据行: 跳过空行与注释行(SSE 规范允许以 ":" 开头的注释行)
                        if (!line.startsWith("data:")) {
                            continue;
                        }
                        //去掉 "data:" 前缀与首尾空白, 得到 JSON 文本
                        String data = line.substring("data:".length()).trim();
                        //空载荷与结束标记 [DONE] 直接跳过
                        //(本接口以 done 事件收尾, 不发送 [DONE], 此处按 SSE 通用规范兼容)
                        if (data.isEmpty() || "[DONE]".equals(data)) {
                            continue;
                        }
                        //解析为 JSON 节点后原样交给回调:
                        //stage/delta 由调用方直接透传前端, done 由调用方暂存待流结束后统一处理
                        JsonNode node = objectMapper.readTree(data);
                        if (node != null) {
                            onEvent.accept(node);
                        }
                    }
                } catch (IOException e) {
                    //读取 FastAPI 响应流中断(服务端异常断流/读超时): 就地包装为 RuntimeException 抛出,
                    //避免被 RestClient 统一包装成 ResourceAccessException 后误报"无法连接 AI 问答服务";
                    //客户端断开由调用方在回调内自行包装, 不经过此分支
                    throw new RuntimeException("AI 流式响应读取中断: " + e.getMessage(), e);
                }
                //exchange 需要返回值, 本方法不消费响应结果
                return null;
            });
        } catch (ResourceAccessException e) {
            //连接不上或读取超时: 给出明确的排查提示(与 AiChatClient 同步调用的文案一致)
            throw new RuntimeException("无法连接 AI 问答服务，请确认 FastAPI 已启动");
        }
    }
}
