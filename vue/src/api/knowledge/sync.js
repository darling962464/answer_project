import request from '@/utils/request'

//查询知识同步状态(语料指纹与索引指纹比对)
export function getSyncStatus() {
  return request({
    url: '/knowledge/sync/selectSyncStatus',
    method: 'get'
  })
}

//手动重建知识索引(全量重新向量化)
//后端读取超时为180秒, 前端放宽到200秒避免先断开
export function rebuildSync() {
  return request({
    url: '/knowledge/sync/rebuildIndex',
    method: 'post',
    timeout: 200000
  })
}

//分页查询同步历史(可按同步结果筛选)
export function listSync(query) {
  return request({
    url: '/knowledge/sync/selectSyncList',
    method: 'get',
    params: query
  })
}
