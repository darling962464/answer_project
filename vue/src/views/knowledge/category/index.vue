<template>
  <div class="app-container">
    <!-- 顶部查询 -->
    <div class="flex flex-wrap items-end gap-3 mb-4">
      <div class="flex items-center gap-2">
        <label class="text-sm text-gray-600 w-[70px]">分类名称</label>
        <input v-model="query.categoryName" placeholder="请输入分类名称" class="h-9 px-3 rounded-lg border border-gray-300 text-sm outline-none focus:border-[var(--color-primary)] focus:ring-2 focus:ring-[var(--color-primary)]/20 w-52" @keyup.enter="handleQuery"/>
      </div>
      <div class="flex items-center gap-2">
        <label class="text-sm text-gray-600 w-[70px]">状态</label>
        <Select v-model="query.status" :options="statusOptions" placeholder="全部" class="w-36"/>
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
            <th class="w-[140px] px-3 py-3 text-center font-medium text-gray-600">序号</th>
            <th class="w-[200px] px-3 py-3 text-center font-medium text-gray-600">分类名称</th>
            <th class="min-w-[240px] px-3 py-3 text-center font-medium text-gray-600">分类描述</th>
            <th class="w-[120px] px-3 py-3 text-center font-medium text-gray-600">排序号</th>
            <th class="w-[120px] px-3 py-3 text-center font-medium text-gray-600">状态</th>
            <th class="w-[200px] px-3 py-3 text-center font-medium text-gray-600">创建时间</th>
            <th class="w-[120px] px-3 py-3 text-center font-medium text-gray-600">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(row, index) in categoryList" :key="row.categoryId" class="border-t border-gray-100 hover:bg-gray-50/50 transition-colors" :class="{ 'bg-[var(--color-primary-bg)]/30': selectedIds.has(row.categoryId) }">
            <td class="px-3 py-3 text-center">
              <input type="checkbox" :checked="selectedIds.has(row.categoryId)" @change="toggleRow(row.categoryId)" class="w-4 h-4 rounded"/>
            </td>
            <td class="px-3 py-3 text-center text-gray-600">{{ (query.pageNum - 1) * query.pageSize + index + 1 }}</td>
            <td class="px-3 py-3 text-center">{{ row.categoryName }}</td>
            <td class="px-3 py-3 text-center text-gray-500">{{ row.description || '-' }}</td>
            <td class="px-3 py-3 text-center text-gray-600">{{ row.sortNum }}</td>
            <td class="px-3 py-3 text-center">
              <div class="inline-flex items-center gap-2">
                <button @click="handleChangeStatus(row)" :disabled="statusLoadingId === row.categoryId" role="switch" :aria-checked="row.status === 1" class="relative inline-flex h-5 w-9 items-center rounded-full transition-colors duration-200 disabled:opacity-60 disabled:cursor-not-allowed" :class="row.status === 1 ? 'bg-[var(--color-primary)]' : 'bg-gray-300'">
                  <span class="inline-block h-4 w-4 rounded-full bg-white shadow transition-transform duration-200" :class="row.status === 1 ? 'translate-x-4' : 'translate-x-0.5'"/>
                </button>
                <span class="text-xs font-medium" :class="row.status === 1 ? 'text-green-600' : 'text-gray-500'">{{ row.status === 1 ? '启用' : '停用' }}</span>
              </div>
            </td>
            <td class="px-3 py-3 text-center text-gray-500">{{ row.createTime }}</td>
            <td class="px-3 py-3 text-center">
              <button @click="handleUpdate(row)" class="text-[var(--color-primary)] hover:text-[var(--color-primary-dark)] text-sm mr-3 font-medium">修改</button>
              <button @click="handleDelete(row)" class="text-red-500 hover:text-red-600 text-sm font-medium">删除</button>
            </td>
          </tr>
          <tr v-if="categoryList.length === 0"><td colspan="8" class="px-3 py-12 text-center text-gray-400">暂无数据</td></tr>
        </tbody>
      </table>
    </div>

    <!-- 分页 -->
    <pagination :total="total" v-model:page="query.pageNum" v-model:limit="query.pageSize" @pagination="getList"/>

    <!-- 新增/修改弹窗 -->
    <Modal :title="title" v-model="open" width="500px">
      <form @submit.prevent="submitForm" class="space-y-4">
        <div class="flex items-start gap-3">
          <label class="w-20 pt-2 text-sm text-gray-600 text-right flex-shrink-0">分类名称</label>
          <div class="flex-1">
            <input v-model="form.categoryName" placeholder="请输入分类名称" class="w-full h-9 px-3 rounded-lg border border-gray-300 text-sm outline-none focus:border-[var(--color-primary)] focus:ring-2 focus:ring-[var(--color-primary)]/20" :class="{ '!border-red-400': errors.categoryName }"/>
            <p v-if="errors.categoryName" class="text-red-500 text-xs mt-1">{{ errors.categoryName }}</p>
          </div>
        </div>
        <div class="flex items-start gap-3">
          <label class="w-20 pt-2 text-sm text-gray-600 text-right flex-shrink-0">分类描述</label>
          <div class="flex-1">
            <textarea v-model="form.description" placeholder="请输入分类描述" rows="3" class="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm outline-none resize-none focus:border-[var(--color-primary)] focus:ring-2 focus:ring-[var(--color-primary)]/20"></textarea>
          </div>
        </div>
        <div class="flex items-start gap-3">
          <label class="w-20 pt-2 text-sm text-gray-600 text-right flex-shrink-0">排序号</label>
          <div class="flex-1">
            <input v-model="form.sortNum" type="number" :placeholder="form.categoryId == null ? '留空自动追加到末尾' : '留空保持原排序号'" class="w-full h-9 px-3 rounded-lg border border-gray-300 text-sm outline-none focus:border-[var(--color-primary)] focus:ring-2 focus:ring-[var(--color-primary)]/20"/>
          </div>
        </div>
        <div class="flex items-start gap-3">
          <label class="w-20 pt-2 text-sm text-gray-600 text-right flex-shrink-0">状态</label>
          <div class="flex-1">
            <Select v-model="form.status" :options="formStatusOptions" placeholder="请选择状态"/>
          </div>
        </div>
      </form>
      <template #footer>
        <button @click="submitForm" class="h-9 px-5 rounded-lg text-sm font-medium text-white bg-[var(--color-primary)] hover:bg-[var(--color-primary-dark)] transition-colors">保存</button>
        <button @click="open = false" class="h-9 px-5 rounded-lg text-sm font-medium text-gray-600 border border-gray-300 bg-white hover:bg-gray-50 transition-colors">取消</button>
      </template>
    </Modal>
  </div>
