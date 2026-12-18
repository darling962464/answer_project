<template>
  <div class="app-container">
    <!-- 顶部查询 -->
    <div class="flex flex-wrap items-end gap-3 mb-4">
      <div class="flex items-center gap-2">
        <label class="text-sm text-gray-600 w-[70px]">意图编码</label>
        <input v-model="query.intentCode" placeholder="请输入意图编码" class="h-9 px-3 rounded-lg border border-gray-300 text-sm outline-none focus:border-[var(--color-primary)] focus:ring-2 focus:ring-[var(--color-primary)]/20 w-52" @keyup.enter="handleQuery"/>
      </div>
      <div class="flex items-center gap-2">
        <label class="text-sm text-gray-600 w-[70px]">意图名称</label>
        <input v-model="query.intentName" placeholder="请输入意图名称" class="h-9 px-3 rounded-lg border border-gray-300 text-sm outline-none focus:border-[var(--color-primary)] focus:ring-2 focus:ring-[var(--color-primary)]/20 w-52" @keyup.enter="handleQuery"/>
      </div>
      <div class="flex gap-2">
        <button @click="handleQuery" :disabled="loading" class="h-9 px-4 rounded-lg text-sm font-medium text-white transition-colors flex items-center gap-1" :class="loading ? 'bg-[var(--color-primary)]/50 cursor-not-allowed' : 'bg-[var(--color-primary)] hover:bg-[var(--color-primary-dark)]'">
          <svg v-if="!loading" class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
          <svg v-else class="w-3.5 h-3.5 animate-spin" viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="3" stroke-dasharray="32" stroke-linecap="round" class="opacity-25"/><path d="M12 2a10 10 0 0 1 10 10" stroke="currentColor" stroke-width="3" stroke-linecap="round"/></svg>
          {{ loading ? '查询中...' : '搜索' }}
        </button>
        <button @click="resetQuery" :disabled="loading" class="h-9 px-4 rounded-lg text-sm font-medium text-gray-600 border border-gray-300 bg-white hover:bg-gray-50 transition-colors flex items-center gap-1" :class="{ 'opacity-50 cursor-not-allowed': loading }">
          <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/></svg>重置
        </button>
      </div>
    </div>

    <!-- 操作按钮 -->
    <div class="flex gap-2 mb-2">
      <button @click="handleInsert" class="h-9 px-4 rounded-lg text-sm font-medium text-[var(--color-primary)] border border-[var(--color-primary)] bg-white hover:bg-[var(--color-primary-bg)] transition-colors flex items-center gap-1">
        <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>新增
      </button>
      <button :disabled="multiple" @click="handleDelete()" class="h-9 px-4 rounded-lg text-sm font-medium transition-colors flex items-center gap-1" :class="multiple ? 'text-gray-400 border border-gray-200 bg-gray-50 cursor-not-allowed' : 'text-red-500 border border-red-400 bg-white hover:bg-red-50'">
        <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>删除
      </button>
    </div>

    <!-- 数据表格 -->
    <div class="overflow-x-auto border border-gray-200 rounded-lg relative">
      <div v-if="loading" class="absolute inset-0 bg-white/60 z-10 flex items-center justify-center rounded-lg">
        <div class="flex flex-col items-center gap-2">
          <svg class="w-8 h-8 animate-spin text-[var(--color-primary)]" viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="3" stroke-dasharray="32" stroke-linecap="round" class="opacity-25"/><path d="M12 2a10 10 0 0 1 10 10" stroke="currentColor" stroke-width="3" stroke-linecap="round"/></svg>
          <span class="text-sm text-gray-500">加载中...</span>
        </div>
      </div>
      <table class="w-full text-sm">
        <thead class="bg-gray-50">
          <tr>
            <th class="w-[55px] px-3 py-3 text-center">
              <input type="checkbox" :checked="isAllSelected" @change="toggleSelectAll" class="w-4 h-4 rounded"/>
            </th>
            <th class="w-[70px] px-3 py-3 text-center font-medium text-gray-600">序号</th>
            <th class="w-[140px] px-3 py-3 text-center font-medium text-gray-600">意图编码</th>
            <th class="w-[140px] px-3 py-3 text-center font-medium text-gray-600">意图名称</th>
            <th class="min-w-[220px] px-3 py-3 text-left font-medium text-gray-600">意图说明</th>
            <th class="w-[110px] px-3 py-3 text-center font-medium text-gray-600">示例问法</th>
            <th class="w-[180px] px-3 py-3 text-center font-medium text-gray-600">关键词</th>
            <th class="w-[180px] px-3 py-3 text-center font-medium text-gray-600">创建时间</th>
            <th class="w-[180px] px-3 py-3 text-center font-medium text-gray-600">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(row, index) in intentList" :key="row.intentId" class="border-t border-gray-100 hover:bg-gray-50/50 transition-colors" :class="{ 'bg-[var(--color-primary-bg)]/30': selectedIds.has(row.intentId) }">
            <td class="px-3 py-3 text-center">
              <input type="checkbox" :checked="selectedIds.has(row.intentId)" @change="toggleRow(row.intentId)" class="w-4 h-4 rounded"/>
            </td>
            <td class="px-3 py-3 text-center text-gray-600">{{ (query.pageNum - 1) * query.pageSize + index + 1 }}</td>
            <td class="px-3 py-3 text-center">
              <span class="inline-block px-2 py-0.5 rounded bg-[var(--color-primary-bg)] text-[var(--color-primary)] text-xs font-medium">{{ row.intentCode }}</span>
            </td>
            <td class="px-3 py-3 text-center">{{ row.intentName }}</td>
            <td class="px-3 py-3">
              <div class="max-w-[280px] truncate text-gray-500" :title="row.description">{{ row.description || '-' }}</div>
            </td>
            <td class="px-3 py-3 text-center">
              <span class="inline-block px-2 py-0.5 rounded bg-gray-100 text-gray-600 text-xs font-medium cursor-default" :title="parseExampleQuestions(row.exampleQuestions).join('\n')">{{ exampleCount(row.exampleQuestions) }} 条</span>
            </td>
            <td class="px-3 py-3 text-center">
              <div class="max-w-[180px] truncate mx-auto text-gray-500" :title="row.keywords">{{ row.keywords || '-' }}</div>
            </td>
            <td class="px-3 py-3 text-center text-gray-500">{{ row.createTime }}</td>
            <td class="px-3 py-3 text-center whitespace-nowrap">
              <button @click="handleView(row)" class="text-[var(--color-primary)] hover:text-[var(--color-primary-dark)] text-sm mr-3 font-medium">查看</button>
              <button @click="handleUpdate(row)" class="text-[var(--color-primary)] hover:text-[var(--color-primary-dark)] text-sm mr-3 font-medium">修改</button>
              <button @click="handleDelete(row)" class="text-red-500 hover:text-red-600 text-sm font-medium">删除</button>
            </td>
          </tr>
          <tr v-if="intentList.length === 0"><td colspan="9" class="px-3 py-12 text-center text-gray-400">暂无数据</td></tr>
        </tbody>
      </table>
    </div>

    <!-- 分页 -->
    <pagination :total="total" v-model:page="query.pageNum" v-model:limit="query.pageSize" @pagination="getList"/>

    <!-- 新增/修改弹窗 -->
    <Modal :title="title" v-model="open" width="640px">
      <form @submit.prevent="submitForm" class="space-y-4">
        <div class="flex items-start gap-3">
          <label class="w-20 pt-2 text-sm text-gray-600 text-right flex-shrink-0">意图编码</label>
          <div class="flex-1">
            <input v-model="form.intentCode" placeholder="仅支持小写字母、数字和下划线, 如 refund" class="w-full h-9 px-3 rounded-lg border border-gray-300 text-sm outline-none focus:border-[var(--color-primary)] focus:ring-2 focus:ring-[var(--color-primary)]/20" :class="{ '!border-red-400': errors.intentCode }"/>
            <p v-if="errors.intentCode" class="text-red-500 text-xs mt-1">{{ errors.intentCode }}</p>
          </div>
        </div>
        <div class="flex items-start gap-3">
          <label class="w-20 pt-2 text-sm text-gray-600 text-right flex-shrink-0">意图名称</label>
          <div class="flex-1">
            <input v-model="form.intentName" placeholder="请输入意图名称" class="w-full h-9 px-3 rounded-lg border border-gray-300 text-sm outline-none focus:border-[var(--color-primary)] focus:ring-2 focus:ring-[var(--color-primary)]/20" :class="{ '!border-red-400': errors.intentName }"/>
            <p v-if="errors.intentName" class="text-red-500 text-xs mt-1">{{ errors.intentName }}</p>
          </div>
        </div>
        <div class="flex items-start gap-3">
          <label class="w-20 pt-2 text-sm text-gray-600 text-right flex-shrink-0">意图说明</label>
          <div class="flex-1">
            <textarea v-model="form.description" placeholder="请输入意图说明" rows="3" class="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm outline-none resize-none focus:border-[var(--color-primary)] focus:ring-2 focus:ring-[var(--color-primary)]/20"></textarea>
          </div>
        </div>
        <div class="flex items-start gap-3">
          <label class="w-20 pt-2 text-sm text-gray-600 text-right flex-shrink-0">示例问法</label>
          <div class="flex-1">
            <textarea v-model="form.exampleQuestionsText" placeholder="每行一条示例问法" rows="5" class="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm outline-none resize-none focus:border-[var(--color-primary)] focus:ring-2 focus:ring-[var(--color-primary)]/20"></textarea>
          </div>
        </div>
        <div class="flex items-start gap-3">
          <label class="w-20 pt-2 text-sm text-gray-600 text-right flex-shrink-0">关键词</label>
          <div class="flex-1">
            <input v-model="form.keywords" placeholder="多个关键词用英文逗号分隔" class="w-full h-9 px-3 rounded-lg border border-gray-300 text-sm outline-none focus:border-[var(--color-primary)] focus:ring-2 focus:ring-[var(--color-primary)]/20"/>
          </div>
        </div>
      </form>
      <template #footer>
        <button @click="submitForm" class="h-9 px-5 rounded-lg text-sm font-medium text-white bg-[var(--color-primary)] hover:bg-[var(--color-primary-dark)] transition-colors">保存</button>
        <button @click="open = false" class="h-9 px-5 rounded-lg text-sm font-medium text-gray-600 border border-gray-300 bg-white hover:bg-gray-50 transition-colors">取消</button>
      </template>
    </Modal>

    <!-- 查看弹窗 -->
    <Modal title="查看意图" v-model="viewOpen" width="640px">
      <div class="space-y-4 text-sm">
        <div class="flex items-start gap-3">
          <span class="w-20 text-right text-gray-500 flex-shrink-0">意图编码</span>
          <span class="flex-1 text-gray-800">{{ viewData.intentCode }}</span>
        </div>
        <div class="flex items-start gap-3">
          <span class="w-20 text-right text-gray-500 flex-shrink-0">意图名称</span>
          <span class="flex-1 text-gray-800 font-medium">{{ viewData.intentName }}</span>
        </div>
        <div class="flex items-start gap-3">
          <span class="w-20 text-right text-gray-500 flex-shrink-0">意图说明</span>
          <span class="flex-1 text-gray-700 whitespace-pre-wrap leading-relaxed">{{ viewData.description || '-' }}</span>
        </div>
        <div class="flex items-start gap-3">
          <span class="w-20 text-right text-gray-500 flex-shrink-0">示例问法</span>
          <div class="flex-1 space-y-1">
            <p v-for="(item, index) in viewExamples" :key="index" class="text-gray-700">{{ index + 1 }}. {{ item }}</p>
            <p v-if="viewExamples.length === 0" class="text-gray-400">-</p>
          </div>
        </div>
        <div class="flex items-start gap-3">
          <span class="w-20 text-right text-gray-500 flex-shrink-0">关键词</span>
          <span class="flex-1 text-gray-700">{{ viewData.keywords || '-' }}</span>
        </div>
        <div class="flex items-start gap-3">
          <span class="w-20 text-right text-gray-500 flex-shrink-0">创建时间</span>
          <span class="flex-1 text-gray-700">{{ viewData.createTime || '-' }}</span>
        </div>
        <div class="flex items-start gap-3">
          <span class="w-20 text-right text-gray-500 flex-shrink-0">更新时间</span>
          <span class="flex-1 text-gray-700">{{ viewData.updateTime || '-' }}</span>
        </div>
      </div>
      <template #footer>
        <button @click="viewOpen = false" class="h-9 px-5 rounded-lg text-sm font-medium text-gray-600 border border-gray-300 bg-white hover:bg-gray-50 transition-colors">关闭</button>
      </template>
    </Modal>
  </div>
