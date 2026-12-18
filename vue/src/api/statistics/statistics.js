import request from '@/utils/request'

//查询管理端首页看板数据
export function getDashboardData() {
  return request({
    url: '/statistics/getDashboardData',
    method: 'get'
  })
}
