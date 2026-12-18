package com.fast.system.config;

import io.swagger.v3.oas.models.Components;
import io.swagger.v3.oas.models.OpenAPI;
import io.swagger.v3.oas.models.info.Info;
import io.swagger.v3.oas.models.media.Schema;
import io.swagger.v3.oas.models.security.SecurityRequirement;
import io.swagger.v3.oas.models.security.SecurityScheme;
import org.springdoc.core.customizers.OpenApiCustomizer;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

/**
 * SpringDoc(Swagger) 接口文档配置类
 * 作用: 定制接口文档的基本信息 + 配置JWT认证入口
 * 访问地址: http://localhost:8080/docs
 *
 * 使用方式:
 * 1. 先在文档页面调用 /login 登录接口获取 token
 * 2. 点击页面右上角 Authorize 按钮, 填入 token(不需要手动带 Bearer 前缀)
 * 3. 之后调试任何需要登录的接口, 请求都会自动携带 Authorization: Bearer {token}
 */
@Configuration
public class SwaggerConfig {

    //Swagger文档中日期字段统一展示的示例值(与实体@JsonFormat的格式保持一致)
    private static final String DATE_EXAMPLE = "2026-10-30 13:13:01";

    /**
     * 自定义OpenAPI文档配置
     * 就像给接口文档写一份"封面"和"使用说明书"
     * @return OpenAPI文档对象
     */
    @Bean
    public OpenAPI customOpenAPI() {
        //认证方案的名称(页面右上角Authorize按钮对应的那把"钥匙")
        final String securitySchemeName = "Bearer";
        return new OpenAPI()
                //文档基本信息
                .info(new Info()
                        .title("WMS 仓库管理系统接口文档")
                        .description("在线接口调试文档: 先调用 /login 获取token, 再点击右上角 Authorize 填入即可测试需要登录的接口")
                        .version("1.0"))
                //配置JWT认证方式: 填入token后请求自动带上 Authorization: Bearer {token} 请求头
                .components(new Components()
                        .addSecuritySchemes(securitySchemeName,
                                new SecurityScheme()
                                        .type(SecurityScheme.Type.HTTP)
                                        .scheme("bearer")
                                        .bearerFormat("JWT")))
                //给所有接口默认开启这把"钥匙"
                .addSecurityItem(new SecurityRequirement().addList(securitySchemeName));
    }

    /**
     * 全局定制接口文档中的日期字段展示
     * 作用: springdoc默认把 java.util.Date 展示为 string($date-time)类型, Swagger UI会为它自动预填
     * ISO-8601格式的示例值(如 2026-10-30T05:13:01.298Z), 与后端常用的 yyyy-MM-dd HH:mm:ss 格式不一致。
     * 这里统一把 date-time 格式移除并预填符合后端要求格式的示例值,
     * 这样实体类不需要逐个字段加 @Schema 注解
     */
    @Bean
    public OpenApiCustomizer dateTimeSchemaCustomizer() {
        return openApi -> {
            if (openApi.getComponents() == null || openApi.getComponents().getSchemas() == null) {
                return;
            }
            //遍历所有接口模型, 统一调整日期字段
            openApi.getComponents().getSchemas().values().forEach(this::customizeDateSchema);
        };
    }

    /**
     * 递归处理模型中的日期属性(包括嵌套对象、数组里的日期字段)
     * @param schema 待处理的模型定义
     */
    private void customizeDateSchema(Schema<?> schema) {
        if (schema == null) {
            return;
        }
        //先处理数组元素类型
        customizeDateSchema(schema.getItems());
        if (schema.getProperties() == null) {
            return;
        }
        schema.getProperties().forEach((name, property) -> {
            if (property == null) {
                return;
            }
            //识别date-time格式的字段: 移除格式标记, 并预填符合后端格式的示例值
            if ("date-time".equals(property.getFormat())) {
                property.setFormat(null);
                property.setExample(DATE_EXAMPLE);
            }
            //递归处理嵌套属性
            customizeDateSchema(property);
        });
    }
}