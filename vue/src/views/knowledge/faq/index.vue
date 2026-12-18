<template>
  <div class="app-container">
    <!-- 顶部查询 -->
    <div class="flex flex-wrap items-end gap-3 mb-4">
      <div class="flex items-center gap-2">
        <label class="text-sm text-gray-600 w-[80px]">问题关键词</label>
        <input v-model="query.question" placeholder="请输入问题或关键词" class="h-9 px-3 rounded-lg border border-gray-300 text-sm outline-none focus:border-[var(--color-primary)] focus:ring-2 focus:ring-[var(--color-primary)]/20 w-52" @keyup.enter="handleQuery"/>
      </div>
      <div class="flex items-center gap-2">
        <label class="text-sm text-gray-600 w-[40px]">分类</label>
        <Select v-model="query.categoryId" :options="queryCategoryOptions" placeholder="全部" class="w-40"/>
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
      <button :disabled="multple" @click="handleDelete()" class="h-9 px-4 rounded-lg text-sm font-medium transition-colors flex items-center gap-1" :class="multple ? 'text-gray-400 border border-gray-200 bg-gray-50 cursor-not-allowed' : 'text-red-500 border border-red-400 bg-white hover:bg-red-50'">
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
            <th class="w-[120px] px-3 py-3 text-center font-medium text-gray-600">分类</th>
            <th class="min-w-[240px] px-3 py-3 text-left font-medium text-gray-600">问题</th>
            <th class="min-w-[280px] px-3 py-3 text-left font-medium text-gray-600">标准答案</th>
            <th class="w-[160px] px-3 py-3 text-center font-medium text-gray-600">关键词</th>
            <th class="w-[180px] px-3 py-3 text-center font-medium text-gray-600">创建时间</th>
            <th class="w-[180px] px-3 py-3 text-center font-medium text-gray-600">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(row, index) in faqList" :key="row.faqId" class="border-t border-gray-100 hover:bg-gray-50/50 transition-colors" :class="{ 'bg-[var(--color-primary-bg)]/30': selectedIds.has(row.faqId) }">
            <td class="px-3 py-3 text-center">
              <input type="checkbox" :checked="selectedIds.has(row.faqId)" @change="toggleRow(row.faqId)" class="w-4 h-4 rounded"/>
            </td>
            <td class="px-3 py-3 text-center text-gray-600">{{ (query.pageNum - 1) * query.pageSize + index + 1 }}</td>
            <td class="px-3 py-3 text-center">
              <span class="inline-block px-2 py-0.5 rounded bg-[var(--color-primary-bg)] text-[var(--color-primary)] text-xs font-medium">{{ categoryMap[row.categoryId] || '-' }}</span>
            </td>
            <td class="px-3 py-3">
              <div class="max-w-[300px] truncate" :title="row.question">{{ row.question }}</div>
            </td>
            <td class="px-3 py-3">
              <div class="max-w-[340px] truncate text-gray-500" :title="row.answer">{{ row.answer }}</div>
            </td>
            <td class="px-3 py-3 text-center">
              <div class="max-w-[160px] truncate mx-auto text-gray-500" :title="row.keywords">{{ row.keywords || '-' }}</div>
            </td>
            <td class="px-3 py-3 text-center text-gray-500">{{ row.createTime }}</td>
            <td class="px-3 py-3 text-center whitespace-nowrap">
              <button @click="handleView(row)" class="text-[var(--color-primary)] hover:text-[var(--color-primary-dark)] text-sm mr-3 font-medium">查看</button>
              <button @click="handleUpdate(row)" class="text-[var(--color-primary)] hover:text-[var(--color-primary-dark)] text-sm mr-3 font-medium">修改</button>
              <button @click="handleDelete(row)" class="text-red-500 hover:text-red-600 text-sm font-medium">删除</button>
            </td>
          </tr>
          <tr v-if="faqList.length === 0"><td colspan="8" class="px-3 py-12 text-center text-gray-400">暂无数据</td></tr>
        </tbody>
      </table>
    </div>

    <!-- 分页 -->
    <pagination :total="total" v-model:page="query.pageNum" v-model:limit="query.pageSize" @pagination="getList"/>

    <!-- 新增/修改弹窗 -->
    <Modal :title="title" v-model="open" width="640px">
      <form @submit.prevent="submitForm" class="space-y-4">
        <div class="flex items-start gap-3">
          <label class="w-20 pt-2 text-sm text-gray-600 text-right flex-shrink-0">分类</label>
          <div class="flex-1">
            <Select v-model="form.categoryId" :options="formCategoryOptions" placeholder="请选择分类" :error="!!errors.categoryId"/>
            <p v-if="errors.categoryId" class="text-red-500 text-xs mt-1">{{ errors.categoryId }}</p>
          </div>
        </div>
        <div class="flex items-start gap-3">
          <label class="w-20 pt-2 text-sm text-gray-600 text-right flex-shrink-0">问题</label>
          <div class="flex-1">
            <input v-model="form.question" placeholder="请输入问题" class="w-full h-9 px-3 rounded-lg border border-gray-300 text-sm outline-none focus:border-[var(--color-primary)] focus:ring-2 focus:ring-[var(--color-primary)]/20" :class="{ '!border-red-400': errors.question }"/>
            <p v-if="errors.question" class="text-red-500 text-xs mt-1">{{ errors.question }}</p>
          </div>
        </div>
        <div class="flex items-start gap-3">
          <label class="w-20 pt-2 text-sm text-gray-600 text-right flex-shrink-0">标准答案</label>
          <div class="flex-1">
            <textarea v-model="form.answer" placeholder="请输入标准答案" rows="5" class="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm outline-none resize-none focus:border-[var(--color-primary)] focus:ring-2 focus:ring-[var(--color-primary)]/20" :class="{ '!border-red-400': errors.answer }"></textarea>
            <p v-if="errors.answer" class="text-red-500 text-xs mt-1">{{ errors.answer }}</p>
          </div>
        </div>
        <div class="flex items-start gap-3">
          <label class="w-20 pt-2 text-sm text-gray-600 text-right flex-shrink-0">相似问法</label>
          <div class="flex-1">
            <textarea v-model="form.similarQuestionsText" placeholder="每行一条相似问法" rows="4" class="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm outline-none resize-none focus:border-[var(--color-primary)] focus:ring-2 focus:ring-[var(--color-primary)]/20"></textarea>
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
    <Modal title="查看FAQ" v-model="viewOpen" width="640px">
      <div class="space-y-4 text-sm">
        <div class="flex items-start gap-3">
          <span class="w-20 text-right text-gray-500 flex-shrink-0">分类</span>
          <span class="flex-1 text-gray-800">{{ categoryMap[viewData.categoryId] || '-' }}</span>
        </div>
        <div class="flex items-start gap-3">
          <span class="w-20 text-right text-gray-500 flex-shrink-0">问题</span>
          <span class="flex-1 text-gray-800 font-medium">{{ viewData.question }}</span>
        </div>
        <div class="flex items-start gap-3">
          <span class="w-20 text-right text-gray-500 flex-shrink-0">标准答案</span>
          <span class="flex-1 text-gray-700 whitespace-pre-wrap leading-relaxed">{{ viewData.answer }}</span>
        </div>
        <div class="flex items-start gap-3">
          <span class="w-20 text-right text-gray-500 flex-shrink-0">相似问法</span>
          <div class="flex-1 space-y-1">
            <p v-for="(item, index) in viewSimilar" :key="index" class="text-gray-700">{{ index + 1 }}. {{ item }}</p>
            <p v-if="viewSimilar.length === 0" class="text-gray-400">-</p>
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
import {deleteFaqByFaqIds, insertFaq, listFaq, selectFaqByFaqId, updateFaq} from "@/api/knowledge/faq.js";
import {selectCategoryOptions} from "@/api/knowledge/category.js";
import Pagination from "@/components/Pagination/index.vue";
import {ElMessage, ElMessageBox} from "@/utils/toast.js";