</template>

<script setup>
import {computed, onMounted, reactive, ref} from "vue";
import {deleteIntentByIntentIds, insertIntent, listIntent, selectIntentByIntentId, updateIntent} from "@/api/intent/intent.js";
import Pagination from "@/components/Pagination/index.vue";
import {ElMessage, ElMessageBox} from "@/utils/toast.js";

const query = ref({ pageNum: 1, pageSize: 10, intentCode: '', intentName: '' })
const intentList = ref([])
const total = ref(0)
const ids = ref([])
const selectedIds = reactive(new Set())
const loading = ref(false)

//弹窗控制
const open = ref(false)
const title = ref('')
const form = reactive({ intentId: null, intentCode: '', intentName: '', description: '', exampleQuestionsText: '', keywords: '' })
//表单校验错误信息
const errors = reactive({ intentCode: '', intentName: '' })

//未勾选任何行时禁用批量删除
const multiple = computed(() => ids.value.length === 0)
const isAllSelected = computed(() => intentList.value.length > 0 && selectedIds.size === intentList.value.length)

const syncSelected = () => {
  ids.value = [...selectedIds]
}
const toggleRow = (id) => {
  if (selectedIds.has(id)) selectedIds.delete(id)
  else selectedIds.add(id)
  syncSelected()
}
const toggleSelectAll = () => {
  if (isAllSelected.value) {
    intentList.value.forEach(r => selectedIds.delete(r.intentId))
  } else {
    intentList.value.forEach(r => selectedIds.add(r.intentId))
  }
  syncSelected()
}

