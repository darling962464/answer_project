<template>
  <div class="app-container">
    <!-- 问题输入与检索 -->
    <div class="bg-white border border-gray-200 rounded-lg p-4 mb-4">
      <div class="flex flex-wrap items-center gap-3">
        <div class="relative flex-1 min-w-[260px]">
          <svg class="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
          <input v-model="form.question" @keyup.enter="handleSearch" placeholder="请输入要检索的问题，按回车快速检索" class="w-full h-10 pl-9 pr-3 rounded-lg border border-gray-300 text-sm outline-none focus:border-[var(--color-primary)] focus:ring-2 focus:ring-[var(--color-primary)]/20"/>
        </div>
        <button @click="handleSearch" :disabled="loading" class="h-10 px-5 rounded-lg text-sm font-medium text-white transition-colors flex items-center gap-1" :class="loading ? 'bg-[var(--color-primary)]/50 cursor-not-allowed' : 'bg-[var(--color-primary)] hover:bg-[var(--color-primary-dark)]'">
          <svg v-if="!loading" class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
          <svg v-else class="w-4 h-4 animate-spin" viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="3" stroke-dasharray="32" stroke-linecap="round" class="opacity-25"/><path d="M12 2a10 10 0 0 1 10 10" stroke="currentColor" stroke-width="3" stroke-linecap="round"/></svg>
          {{ loading ? '检索中...' : '检索' }}
        </button>
        <button @click="showParams = !showParams" class="h-10 px-4 rounded-lg text-sm font-medium text-gray-600 border border-gray-300 bg-white hover:bg-gray-50 transition-colors flex items-center gap-1">
          参数过滤
          <svg class="w-3.5 h-3.5 transition-transform duration-200" :class="{ 'rotate-180': showParams }" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="6 9 12 15 18 9"/></svg>
        </button>
      </div>

      <!-- 折叠参数区: 留空表示走后端默认值 -->
      <div v-show="showParams" class="mt-4 pt-4 border-t border-gray-100">
        <div class="flex flex-wrap items-end gap-4">
          <div>
            <label class="block mb-1 text-xs text-gray-500">返回条数 topK</label>
            <input v-model="form.topK" type="number" min="1" max="50" placeholder="5" class="w-32 h-9 px-3 rounded-lg border border-gray-300 text-sm outline-none focus:border-[var(--color-primary)] focus:ring-2 focus:ring-[var(--color-primary)]/20"/>
          </div>
          <div>
            <label class="block mb-1 text-xs text-gray-500">相似度阈值</label>
            <input v-model="form.scoreThreshold" type="number" min="0" max="1" step="0.05" placeholder="0.35" class="w-32 h-9 px-3 rounded-lg border border-gray-300 text-sm outline-none focus:border-[var(--color-primary)] focus:ring-2 focus:ring-[var(--color-primary)]/20"/>
          </div>
          <div>
            <label class="block mb-1 text-xs text-gray-500">来源类型</label>
            <Select v-model="form.sourceType" :options="sourceOptions" placeholder="全部" class="w-40"/>
          </div>
        </div>
        <p class="mt-2 text-xs text-gray-400">留空使用后端默认值（topK 5 / 阈值 0.35）；topK 范围 1~50，阈值范围 0~1</p>
      </div>
    </div>

    <!-- 加载态 -->
    <div v-if="loading" class="bg-white border border-gray-200 rounded-lg py-16 flex flex-col items-center gap-2">
      <svg class="w-8 h-8 animate-spin text-[var(--color-primary)]" viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="3" stroke-dasharray="32" stroke-linecap="round" class="opacity-25"/><path d="M12 2a10 10 0 0 1 10 10" stroke="currentColor" stroke-width="3" stroke-linecap="round"/></svg>
      <p class="text-sm text-gray-500">检索中，首次检索需构建索引请稍候...</p>
    </div>

    <!-- 检索失败 -->
    <div v-else-if="searchFailed" class="bg-white border border-gray-200 rounded-lg py-16 flex flex-col items-center gap-2">
      <svg class="w-10 h-10 text-red-300" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>
      <p class="text-sm text-gray-500">检索失败，请稍后重试或检查 AI 服务状态</p>
      <p class="text-xs text-gray-400">请求未返回结果，已清空上一轮检索内容</p>
    </div>

    <!-- 初始引导 -->
    <div v-else-if="!searched" class="bg-white border border-gray-200 rounded-lg py-16 flex flex-col items-center gap-2">
      <svg class="w-10 h-10 text-gray-300" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
      <p class="text-sm text-gray-500">输入问题后点击检索，查看 FAQ 与文档块的召回结果</p>
      <p class="text-xs text-gray-400">结果按相似度降序展示，低于阈值的候选不会出现</p>
    </div>

    <!-- 空结果 -->
    <div v-else-if="results.length === 0" class="bg-white border border-gray-200 rounded-lg py-16 flex flex-col items-center gap-2">
      <svg class="w-10 h-10 text-gray-300" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>
      <p class="text-sm text-gray-500">未命中，可调低阈值或补充知识</p>
      <p class="text-xs text-gray-400">耗时 {{ elapsedMs }} ms · 命中 0 条</p>
    </div>

    <!-- 结果卡片 -->
    <div v-else class="space-y-3">
      <div v-for="item in results" :key="keyOf(item)" class="bg-white border border-gray-200 rounded-lg p-4 hover:shadow-sm transition-shadow">
        <div class="flex items-center justify-between gap-4 flex-wrap">
          <div class="flex items-center gap-2 min-w-0">
            <span class="w-6 h-6 rounded-full bg-gray-100 text-gray-500 text-xs font-medium flex items-center justify-center flex-shrink-0">{{ item.rank }}</span>
            <span class="px-2 py-0.5 rounded text-xs font-medium flex-shrink-0" :class="item.sourceType === 'faq' ? 'bg-[var(--color-primary-bg)] text-[var(--color-primary)]' : 'bg-emerald-50 text-emerald-600'">
              {{ item.sourceType === 'faq' ? 'FAQ' : '文档块' }}
            </span>
            <span v-if="item.categoryName" class="px-2 py-0.5 rounded bg-gray-100 text-gray-500 text-xs flex-shrink-0">{{ item.categoryName }}</span>
            <h3 class="text-sm font-medium text-gray-800 truncate" :title="item.sourceType === 'faq' ? item.question : item.docName">{{ item.sourceType === 'faq' ? (item.question || '未命名问题') : (item.docName || '未命名文档') }}</h3>
            <span v-if="item.sourceType === 'chunk'" class="px-1.5 py-0.5 rounded bg-gray-100 text-gray-500 text-xs flex-shrink-0">第 {{ item.chunkIndex || '?' }} 块</span>
          </div>
          <div class="flex items-center gap-2 w-[170px] flex-shrink-0">
            <div class="flex-1 h-1.5 rounded-full bg-gray-100 overflow-hidden">
              <div class="h-full rounded-full transition-all" :class="scoreBarClass(item.score)" :style="{ width: percent(item.score) + '%' }"></div>
            </div>
            <span class="text-xs font-medium w-[46px] text-right" :class="scoreTextClass(item.score)">{{ percent(item.score) }}%</span>
          </div>
        </div>

        <!-- 知识正文: FAQ 为标准答案, 文档块为块内容; 长内容默认折叠 -->
        <div class="mt-3">
          <p class="text-sm text-gray-600 leading-relaxed whitespace-pre-wrap" :class="{ 'max-h-[96px] overflow-hidden': isLong(item) && !isExpanded(item) }">{{ item.content || '-' }}</p>
          <button v-if="isLong(item)" @click="toggleExpand(item)" class="mt-1 text-xs font-medium text-[var(--color-primary)] hover:text-[var(--color-primary-dark)]">
            {{ isExpanded(item) ? '收起' : '展开全部' }}
          </button>
        </div>

        <!-- FAQ 专属: 实际命中的相似问法或关键词 -->
        <p v-if="item.sourceType === 'faq' && item.matchedText && item.matchedText !== item.question" class="mt-2 text-xs text-gray-400">
          命中：<span class="text-gray-500">{{ item.matchedText }}</span>
        </p>
      </div>

      <div class="flex items-center justify-center gap-3 pt-1 text-xs text-gray-400">
        <span>耗时 {{ elapsedMs }} ms</span>
        <span class="w-1 h-1 rounded-full bg-gray-300"></span>
        <span>命中 {{ total }} 条</span>
        <span class="w-1 h-1 rounded-full bg-gray-300"></span>
        <span class="max-w-[280px] truncate" :title="lastQuestion">问题：{{ lastQuestion }}</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import {reactive, ref} from "vue";
