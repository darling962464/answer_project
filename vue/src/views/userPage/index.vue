<template>
  <div class="min-h-screen bg-[var(--color-bg-page)]">
    <!-- 顶部导航 — 悬浮毛玻璃胶囊 -->
    <header class="sticky top-0 z-[1000] px-3 pt-3 sm:px-6">
      <!-- 内容滚动时的背景渐隐，避免穿过胶囊间隙 -->
      <div class="pointer-events-none absolute inset-x-0 top-0 -z-10 h-24 bg-gradient-to-b from-[var(--color-bg-page)] via-[var(--color-bg-page)]/85 to-transparent"></div>

      <div class="mx-auto flex h-16 max-w-[1200px] items-center gap-3 rounded-2xl border border-white/70 bg-white/80 px-3 shadow-[0_18px_40px_-28px_rgba(15,23,42,0.45)] ring-1 ring-slate-900/[0.04] backdrop-blur-xl sm:gap-5 sm:px-5">
        <!-- 品牌 -->
        <router-link
          to="/user/home"
          class="group flex flex-shrink-0 items-center gap-3"
          aria-label="AI 通用智能客服首页"
        >
          <span class="relative flex h-9 w-9 items-center justify-center rounded-xl bg-slate-900 text-white shadow-sm transition-all duration-200 group-hover:-translate-y-0.5 group-hover:shadow-md">
            <svg class="h-[18px] w-[18px]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/></svg>
            <span class="absolute -bottom-0.5 -right-0.5 h-2.5 w-2.5 rounded-full bg-emerald-400 ring-2 ring-white"></span>
          </span>
          <span class="hidden text-[17px] font-semibold tracking-tight text-slate-900 sm:block">AI 通用智能客服</span>
        </router-link>

        <!-- 导航：分段胶囊 -->
        <nav class="flex flex-1 justify-center" aria-label="主导航">
          <div class="flex items-center gap-1 rounded-full bg-slate-100/80 p-1 ring-1 ring-slate-900/5">
            <router-link
              to="/user/home"
              class="flex h-8 items-center gap-1.5 rounded-full px-3 text-xs font-semibold transition-all duration-200 sm:px-4 sm:text-sm"
              :class="route.path === '/user/home'
                ? 'bg-white text-slate-900 shadow-sm ring-1 ring-slate-900/5'
                : 'text-slate-500 hover:text-slate-800'"
              :aria-current="route.path === '/user/home' ? 'page' : undefined"
            >
              <svg class="hidden h-4 w-4 sm:block" :class="route.path === '/user/home' ? 'text-sky-600' : ''" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/></svg>
              智能客服
            </router-link>
            <router-link
              to="/user/self"
              class="flex h-8 items-center gap-1.5 rounded-full px-3 text-xs font-semibold transition-all duration-200 sm:px-4 sm:text-sm"
              :class="route.path === '/user/self'
                ? 'bg-white text-slate-900 shadow-sm ring-1 ring-slate-900/5'
                : 'text-slate-500 hover:text-slate-800'"
              :aria-current="route.path === '/user/self' ? 'page' : undefined"
            >
              <svg class="hidden h-4 w-4 sm:block" :class="route.path === '/user/self' ? 'text-sky-600' : ''" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>
              个人中心
            </router-link>
          </div>
        </nav>

        <!-- 右侧用户区 -->
        <div class="flex flex-shrink-0 items-center gap-2">
          <template v-if="!userStore.name">
            <button
              @click="router.push('/login')"
              class="hidden h-9 items-center rounded-full px-4 text-sm font-medium text-slate-600 transition-colors hover:bg-slate-100 hover:text-slate-900 sm:inline-flex"
            >
              登录
            </button>
            <button
              @click="router.push('/register')"
              class="inline-flex h-9 items-center rounded-full bg-slate-900 px-4 text-sm font-medium text-white shadow-sm transition-all duration-200 hover:-translate-y-0.5 hover:bg-slate-800 hover:shadow-md active:translate-y-0 active:scale-[0.98]"
            >
              注册
            </button>
          </template>

          <div v-else class="relative" ref="dropdownRef">
            <button
              @click="dropdownOpen = !dropdownOpen"
              class="flex items-center gap-2 rounded-full py-1 pl-1 pr-2 transition-colors hover:bg-slate-100"
              :aria-expanded="dropdownOpen"
              aria-haspopup="menu"
            >
              <img :src="userStore.avatar" alt="" class="h-8 w-8 rounded-full object-cover shadow-sm ring-2 ring-white">
              <span class="max-w-[7.5rem] truncate text-sm font-medium text-slate-700">{{ userStore.name }}</span>
              <svg
                class="h-3.5 w-3.5 text-slate-400 transition-transform duration-200"
                :class="{ 'rotate-180': dropdownOpen }"
                viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"
              ><path d="m6 9 6 6 6-6"/></svg>
            </button>

            <Transition name="dropdown-fade">
              <div
                v-if="dropdownOpen"
                role="menu"
                class="absolute right-0 top-full mt-2 w-40 overflow-hidden rounded-xl border border-slate-100 bg-white p-1.5 shadow-xl shadow-slate-900/10"
              >
                <button
                  role="menuitem"
                  class="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left text-sm text-slate-600 transition-colors hover:bg-rose-50 hover:text-rose-600"
                  @click="logout"
                >
                  <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><path d="m16 17 5-5-5-5"/><path d="M21 12H9"/></svg>
                  退出登录
                </button>
              </div>
            </Transition>
          </div>
        </div>
      </div>
    </header>

    <!-- 主体内容 -->
    <main>
      <router-view />
    </main>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessageBox } from '@/utils/toast.js'
import useUserStore from '@/stores/modules/userStore.js'

const userStore = useUserStore()
const route = useRoute()
const router = useRouter()
const dropdownOpen = ref(false)

const dropdownRef = ref(null)
onMounted(() =>
  document.addEventListener('click', (e) => {
    if (dropdownRef.value && !dropdownRef.value.contains(e.target)) dropdownOpen.value = false
  })
)

const logout = () => {
  ElMessageBox.confirm('确定注销并退出系统吗？', '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning',
  })
    .then(() => {
      userStore.logOut().then(() => {
        location.href = '/index'
      })
    })
    .catch(() => {})
}
</script>

<style scoped>
/* 下拉菜单动画 */
.dropdown-fade-enter-active,
.dropdown-fade-leave-active {
  transition: opacity 0.15s ease, transform 0.15s ease;
}
.dropdown-fade-enter-from,
.dropdown-fade-leave-to {
  opacity: 0;
  transform: translateY(-6px);
}
</style>
