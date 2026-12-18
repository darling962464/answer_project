package com.fast.knowledge.service; //当前类所在包: 知识库模块的 Service 层

import com.fasterxml.jackson.databind.JsonNode; //第三方: Jackson 的 JSON 节点(用于读取错误响应中的 msg)
import com.fasterxml.jackson.databind.ObjectMapper; //第三方: JSON 解析器(把错误响应体解析成对象)
import com.fast.knowledge.domain.DocumentParseResult; //项目内: FastAPI 解析接口的响应结构
import com.fast.system.config.AiConfig; //项目内: AI 服务配置(读取 ai.base-url)
import jakarta.annotation.PostConstruct; //Jakarta: 初始化方法注解(Bean 创建完成后执行一次)
import jakarta.annotation.Resource; //Jakarta: 依赖注入注解(把容器中的 Bean 注入进来)
import org.springframework.beans.factory.annotation.Value; //Spring: 读取配置文件中的值
import org.springframework.core.io.ByteArrayResource; //Spring: 字节数组资源(multipart 请求中的文件部分)
import org.springframework.http.HttpHeaders; //Spring: HTTP 请求头常量(Authorization)
import org.springframework.http.MediaType; //Spring: HTTP 媒体类型常量(multipart/form-data)
import org.springframework.http.client.MultipartBodyBuilder; //Spring: multipart 请求体构建器
import org.springframework.http.client.SimpleClientHttpRequestFactory; //Spring: 简单 HTTP 请求工厂(可设置超时)
import org.springframework.stereotype.Component; //Spring: 组件注解(交给 Spring 容器管理)
import org.springframework.util.StringUtils; //Spring: 字符串工具(判断字符串是否有内容)
import org.springframework.web.client.ResourceAccessException; //Spring: 网络访问异常(连接失败/读取超时)
import org.springframework.web.client.RestClient; //Spring: 声明式 HTTP 客户端(发送请求)
import org.springframework.web.client.RestClientResponseException; //Spring: 收到 4xx/5xx 响应时抛出的异常
import org.springframework.web.context.request.RequestContextHolder; //Spring: 请求上下文持有者(获取当前请求)
import org.springframework.web.context.request.ServletRequestAttributes; //Spring: Servlet 请求属性(取出 HttpServletRequest)

import java.io.File; //标准库: 文件对象(代表已存盘的文档)
import java.io.IOException; //标准库: IO 异常(读取文件失败时使用)
import java.nio.file.Files; //标准库: 文件工具类(读取文件字节)

/**
 * 知识库 AI 能力客户端
 *
 * 用 RestClient 调用 FastAPI 的知识库接口, 并把当前请求的 Authorization
 * 透传给 AI 服务(由 FastAPI 复用同一 JWT 密钥完成登录校验)。
 * 目前提供文档解析切分(步骤七), 后续知识检索测试可在此扩展。
 */
@Component //告诉 Spring: 我是组件, 请把我放进容器统一管理
public class AiKnowledgeClient {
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
     * 初始化 RestClient: 连接超时5秒, 读取超时60秒(文档解析可能耗时较长)
     */
    @PostConstruct //标记初始化方法: Spring 创建完本对象后会自动调用一次
    public void init() {
        //创建简单请求工厂: 真正负责建立连接并发送 HTTP 请求
        SimpleClientHttpRequestFactory requestFactory = new SimpleClientHttpRequestFactory();
        //连接超时 5 秒: AI 服务未启动时尽快失败, 不必让用户长时间等待
        requestFactory.setConnectTimeout(5000);
        //读取超时 60 秒: 文档解析切分可能较慢, 给足 AI 服务处理时间
        requestFactory.setReadTimeout(60000);
        //构建 RestClient: 指定基础地址与请求工厂, 后续调用只需写相对路径
        restClient = RestClient.builder()
                .baseUrl(aiConfig.getBaseUrl()) //基础地址: 来自 application.yml 的 ai.base-url
                .requestFactory(requestFactory) //使用上面配置好超时的请求工厂
                .build(); //构建客户端实例
    }

