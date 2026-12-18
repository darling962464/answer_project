package com.fast.system.config;

import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.stereotype.Component;

/**
 * AI 服务(FastAPI)配置
 *
 * 对应 application.yml 中的 ai.* 配置项,
 * 目前只有 base-url(文档解析、知识检索等 AI 接口的统一入口地址)
 */
@Component
@ConfigurationProperties(prefix = "ai")
public class AiConfig {
    //AI 服务基础地址, 如 http://localhost:8000
    private String baseUrl;

    public String getBaseUrl() {
        return baseUrl;
    }

    public void setBaseUrl(String baseUrl) {
        this.baseUrl = baseUrl;
    }
}
