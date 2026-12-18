import {createService} from "@/utils/request";

/**
 * FastAPI(Agent 服务)专用 axios 实例
 *
 * 与 Spring Boot 实例唯一的区别是 baseURL:
 * - 开发环境 VITE_APP_AGENT_API = '/agent' → vite 代理转发到 http://localhost:8000
 * - 生产环境填 FastAPI 完整域名(直连)或 '/agent'(由 Nginx 反向代理)
 *
 * 拦截器(附加token / 401重新登录 / 业务code判定)与 request.js 完全共用,
 * 因为 FastAPI 的响应结构与 Spring Boot 一致: {code, msg, data} / {total, rows, code, msg}
 *
 * 用法: import requestAgent from '@/utils/requestAgent'
 *       requestAgent.get('/xxx')  // 等价于请求 FastAPI 的 /xxx
 */
export default createService(import.meta.env.VITE_APP_AGENT_API)