const query = ref({ pageNum: 1, pageSize: 10, question: '', categoryId: null })
const faqList = ref([])
const total = ref(0)
const ids = ref([])
const selectedIds = reactive(new Set())
const loading = ref(false)
//全部分类, 供筛选下拉与分类名映射
const categoryOptions = ref([])

//弹窗控制
const open = ref(false)
const title = ref('')
const form = reactive({ faqId: null, categoryId: null, question: '', answer: '', similarQuestionsText: '', keywords: '' })
//表单校验错误信息
const errors = reactive({ categoryId: '', question: '', answer: '' })

//查询区分类选项(含"全部")
const queryCategoryOptions = computed(() => [
  { label: '全部', value: null },
  ...categoryOptions.value.map(c => ({ label: c.categoryName, value: c.categoryId }))
])

//分类ID到分类名的映射
const categoryMap = computed(() => {
  const map = {}
  categoryOptions.value.forEach(c => { map[c.categoryId] = c.categoryName })
  return map
})

//表单分类选项: 只展示启用分类; 编辑时若原分类已停用则追加该项并标注
const formCategoryOptions = computed(() => {
  const options = categoryOptions.value
    .filter(c => c.status === 1)
    .map(c => ({ label: c.categoryName, value: c.categoryId }))
  if (form.categoryId != null && !options.some(o => o.value === form.categoryId)) {
    const current = categoryOptions.value.find(c => c.categoryId === form.categoryId)
    if (current) options.push({ label: current.categoryName + '（已停用）', value: current.categoryId })
  }
  return options
})

