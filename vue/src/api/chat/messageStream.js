import { getToken } from '@/utils/auth'

/**
 * 流式发送消息(SSE)
 *
 * 为什么不用 axios: axios 在响应结束前拿不到响应体, 无法增量读取;
 * 这里用原生 fetch + ReadableStream 逐块读取后端推送的 text/event-stream。
 *
 * 事件契约(每条响应行为 "data: {json}", Java 侧定义见 ChatStreamServiceImpl):
 * - {"type":"user","userMessage":{...}}          客户消息落库后立即发出
 * - {"type":"stage","stage":"...","state":"...","title":"...","tool":"...","detail":"...",
 *    "elapsedMs":...,"meta":[{"k":"...","v":"..."}]}
 *     工具调用卡片的一次状态推送: stage 取 rewrite/intent/retrieve/generate,
 *     同一步骤先 running(只有 title/tool/detail) 再 done(带 elapsedMs 与 meta 明细)
 * - {"type":"delta","text":"..."}                增量文本, 前端累加
 * - {"type":"done","userMessage":...,"aiMessage":...,"session":...} 最终结果(已落库)
 * - {"type":"error","msg":"..."}                 任一步失败
 *
 * done/error 为终止事件: 收到后立即停止读取并断开连接, 不依赖服务端主动关闭(否则页面会停在发送态)。
 *
 * @param {Object} params
 * @param {number} params.sessionId 会话ID
 * @param {string} params.content 客户问题
 * @param {(event: Object) => void} params.onEvent 每解析出一条事件回调一次;
 *        回调内抛出的异常会中断读取并向外抛出, 由调用方统一收尾
 */
export async function sendMessageStream({ sessionId, content, onEvent }) {
  const response = await fetch(`${import.meta.env.VITE_APP_BASE_API}/chat/message/sendMessageStream`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: 'Bearer ' + getToken(),
    },
    body: JSON.stringify({ sessionId, content }),
  })

  //失败响应为普通 JSON(AjaxResult/安全框架), 尽量取出后端提示文案
  if (!response.ok) {
    //401 由安全框架直接返回, 响应体没有业务 msg, 单独给出重新登录提示
    if (response.status === 401) {
      throw new Error('登录状态已过期，请重新登录')
    }
    let msg = `请求失败(HTTP ${response.status})`
    try {
      const data = await response.json()
      if (data && data.msg) msg = data.msg
    } catch {
      //非 JSON 响应: 保留按状态码拼出的默认提示
    }
    throw new Error(msg)
  }

  if (!response.body) {
    throw new Error('当前浏览器不支持流式响应')
  }

  const reader = response.body.getReader()
  //TextDecoder 以 stream 模式解码: 多字节中文可能被切在两个分块之间, 不能逐块当完整文本解析
  const decoder = new TextDecoder('utf-8')
  let buffer = ''
  //是否已收到终止事件(done/error): 收到后立即停止读取, 不必等连接结束
  let terminal = false
  try {
    while (!terminal) {
      const { value, done } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      //SSE 事件以空行分隔(Spring SseEmitter 固定输出 \n): 按 \n\n 切出完整事件块, 残片留在缓冲区等待后续分块
      let sepIndex = buffer.indexOf('\n\n')
      while (sepIndex !== -1) {
        const block = buffer.slice(0, sepIndex)
        buffer = buffer.slice(sepIndex + 2)
        //一个事件块可能包含多行 data:, 按 SSE 规范逐行截取前缀后的内容; 兼容 "data:" 与 "data: " 两种写法
        const data = block
          .split('\n')
          .filter((line) => line.startsWith('data:'))
          .map((line) => line.slice(5).trim())
          .join('\n')
        if (data) {
          let payload = null
          try {
            payload = JSON.parse(data)
          } catch {
            //单条事件解析失败不影响后续事件: 理论上后端只会输出合法 JSON
            payload = null
          }
          if (payload) {
            onEvent(payload)
            //终止事件: 立即结束读取并断开连接, 让调用方马上释放发送态
            if (payload.type === 'done' || payload.type === 'error') {
              terminal = true
              break
            }
          }
        }
        sepIndex = buffer.indexOf('\n\n')
      }
    }
  } finally {
    //统一收尾: 终止事件后残留字节不再需要; onEvent 抛错(页面判定失败)时同样中断连接, 让服务端停止生成
    try {
      await reader.cancel()
    } catch {
      //取消失败(连接已断)无需处理
    }
  }
}
