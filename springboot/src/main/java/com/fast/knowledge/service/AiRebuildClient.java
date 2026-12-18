package com.fast.knowledge.service;

import com.fasterxml.jackson.databind.JsonNode; //第三方: Jackson 的 JSON 节点(用于读取错误响应中的 msg)
import com.fasterxml.jackson.databind.ObjectMapper; //第三方: JSON 解析器(把错误响应体解析成对象)
import com.fast.knowledge.domain.SyncRebuildResult; //项目内: FastAPI 索引重建接口的响应结构
import com.fast.system.config.AiConfig; //项目内: AI 服务配置(读取 ai.base-url)
import jakarta.annotation.PostConstruct; //Jakarta: 初始化方法注解(Bean 创建完成后执行一次)
import jakarta.annotation.Resource; //Jakarta: 依赖注入注解(把容器中的 Bean 注入进来)
import org.springframework.beans.factory.annotation.Value; //Spring: 读取配置文件中的值
import org.springframework.http.HttpHeaders; //Spring: HTTP 请求头常量(Authorization)
import org.springframework.http.client.SimpleClientHttpRequestFactory; //Spring: 简单 HTTP 请求工厂(可设置超时)
import org.springframework.stereotype.Component; //Spring: 组件注解(交给 Spring 容器管理)
import org.springframework.util.StringUtils; //Spring: 字符串工具(判断字符串是否有内容)
import org.springframework.web.client.ResourceAccessException; //Spring: 网络访问异常(连接失败/读取超时)
import org.springframework.web.client.RestClient; //Spring: 声明式 HTTP 客户端(发送请求)
import org.springframework.web.client.RestClientResponseException; //Spring: 收到 4xx/5xx 响应时抛出的异常
import org.springframework.web.context.request.RequestContextHolder; //Spring: 请求上下文持有者(获取当前请求)
import org.springframework.web.context.request.ServletRequestAttributes; //Spring: Servlet 请求属性(取出 HttpServletRequest)

/**
 * 知识索引重建 AI 客户端
 *
 * 用 RestClient 调用 FastAPI 的强制重建接口(重新向量化全部知识候选),
 * 并把当前请求的 Authorization 透传给 AI 服务(由 FastAPI 复用同一 JWT 完成登录校验)。
 * 独立于状态查询客户端 AiSyncClient: 重建要分批调向量接口, 读取超时需要放大到 180 秒,
 * 状态查询是只读轻操作(30 秒), 两者分离互不影响。
 */
@Component //告诉 Spring: 我是组件, 请把我放进容器统一管理
public class AiRebuildClient {
    //请求头字段名, 与后端 token.header 配置保持一致(默认 Authorization)
    @Value("${token.header:Authorization}")
    private String tokenHeader; //保存请求头字段名, 供读取当前请求的登录凭证使用

    @Resource //注入 AI 服务配置对象
    private AiConfig aiConfig; //保存 AI 服务配置(从中读取 base-url)
    @Resource //注入 Spring Boot 自动配置的 JSON 解析器
    private ObjectMapper objectMapper; //用于把 FastAPI 的错误响应体解析成 JSON 节点

    //调用 FastAPI 的 HTTP 客户端(AI 服务地址来自 ai.base-url)
    private RestClient restClient; //保存构建好的客户端实例, 所有请求共用

    /**
     * 初始化 RestClient: 连接超时5秒, 读取超时180秒(批量向量化可能远超解析的60秒)
     */
    @PostConstruct //标记初始化方法: Spring 创建完本对象后会自动调用一次
    public void init() {
        //创建简单请求工厂: 真正负责建立连接并发送 HTTP 请求
        SimpleClientHttpRequestFactory requestFactory = new SimpleClientHttpRequestFactory();
        //连接超时 5 秒: AI 服务未启动时尽快失败, 不必让用户长时间等待
        requestFactory.setConnectTimeout(5000);
        //读取超时 180 秒: 全量重新向量化按批调用向量接口, 知识量大时耗时较长
        requestFactory.setReadTimeout(180000);
        //构建 RestClient: 指定基础地址与请求工厂, 后续调用只需写相对路径
        restClient = RestClient.builder()
                .baseUrl(aiConfig.getBaseUrl()) //基础地址: 来自 application.yml 的 ai.base-url
                .requestFactory(requestFactory) //使用上面配置好超时的请求工厂
                .build(); //构建客户端实例
    }

