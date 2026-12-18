<template>
  <div class="px-3 pb-4 pt-3 sm:px-6 sm:pb-6 sm:pt-4">
    <div class="mx-auto max-w-[1320px]">
      <!-- 会话工作台 -->
      <div class="console-in relative flex h-[calc(100dvh_-_6.5rem)] min-h-[520px] overflow-hidden rounded-2xl border border-slate-200/80 bg-white shadow-[0_24px_50px_-40px_rgba(15,23,42,0.4)] ring-1 ring-slate-900/[0.03] sm:h-[calc(100dvh_-_7.25rem)]">

        <!-- 移动端遮罩 -->
        <div
          v-if="mobileSidebar"
          class="absolute inset-0 z-20 bg-slate-900/25 backdrop-blur-[1px] lg:hidden"
          @click="mobileSidebar = false"
        ></div>

        <!-- 会话侧栏 -->
        <aside
          class="flex w-[264px] flex-shrink-0 flex-col border-r border-slate-200/80 bg-white max-lg:absolute max-lg:inset-y-0 max-lg:left-0 max-lg:z-30 max-lg:w-[280px] max-lg:shadow-2xl"
          :class="{ 'lg:hidden': !desktopSidebar, 'max-lg:hidden': !mobileSidebar }"
        >
          <div class="flex flex-shrink-0 flex-col gap-2.5 p-3">
            <button
              type="button"
              class="flex h-10 w-full items-center justify-center gap-1.5 rounded-xl border border-dashed border-sky-300 bg-white text-[13px] font-medium text-sky-600 transition-colors duration-200 hover:border-sky-400 hover:bg-sky-50"
              @click="startNewChat"
            >
              <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14"/><path d="M12 5v14"/></svg>
              新建对话
            </button>

            <div class="relative">
              <svg class="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>
              <input
                v-model="historyQuery"
                type="text"
                placeholder="搜索历史对话…"
                aria-label="搜索历史对话"
                class="h-9 w-full rounded-lg border border-slate-200 bg-white pl-9 pr-3 text-[13px] text-slate-700 outline-none transition-colors duration-200 placeholder:text-slate-400 focus:border-sky-300 focus:ring-2 focus:ring-sky-100"
                @keydown.enter.prevent="onSearchEnter"
              />
            </div>
          </div>

          <div class="h-px flex-shrink-0 bg-slate-100"></div>

          <!-- 会话列表 -->
          <div v-if="listLoading" class="flex flex-1 items-center justify-center gap-2 px-4 py-6 text-xs text-slate-400">
            <span class="h-3.5 w-3.5 animate-spin rounded-full border-2 border-slate-200 border-t-sky-400"></span>
            加载中…
          </div>

          <div v-else-if="listError" class="flex flex-1 flex-col items-center justify-center gap-2 px-4 py-6 text-center">
            <svg class="h-6 w-6 text-rose-300" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 8v4"/><path d="M12 16h.01"/></svg>
            <p class="text-xs text-slate-400">会话列表加载失败</p>
            <button
              type="button"
              class="mt-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs text-slate-600 transition-colors hover:border-sky-300 hover:bg-sky-50 hover:text-sky-700"
              @click="loadSessions()"
            >
              重新加载
            </button>
          </div>

          <div v-else-if="!sessions.length" class="flex flex-1 flex-col items-center justify-center gap-2 overflow-y-auto px-4 py-6 text-center">
            <svg class="h-6 w-6 text-slate-300" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M3 3v5h5"/><path d="M3.05 13A9 9 0 1 0 6 5.3L3 8"/><path d="M12 7v5l4 2"/></svg>
            <p class="text-xs text-slate-400">{{ historyQuery.trim() ? '未找到匹配的会话' : '暂无对话记录' }}</p>
          </div>

          <div v-else class="flex-1 space-y-1 overflow-y-auto px-2 py-2">
            <button
              v-for="session in sessions"
              :key="session.sessionId"
              type="button"
              class="flex w-full flex-col gap-1 rounded-xl border px-3 py-2.5 text-left transition-all duration-200"
              :class="currentSession && currentSession.sessionId === session.sessionId
                ? 'border-sky-300/80 bg-sky-50/80 shadow-[0_6px_16px_-12px_rgba(2,132,199,0.6)]'
                : 'border-transparent hover:border-slate-200 hover:bg-slate-50'"
              @click="selectSession(session)"
            >
              <div class="flex w-full items-center gap-2">
                <span
                  class="truncate text-[13px] font-medium"
                  :class="currentSession && currentSession.sessionId === session.sessionId ? 'text-sky-700' : 'text-slate-700'"
                >
                  {{ session.sessionTitle }}
                </span>
                <span
                  class="ml-auto flex-shrink-0 rounded px-1.5 py-0.5 text-[10px] font-medium ring-1"
                  :class="session.sessionStatus === 0
                    ? 'bg-emerald-50 text-emerald-600 ring-emerald-500/15'
                    : 'bg-slate-100 text-slate-500 ring-slate-400/20'"
                >
                  {{ session.sessionStatus === 0 ? '进行中' : '已结束' }}
                </span>
              </div>
              <span class="text-[11px] text-slate-400">{{ formatSessionTime(session.lastMessageTime || session.createTime) }}</span>
            </button>
          </div>

          <div class="flex flex-shrink-0 items-center gap-1.5 border-t border-slate-100 px-4 py-3 text-[11px] text-slate-400">
            <svg class="h-3 w-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="18" height="11" x="3" y="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
            会话记录仅自己可见
          </div>
        </aside>

        <!-- 主会话区 -->
        <section class="flex min-w-0 flex-1 flex-col">
          <header class="flex h-14 flex-shrink-0 items-center justify-between gap-3 border-b border-slate-200/80 px-3 sm:h-16 sm:px-5">
            <div class="flex min-w-0 items-center gap-2">
              <button
                type="button"
                class="inline-flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-lg text-slate-500 transition-colors hover:bg-slate-100 hover:text-slate-800"
                aria-label="显示或隐藏会话列表"
                @click="toggleSidebar"
              >
                <svg class="h-[18px] w-[18px]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect width="18" height="18" x="3" y="3" rx="2"/><path d="M9 3v18"/></svg>
              </button>

              <div class="flex min-w-0 items-center gap-2 pl-1">
                <span class="truncate text-sm font-semibold text-slate-800">{{ currentSession ? currentSession.sessionTitle : '新的对话' }}</span>
                <span
                  v-if="sessionEnded"
                  class="flex-shrink-0 rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-500 ring-1 ring-slate-400/20"
                >已结束</span>
                <span
                  v-else-if="currentSession"
                  class="flex-shrink-0 rounded-md bg-emerald-50 px-2 py-0.5 text-[11px] font-medium text-emerald-600 ring-1 ring-emerald-500/15"
                >进行中</span>
                <span
                  v-else
                  class="flex-shrink-0 rounded-md bg-emerald-50 px-2 py-0.5 text-[11px] font-medium text-emerald-600 ring-1 ring-emerald-500/15"
                >在线</span>
              </div>
            </div>

            <div class="flex flex-shrink-0 items-center gap-1.5">
              <button
                type="button"
                class="inline-flex h-8 items-center gap-1.5 rounded-lg border px-2.5 text-xs font-medium transition-colors duration-200"
                :class="canEndSession
                  ? 'border-slate-200 text-slate-600 hover:border-rose-200 hover:bg-rose-50 hover:text-rose-600'
                  : 'cursor-not-allowed border-slate-100 text-slate-300'"
                :disabled="!canEndSession"
                title="结束会话"
                @click="endCurrentSession"
              >
                <svg class="h-3.5 w-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="10" height="10" x="7" y="7" rx="2"/></svg>
                <span class="hidden sm:inline">结束会话</span>
              </button>

              <button
                type="button"
                class="inline-flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-lg text-slate-400 transition-colors hover:bg-slate-100 hover:text-slate-700 disabled:cursor-not-allowed disabled:opacity-40"
                aria-label="清空当前输入"
                title="清空当前输入"
                :disabled="!question.trim() || sending"
                @click="clearQuestion"
              >
                <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/><line x1="10" x2="10" y1="11" y2="17"/><line x1="14" x2="14" y1="11" y2="17"/></svg>
              </button>
            </div>
          </header>

          <!-- 消息区 -->
          <div ref="messageListRef" class="flex flex-1 flex-col overflow-y-auto">
            <div v-if="messageLoading" class="flex flex-1 items-center justify-center gap-2 px-4 py-10 text-xs text-slate-400">
              <span class="h-3.5 w-3.5 animate-spin rounded-full border-2 border-slate-200 border-t-sky-400"></span>
              消息加载中…
            </div>

            <div v-else-if="messageError" class="flex flex-1 flex-col items-center justify-center gap-2 px-4 py-10 text-center">
              <svg class="h-6 w-6 text-rose-300" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 8v4"/><path d="M12 16h.01"/></svg>
              <p class="text-xs text-slate-400">消息加载失败</p>
              <button
                type="button"
                class="mt-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs text-slate-600 transition-colors hover:border-sky-300 hover:bg-sky-50 hover:text-sky-700"
                @click="loadMessages(currentSession && currentSession.sessionId)"
              >
                重新加载
              </button>
            </div>

            <div v-else class="flex flex-1 flex-col">
              <!-- 欢迎空态: 无消息时保留 -->
              <div v-if="!messages.length && !sending" class="empty-in flex flex-1 flex-col items-center justify-center px-5 py-10 text-center sm:px-8">
                <span class="flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-sky-500 to-cyan-500 text-white shadow-[0_16px_30px_-18px_rgba(2,132,199,0.85)]">
                  <svg class="h-7 w-7" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/><path d="M9 10h.01"/><path d="M15 10h.01"/></svg>
                </span>

                <h1 class="mt-5 text-[19px] font-semibold tracking-tight text-slate-900 sm:text-xl">您好，我是 AI 通用智能客服</h1>
                <p class="mt-2 max-w-[420px] text-[13px] leading-relaxed text-slate-500 sm:text-sm">随时提问，秒级解答。售后、退款、物流、账户等问题都可以交给我。</p>

                <div class="mt-7 grid w-full max-w-[460px] grid-cols-2 gap-2.5">
                  <button
                    v-for="item in suggestions"
                    :key="item"
                    type="button"
                    class="rounded-full border border-slate-200 bg-white px-3 py-2.5 text-center text-xs text-slate-600 transition-all duration-200 hover:-translate-y-0.5 hover:border-sky-300 hover:bg-sky-50/70 hover:text-sky-700 sm:px-4 sm:text-[13px]"
                    @click="useSuggestion(item)"
                  >
                    {{ item }}
                  </button>
                </div>
              </div>

              <!-- 消息列表 -->
              <div v-else class="mx-auto w-full max-w-[820px] space-y-4 px-3 py-5 sm:px-5">
                <template v-for="message in messages" :key="message.messageId">
                  <!-- 客户消息: 右对齐 -->
                  <div v-if="message.role === 'user'" class="flex justify-end">
                    <div class="max-w-[85%] whitespace-pre-wrap break-words rounded-2xl rounded-br-md bg-sky-600 px-4 py-2.5 text-sm leading-relaxed text-white shadow-[0_8px_18px_-14px_rgba(2,132,199,0.9)] sm:max-w-[70%]">{{ message.content }}</div>
                  </div>

                  <!-- AI 消息: 左对齐 -->
                  <div v-else class="flex items-start gap-2.5">
                    <span class="mt-0.5 flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-xl bg-sky-50 text-sky-600 ring-1 ring-sky-100">
                      <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/><path d="M9 10h.01"/><path d="M15 10h.01"/></svg>
                    </span>
                    <div class="min-w-0 max-w-[85%] sm:max-w-[76%]">
                      <div class="mb-1 text-[11px] font-medium text-slate-400">AI 通用智能客服</div>
                      <!-- 工具调用卡片: 常驻展示本轮调用轨迹, 每步带状态、耗时与可展开明细 -->
                      <div v-if="message.steps && message.steps.length" class="mb-2 space-y-1.5">
                        <div
                          v-for="step in message.steps"
                          :key="step.stage"
                          class="step-card relative rounded-xl border px-3 py-2"
                          :class="stepCardClass(step.state)"
                        >
                          <!-- 轨迹连接线: 最后一步不再向下延伸 -->
                          <span
                            v-if="step.stage !== lastStepStage(message)"
                            class="absolute left-[11px] top-full h-1.5 w-px bg-slate-200"
                          ></span>

                          <button
                            type="button"
                            class="flex w-full items-start gap-2 text-left disabled:cursor-default"
                            :disabled="!step.meta || !step.meta.length"
                            @click="toggleStep(step)"
                          >
                            <!-- 状态图标: 运行中呼吸点 / 失败叉号 / 完成对勾 -->
                            <span class="mt-0.5 flex h-4 w-4 flex-shrink-0 items-center justify-center">
                              <span v-if="step.state === 'running'" class="pulse-dot h-2 w-2 rounded-full bg-sky-500"></span>
                              <svg v-else-if="step.state === 'failed'" class="check-pop h-3.5 w-3.5 text-rose-500" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18"/><path d="m6 6 12 12"/></svg>
                              <svg v-else class="check-pop h-3.5 w-3.5 text-emerald-500" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5"/></svg>
                            </span>

                            <span class="min-w-0 flex-1">
                              <span class="flex items-center gap-2">
                                <span class="font-mono text-[11px] font-medium" :class="step.state === 'running' ? 'text-sky-700' : 'text-slate-600'">{{ step.tool }}</span>
                                <span class="truncate text-[11px] text-slate-400">{{ step.title }}</span>
                                <span class="ml-auto flex-shrink-0 font-mono text-[10px] text-slate-400">{{ stepDuration(step) }}</span>
                              </span>
                              <span class="mt-0.5 block truncate text-[11px] leading-relaxed" :class="step.state === 'running' ? 'text-sky-600/80' : 'text-slate-500'" :title="step.detail">{{ step.detail }}</span>
                            </span>

                            <svg
                              v-if="step.meta && step.meta.length"
                              class="mt-0.5 h-3 w-3 flex-shrink-0 text-slate-300 transition-transform duration-200"
                              :class="{ 'rotate-180': step.expanded }"
                              viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"
                            ><path d="m6 9 6 6 6-6"/></svg>
                          </button>

                          <!-- 入参与返回明细: 点击卡片展开 -->
                          <dl
                            v-if="step.expanded && step.meta && step.meta.length"
                            class="mt-1.5 grid grid-cols-[auto,1fr] gap-x-3 gap-y-1 border-t border-slate-200/70 pt-1.5 pl-6"
                          >
                            <template v-for="item in step.meta" :key="item.k">
                              <dt class="whitespace-nowrap font-mono text-[10px] leading-relaxed text-slate-400">{{ item.k }}</dt>
                              <dd class="break-all text-[11px] leading-relaxed text-slate-600">{{ item.v }}</dd>
                            </template>
                          </dl>
                        </div>
                      </div>

                      <!-- 回答气泡: 失败态单独配色; 尚无正文时显示骨架, 已有正文时逐字累加并在末尾显示光标 -->
                      <div
                        class="whitespace-pre-wrap break-words rounded-2xl rounded-tl-md border px-4 py-2.5 text-sm leading-relaxed"
                        :class="message.failed ? 'border-rose-200 bg-rose-50/60 text-rose-600' : 'border-slate-200 bg-white text-slate-700'"
                      >
                        <template v-if="message.content">{{ message.content }}</template>
                        <div v-else-if="message.streaming" class="space-y-1.5 py-0.5">
                          <span class="skeleton block h-2.5 w-4/5 rounded-full"></span>
                          <span class="skeleton block h-2.5 w-3/5 rounded-full"></span>
                        </div>
                        <span v-if="message.streaming" class="ml-0.5 inline-block h-4 w-[2px] animate-pulse rounded-full bg-sky-500 align-middle"></span>
                      </div>

                      <!-- 来源引用: 默认折叠 -->
                      <div v-if="parseSources(message.sources).length" class="mt-1.5">
                        <button
                          type="button"
                          class="inline-flex items-center gap-1 rounded-md px-1.5 py-1 text-[11px] text-slate-400 transition-colors hover:bg-slate-100 hover:text-slate-600"
                          @click="toggleSources(message.messageId)"
                        >
                          <svg class="h-3 w-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>
                          引用 {{ parseSources(message.sources).length }} 条来源
                        </button>
                        <ul v-if="expandedSources[message.messageId]" class="mt-1 space-y-1 rounded-xl border border-slate-100 bg-slate-50/70 p-2">
                          <li v-for="source in parseSources(message.sources)" :key="source.rank" class="text-[11px] leading-relaxed text-slate-500">
                            <span class="mr-1.5 rounded bg-white px-1 py-0.5 text-[10px] text-slate-400 ring-1 ring-slate-200">{{ source.sourceType === 'chunk' ? '文档' : 'FAQ' }}</span>
                            {{ sourceLabel(source) }}
                            <span v-if="source.score != null" class="ml-1 text-slate-400">相似度 {{ formatScore(source.score) }}</span>
                          </li>
                        </ul>
                      </div>

                      <!-- 未命中提示: 建单入口留阶段五接入 -->
                      <div v-if="message.hit === 0" class="mt-1.5 text-[11px] text-amber-600">未命中知识库，可转人工建单（即将开放）</div>
                    </div>
                  </div>
                </template>

                <!-- 建连占位: 仅在没有流式占位气泡时展示(如新建会话请求期间), 避免两个占位态 -->
                <div v-if="sending && !hasStreamingPlaceholder" class="flex items-start gap-2.5">
                  <span class="mt-0.5 flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-xl bg-sky-50 text-sky-600 ring-1 ring-sky-100">
                    <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/><path d="M9 10h.01"/><path d="M15 10h.01"/></svg>
                  </span>
                  <div class="w-full max-w-[76%] rounded-2xl rounded-tl-md border border-slate-200 bg-white px-4 py-3">
                    <div class="space-y-1.5">
                      <span class="skeleton block h-2.5 w-3/5 rounded-full"></span>
                      <span class="skeleton block h-2.5 w-4/5 rounded-full"></span>
                    </div>
                    <p class="mt-2 font-mono text-[10px] text-slate-400">正在建立连接…</p>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- 输入区 -->
          <footer class="flex-shrink-0 border-t border-slate-200/80 px-3 py-3 sm:px-6 sm:py-4">
            <div class="mx-auto max-w-[820px]">
              <div class="rounded-2xl border border-slate-200 bg-white p-2 transition-all duration-200 focus-within:border-sky-300 focus-within:ring-4 focus-within:ring-sky-100/80">
                <textarea
                  ref="composerRef"
                  v-model="question"
                  rows="2"
                  :placeholder="sessionEnded ? '该会话已结束，请新建对话' : (sending ? 'AI 正在思考，请稍候…' : '输入你的问题，按 Enter 发送，Shift + Enter 换行…')"
                  aria-label="咨询内容"
                  class="max-h-[160px] w-full resize-none bg-transparent px-3 py-2 text-sm leading-relaxed text-slate-800 outline-none placeholder:text-slate-400 disabled:cursor-not-allowed disabled:opacity-60"
                  :disabled="sessionEnded || sending"
                  @keydown="handleKeydown"
                ></textarea>

                <div class="flex items-center justify-between gap-3 pl-2">
                  <span class="truncate text-[11px] text-slate-400">AI 生成内容仅供参考</span>
                  <button
                    type="button"
                    class="inline-flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-xl transition-all duration-200 active:scale-95 disabled:cursor-not-allowed disabled:active:scale-100"
                    :class="(sessionEnded || sending)
                      ? 'bg-slate-100 text-slate-300'
                      : (question.trim()
                        ? 'bg-sky-600 text-white shadow-[0_8px_18px_-10px_rgba(2,132,199,0.9)] hover:bg-sky-500'
                        : 'bg-slate-100 text-slate-400 hover:bg-slate-200')"
                    :disabled="sessionEnded || sending"
                    aria-label="发送"
                    title="发送"
                    @click="handleSend"
                  >
                    <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/></svg>
                  </button>
                </div>
              </div>
            </div>
          </footer>
        </section>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from '@/utils/toast.js'
