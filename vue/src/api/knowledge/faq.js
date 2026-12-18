import request from '@/utils/request'

//查询FAQ列表
export function listFaq(query) {
  return request({
    url: '/knowledge/faq/selectFaqList',
    method: 'get',
    params: query
  })
}

//根据FAQ ID查询FAQ信息
export function selectFaqByFaqId(faqId) {
  return request({
    url: '/knowledge/faq/selectFaqByFaqId/' + faqId,
    method: 'get'
  })
}

//新增FAQ
export function insertFaq(data) {
  return request({
    url: '/knowledge/faq/insertFaq',
    method: 'post',
    data
  })
}

//修改FAQ
export function updateFaq(data) {
  return request({
    url: '/knowledge/faq/updateFaq',
    method: 'put',
    data
  })
}

//删除FAQ
export function deleteFaqByFaqIds(faqIds) {
  return request({
    url: '/knowledge/faq/deleteFaqByFaqIds/' + faqIds,
    method: 'delete'
  })
}
