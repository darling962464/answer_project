import request from '@/utils/request'

//查询知识分类列表
export function listCategory(query) {
  return request({
    url: '/knowledge/category/selectCategoryList',
    method: 'get',
    params: query
  })
}

//根据分类ID查询分类信息
export function selectCategoryByCategoryId(categoryId) {
  return request({
    url: '/knowledge/category/selectCategoryByCategoryId/' + categoryId,
    method: 'get'
  })
}

//查询分类下拉选项(全部分类)
export function selectCategoryOptions() {
  return request({
    url: '/knowledge/category/selectCategoryOptions',
    method: 'get'
  })
}

//新增知识分类
export function insertCategory(data) {
  return request({
    url: '/knowledge/category/insertCategory',
    method: 'post',
    data
  })
}

//修改知识分类
export function updateCategory(data) {
  return request({
    url: '/knowledge/category/updateCategory',
    method: 'put',
    data
  })
}

//删除知识分类
export function deleteCategoryByCategoryIds(categoryIds) {
  return request({
    url: '/knowledge/category/deleteCategoryByCategoryIds/' + categoryIds,
    method: 'delete'
  })
}

//修改知识分类启停状态
export function changeCategoryStatus(data) {
  return request({
    url: '/knowledge/category/changeStatus',
    method: 'put',
    data
  })
}
