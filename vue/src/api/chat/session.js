import request from '@/utils/request'

//查询当前登录客户的会话列表
export function listSession(query) {
  return request({
    url: '/chat/session/selectSessionList',
    method: 'get',
    params: query
  })
}

//根据会话 ID查询会话信息
export function selectSessionBySessionId(sessionId) {
  return request({
    url: '/chat/session/selectSessionBySessionId/' + sessionId,
    method: 'get'
  })
}

//新建会话(复用已有空白会话)
export function insertSession() {
  return request({
    url: '/chat/session/insertSession',
    method: 'post'
  })
}

//结束会话
export function endSession(sessionId) {
  return request({
    url: '/chat/session/endSession/' + sessionId,
    method: 'put'
  })
}