import { endSession, insertSession, listSession, selectSessionBySessionId } from '@/api/chat/session.js'
import { listMessages } from '@/api/chat/message.js'
import { sendMessageStream } from '@/api/chat/messageStream.js'

const question = ref('')
const composerRef = ref(null)
const messageListRef = ref(null)
const historyQuery = ref('')
const desktopSidebar = ref(true)
const mobileSidebar = ref(false)
const sessions = ref([])
const currentSession = ref(null)
const listLoading = ref(false)
const listError = ref(false)
const creating = ref(false)
const messages = ref([])
const messageLoading = ref(false)
const messageError = ref(false)
const sending = ref(false)
//来源折叠状态: 按消息ID记录是否展开
const expandedSources = reactive({})
//时间刻度: 存在运行中步骤时定时推进, 让卡片耗时实时跳动
const nowTick = ref(Date.now())
//时间刻度定时器: 没有运行中步骤时停掉, 避免空转
let tickTimer = null

//会话已结束: 输入区与发送按钮禁用
const sessionEnded = computed(() => currentSession.value?.sessionStatus === 1)
//存在进行中的当前会话才允许结束(发送中不允许结束)
const canEndSession = computed(() => !!currentSession.value && !sessionEnded.value && !sending.value)
//流式占位气泡是否已出现: 出现后不再额外展示建连占位块
const hasStreamingPlaceholder = computed(() => messages.value.some((item) => item.streaming))
//是否存在运行中的工具步骤: 决定耗时计时器是否需要开启
const hasRunningStep = computed(() => messages.value.some(
  (item) => (item.steps || []).some((step) => step.state === 'running'),
))

