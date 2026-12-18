<template>
  <div class="app-container">
    <!-- AI 服务不可达提示: 优先于待同步提示, 此时指纹无法比对 -->
    <div v-if="statusLoaded && status.aiAvailable === false" class="mb-4 flex items-start gap-2 px-3 py-2 rounded-lg bg-red-50 border border-red-200 text-xs text-red-500">
      <svg class="w-4 h-4 flex-shrink-0 mt-px" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>
      <span>无法连接 AI 服务，索引状态未知</span>
    </div>
    <!-- 待同步提示: 知识有变更, 检索与问答仍命中旧索引 -->
    <div v-else-if="statusLoaded && status.syncStatus === 0" class="mb-4 flex items-start gap-2 px-3 py-2 rounded-lg bg-amber-50 border border-amber-200 text-xs text-amber-600">
      <svg class="w-4 h-4 flex-shrink-0 mt-px" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>
      <span>知识有变更，重建后检索与问答才能命中最新内容</span>
    </div>

    <!-- 状态卡 -->
    <div class="bg-white border border-gray-200 rounded-lg p-5 mb-4">
      <div class="flex items-start justify-between gap-4 flex-wrap">
        <div class="min-w-0">
          <div class="flex items-center gap-3 flex-wrap">
            <span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full border text-xs font-medium" :class="statusBadge.cls">
              <span class="w-1.5 h-1.5 rounded-full" :class="statusBadge.dot"></span>
              {{ statusBadge.label }}
            </span>
            <span class="text-xs text-gray-400">
              上次同步：{{ status.lastSyncTime || '暂无记录' }}
              <template v-if="status.lastSyncTime"> · {{ status.lastOperator || '未知操作人' }}</template>
            </span>
          </div>
          <p class="mt-2 text-sm text-gray-500">知识索引是全量重建，FAQ 与文档切分块的变化需重建后才会被检索与问答命中</p>
        </div>
        <button @click="handleRebuild" :disabled="rebuilding" class="h-10 px-5 rounded-lg text-sm font-medium text-white transition-colors flex items-center gap-1.5 flex-shrink-0" :class="rebuilding ? 'bg-[var(--color-primary)]/50 cursor-not-allowed' : 'bg-[var(--color-primary)] hover:bg-[var(--color-primary-dark)]'">
          <svg v-if="!rebuilding" class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/></svg>
          <svg v-else class="w-4 h-4 animate-spin" viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="3" stroke-dasharray="32" stroke-linecap="round" class="opacity-25"/><path d="M12 2a10 10 0 0 1 10 10" stroke="currentColor" stroke-width="3" stroke-linecap="round"/></svg>
          {{ rebuilding ? '重建中...' : '重建索引' }}
        </button>
      </div>

      <!-- 失败原因: 只在最近一次同步失败时展示 -->
      <div v-if="statusLoaded && status.syncStatus === 2 && status.lastErrorMsg" class="mt-3 flex items-start gap-2 px-3 py-2 rounded-lg bg-red-50 border border-red-200 text-xs text-red-500">
        <svg class="w-4 h-4 flex-shrink-0 mt-px" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>
        <span class="flex-1 break-all leading-relaxed">{{ status.lastErrorMsg }}</span>
      </div>

      <!-- 语料概况与索引条数 -->
      <div class="grid grid-cols-2 md:grid-cols-4 gap-4 mt-4 pt-4 border-t border-gray-100">
        <div>
          <p class="text-xs text-gray-400">FAQ 条数</p>
          <p class="mt-1 text-xl font-semibold text-gray-800">{{ status.faqCount ?? 0 }}</p>
        </div>
        <div>
          <p class="text-xs text-gray-400">已解析块数</p>
          <p class="mt-1 text-xl font-semibold text-gray-800">{{ status.chunkCount ?? 0 }}</p>
        </div>
        <div>
          <p class="text-xs text-gray-400">索引条数</p>
          <p class="mt-1 text-xl font-semibold text-[var(--color-primary)]">{{ status.itemCount ?? 0 }}</p>
        </div>
        <div>
          <p class="text-xs text-gray-400">上次耗时</p>
          <p class="mt-1 text-xl font-semibold text-gray-800">{{ formatElapsed(status.lastElapsedMs) }}</p>
        </div>
      </div>
    </div>

    <!-- 同步历史 -->
    <div class="bg-white border border-gray-200 rounded-lg">
      <div class="flex items-center justify-between gap-3 px-4 py-3 border-b border-gray-100">
        <h3 class="text-sm font-semibold text-gray-800">同步历史</h3>
        <div class="flex items-center gap-2">
          <span class="text-xs text-gray-500">同步结果</span>
          <Select v-model="query.syncStatus" :options="statusOptions" placeholder="全部" class="w-32" @update:model-value="handleQuery"/>
        </div>
      </div>

      <div class="overflow-x-auto relative">
        <div v-if="loading" class="absolute inset-0 bg-white/60 z-10 flex items-center justify-center">
          <div class="flex flex-col items-center gap-2">
            <svg class="w-8 h-8 animate-spin text-[var(--color-primary)]" viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="3" stroke-dasharray="32" stroke-linecap="round" class="opacity-25"/><path d="M12 2a10 10 0 0 1 10 10" stroke="currentColor" stroke-width="3" stroke-linecap="round"/></svg>
            <span class="text-sm text-gray-500">加载中...</span>
          </div>
        </div>
        <table class="w-full text-sm">
          <thead class="bg-gray-50">
            <tr>
              <th class="w-[180px] px-3 py-3 text-center font-medium text-gray-600">同步时间</th>
              <th class="w-[100px] px-3 py-3 text-center font-medium text-gray-600">结果</th>
              <th class="w-[100px] px-3 py-3 text-center font-medium text-gray-600">索引条数</th>
              <th class="w-[100px] px-3 py-3 text-center font-medium text-gray-600">FAQ 条数</th>
              <th class="w-[100px] px-3 py-3 text-center font-medium text-gray-600">块条数</th>
              <th class="w-[120px] px-3 py-3 text-center font-medium text-gray-600">耗时</th>
              <th class="w-[140px] px-3 py-3 text-center font-medium text-gray-600">操作人</th>
              <th class="min-w-[240px] px-3 py-3 text-left font-medium text-gray-600">失败原因</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in syncList" :key="row.syncId" class="border-t border-gray-100 hover:bg-gray-50/50 transition-colors">
              <td class="px-3 py-3 text-center text-gray-500">{{ row.createTime || '-' }}</td>
              <td class="px-3 py-3 text-center">
                <span class="inline-block px-2 py-0.5 rounded text-xs font-medium" :class="historyStatusMeta(row.syncStatus).cls">{{ historyStatusMeta(row.syncStatus).label }}</span>
              </td>
              <td class="px-3 py-3 text-center text-gray-600">{{ row.itemCount ?? 0 }}</td>
              <td class="px-3 py-3 text-center text-gray-600">{{ row.faqCount ?? 0 }}</td>
              <td class="px-3 py-3 text-center text-gray-600">{{ row.chunkCount ?? 0 }}</td>
              <td class="px-3 py-3 text-center text-gray-600">{{ formatElapsed(row.elapsedMs) }}</td>
              <td class="px-3 py-3 text-center text-gray-600">{{ row.operator || '-' }}</td>
              <td class="px-3 py-3">
                <div v-if="row.errorMsg" class="max-w-[320px] truncate text-red-500" :title="row.errorMsg">{{ row.errorMsg }}</div>
                <span v-else class="text-gray-400">-</span>
              </td>
            </tr>
            <tr v-if="syncList.length === 0"><td colspan="8" class="px-3 py-12 text-center text-gray-400">暂无数据</td></tr>
          </tbody>
        </table>
      </div>

      <pagination :total="total" v-model:page="query.pageNum" v-model:limit="query.pageSize" @pagination="getList"/>
    </div>
  </div>