//解析示例问法: 正常为JSON数组字符串, 解析失败时按换行文本兜底
const parseExampleQuestions = (raw) => {
  if (!raw) return []
  try {
    const list = JSON.parse(raw)
    return Array.isArray(list) ? list.map(item => String(item)).filter(Boolean) : []
  } catch (e) {
    return String(raw).split('\n').map(item => item.trim()).filter(Boolean)
  }
}

//示例问法条数
const exampleCount = (raw) => parseExampleQuestions(raw).length

//点击新增: 重置表单后打开弹窗
const handleInsert = () => {
  Object.assign(form, { intentId: null, intentCode: '', intentName: '', description: '', exampleQuestionsText: '', keywords: '' })
  Object.assign(errors, { intentCode: '', intentName: '' })
  title.value = '新增意图'
  open.value = true
}

//点击修改: 根据ID查询详情回显到弹窗表单
const handleUpdate = (row) => {
  Object.assign(errors, { intentCode: '', intentName: '' })
  selectIntentByIntentId(row.intentId).then(res => {
    const data = res.data || {}
    Object.assign(form, {
      intentId: data.intentId,
      intentCode: data.intentCode,
      intentName: data.intentName,
      description: data.description || '',
      exampleQuestionsText: parseExampleQuestions(data.exampleQuestions).join('\n'),
      keywords: data.keywords || ''
    })
    title.value = '修改意图'
    open.value = true
  })
}

