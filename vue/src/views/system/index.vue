<template>
  <div class="app-container">
    <!-- 加载态 -->
    <div v-if="loading" class="flex flex-col items-center justify-center py-32 gap-2">
      <svg class="w-8 h-8 animate-spin text-[var(--color-primary)]" viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="3" stroke-dasharray="32" stroke-linecap="round" class="opacity-25"/><path d="M12 2a10 10 0 0 1 10 10" stroke="currentColor" stroke-width="3" stroke-linecap="round"/></svg>
      <span class="text-sm text-gray-500">加载中...</span>
    </div>

    <template v-else>
      <!-- 核心指标卡 -->
      <div class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4 mb-4">
        <!-- 会话总数 -->
        <div class="bg-white border border-gray-200 rounded-lg p-4 flex items-center gap-3">
          <div class="w-10 h-10 rounded-lg bg-[var(--color-primary-bg)] text-[var(--color-primary)] flex items-center justify-center flex-shrink-0">
            <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
          </div>
          <div class="min-w-0">
            <div class="text-xs text-gray-500 mb-0.5">会话总数</div>
            <div class="text-2xl font-semibold text-gray-800 leading-tight">{{ dashboard.sessionTotal || 0 }}</div>
            <div class="text-xs text-gray-400 mt-0.5">今日新增 +{{ dashboard.todaySessionCount || 0 }}</div>
          </div>
        </div>

        <!-- AI 回复数 -->
        <div class="bg-white border border-gray-200 rounded-lg p-4 flex items-center gap-3">
          <div class="w-10 h-10 rounded-lg bg-teal-50 text-teal-600 flex items-center justify-center flex-shrink-0">
            <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="4" y="8" width="16" height="12" rx="2"/><path d="M12 8V4M8 4h8"/><circle cx="9" cy="14" r="1" fill="currentColor" stroke="none"/><circle cx="15" cy="14" r="1" fill="currentColor" stroke="none"/></svg>
          </div>
          <div class="min-w-0">
            <div class="text-xs text-gray-500 mb-0.5">AI 回复数</div>
            <div class="text-2xl font-semibold text-gray-800 leading-tight">{{ dashboard.aiMessageCount || 0 }}</div>
            <div class="text-xs text-gray-400 mt-0.5">累计自动回复消息</div>
          </div>
        </div>

        <!-- AI 解决率 -->
        <div class="bg-white border border-gray-200 rounded-lg p-4 flex items-center gap-3">
          <div class="w-10 h-10 rounded-lg bg-green-50 text-green-600 flex items-center justify-center flex-shrink-0">
            <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M8 12.5l2.5 2.5L16 9.5"/></svg>
          </div>
          <div class="min-w-0">
            <div class="text-xs text-gray-500 mb-0.5">AI 解决率</div>
            <div class="text-2xl font-semibold text-gray-800 leading-tight">{{ formatPercent(dashboard.resolveRate) }}</div>
            <div class="text-xs text-gray-400 mt-0.5">知识命中即视为解决</div>
          </div>
        </div>

        <!-- 兜底率 -->
        <div class="bg-white border border-gray-200 rounded-lg p-4 flex items-center gap-3">
          <div class="w-10 h-10 rounded-lg bg-orange-50 text-orange-500 flex items-center justify-center flex-shrink-0">
            <svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 3l7 3v5c0 4.4-3 8.2-7 10-4-1.8-7-5.6-7-10V6z"/><path d="M12 8v4M12 15.5v.5"/></svg>
          </div>
          <div class="min-w-0">
            <div class="text-xs text-gray-500 mb-0.5">兜底率</div>
            <div class="text-2xl font-semibold text-gray-800 leading-tight">{{ formatPercent(dashboard.fallbackRate) }}</div>
            <div class="text-xs text-gray-400 mt-0.5">未命中转入降级回复</div>
          </div>
        </div>
      </div>

      <!-- 图表区 -->
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-4 mb-4">
        <!-- 近 7 日趋势 -->
        <div class="bg-white border border-gray-200 rounded-lg p-4">
          <div class="text-sm font-medium text-gray-700 mb-2">近 7 日会话与消息趋势</div>
          <div ref="trendRef" class="w-full h-[360px]"></div>
        </div>

        <!-- 意图分布 -->
        <div class="bg-white border border-gray-200 rounded-lg p-4">
          <div class="text-sm font-medium text-gray-700 mb-2">意图分布</div>
          <div v-if="intentEmpty" class="w-full h-[360px] flex flex-col items-center justify-center gap-2 text-gray-400">
            <svg class="w-10 h-10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M12 3a9 9 0 1 0 9 9H12z"/><path d="M12 3v9h9a9 9 0 0 0-9-9z"/></svg>
            <span class="text-sm">暂无意图数据</span>
          </div>
          <div v-else ref="intentRef" class="w-full h-[360px]"></div>
        </div>
      </div>

      <!-- 知识库概览 -->
      <div class="bg-white border border-gray-200 rounded-lg p-4">
        <div class="text-sm font-medium text-gray-700 mb-3">知识库概览</div>
        <div class="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <div class="rounded-lg bg-gray-50 px-4 py-3">
            <div class="text-xs text-gray-500 mb-1">知识文档</div>
            <div class="text-xl font-semibold text-gray-800">{{ knowledge.docCount || 0 }}</div>
          </div>
          <div class="rounded-lg bg-gray-50 px-4 py-3">
            <div class="text-xs text-gray-500 mb-1">FAQ 条目</div>
            <div class="text-xl font-semibold text-gray-800">{{ knowledge.faqCount || 0 }}</div>
          </div>
          <div class="rounded-lg bg-gray-50 px-4 py-3">
            <div class="text-xs text-gray-500 mb-1">文档切分块</div>
            <div class="text-xl font-semibold text-gray-800">{{ knowledge.chunkCount || 0 }}</div>
          </div>
          <div class="rounded-lg px-4 py-3" :class="(knowledge.abnormalCount || 0) > 0 ? 'bg-red-50' : 'bg-gray-50'">
            <div class="text-xs mb-1" :class="(knowledge.abnormalCount || 0) > 0 ? 'text-red-500' : 'text-gray-500'">异常项</div>
            <div class="text-xl font-semibold" :class="(knowledge.abnormalCount || 0) > 0 ? 'text-red-500' : 'text-gray-800'">{{ knowledge.abnormalCount || 0 }}</div>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup>