import {searchKnowledge} from "@/api/knowledge/search.js";
import {ElMessage} from "@/utils/toast.js";

//检索表单: 问题必填; topK/阈值/来源类型留空表示使用后端默认值(不过滤)
const form = reactive({ question: '', topK: '', scoreThreshold: '', sourceType: null })
const showParams = ref(false) //参数区折叠状态(默认收起)
const loading = ref(false) //检索请求进行中
const searched = ref(false) //是否已发起过检索(区分初始引导与空结果)
const searchFailed = ref(false) //本轮检索是否请求失败(失败时清空旧结果并单独提示)
const results = ref([]) //命中结果(后端已按相似度降序)
const elapsedMs = ref(0) //后端检索耗时(毫秒, 含必要的索引重建)
const total = ref(0) //命中条数
const lastQuestion = ref('') //本轮检索的问题(底部回显)
const expanded = reactive(new Set()) //已展开长内容的结果集合

//来源类型选项: null 表示不过滤, 选项值需与后端 faq/chunk 一致
const sourceOptions = [
  { label: '全部', value: null },
  { label: 'FAQ', value: 'faq' },
  { label: '文档块', value: 'chunk' }
]

//结果唯一键: 同一 FAQ 多候选已聚合为一条, 来源类型 + 主键可唯一定位
const keyOf = (item) => item.sourceType + '-' + item.sourceId

