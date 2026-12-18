import request from '@/utils/request'

//查询文档列表
export function listDocument(query) {
  return request({
    url: '/knowledge/document/selectDocumentList',
    method: 'get',
    params: query
  })
}

//根据文档ID查询文档信息
export function selectDocumentByDocId(docId) {
  return request({
    url: '/knowledge/document/selectDocumentByDocId/' + docId,
    method: 'get'
  })
}

//上传文档(存盘、建档并触发解析切分)
//解析为同步执行, 超时放宽到60秒
export function uploadDocument(data) {
  return request({
    url: '/knowledge/document/uploadDocument',
    method: 'post',
    data,
    timeout: 60000,
    headers: { 'Content-Type': 'multipart/form-data' }
  })
}

//重新解析文档(读取已存文件重新解析切分)
export function reparseDocument(docId) {
  return request({
    url: '/knowledge/document/reparseDocument/' + docId,
    method: 'post',
    timeout: 60000
  })
}

//分页查询指定文档的切分块列表
export function selectChunkList(query) {
  return request({
    url: '/knowledge/document/selectChunkList',
    method: 'get',
    params: query
  })
}

//根据切分块ID查询切分块
export function selectChunkByChunkId(chunkId) {
  return request({
    url: '/knowledge/document/selectChunkByChunkId/' + chunkId,
    method: 'get'
  })
}

//修改切分块内容(后端重算字符数)
export function updateChunk(data) {
  return request({
    url: '/knowledge/document/updateChunk',
    method: 'put',
    data
  })
}

//删除切分块(支持逗号分隔批量), 后端同步重算文档切分块数
export function deleteChunkByChunkIds(chunkIds) {
  return request({
    url: '/knowledge/document/deleteChunkByChunkIds/' + chunkIds,
    method: 'delete'
  })
}

//删除文档(支持逗号分隔批量), 后端同步清理切分块与磁盘文件
export function deleteDocumentByDocIds(docIds) {
  return request({
    url: '/knowledge/document/deleteDocumentByDocIds/' + docIds,
    method: 'delete'
  })
}