    /**
     * 调用 FastAPI 强制重建本地向量索引(重新向量化全部知识候选)
     * @return 重建结果数据(rebuilt/itemCount/faqCount/chunkCount/elapsedMs)
     */
    public SyncRebuildResult.RebuildData rebuildIndex() {
        //取出当前请求的 Authorization 头(用户登录后由前端携带), 非 Web 线程无请求上下文时给 null
        ServletRequestAttributes attributes = (ServletRequestAttributes) RequestContextHolder.getRequestAttributes();
        String authorization = attributes == null ? null : attributes.getRequest().getHeader(tokenHeader);
        //声明结果变量: 用于保存 FastAPI 返回的重建结果
        SyncRebuildResult result;
        try {
            //构建 POST 请求: 接口无请求体, 只有登录校验与数据库会话依赖
            RestClient.RequestHeadersSpec<?> request = restClient.post()
                    .uri("/ai/knowledge/sync/rebuild"); //完整路径 /ai/knowledge/sync/rebuild
            //透传登录凭证: FastAPI 端复用同一 JWT 校验, 缺少凭证会被拒绝
            if (StringUtils.hasText(authorization)) {
                //把用户请求里的 Authorization 原样带上(包含 Bearer 前缀)
                request = request.header(HttpHeaders.AUTHORIZATION, authorization);
            }
            //发送请求: 并把响应 JSON 反序列化为结果对象
            result = request.retrieve().body(SyncRebuildResult.class);
        } catch (RestClientResponseException e) {
            //FastAPI 返回 4xx/5xx: 先尝试从响应体取业务提示, 解析失败时用通用文案
            String errorMsg = "AI 索引重建服务调用失败";
            try {
                //按字节解析: 避免响应头未声明 charset 时中文乱码
                JsonNode node = objectMapper.readTree(e.getResponseBodyAsByteArray());
                //响应体是 JSON 且包含 msg 字段时, 使用其中的业务提示
                if (node != null && node.hasNonNull("msg")) {
                    errorMsg = node.get("msg").asText();
                }
            } catch (Exception ignored) {
                //响应体不是合法 JSON 时忽略异常, 使用上面的通用文案
            }
            throw new RuntimeException("AI 索引重建失败: " + errorMsg);
        } catch (ResourceAccessException e) {
            //连接不上或读取超时: 给出明确的排查提示
            throw new RuntimeException("无法连接 AI 服务，请确认 FastAPI 已启动");
        }
        //防御性判断: 响应为空说明调用过程异常
        if (result == null) {
            //抛出业务异常, 由 Service 记录失败留痕后再向上抛
            throw new RuntimeException("AI 索引重建服务未返回结果");
        }
        //防御性判断: 业务状态码不是 200 一律视为失败
        if (result.getCode() == null || result.getCode() != 200) {
            //优先使用 FastAPI 返回的提示, 没有提示时使用通用文案
            throw new RuntimeException(StringUtils.hasText(result.getMsg()) ? result.getMsg() : "AI 索引重建失败");
        }
        //防御性判断: 没有重建数据同样视为失败(不能拿空对象去写同步记录)
        if (result.getData() == null) {
            //抛出业务异常, 由 Service 记录失败留痕后再向上抛
            throw new RuntimeException("AI 索引重建服务未返回重建数据");
        }
        //校验全部通过: 返回重建结果数据(是否重建/条数/耗时)
        return result.getData();
    }
}
