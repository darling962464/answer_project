<template>
  <nav class="w-full h-16 flex items-center gap-1">
    <template v-for="(item, index) in topMenuItems" :key="item.path + index">
      <app-link :to="getTopMenuPath(item)">
        <div
          class="h-10 flex items-center px-4 rounded-full text-[15px] cursor-pointer transition-colors duration-200"
          :class="activeMenuName === item.name
            ? 'text-[var(--color-primary)] bg-[var(--color-primary-bg)] font-semibold'
            : 'text-gray-600 hover:text-gray-600 hover:bg-gray-100/80'"
        >
          <svg-icon :icon-class="item.displayIcon" class="w-4 h-4 mr-2"/>
          <span>{{ item.displayTitle }}</span>
        </div>
      </app-link>
    </template>
  </nav>
</template>

<script setup>
import {computed} from "vue";
import {useRoute} from "vue-router";
import AppLink from "@/views/layout/components/Sidebar/AppLink.vue";
import SvgIcon from "@/components/SvgIcon/index.vue";
import useRouteStore from "@/stores/modules/routeStore.js";

const route = useRoute()
const routeStore = useRouteStore()

const topMenuItems = computed(() => {
  return routeStore.sidebarRouters
    .filter(r => !r.hidden)
    .map(item => {
      let displayTitle = item.meta?.title
      let displayIcon = item.meta?.icon
      if (!displayTitle) {
        const firstChild = (item.children || []).find(c => !c.hidden)
        if (firstChild?.meta) {
          displayTitle = firstChild.meta.title
          displayIcon = firstChild.meta.icon
        }
      }
      return { ...item, displayTitle, displayIcon }
    })
})

// 顶部菜单的真实地址前缀：
// 后端会给所有顶级 C 类菜单统一包装成 path='/' + 一个子路由(首页 index、意图管理 intent),
// 只用 item.path 会让它们都变成 '/', 无法区分, 所以要从子路由还原真实前缀
const getMenuBasePath = (item) => {
  if (item.path !== '/') return item.path
  const firstChild = (item.children || []).find(c => !c.hidden)
  return firstChild ? ('/' + firstChild.path).replace(/\/+/g, '/') : '/'
}

// 用 name 作为唯一标识比较(顶级菜单 name = path + '_' + menuId, 不会重复)
const activeMenuName = computed(() => {
  const path = route.path
  let best = null
  let bestLen = -1
  for (const item of topMenuItems.value) {
    const base = getMenuBasePath(item)
    const matches = base === '/'
      ? path === '/'
      : (path === base || path.startsWith(base + '/'))
    if (matches && base.length > bestLen) { best = item; bestLen = base.length }
  }
  // 当只有一个顶部菜单时，直接选中它
  if (!best && topMenuItems.value.length === 1) {
    return topMenuItems.value[0].name
  }
  return best ? best.name : ''
})

const getTopMenuPath = (item) => {
  const visibleChildren = (item.children || []).filter(c => !c.hidden)
  if (visibleChildren.length === 0) return item.path
  const findLeaf = (node) => {
    const children = (node.children || []).filter(c => !c.hidden)
    if (children.length === 0) return node.path
    return findLeaf(children[0])
  }
  const leafPath = findLeaf(visibleChildren[0])
  if (!leafPath) return item.path  // 一级菜单(非首页): 子路由为空 path, 顶级路径即最终地址
  const base = item.path === '/' ? '' : item.path
  return (base + '/' + leafPath).replace(/\/\//g, '/')
}
</script>