//未勾选任何行时禁用批量删除
const multple = computed(() => ids.value.length === 0)
const isAllSelected = computed(() => faqList.value.length > 0 && selectedIds.size === faqList.value.length)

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
    faqList.value.forEach(r => selectedIds.delete(r.faqId))
  } else {
    faqList.value.forEach(r => selectedIds.add(r.faqId))
  }
  syncSelected()
}

//解析相似问法: 正常为JSON数组字符串, 解析失败时按换行文本兜底
const parseSimilarQuestions = (raw) => {
  if (!raw) return []
  try {
    const list = JSON.parse(raw)
    return Array.isArray(list) ? list.map(item => String(item)).filter(Boolean) : []
  } catch (e) {
    return String(raw).split('\n').map(item => item.trim()).filter(Boolean)
  }
}

//点击新增: 重置表单后打开弹窗
const handleInsert = () => {
  Object.assign(form, { faqId: null, categoryId: null, question: '', answer: '', similarQuestionsText: '', keywords: '' })
  Object.assign(errors, { categoryId: '', question: '', answer: '' })
  title.value = '新增FAQ'
  open.value = true
}

//点击修改: 根据ID查询详情回显到弹窗表单
const handleUpdate = (row) => {
  Object.assign(errors, { categoryId: '', question: '', answer: '' })
  selectFaqByFaqId(row.faqId).then(res => {
    const data = res.data || {}
    Object.assign(form, {
      faqId: data.faqId,
      categoryId: data.categoryId,
      question: data.question,
      answer: data.answer,
      similarQuestionsText: parseSimilarQuestions(data.similarQuestions).join('\n'),
      keywords: data.keywords || ''
    })
    title.value = '修改FAQ'
    open.value = true
  })
}

//表单校验: 分类必填、问题与标准答案非空
const validateForm = () => {
  errors.categoryId = form.categoryId == null ? '请选择分类' : ''
  errors.question = form.question && form.question.trim() ? '' : '请输入问题'
  errors.answer = form.answer && form.answer.trim() ? '' : '请输入标准答案'
  return !errors.categoryId && !errors.question && !errors.answer
}

//保存: 相似问法每行一条, 过滤空行后转JSON数组字符串; 关键词按逗号分隔原样提交
const submitForm = () => {
  if (!validateForm()) return
  const similarList = form.similarQuestionsText.split('\n').map(item => item.trim()).filter(Boolean)
  const data = {
    faqId: form.faqId,
    categoryId: form.categoryId,
    question: form.question.trim(),
    answer: form.answer.trim(),
    similarQuestions: similarList.length ? JSON.stringify(similarList) : '',
    keywords: (form.keywords || '').trim()
  }
  const isUpdate = form.faqId != null
  const request = isUpdate ? updateFaq : insertFaq
  request(data).then(() => {
    ElMessage.success(isUpdate ? '修改成功' : '新增成功')
    open.value = false
    getList()
  })
}

//查看: 只读展示完整内容
const viewOpen = ref(false)
const viewData = ref({})
const viewSimilar = ref([])
const handleView = (row) => {
  viewData.value = row
  viewSimilar.value = parseSimilarQuestions(row.similarQuestions)
  viewOpen.value = true
}

//删除: 传row为单条删除, 不传为批量删除; 二次确认后调用
const handleDelete = (row) => {
  const faqIds = row ? [row.faqId] : ids.value
  if (!faqIds || faqIds.length === 0) return
  ElMessageBox.confirm('是否确认删除FAQ?', '系统提示', {
    confirmButtonText: '确定', cancelButtonText: '取消', type: 'warning'
  }).then(() => {
    deleteFaqByFaqIds(faqIds.join(',')).then(() => {
      ElMessage.success('删除成功')
      selectedIds.clear()
      syncSelected()
      getList()
    })
  }).catch(() => {})
}

const handleQuery = () => { query.value.pageNum = 1; getList() }
const resetQuery = () => { query.value.question = ''; query.value.categoryId = null; handleQuery() }

const getCategoryOptions = () => {
  selectCategoryOptions().then(res => { categoryOptions.value = res.data || [] })
}

const getList = () => {
  loading.value = true
  listFaq(query.value).then(res => {
    faqList.value = res.rows
    total.value = res.total
    //列表刷新后清空勾选, 避免残留ID导致误删
    selectedIds.clear()
    syncSelected()
  }).finally(() => { loading.value = false })
}

onMounted(() => {
  getCategoryOptions()
  getList()
})
</script>

