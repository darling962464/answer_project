<template>
  <div class="app-container">
    <!-- 顶部查询 -->
    <div class="flex flex-wrap items-end gap-3 mb-4">
      <div class="flex items-center gap-2">
        <label class="text-sm text-gray-600 w-[70px]">文档名称</label>
        <input v-model="query.docName" placeholder="请输入文档名称" class="h-9 px-3 rounded-lg border border-gray-300 text-sm outline-none focus:border-[var(--color-primary)] focus:ring-2 focus:ring-[var(--color-primary)]/20 w-52" @keyup.enter="handleQuery"/>
      </div>
      <div class="flex items-center gap-2">
        <label class="text-sm text-gray-600 w-[40px]">分类</label>
        <Select v-model="query.categoryId" :options="queryCategoryOptions" placeholder="全部" class="w-40"/>
      </div>
      <div class="flex items-center gap-2">
        <label class="text-sm text-gray-600 w-[70px]">解析状态</label>
        <Select v-model="query.parseStatus" :options="queryStatusOptions" placeholder="全部" class="w-36"/>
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
      <button @click="openUpload" class="h-9 px-4 rounded-lg text-sm font-medium text-[var(--color-primary)] border border-[var(--color-primary)] bg-white hover:bg-[var(--color-primary-bg)] transition-colors flex items-center gap-1">
        <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>上传文档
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
            <th class="min-w-[240px] px-3 py-3 text-left font-medium text-gray-600">文档名称</th>
            <th class="w-[120px] px-3 py-3 text-center font-medium text-gray-600">分类</th>
            <th class="w-[90px] px-3 py-3 text-center font-medium text-gray-600">文件类型</th>
            <th class="w-[100px] px-3 py-3 text-center font-medium text-gray-600">文件大小</th>
            <th class="w-[110px] px-3 py-3 text-center font-medium text-gray-600">解析状态</th>
            <th class="w-[100px] px-3 py-3 text-center font-medium text-gray-600">切分块数</th>
            <th class="w-[180px] px-3 py-3 text-center font-medium text-gray-600">创建时间</th>
            <th class="w-[260px] px-3 py-3 text-center font-medium text-gray-600">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(row, index) in documentList" :key="row.docId" class="border-t border-gray-100 hover:bg-gray-50/50 transition-colors" :class="{ 'bg-[var(--color-primary-bg)]/30': selectedIds.has(row.docId) }">
            <td class="px-3 py-3 text-center">
              <input type="checkbox" :checked="selectedIds.has(row.docId)" @change="toggleRow(row.docId)" class="w-4 h-4 rounded"/>
            </td>
            <td class="px-3 py-3 text-center text-gray-600">{{ (query.pageNum - 1) * query.pageSize + index + 1 }}</td>
            <td class="px-3 py-3">
              <div class="max-w-[320px] truncate" :title="row.docName">{{ row.docName }}</div>
            </td>
            <td class="px-3 py-3 text-center">
              <span class="inline-block px-2 py-0.5 rounded bg-[var(--color-primary-bg)] text-[var(--color-primary)] text-xs font-medium">{{ categoryMap[row.categoryId] || '-' }}</span>
            </td>
            <td class="px-3 py-3 text-center text-gray-600 uppercase">{{ row.fileType || '-' }}</td>
            <td class="px-3 py-3 text-center text-gray-600">{{ formatFileSize(row.fileSize) }}</td>
            <td class="px-3 py-3 text-center">
              <span class="inline-block px-2 py-0.5 rounded text-xs font-medium" :class="parseStatusMeta(row.parseStatus).cls" :title="row.parseStatus === 3 ? row.errorMsg : ''">{{ parseStatusMeta(row.parseStatus).label }}</span>
            </td>
            <td class="px-3 py-3 text-center text-gray-600">{{ row.chunkCount == null ? 0 : row.chunkCount }}</td>
            <td class="px-3 py-3 text-center text-gray-500">{{ row.createTime || '-' }}</td>
            <td class="px-3 py-3 text-center whitespace-nowrap">
              <button @click="handleView(row)" class="text-[var(--color-primary)] hover:text-[var(--color-primary-dark)] text-sm font-medium">查看</button>
              <button @click="openChunk(row)" class="ml-3 text-[var(--color-primary)] hover:text-[var(--color-primary-dark)] text-sm font-medium">切分块</button>
              <button v-if="row.parseStatus !== 1" @click="handleReparse(row)" :disabled="reparseDocId === row.docId" class="ml-3 text-sm font-medium transition-colors" :class="reparseDocId === row.docId ? 'text-gray-400 cursor-not-allowed' : 'text-[var(--color-primary)] hover:text-[var(--color-primary-dark)]'">
                {{ reparseDocId === row.docId ? '解析中...' : '重新解析' }}
              </button>
              <button @click="handleDelete(row)" class="ml-3 text-red-500 hover:text-red-600 text-sm font-medium">删除</button>
            </td>
          </tr>
          <tr v-if="documentList.length === 0"><td colspan="10" class="px-3 py-12 text-center text-gray-400">暂无数据</td></tr>
        </tbody>
      </table>
    </div>

    <!-- 分页 -->
    <pagination :total="total" v-model:page="query.pageNum" v-model:limit="query.pageSize" @pagination="getList"/>

    <!-- 查看弹窗 -->
    <Modal title="查看文档" v-model="viewOpen" width="600px">
      <div class="space-y-4 text-sm">
        <div class="flex items-start gap-3">
          <span class="w-20 text-right text-gray-500 flex-shrink-0">文档名称</span>
          <span class="flex-1 text-gray-800 font-medium">{{ viewData.docName || '-' }}</span>
        </div>
        <div class="flex items-start gap-3">
          <span class="w-20 text-right text-gray-500 flex-shrink-0">所属分类</span>
          <span class="flex-1 text-gray-800">{{ categoryMap[viewData.categoryId] || '-' }}</span>
        </div>
        <div class="flex items-start gap-3">
          <span class="w-20 text-right text-gray-500 flex-shrink-0">文件类型</span>
          <span class="flex-1 text-gray-700 uppercase">{{ viewData.fileType || '-' }}</span>
        </div>
        <div class="flex items-start gap-3">
          <span class="w-20 text-right text-gray-500 flex-shrink-0">文件大小</span>
          <span class="flex-1 text-gray-700">{{ formatFileSize(viewData.fileSize) }}</span>
        </div>
        <div class="flex items-start gap-3">
          <span class="w-20 text-right text-gray-500 flex-shrink-0">解析状态</span>
          <span class="flex-1">
            <span class="inline-block px-2 py-0.5 rounded text-xs font-medium" :class="parseStatusMeta(viewData.parseStatus).cls">{{ parseStatusMeta(viewData.parseStatus).label }}</span>
          </span>
        </div>
        <div class="flex items-start gap-3">
          <span class="w-20 text-right text-gray-500 flex-shrink-0">切分块数</span>
          <span class="flex-1 text-gray-700">{{ viewData.chunkCount == null ? 0 : viewData.chunkCount }}</span>
        </div>
        <div v-if="viewData.parseStatus === 3" class="flex items-start gap-3">
          <span class="w-20 text-right text-gray-500 flex-shrink-0">失败原因</span>
          <span class="flex-1 text-red-500 whitespace-pre-wrap leading-relaxed">{{ viewData.errorMsg || '-' }}</span>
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

    <!-- 上传弹窗 -->
    <Modal title="上传文档" v-model="uploadOpen" width="560px" :close-on-overlay="!uploading">
      <div class="space-y-4 text-sm">
        <div class="flex items-start gap-3">
          <label class="w-20 text-right text-gray-600 flex-shrink-0 pt-2">所属分类<span class="text-red-500">*</span></label>
          <div class="flex-1">
            <Select v-model="uploadForm.categoryId" :options="uploadCategoryOptions" placeholder="请选择分类" :error="!!uploadErrors.categoryId"/>
            <p v-if="uploadErrors.categoryId" class="text-xs text-red-500 mt-1">{{ uploadErrors.categoryId }}</p>
          </div>
        </div>
        <div class="flex items-start gap-3">
          <label class="w-20 text-right text-gray-600 flex-shrink-0 pt-2">文档名称<span class="text-red-500">*</span></label>
          <div class="flex-1">
            <input v-model="uploadForm.docName" placeholder="默认取文件名" class="w-full h-9 px-3 rounded-lg border text-sm outline-none focus:ring-2 focus:ring-[var(--color-primary)]/20" :class="uploadErrors.docName ? 'border-red-400' : 'border-gray-300 focus:border-[var(--color-primary)]'"/>
            <p v-if="uploadErrors.docName" class="text-xs text-red-500 mt-1">{{ uploadErrors.docName }}</p>
          </div>
        </div>
        <div class="flex items-start gap-3">
          <label class="w-20 text-right text-gray-600 flex-shrink-0 pt-2">文档文件<span class="text-red-500">*</span></label>
          <div class="flex-1">
            <div v-if="!uploadFile" class="border-2 border-dashed rounded-xl p-6 text-center cursor-pointer transition-colors" :class="uploadErrors.file ? 'border-red-400 bg-red-50/30' : 'border-gray-300 hover:border-[var(--color-primary)] hover:bg-[var(--color-primary-bg)]/30'" @click="triggerFileSelect" @dragover.prevent @drop.prevent="handleFileDrop">
              <div class="flex flex-col items-center gap-2">
                <svg class="w-9 h-9 text-gray-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
                <p class="text-sm text-gray-500">点击或拖拽文件到此处</p>
                <p class="text-xs text-gray-400">仅支持 pdf、docx、txt、md，单个文件不超过 20MB</p>
              </div>
            </div>
            <div v-else class="flex items-center justify-between px-3 py-2 rounded-lg border border-gray-200 bg-white">
              <div class="flex items-center gap-2 flex-1 min-w-0">
                <svg class="w-5 h-5 text-gray-400 flex-shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M13 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"/><polyline points="13 2 13 9 20 9"/></svg>
                <span class="text-sm text-gray-700 truncate" :title="uploadFile.name">{{ uploadFile.name }}</span>
                <span class="text-xs text-gray-400 flex-shrink-0">{{ formatFileSize(uploadFile.size) }}</span>
              </div>
              <button @click="clearUploadFile" class="text-gray-400 hover:text-red-500 transition-colors flex-shrink-0">
                <svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
              </button>
            </div>
            <input ref="fileInput" type="file" accept=".pdf,.docx,.txt,.md" class="hidden" @change="handleFileChange"/>
            <p v-if="uploadErrors.file" class="text-xs text-red-500 mt-1">{{ uploadErrors.file }}</p>
          </div>
        </div>
      </div>
      <template #footer>
        <button @click="closeUpload" :disabled="uploading" class="h-9 px-5 rounded-lg text-sm font-medium text-gray-600 border border-gray-300 bg-white hover:bg-gray-50 transition-colors" :class="{ 'opacity-50 cursor-not-allowed': uploading }">取消</button>
        <button @click="submitUpload" :disabled="uploading" class="h-9 px-5 rounded-lg text-sm font-medium text-white transition-colors flex items-center gap-1" :class="uploading ? 'bg-[var(--color-primary)]/50 cursor-not-allowed' : 'bg-[var(--color-primary)] hover:bg-[var(--color-primary-dark)]'">
          <svg v-if="uploading" class="w-3.5 h-3.5 animate-spin" viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="3" stroke-dasharray="32" stroke-linecap="round" class="opacity-25"/><path d="M12 2a10 10 0 0 1 10 10" stroke="currentColor" stroke-width="3" stroke-linecap="round"/></svg>
          {{ uploading ? '上传解析中...' : '开始上传' }}
        </button>
      </template>
    </Modal>

    <!-- 切分块弹窗: 逐块查看、编辑与删除 -->
    <Modal :title="chunkModalTitle" v-model="chunkOpen" width="880px">
      <div class="mb-3 flex items-start gap-2 px-3 py-2 rounded-lg bg-amber-50 border border-amber-200 text-xs text-amber-600">
        <svg class="w-4 h-4 flex-shrink-0 mt-px" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>
        <span>切分内容修改或删除后，需在“知识同步”中重建索引后才会生效</span>
      </div>
      <div class="overflow-x-auto border border-gray-200 rounded-lg relative">
        <div v-if="chunkLoading" class="absolute inset-0 bg-white/60 z-10 flex items-center justify-center rounded-lg">
          <span class="text-sm text-gray-500">加载中...</span>
        </div>
        <table class="w-full text-sm">
          <thead class="bg-gray-50">
            <tr>
              <th class="w-[70px] px-3 py-3 text-center font-medium text-gray-600">序号</th>
              <th class="min-w-[440px] px-3 py-3 text-left font-medium text-gray-600">内容</th>
              <th class="w-[80px] px-3 py-3 text-center font-medium text-gray-600">字数</th>
              <th class="w-[120px] px-3 py-3 text-center font-medium text-gray-600">操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="chunk in chunkList" :key="chunk.chunkId" class="border-t border-gray-100 hover:bg-gray-50/50 transition-colors">
              <td class="px-3 py-3 text-center text-gray-600">{{ chunk.chunkIndex }}</td>
              <td class="px-3 py-3">
                <!-- 内容限高裁切展示, 悬浮 title 可看全文 -->
                <div class="max-w-[560px] overflow-hidden whitespace-pre-wrap break-all text-gray-700 leading-relaxed" :style="{ maxHeight: '84px' }" :title="chunk.content">{{ chunk.content }}</div>
              </td>
              <td class="px-3 py-3 text-center text-gray-600">{{ chunk.charCount == null ? 0 : chunk.charCount }}</td>
              <td class="px-3 py-3 text-center whitespace-nowrap">
                <button @click="openChunkEdit(chunk)" class="text-[var(--color-primary)] hover:text-[var(--color-primary-dark)] text-sm font-medium">编辑</button>
                <button @click="handleChunkDelete(chunk)" class="ml-3 text-red-500 hover:text-red-600 text-sm font-medium">删除</button>
              </td>
            </tr>
            <tr v-if="chunkList.length === 0"><td colspan="4" class="px-3 py-12 text-center text-gray-400">暂无切分块</td></tr>
          </tbody>
        </table>
      </div>
      <Pagination :total="chunkTotal" v-model:page="chunkQuery.pageNum" v-model:limit="chunkQuery.pageSize" @pagination="getChunkList"/>
      <template #footer>
        <button @click="chunkOpen = false" class="h-9 px-5 rounded-lg text-sm font-medium text-gray-600 border border-gray-300 bg-white hover:bg-gray-50 transition-colors">关闭</button>
      </template>
    </Modal>

    <!-- 编辑切分块弹窗: 层级高于切分块弹窗, 避免被遮挡 -->
    <Modal title="编辑切分块" v-model="chunkEditOpen" width="720px" :z-index="10050">
      <div class="space-y-2 text-sm">
        <div class="flex items-center justify-between text-gray-500">
          <span>块序号：{{ chunkEditForm.chunkIndex }}</span>
          <span>字数：{{ chunkEditForm.content.length }}</span>
        </div>
        <textarea v-model="chunkEditForm.content" rows="12" placeholder="请输入切分块内容" class="w-full px-3 py-2 rounded-lg border text-sm outline-none focus:ring-2 focus:ring-[var(--color-primary)]/20 leading-relaxed resize-y" :class="chunkEditError ? 'border-red-400' : 'border-gray-300 focus:border-[var(--color-primary)]'"></textarea>
        <p v-if="chunkEditError" class="text-xs text-red-500">{{ chunkEditError }}</p>
      </div>
      <template #footer>
        <button @click="chunkEditOpen = false" :disabled="chunkSaving" class="h-9 px-5 rounded-lg text-sm font-medium text-gray-600 border border-gray-300 bg-white hover:bg-gray-50 transition-colors" :class="{ 'opacity-50 cursor-not-allowed': chunkSaving }">取消</button>
        <button @click="submitChunkEdit" :disabled="chunkSaving" class="h-9 px-5 rounded-lg text-sm font-medium text-white transition-colors flex items-center gap-1" :class="chunkSaving ? 'bg-[var(--color-primary)]/50 cursor-not-allowed' : 'bg-[var(--color-primary)] hover:bg-[var(--color-primary-dark)]'">
          <svg v-if="chunkSaving" class="w-3.5 h-3.5 animate-spin" viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="3" stroke-dasharray="32" stroke-linecap="round" class="opacity-25"/><path d="M12 2a10 10 0 0 1 10 10" stroke="currentColor" stroke-width="3" stroke-linecap="round"/></svg>
          保存
        </button>
      </template>
    </Modal>
  </div>