//表单校验: 编码与名称必填, 编码限小写字母/数字/下划线
const validateForm = () => {
  errors.intentCode = ''
  errors.intentName = ''
  if (!form.intentCode || !form.intentCode.trim()) {
    errors.intentCode = '请输入意图编码'
    return false
  }
  if (!/^[a-z0-9_]+$/.test(form.intentCode.trim())) {
    errors.intentCode = '意图编码仅支持小写字母、数字和下划线'
    return false
  }
  if (!form.intentName || !form.intentName.trim()) {
    errors.intentName = '请输入意图名称'
    return false
  }
  return true
}

//保存: 示例问法每行一条, 过滤空行后转JSON数组字符串; 关键词按逗号分隔原样提交
const submitForm = () => {
  if (!validateForm()) return
  const questionList = form.exampleQuestionsText.split('\n').map(item => item.trim()).filter(Boolean)
  const data = {
    intentId: form.intentId,
    intentCode: form.intentCode.trim(),
    intentName: form.intentName.trim(),
    description: (form.description || '').trim(),
    exampleQuestions: questionList.length ? JSON.stringify(questionList) : '',
    keywords: (form.keywords || '').trim()
  }
  const isUpdate = form.intentId != null
  const request = isUpdate ? updateIntent : insertIntent
  request(data).then(() => {
    ElMessage.success(isUpdate ? '修改成功' : '新增成功')
    open.value = false
    getList()
  })
}

//查看: 只读展示完整内容
const viewOpen = ref(false)
const viewData = ref({})
const viewExamples = ref([])
const handleView = (row) => {
  viewData.value = row
  viewExamples.value = parseExampleQuestions(row.exampleQuestions)
  viewOpen.value = true
}

//删除: 传row为单条删除, 不传为批量删除; 二次确认后调用
const handleDelete = (row) => {
  const intentIds = row ? [row.intentId] : ids.value
  if (!intentIds || intentIds.length === 0) return
  ElMessageBox.confirm('是否确认删除意图?', '系统提示', {
    confirmButtonText: '确定', cancelButtonText: '取消', type: 'warning'
  }).then(() => {
    deleteIntentByIntentIds(intentIds.join(',')).then(() => {
      ElMessage.success('删除成功')
      selectedIds.clear()
      syncSelected()
      getList()
    })
  }).catch(() => {})
}

const handleQuery = () => { query.value.pageNum = 1; getList() }
const resetQuery = () => { query.value.intentCode = ''; query.value.intentName = ''; handleQuery() }

const getList = () => {
  loading.value = true
  listIntent(query.value).then(res => {
    intentList.value = res.rows
    total.value = res.total
    //列表刷新后清空勾选, 避免残留ID导致误删
    selectedIds.clear()
    syncSelected()
  }).finally(() => { loading.value = false })
}

onMounted(() => getList())
</script>