</template>

<script setup>
import {onMounted, reactive, ref, computed} from "vue";
import {changeCategoryStatus, deleteCategoryByCategoryIds, insertCategory, listCategory, selectCategoryByCategoryId, updateCategory} from "@/api/knowledge/category.js";
import Pagination from "@/components/Pagination/index.vue";
import {ElMessage, ElMessageBox} from "@/utils/toast.js";

//状态筛选选项(全部不传值, axios 自动忽略 null 参数)
const statusOptions = [
  { label: '全部', value: null },
  { label: '启用', value: 1 },
  { label: '停用', value: 0 }
]

//弹窗表单状态选项
const formStatusOptions = [
  { label: '启用', value: 1 },
  { label: '停用', value: 0 }
]

//弹窗控制
const open = ref(false)
const title = ref('')
const form = reactive({ categoryId: null, categoryName: '', description: '', sortNum: null, status: 1 })
//表单校验错误信息
const errors = reactive({ categoryName: '' })

const validateForm = () => {
  errors.categoryName = ''
  if (!form.categoryName || !form.categoryName.trim()) {
    errors.categoryName = '请输入分类名称'
    return false
  }
  return true
}

//点击新增: 重置表单后打开弹窗
const handleInsert = () => {
  Object.assign(form, { categoryId: null, categoryName: '', description: '', sortNum: null, status: 1 })
  errors.categoryName = ''
  open.value = true
  title.value = '新增知识分类'
}

//点击修改: 根据ID查询详情回显到弹窗表单
const handleUpdate = (row) => {
  errors.categoryName = ''
  selectCategoryByCategoryId(row.categoryId).then(res => {
    const data = res.data || {}
    Object.assign(form, {
      categoryId: data.categoryId,
      categoryName: data.categoryName,
      description: data.description,
      sortNum: data.sortNum,
      status: data.status
    })
    open.value = true
    title.value = '修改知识分类'
  })
}

//保存: 名称必填; 新增时排序号留空传 null 由后端取最大值+1, 修改时留空保持原排序号
const submitForm = () => {
  if (!validateForm()) return
  const data = { ...form, sortNum: form.sortNum === '' ? null : form.sortNum }
  const isUpdate = form.categoryId != null
  const request = isUpdate ? updateCategory : insertCategory
  request(data).then(() => {
    ElMessage.success(isUpdate ? '修改成功' : '新增成功')
    open.value = false
    getList()
  })
}

const query = ref({ pageNum: 1, pageSize: 10, categoryName: '', status: null })
const categoryList = ref([])
const total = ref(0)
const ids = ref([])
const selectedIds = reactive(new Set())
const loading = ref(false)
//正在切换启停状态的分类ID(按行禁用开关, 防止重复点击)
const statusLoadingId = ref(null)

//未勾选任何行时禁用批量删除
const multple = computed(() => ids.value.length === 0)
const isAllSelected = computed(() => categoryList.value.length > 0 && selectedIds.size === categoryList.value.length)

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
    categoryList.value.forEach(r => selectedIds.delete(r.categoryId))
  } else {
    categoryList.value.forEach(r => selectedIds.add(r.categoryId))
  }
  syncSelected()
}

//删除: 传row为单条删除, 不传为批量删除; 二次确认后调用
const handleDelete = (row) => {
  const categoryIds = row ? [row.categoryId] : ids.value
  if (!categoryIds || categoryIds.length === 0) return
  ElMessageBox.confirm('是否确认删除分类?', '系统提示', {
    confirmButtonText: '确定', cancelButtonText: '取消', type: 'warning'
  }).then(() => {
    deleteCategoryByCategoryIds(categoryIds.join(',')).then(() => {
      ElMessage.success('删除成功')
      selectedIds.clear()
      syncSelected()
      getList()
    })
  }).catch(() => {})
}

//启用/停用: 取反当前状态后调用接口, 成功后刷新列表
const handleChangeStatus = (row) => {
  if (statusLoadingId.value != null) return
  const nextStatus = row.status === 1 ? 0 : 1
  statusLoadingId.value = row.categoryId
  changeCategoryStatus({ categoryId: row.categoryId, status: nextStatus }).then(() => {
    ElMessage.success(nextStatus === 1 ? '启用成功' : '停用成功')
    getList()
  }).finally(() => { statusLoadingId.value = null })
}

const handleQuery = () => { query.value.pageNum = 1; getList() }
const resetQuery = () => { query.value.categoryName = ''; query.value.status = null; handleQuery() }

const getList = () => {
  loading.value = true
  listCategory(query.value).then(res => {
    categoryList.value = res.rows
    total.value = res.total
    //列表刷新后清空勾选, 避免残留ID导致误删
    selectedIds.clear()
    syncSelected()
  }).finally(() => { loading.value = false })
}

onMounted(() => getList())
</script>