</template>

<script setup>
import {computed, onMounted, reactive, ref} from "vue";
import {deleteChunkByChunkIds, deleteDocumentByDocIds, listDocument, reparseDocument, selectChunkByChunkId, selectChunkList, selectDocumentByDocId, updateChunk, uploadDocument} from "@/api/knowledge/doc.js";
import {selectCategoryOptions} from "@/api/knowledge/category.js";
import Pagination from "@/components/Pagination/index.vue";
import {ElMessage, ElMessageBox} from "@/utils/toast.js";

const query = ref({ pageNum: 1, pageSize: 10, docName: '', categoryId: null, parseStatus: null })
const documentList = ref([])
const total = ref(0)
const ids = ref([])
const selectedIds = reactive(new Set())
const loading = ref(false)
//全部分类, 供筛选下拉与分类名映射
const categoryOptions = ref([])

//未勾选任何行时禁用批量删除
const multple = computed(() => ids.value.length === 0)
const isAllSelected = computed(() => documentList.value.length > 0 && selectedIds.size === documentList.value.length)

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
    documentList.value.forEach(r => selectedIds.delete(r.docId))
  } else {
    documentList.value.forEach(r => selectedIds.add(r.docId))
  }
  syncSelected()
}

//解析状态展示元数据
const parseStatusMeta = (status) => {
  const map = {
    0: { label: '待解析', cls: 'text-gray-600 bg-gray-100' },
    1: { label: '解析中', cls: 'text-[var(--color-primary)] bg-[var(--color-primary-bg)]' },
    2: { label: '解析成功', cls: 'text-emerald-600 bg-emerald-50' },
    3: { label: '解析失败', cls: 'text-red-500 bg-red-50' }
  }
  return map[status] || { label: '-', cls: 'text-gray-500 bg-gray-100' }
}