</template>

<script setup>
import {computed, onMounted, ref} from "vue";
import {getSyncStatus as getSyncStatusApi, listSync, rebuildSync} from "@/api/knowledge/sync.js";
import Pagination from "@/components/Pagination/index.vue";
import {ElMessage, ElMessageBox} from "@/utils/toast.js";

//同步状态: 0待同步 1已同步 2失败(0 只存在于状态接口, 历史记录只会是 1/2)
const STATUS_META = {
  0: { label: '待同步', cls: 'bg-amber-50 text-amber-600 border-amber-200', dot: 'bg-amber-500' },
  1: { label: '已同步', cls: 'bg-emerald-50 text-emerald-600 border-emerald-200', dot: 'bg-emerald-500' },
  2: { label: '失败', cls: 'bg-rose-50 text-rose-600 border-rose-200', dot: 'bg-rose-500' }
}
//状态未知: 首次加载失败或未完成时使用中性样式
const UNKNOWN_META = { label: '状态未知', cls: 'bg-gray-100 text-gray-500 border-gray-200', dot: 'bg-gray-400' }

//状态卡数据(字段与后端 selectSyncStatus 返回一致)
const status = ref({ syncStatus: 0, statusName: '', aiAvailable: true, itemCount: 0, faqCount: 0, chunkCount: 0, lastSyncTime: '', lastElapsedMs: 0, lastOperator: '', lastErrorMsg: '' })
const statusLoaded = ref(false) //状态是否已成功加载(未加载时不展示待同步/AI不可达提示)
const rebuilding = ref(false) //重建请求进行中(按钮 loading 禁用)