    /**
     * 调用 FastAPI 解析并切分文档(不落库, 只返回切分块)
     * @param file 已存盘的文档文件
     * @param docName 文档名称
     * @param fileType 文件类型(pdf/docx/txt/md)
     * @return 解析结果数据(切分块列表)
     */
    public DocumentParseResult.ParseData parseDocument(File file, String docName, String fileType) {
        byte[] content; //保存文档文件的原始字节
        try {
            //读取磁盘文件: 把文件内容一次性读入内存(上传时已限制 20MB, 不会太大)
            content = Files.readAllBytes(file.toPath());
        } catch (IOException e) {
            //读取失败属于业务异常: 抛出后由上层记录解析失败原因
            throw new RuntimeException("读取文档文件失败: " + e.getMessage());
        }
        //文件部分用 ASCII 文件名: 解析方式由表单 fileType 决定, 避免中文文件名在 multipart 中编码异常
        ByteArrayResource fileResource = new ByteArrayResource(content) {
            @Override //重写获取文件名的方法
            public String getFilename() {
                //返回 ASCII 文件名: 形如 document.pdf, 不携带中文, 防止编码问题
                return "document." + fileType;
            }
        };
        //multipart 请求体构建器: 负责组装文件部分与普通表单字段
        MultipartBodyBuilder builder = new MultipartBodyBuilder();
        //文件部分: 字段名 file, 与 FastAPI 接口的 File(...) 参数一一对应
        builder.part("file", fileResource);
        //表单字段 docName: 文档名称, FastAPI 用于错误提示与回退文件名
        builder.part("docName", docName);
        //表单字段 fileType: 文件类型, FastAPI 据此选择对应的解析器
        builder.part("fileType", fileType);

        //取出当前请求的 Authorization 头(用户登录后由前端携带)
        String authorization = currentAuthorization();
        //声明结果变量: 用于保存 FastAPI 返回的解析结果
        DocumentParseResult result;
        try {
            //构建 POST 请求: 先指定接口路径与请求内容类型
            RestClient.RequestBodySpec request = restClient.post()
                    .uri("/ai/knowledge/document/parse") //相对路径: 与 baseUrl 拼接后得到完整地址
                    .contentType(MediaType.MULTIPART_FORM_DATA); //以 multipart 表单形式上传文件
            //透传登录凭证: FastAPI 端复用同一 JWT 校验, 缺少凭证会被拒绝
            if (StringUtils.hasText(authorization)) {
                //把用户请求里的 Authorization 原样带上(包含 Bearer 前缀)
                request.header(HttpHeaders.AUTHORIZATION, authorization);
            }
            //发送请求: 请求体为组装好的 multipart 内容, 并把响应 JSON 反序列化为结果对象
            result = request.body(builder.build())
                    .retrieve() //发起请求并获取响应
                    .body(DocumentParseResult.class); //按结果结构解析响应体
        } catch (RestClientResponseException e) {
            //FastAPI 返回 4xx/5xx: 优先取响应体中的业务提示, 便于定位问题
            throw new RuntimeException("AI 文档解析失败: " + extractErrorMsg(e));
        } catch (ResourceAccessException e) {
            //连接不上或读取超时: 给出明确的排查提示
            throw new RuntimeException("无法连接 AI 文档解析服务，请确认 FastAPI 已启动");
        }
        //防御性判断: 响应为空说明调用过程异常
        if (result == null) {
            //抛出业务异常, 由上层统一记录为解析失败
            throw new RuntimeException("AI 文档解析服务未返回结果");
        }
        //防御性判断: 业务状态码不是 200 一律视为失败
        if (result.getCode() == null || result.getCode() != 200) {
            //优先使用 FastAPI 返回的提示, 没有提示时使用通用文案
            throw new RuntimeException(StringUtils.hasText(result.getMsg()) ? result.getMsg() : "AI 文档解析失败");
        }
        //防御性判断: 没有切分块同样视为失败(不能把空数据写进数据库)
        if (result.getData() == null || result.getData().getChunks() == null || result.getData().getChunks().isEmpty()) {
            //抛出业务异常, 由上层记录失败原因
            throw new RuntimeException("AI 服务未返回切分块");
        }
        //校验全部通过: 返回解析结果数据(包含切分块列表与耗时)
        return result.getData();
    }

    /**
     * 读取当前请求的 Authorization 头(Service 在 HTTP 请求线程中调用)
     * @return 请求头原值(含 Bearer 前缀), 无请求上下文时返回 null
     */
    private String currentAuthorization() {
        //从 Spring 的请求上下文中取出当前线程绑定的请求属性
        ServletRequestAttributes attributes = (ServletRequestAttributes) RequestContextHolder.getRequestAttributes();
        //没有请求上下文(非 Web 线程)时返回 null; 有则按配置的头字段名读取请求头
        return attributes == null ? null : attributes.getRequest().getHeader(tokenHeader);
    }

    /**
     * 从 FastAPI 错误响应体中提取 msg
     * @param e RestClient 响应异常
     * @return 业务提示(解析失败时回退为通用文案)
     */
    private String extractErrorMsg(RestClientResponseException e) {
        try {
            //按字节解析: 避免响应头未声明 charset 时中文乱码
            JsonNode node = objectMapper.readTree(e.getResponseBodyAsByteArray());
            //响应体是 JSON 且包含 msg 字段时, 直接取其中的业务提示
            if (node != null && node.hasNonNull("msg")) {
                //把 msg 节点转成普通字符串返回
                return node.get("msg").asText();
            }
        } catch (Exception ignored) {
            //响应体不是合法 JSON 时忽略异常, 走下面的通用文案
        }
        //无法解析出具体原因时, 返回通用失败提示
        return "AI 文档解析服务调用失败";
    }
}