//查询区解析状态选项(含"全部")
const queryStatusOptions = [
  { label: '全部', value: null },
  { label: '待解析', value: 0 },
  { label: '解析中', value: 1 },
  { label: '解析成功', value: 2 },
  { label: '解析失败', value: 3 }
]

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

//文件大小格式化: 字节转KB/MB
const formatFileSize = (size) => {
  if (size == null) return '-'
  if (size < 1024) return size + ' B'
  if (size < 1024 * 1024) return (size / 1024).toFixed(1) + ' KB'
  return (size / 1024 / 1024).toFixed(1) + ' MB'
}

//上传弹窗
const uploadOpen = ref(false)
const uploadForm = reactive({ categoryId: null, docName: '' })
const uploadErrors = reactive({ categoryId: '', docName: '', file: '' })
const uploadFile = ref(null)
const uploading = ref(false)
const fileInput = ref(null)
//允许上传的后缀(不支持旧版 .doc)与大小上限
const ALLOWED_DOC_TYPES = ['pdf', 'docx', 'txt', 'md']
const MAX_DOC_SIZE = 20 * 1024 * 1024

//上传弹窗分类选项: 只展示启用分类
const uploadCategoryOptions = computed(() => categoryOptions.value
    .filter(c => c.status === 1)
    .map(c => ({ label: c.categoryName, value: c.categoryId })))