//历史查询与列表
const query = ref({ pageNum: 1, pageSize: 10, syncStatus: null })
const syncList = ref([])
const total = ref(0)
const loading = ref(false)

//历史筛选选项: null 表示全部, 与后端 syncStatus 参数对应
const statusOptions = [
  { label: '全部', value: null },
  { label: '已同步', value: 1 },
  { label: '失败', value: 2 }
]

//状态徽标: 优先使用后端 statusName, 未加载成功时显示"状态未知"
const statusBadge = computed(() => {
  if (!statusLoaded.value) return UNKNOWN_META
  const meta = STATUS_META[status.value.syncStatus] || UNKNOWN_META
  return { ...meta, label: status.value.statusName || meta.label }
})

//历史行状态展示: 只可能是已同步(1)或失败(2)
const historyStatusMeta = (value) => STATUS_META[value] || UNKNOWN_META

//耗时格式化: 0 视为无数据, 超过 1 秒显示为秒并保留两位小数
const formatElapsed = (ms) => {
  const value = Number(ms) || 0
  if (value <= 0) return '-'
  return value >= 1000 ? (value / 1000).toFixed(2) + ' s' : value + ' ms'
}

const getStatus = () => {
  getSyncStatusApi().then(res => {
    status.value = { ...status.value, ...(res.data || {}) }
    statusLoaded.value = true
  }).catch(() => {
    //接口失败由 request 拦截器统一 toast, 这里保持"状态未知"展示
  })
}

const getList = () => {
  loading.value = true
  listSync(query.value).then(res => {
    syncList.value = res.rows || []
    total.value = res.total || 0
  }).catch(() => {
    //失败提示由拦截器处理, 列表保持原样
  }).finally(() => { loading.value = false })
}

//筛选切换: 回到第一页重新查询
const handleQuery = () => { query.value.pageNum = 1; getList() }

//重建索引: 二次确认后调用, 成功与失败都刷新状态卡与第一页历史
const handleRebuild = () => {
  if (rebuilding.value) return
  ElMessageBox.confirm('将重新向量化全部知识，耗时取决于知识量，是否继续？', '重建索引', {
    confirmButtonText: '确定', cancelButtonText: '取消', type: 'warning'
  }).then(() => {
    rebuilding.value = true
    rebuildSync().then(res => {
      //空库时后端 msg 为"知识库暂无可同步内容", 正常为"索引重建成功"
      ElMessage.success(res.msg || '索引重建成功')
    }).catch(() => {
      //失败提示由拦截器 toast, 后端已写入失败记录, 这里只需刷新
    }).finally(() => {
      rebuilding.value = false
      //失败也要刷新: 失败记录需要即时出现在历史里
      getStatus()
      query.value.pageNum = 1
      getList()
    })
  }).catch(() => {})
}

onMounted(() => {
  getStatus()
  getList()
})
</script>
