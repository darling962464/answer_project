import requestAgent from '@/utils/requestAgent'

//知识检索测试(直连 FastAPI, 不走 /base 代理)
//首次检索或语料变更后会自动重建索引(约 20 秒以上), 因此单独放宽超时, 避免误报请求超时
export function searchKnowledge(data) {
  return requestAgent({
    url: '/ai/knowledge/search',
    method: 'post',
    data,
    timeout: 120000
  })
}