//打开上传弹窗: 重置表单与已选文件
const openUpload = () => {
  uploadForm.categoryId = null
  uploadForm.docName = ''
  uploadFile.value = null
  Object.assign(uploadErrors, { categoryId: '', docName: '', file: '' })
  uploadOpen.value = true
}

const closeUpload = () => {
  if (uploading.value) return
  uploadOpen.value = false
}

const triggerFileSelect = () => { fileInput.value?.click() }

const clearUploadFile = () => { uploadFile.value = null; uploadErrors.file = '' }

//选择/拖入文件: 前端先做后缀与大小校验, 通过后回填文件名作为默认文档名称
const applyFile = (file) => {
  if (!file) return
  const name = file.name.toLowerCase()
  const extension = name.includes('.') ? name.substring(name.lastIndexOf('.') + 1) : ''
  if (!ALLOWED_DOC_TYPES.includes(extension)) {
    uploadFile.value = null
    uploadErrors.file = '不支持的文件格式，仅支持 pdf、docx、txt、md'
    return
  }
  if (file.size > MAX_DOC_SIZE) {
    uploadFile.value = null
    uploadErrors.file = '文件大小不能超过20MB'
    return
  }
  uploadErrors.file = ''
  uploadFile.value = file
  //文档名称默认为文件名(去扩展名), 用户已填写时保留
  if (!uploadForm.docName.trim()) {
    uploadForm.docName = file.name.substring(0, file.name.length - extension.length - 1)
    uploadErrors.docName = ''
  }
}

