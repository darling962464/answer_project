import request from '@/utils/request'

//查询指定会话的全部消息(按消息ID升序)
export function listMessages(sessionId) {
  return request({
    url: '/chat/message/selectMessagesBySessionId/' + sessionId,
    method: 'get'
  })
}

//发送消息并获取 AI 回答(模型生成耗时较长, 单独放大超时)
export function sendMessage(data) {
  return request({
    url: '/chat/message/sendMessage',
    method: 'post',
    data,
    timeout: 90000
  })
}
