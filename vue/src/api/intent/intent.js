import request from '@/utils/request'

//查询意图列表
export function listIntent(query) {
  return request({
    url: '/intent/selectIntentList',
    method: 'get',
    params: query
  })
}

//根据意图 ID查询意图信息
export function selectIntentByIntentId(intentId) {
  return request({
    url: '/intent/selectIntentByIntentId/' + intentId,
    method: 'get'
  })
}

//新增意图
export function insertIntent(data) {
  return request({
    url: '/intent/insertIntent',
    method: 'post',
    data
  })
}

//修改意图
export function updateIntent(data) {
  return request({
    url: '/intent/updateIntent',
    method: 'put',
    data
  })
}

//删除意图
export function deleteIntentByIntentIds(intentIds) {
  return request({
    url: '/intent/deleteIntentByIntentIds/' + intentIds,
    method: 'delete'
  })
}