const handleFileChange = (e) => {
  applyFile(e.target.files[0])
  e.target.value = ''
}

const handleFileDrop = (e) => { applyFile(e.dataTransfer.files[0]) }

//表单校验: 分类、文档名称、文件均必填
const validateUpload = () => {
  uploadErrors.categoryId = uploadForm.categoryId == null ? '请选择分类' : ''
  uploadErrors.docName = uploadForm.docName.trim() ? '' : '请输入文档名称'
  uploadErrors.file = uploadFile.value ? '' : '请选择要上传的文件'
  return !uploadErrors.categoryId && !uploadErrors.docName && !uploadErrors.file
}

//提交上传: FormData携带文件与表单字段, 成功后关闭弹窗并刷新列表
const submitUpload = () => {
  if (uploading.value || !validateUpload()) return
  const formData = new FormData()
  formData.append('file', uploadFile.value)
  formData.append('categoryId', uploadForm.categoryId)
  formData.append('docName', uploadForm.docName.trim())
  uploading.value = true
  uploadDocument(formData).then(() => {
    ElMessage.success('上传成功')
    uploadOpen.value = false
    getList()
  }).finally(() => { uploading.value = false })
}

//查看: 根据ID查询文档详情回显到弹窗
const viewOpen = ref(false)
const viewData = ref({})
const handleView = (row) => {
  selectDocumentByDocId(row.docId).then(res => {
    viewData.value = res.data || {}
    viewOpen.value = true
  })
}