//相似度百分比(保留 1 位小数)
const percent = (score) => ((Number(score) || 0) * 100).toFixed(1)

//进度条与分数文字按相似度分档着色: 高绿 / 中主色 / 低琥珀
const scoreBarClass = (score) => score >= 0.8 ? 'bg-emerald-500' : score >= 0.6 ? 'bg-[var(--color-primary)]' : 'bg-amber-400'
const scoreTextClass = (score) => score >= 0.8 ? 'text-emerald-600' : score >= 0.6 ? 'text-[var(--color-primary)]' : 'text-amber-600'

//内容超过 160 字视为长内容, 默认折叠为约 6 行
const isLong = (item) => (item.content || '').length > 160
const isExpanded = (item) => expanded.has(keyOf(item))
const toggleExpand = (item) => {
  const key = keyOf(item)
  if (expanded.has(key)) expanded.delete(key)
  else expanded.add(key)
}

//解析数字输入: 空串返回 null(走后端默认值), 非法输入返回 NaN 由校验拦截
const parseNumber = (value) => String(value ?? '').trim() === '' ? null : Number(value)

const handleSearch = () => {
  if (loading.value) return //检索进行中忽略重复触发(回车/连点)
  const question = form.question.trim()
  if (!question) {
    ElMessage.warning('请输入检索问题')
    return
  }
  const topK = parseNumber(form.topK)
  if (topK != null && (!Number.isInteger(topK) || topK < 1 || topK > 50)) {
    ElMessage.warning('返回条数需为 1~50 的整数')
    return
  }
  const scoreThreshold = parseNumber(form.scoreThreshold)
  if (scoreThreshold != null && (Number.isNaN(scoreThreshold) || scoreThreshold < 0 || scoreThreshold > 1)) {
    ElMessage.warning('相似度阈值需为 0~1 之间的数字')
    return
  }

  //只提交有值的参数, 留空项交给后端取 .env 默认值
  const data = { question }
  if (topK != null) data.topK = topK
  if (scoreThreshold != null) data.scoreThreshold = scoreThreshold
  if (form.sourceType) data.sourceType = form.sourceType

  //新一轮检索先清空上一轮结果, 避免请求失败时残留旧数据造成误读
  results.value = []
  total.value = 0
  elapsedMs.value = 0
  lastQuestion.value = ''
  expanded.clear()
  searched.value = false
  searchFailed.value = false

  loading.value = true
  searchKnowledge(data).then(res => {
    const payload = res.data || {}
    results.value = payload.results || []
    total.value = payload.total || 0
    elapsedMs.value = payload.elapsedMs || 0
    lastQuestion.value = payload.question || question
    //新一轮检索后恢复全部折叠状态
    expanded.clear()
    searched.value = true
  }).catch(() => {
    searchFailed.value = true
  }).finally(() => { loading.value = false })
}
</script>