//运行中步骤存在时每 200ms 推进一次时间刻度, 卡片耗时随真实等待时间跳动
watch(hasRunningStep, (running) => {
  clearInterval(tickTimer)
  tickTimer = null
  if (running) tickTimer = setInterval(() => { nowTick.value = Date.now() }, 200)
})

const suggestions = [
  '退款多久能到账？',
  '怎么申请售后维修？',
  '物流一直不更新怎么办？',
  '忘记登录密码怎么办？',
]

const focusComposer = () => nextTick(() => composerRef.value?.focus())

//会话列表时间展示: 当天显示时分, 其余显示月-日
const formatSessionTime = (value) => {
  if (!value) return ''
  //兼容 yyyy-MM-dd HH:mm:ss 在部分浏览器下的解析差异
  const date = new Date(String(value).replace(/-/g, '/'))
  if (Number.isNaN(date.getTime())) return ''
  const pad = (num) => String(num).padStart(2, '0')
  const now = new Date()
  const sameDay = date.getFullYear() === now.getFullYear()
    && date.getMonth() === now.getMonth()
    && date.getDate() === now.getDate()
  if (sameDay) return `${pad(date.getHours())}:${pad(date.getMinutes())}`
  return `${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
}

//消息列表滚动到底部: 切换会话与收到回答后调用
const scrollToBottom = () => nextTick(() => {
  const el = messageListRef.value
  if (el) el.scrollTop = el.scrollHeight
})

//来源引用解析: 兼容 JSON 字符串与数组, 解析失败按无来源处理
const parseSources = (raw) => {
  if (!raw) return []
  if (Array.isArray(raw)) return raw
  try {
    const parsed = JSON.parse(raw)
    return Array.isArray(parsed) ? parsed : []
  } catch {
    return []
  }
}

//来源展示文案: FAQ 显示"分类 · 问题", 文档块显示"文档名 第 N 块"
const sourceLabel = (source) => {
  if (source.sourceType === 'chunk') {
    return `${source.docName || '未知文档'} 第 ${source.chunkIndex || 0} 块`
  }
  return `${source.categoryName || '未分类'} · ${source.question || source.matchedText || '相关知识'}`
}

//相似度展示: 0~1 转百分比
const formatScore = (score) => `${Math.round(Number(score) * 100)}%`

//来源折叠开关
const toggleSources = (messageId) => {
  expandedSources[messageId] = !expandedSources[messageId]
}

//工具卡片配色: 运行中天空蓝, 完成中性灰, 失败玫红
const stepCardClass = (state) => {
  if (state === 'running') return 'border-sky-200 bg-sky-50/60'
  if (state === 'failed') return 'border-rose-200/80 bg-rose-50/50'
  return 'border-slate-200/80 bg-slate-50/60'
}

//最后一步的标识: 用于判断轨迹连接线是否还向下延伸
const lastStepStage = (message) => {
  const steps = message.steps || []
  return steps.length ? steps[steps.length - 1].stage : ''
}

//卡片耗时: 运行中用本地起点实时计算, 完成后用后端下发的耗时
const stepDuration = (step) => {
  if (step.state === 'running') {
    const elapsed = step.startedAt ? nowTick.value - step.startedAt : 0
    return `${(Math.max(0, elapsed) / 1000).toFixed(1)}s`
  }
  if (step.elapsedMs == null) return ''
  return step.elapsedMs >= 1000 ? `${(step.elapsedMs / 1000).toFixed(1)}s` : `${step.elapsedMs}ms`
}

//卡片明细展开开关: 展开态挂在步骤对象上, 气泡ID从临时值换成真实值时不会丢失
const toggleStep = (step) => {
  step.expanded = !step.expanded
}

//合并一条步骤事件: 同一步骤先 running 后 done, 按 stage 原位替换
const applyStepEvent = (placeholder, event) => {
  if (!placeholder.steps) placeholder.steps = []
  const index = placeholder.steps.findIndex((item) => item.stage === event.stage)
  const step = {
    stage: event.stage,
    state: event.state || 'running',
    title: event.title || '',
    tool: event.tool || event.stage,
    detail: event.detail || event.text || '',
    elapsedMs: event.elapsedMs,
    meta: event.meta || [],
    //本地起点: 运行中卡片据此实时跳动耗时, 完成后沿用同一记录避免耗时闪变
    startedAt: index >= 0 ? placeholder.steps[index].startedAt : Date.now(),
    //展开态沿用旧记录: running 时无明细不可展开, done 后展开的内容不应被后续事件收起
    expanded: index >= 0 ? Boolean(placeholder.steps[index].expanded) : false,
  }
  if (index >= 0) placeholder.steps[index] = step
  else placeholder.steps.push(step)
}

//收尾: 把仍停留在运行中的步骤统一改态, 避免卡片一直转圈
const markRunningSteps = (placeholder, state) => {
  if (!placeholder.steps || !placeholder.steps.length) return
  placeholder.steps = placeholder.steps.map((item) => (
    item.state === 'running' ? { ...item, state } : item
  ))
}

//查询指定会话的消息; 切换会话后丢弃过期响应, 避免消息串会话
const loadMessages = async (sessionId) => {
  messages.value = []
  Object.keys(expandedSources).forEach((key) => delete expandedSources[key])
  if (!sessionId) {
    messageLoading.value = false
    messageError.value = false
    return
  }
  messageLoading.value = true
  messageError.value = false
  try {
    const res = await listMessages(sessionId)
    //会话已切换: 当前请求结果作废
    if (!currentSession.value || currentSession.value.sessionId !== sessionId) return
    messages.value = res.data || []
    scrollToBottom()
  } catch {
    if (!currentSession.value || currentSession.value.sessionId !== sessionId) return
    messageError.value = true
  } finally {
    if (currentSession.value && currentSession.value.sessionId === sessionId) {
      messageLoading.value = false
    }
  }
}

//查询会话列表(标题可选筛选)
const loadSessions = async () => {
  listLoading.value = true
  listError.value = false
  try {
    const res = await listSession({
      pageNum: 1,
      pageSize: 50,
      sessionTitle: historyQuery.value.trim() || undefined,
    })
    sessions.value = res.rows || []
  } catch {
    //请求拦截器已 toast 具体错误, 这里只切换为失败态避免列表区空白
    sessions.value = []
    listError.value = true
  } finally {
    listLoading.value = false
  }
}

//新建或复用空白会话, 并选中返回的会话
const requestNewSession = async () => {
  const res = await insertSession()
  currentSession.value = res.data
  await loadSessions()
  return currentSession.value
}

const selectSession = (session) => {
  //发送中不允许切换会话, 避免思考占位与结果落到其它会话
  if (sending.value) return
  currentSession.value = session
  mobileSidebar.value = false
  loadMessages(session.sessionId)
}

const toggleSidebar = () => {
  if (window.innerWidth >= 1024) {
    desktopSidebar.value = !desktopSidebar.value
  } else {
    mobileSidebar.value = !mobileSidebar.value
  }
}

const startNewChat = async () => {
  if (creating.value || sending.value) return
  creating.value = true
  try {
    await requestNewSession()
    question.value = ''
    mobileSidebar.value = false
    await loadMessages(currentSession.value.sessionId)
    focusComposer()
  } catch {
    //接口异常已由请求拦截器提示
  } finally {
    creating.value = false
  }
}

const useSuggestion = (text) => {
  if (sending.value) return
  if (sessionEnded.value) {
    ElMessage.warning('该会话已结束，请新建对话')
    return
  }
  question.value = text
  focusComposer()
}

const clearQuestion = () => {
  question.value = ''
  focusComposer()
}

//结束当前会话: 二次确认后置为已结束并刷新详情与列表
const endCurrentSession = async () => {
  if (!canEndSession.value) return
  const target = currentSession.value
  try {
    await ElMessageBox.confirm('结束后该会话将不可继续发送消息，确定结束吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })
  } catch {
    return
  }
  try {
    await endSession(target.sessionId)
    ElMessage.success('会话已结束')
    const detail = await selectSessionBySessionId(target.sessionId)
    currentSession.value = detail.data
    await loadSessions()
  } catch {
    //接口异常已由请求拦截器提示
  }
}

const handleSend = async () => {
  if (sending.value) return
  const draft = question.value.trim()
  if (!draft) {
    ElMessage.warning('请输入咨询内容')
    return
  }
  if (sessionEnded.value) {
    ElMessage.warning('该会话已结束，请新建对话')
    return
  }
  sending.value = true
  question.value = ''
  //本轮两个临时气泡ID: local- 为客户本地气泡, stream- 为流式占位气泡
  const localUserId = 'local-' + Date.now()
  const streamId = 'stream-' + Date.now()
  //客户消息是否已落库(收到 user 事件): 决定失败时是否保留客户气泡
  let userPersisted = false
  //是否收到 done 事件: 未收到说明流被中断(既无结果也无错误事件)
  let finished = false
  let targetId = currentSession.value ? currentSession.value.sessionId : null
  try {
    //无当前会话时先新建(或复用空白)会话
    if (!currentSession.value) {
      await requestNewSession()
      targetId = currentSession.value.sessionId
    }
    //先追加本地客户气泡, 再追加流式占位气泡(工具调用卡片与逐字输出都由它承载)
    messages.value.push({ messageId: localUserId, role: 'user', content: draft })
    messages.value.push({ messageId: streamId, role: 'assistant', content: '', steps: [], streaming: true })
    scrollToBottom()
    await sendMessageStream({
      sessionId: targetId,
      content: draft,
      onEvent: (event) => {
        //发送期间切换了会话: 事件不再落到其它会话(切换入口已被 sending 拦截, 这里只做防御)
        if (!currentSession.value || currentSession.value.sessionId !== targetId) return
        const placeholderIndex = messages.value.findIndex((item) => item.messageId === streamId)
        if (event.type === 'user' && event.userMessage) {
          //客户消息已落库: 用真实记录原位替换本地气泡, 保证仍排在 AI 占位之前
          userPersisted = true
          const localIndex = messages.value.findIndex((item) => item.messageId === localUserId)
          if (localIndex >= 0) {
            messages.value.splice(localIndex, 1, event.userMessage)
          } else {
            messages.value.push(event.userMessage)
          }
        } else if (event.type === 'stage') {
          //工具步骤: 按 stage 归并到卡片列表, 同一步骤的 running/done 原位替换同一张卡片
          if (placeholderIndex >= 0) applyStepEvent(messages.value[placeholderIndex], event)
        } else if (event.type === 'delta') {
          //增量文本: 累加到正文; 生成工具仍在运行, 只刷新卡片摘要, 等 stage(done) 再置为完成
          if (placeholderIndex >= 0) {
            const placeholder = messages.value[placeholderIndex]
            placeholder.content += event.text || ''
            const generateStep = (placeholder.steps || []).find((item) => item.stage === 'generate')
            if (generateStep && generateStep.state === 'running') {
              generateStep.detail = `正在输出回答（${placeholder.content.length} 字）`
            }
          }
          scrollToBottom()
        } else if (event.type === 'done') {
          //最终事件: 用已落库的 AI 消息替换占位气泡, 并把本轮工具卡片挂到新记录上(仅本轮可见, 不落库)
          if (!event.aiMessage) throw new Error('AI 返回结果缺失，请重试')
          finished = true
          if (event.session) currentSession.value = event.session
          const placeholder = placeholderIndex >= 0 ? messages.value[placeholderIndex] : null
          if (placeholder) markRunningSteps(placeholder, 'done')
          const aiMessage = { ...event.aiMessage, steps: placeholder ? placeholder.steps || [] : [] }
          if (placeholderIndex >= 0) {
            messages.value.splice(placeholderIndex, 1, aiMessage)
          } else {
            messages.value.push(aiMessage)
          }
          scrollToBottom()
        } else if (event.type === 'error') {
          //交给外层 catch 统一收尾(保留卡片、标记失败、还原输入、提示原因)
          throw new Error(event.msg || '问答失败，请稍后重试')
        }
      },
    })
    //流正常结束却没有 done: 按连接中断处理, 避免占位气泡停留在生成态
    if (!finished) throw new Error('AI 问答服务连接中断，请重试')
  } catch (error) {
    //失败收尾: AI 占位气泡保留为失败态(已完成的工具卡片不丢), 客户消息未落库时移除本地气泡
    const placeholder = messages.value.find((item) => item.messageId === streamId)
    if (placeholder) {
      markRunningSteps(placeholder, 'failed')
      placeholder.streaming = false
      placeholder.failed = true
      placeholder.content = error && error.message ? error.message : '问答失败，请稍后重试'
    }
    if (!userPersisted) {
      messages.value = messages.value.filter((item) => !String(item.messageId).startsWith('local-'))
    }
    question.value = draft
    focusComposer()
    ElMessage.error(error && error.message ? error.message : '问答失败，请稍后重试')
  } finally {
    sending.value = false
  }
  //刷新会话列表(标题、最后消息时间、消息条数): 放到发送态释放之后, 刷新期间不会再出现建连占位
  if (finished) loadSessions()
}

const handleKeydown = (e) => {
  if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
    e.preventDefault()
    handleSend()
  }
}

//搜索防抖: 输入停顿 300ms 后查询, 回车立即查询
let searchTimer = null
watch(historyQuery, () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => loadSessions(), 300)
})

const onSearchEnter = () => {
  clearTimeout(searchTimer)
  loadSessions()
}

onMounted(async () => {
  await loadSessions()
  //首次进入自动选中最新一条进行中会话
  if (!currentSession.value) {
    const active = sessions.value.find((item) => item.sessionStatus === 0)
    if (active) currentSession.value = active
  }
  //选中会话后加载历史消息
  if (currentSession.value) await loadMessages(currentSession.value.sessionId)
})

onBeforeUnmount(() => {
  clearTimeout(searchTimer)
  clearInterval(tickTimer)
})
</script>

<style scoped>
/* 工作台入场 */
.console-in {
  animation: console-in 0.4s cubic-bezier(0.22, 0.61, 0.36, 1) both;
}
@keyframes console-in {
  from {
    opacity: 0;
    transform: translateY(10px) scale(0.995);
  }
  to {
    opacity: 1;
    transform: none;
  }
}

/* 空态内容延迟入场 */
.empty-in {
  animation: empty-in 0.45s ease-out 0.06s both;
}
@keyframes empty-in {
  from {
    opacity: 0;
    transform: translateY(12px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

/* 工具调用卡片: 入场轻微上滑 */
.step-card {
  animation: step-in 0.28s cubic-bezier(0.22, 0.61, 0.36, 1) both;
}
@keyframes step-in {
  from {
    opacity: 0;
    transform: translateY(6px);
  }
  to {
    opacity: 1;
    transform: none;
  }
}

/* 运行中状态点: 外圈呼吸光晕 */
.pulse-dot {
  position: relative;
}
.pulse-dot::after {
  content: '';
  position: absolute;
  inset: -3px;
  border-radius: 9999px;
  background: rgba(14, 165, 233, 0.25);
  animation: pulse-ring 1.4s ease-out infinite;
}
@keyframes pulse-ring {
  0% {
    transform: scale(0.6);
    opacity: 0.9;
  }
  100% {
    transform: scale(1.8);
    opacity: 0;
  }
}

/* 完成/失败图标: 轻微弹入 */
.check-pop {
  animation: check-pop 0.24s cubic-bezier(0.34, 1.56, 0.64, 1) both;
}
@keyframes check-pop {
  from {
    transform: scale(0.5);
    opacity: 0.4;
  }
  to {
    transform: scale(1);
    opacity: 1;
  }
}

/* 骨架条: 生成中的占位, 扫光提示仍在等待 */
.skeleton {
  position: relative;
  overflow: hidden;
  background: #e2e8f0;
}
.skeleton::after {
  content: '';
  position: absolute;
  inset: 0;
  transform: translateX(-100%);
  background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.75), transparent);
  animation: shimmer 1.4s infinite;
}
@keyframes shimmer {
  100% {
    transform: translateX(100%);
  }
}
</style>