//重新解析: 后端读取已存文件重新调用 AI 服务解析切分
//失败时后端返回业务错误(由拦截器统一提示), 无论成败都刷新列表以展示最新状态
const reparseDocId = ref(null)
const handleReparse = (row) => {
  if (reparseDocId.value != null) return
  reparseDocId.value = row.docId
  reparseDocument(row.docId).then(() => {
    ElMessage.success('重新解析成功')
  }).finally(() => {
    reparseDocId.value = null
    getList()
  })
}

//切分块弹窗: 按文档分页展示切分结果
const chunkOpen = ref(false)
const chunkLoading = ref(false)
//当前查看切分块的文档行数据
const chunkDoc = ref({})
const chunkList = ref([])
const chunkTotal = ref(0)
const chunkQuery = ref({ docId: null, pageNum: 1, pageSize: 10 })

//弹窗标题: 带文档名与块总数
const chunkModalTitle = computed(() => `切分块 - ${chunkDoc.value.docName || ''}（共 ${chunkTotal.value} 块）`)

//打开切分块弹窗: 记录当前文档, 重置到第一页并加载
const openChunk = (row) => {
  chunkDoc.value = row
  chunkQuery.value.docId = row.docId
  chunkQuery.value.pageNum = 1
  chunkOpen.value = true
  getChunkList()
}