import {computed, nextTick, onMounted, onUnmounted, ref} from "vue";
import * as echarts from "echarts";
import {getDashboardData} from "@/api/statistics/statistics.js";

//看板数据(接口未返回前用空对象占位, 模板统一取默认值)
const dashboard = ref({})
const loading = ref(true)
const trendRef = ref(null)
const intentRef = ref(null)
//图表实例, 卸载时统一销毁
let trendChart = null
let intentChart = null

//趋势数据与意图分布(接口字段缺失时降级为空数组, 避免图表渲染报错)
const trend = computed(() => dashboard.value.trend || [])
const intentDistribution = computed(() => dashboard.value.intentDistribution || [])
const knowledge = computed(() => dashboard.value.knowledge || {})
const intentEmpty = computed(() => intentDistribution.value.length === 0)

//0-1 小数转百分比展示, 空值按 0 处理
const formatPercent = (rate) => ((Number(rate) || 0) * 100).toFixed(1) + '%'

//渲染两个图表: 折线图展示近 7 日会话/消息量, 环形图展示意图分布
//必须在图表容器真正渲染到 DOM 之后调用, 否则拿不到 DOM 节点
const renderCharts = () => {
  //趋势容器不存在时直接返回, 避免对 null 调用 init
  if (!trendRef.value) return
  //重复渲染前先销毁旧实例, 防止同一容器重复初始化
  trendChart?.dispose()
  trendChart = echarts.init(trendRef.value)
  trendChart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['会话数', '消息数'], top: 0, right: 0, itemWidth: 12, itemHeight: 8, textStyle: { color: '#606266', fontSize: 12 } },
    grid: { left: 8, right: 16, top: 36, bottom: 4, containLabel: true },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: trend.value.map(item => item.date.slice(5)),
      axisLine: { lineStyle: { color: '#e5e7eb' } },
      axisTick: { show: false },
      axisLabel: { color: '#909399', fontSize: 12 }
    },
    yAxis: {
      type: 'value',
      minInterval: 1,
      splitLine: { lineStyle: { color: '#f1f2f4' } },
      axisLabel: { color: '#909399', fontSize: 12 }
    },
    series: [
      {
        name: '会话数',
        type: 'line',
        smooth: true,
        symbolSize: 6,
        data: trend.value.map(item => item.sessionCount),
        itemStyle: { color: '#409EFF' },
        lineStyle: { width: 2, color: '#409EFF' },
        areaStyle: { color: 'rgba(64, 158, 255, 0.10)' }
      },
      {
        name: '消息数',
        type: 'line',
        smooth: true,
        symbolSize: 6,
        data: trend.value.map(item => item.messageCount),
        itemStyle: { color: '#26a69a' },
        lineStyle: { width: 2, color: '#26a69a' },
        areaStyle: { color: 'rgba(38, 166, 154, 0.08)' }
      }
    ]
  })

  //意图为空时不渲染饼图, 由模板展示空态
  if (!intentEmpty.value && intentRef.value) {
    intentChart?.dispose()
    intentChart = echarts.init(intentRef.value)
    intentChart.setOption({
      tooltip: { trigger: 'item', formatter: '{b}: {c} 条 ({d}%)' },
      legend: { type: 'scroll', orient: 'vertical', right: 0, top: 'middle', itemWidth: 10, itemHeight: 10, textStyle: { color: '#606266', fontSize: 12 } },
      color: ['#409EFF', '#26a69a', '#faad14', '#e8746b', '#5b8ff9', '#73c0de', '#f6bd16', '#9a9a9a'],
      series: [
        {
          name: '意图分布',
          type: 'pie',
          radius: ['46%', '70%'],
          center: ['38%', '50%'],
          itemStyle: { borderColor: '#fff', borderWidth: 2, borderRadius: 4 },
          label: { show: false },
          emphasis: { label: { show: true, fontSize: 13, fontWeight: 600, formatter: '{b}\n{d}%' } },
          data: intentDistribution.value.map(item => ({ name: item.name, value: item.value }))
        }
      ]
    })
  }
}

//窗口缩放时两个图表自适应
const handleResize = () => {
  trendChart?.resize()
  intentChart?.resize()
}

//拉取看板数据
const getData = () => {
  loading.value = true
  getDashboardData().then(res => {
    dashboard.value = res.data || {}
  }).finally(() => {
    //先关闭加载态, 再等这一次 DOM 更新完成(v-else 内的图表容器出现)后初始化图表
    //顺序不能颠倒: 在 loading 仍为 true 时注册的 nextTick 会早于 DOM 更新执行, 导致拿不到容器
    loading.value = false
    nextTick(() => renderCharts())
  })
}

onMounted(() => {
  window.addEventListener('resize', handleResize)
  getData()
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  trendChart?.dispose()
  intentChart?.dispose()
})
</script>

<style scoped>

</style>