//加载当前文档的切分块分页数据
const getChunkList = () => {
  chunkLoading.value = true
  selectChunkList(chunkQuery.value).then(res => {
    chunkList.value = res.rows
    chunkTotal.value = res.total
  }).finally(() => { chunkLoading.value = false })
}

//编辑切分块: 先按ID取最新内容回显到编辑弹窗
const chunkEditOpen = ref(false)
const chunkSaving = ref(false)
const chunkEditError = ref('')
const chunkEditForm = reactive({ chunkId: null, chunkIndex: null, content: '' })
const openChunkEdit = (chunk) => {
  selectChunkByChunkId(chunk.chunkId).then(res => {
    const data = res.data || chunk
    chunkEditForm.chunkId = data.chunkId
    chunkEditForm.chunkIndex = data.chunkIndex
    chunkEditForm.content = data.content || ''
    chunkEditError.value = ''
    chunkEditOpen.value = true
  })
}

//保存切分块: 内容非空校验后提交, 字符数由后端重算
const submitChunkEdit = () => {
  chunkEditError.value = chunkEditForm.content.trim() ? '' : '切分块内容不能为空'
  if (chunkEditError.value || chunkSaving.value) return
  chunkSaving.value = true
  updateChunk({ chunkId: chunkEditForm.chunkId, content: chunkEditForm.content }).then(() => {
    ElMessage.success('修改成功，需在知识同步重建索引后生效')
    chunkEditOpen.value = false
    getChunkList()
  }).finally(() => { chunkSaving.value = false })
}

//删除切分块: 二次确认后删除, 删除后重算的块数由后端落库
const handleChunkDelete = (chunk) => {
  ElMessageBox.confirm(`是否确认删除第 ${chunk.chunkIndex} 块?`, '系统提示', {
    confirmButtonText: '确定', cancelButtonText: '取消', type: 'warning'
  }).then(() => {
    deleteChunkByChunkIds(chunk.chunkId).then(() => {
      ElMessage.success('删除成功，需在知识同步重建索引后生效')
      //当前页只剩这一条时回退一页, 避免停在空页
      if (chunkList.value.length === 1 && chunkQuery.value.pageNum > 1) {
        chunkQuery.value.pageNum--
      }
      //刷新切分列表与主列表(文档切分块数已变化)
      getChunkList()
      getList()
    })
  }).catch(() => {})
}

//删除文档: 传row为单条删除, 不传为批量删除; 二次确认提示将同时删除的切分块数
const handleDelete = (row) => {
  const docIds = row ? [row.docId] : ids.value
  if (!docIds || docIds.length === 0) return
  //按所选行汇总切分块数, 用于确认文案
  const selectedRows = documentList.value.filter(d => docIds.includes(d.docId))
  const chunkTotal = selectedRows.reduce((sum, d) => sum + (d.chunkCount || 0), 0)
  const message = row
      ? `是否确认删除文档「${row.docName}」？将同时删除该文档的 ${chunkTotal} 个切分块且不可恢复`
      : `是否确认删除选中的 ${docIds.length} 个文档？将同时删除这些文档的 ${chunkTotal} 个切分块且不可恢复`
  ElMessageBox.confirm(message, '系统提示', {
    confirmButtonText: '确定', cancelButtonText: '取消', type: 'warning'
  }).then(() => {
    deleteDocumentByDocIds(docIds.join(',')).then(() => {
      ElMessage.success('删除成功，需在知识同步重建索引后生效')
      selectedIds.clear()
      syncSelected()
      //当前页数据被删空时回退一页, 避免停在空页
      if (selectedRows.length >= documentList.value.length && query.value.pageNum > 1) {
        query.value.pageNum--
      }
      getList()
    })
  }).catch(() => {})
}

const handleQuery = () => { query.value.pageNum = 1; getList() }
const resetQuery = () => { query.value.docName = ''; query.value.categoryId = null; query.value.parseStatus = null; handleQuery() }

const getCategoryOptions = () => {
  selectCategoryOptions().then(res => { categoryOptions.value = res.data || [] })
}

const getList = () => {
  loading.value = true
  listDocument(query.value).then(res => {
    documentList.value = res.rows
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
