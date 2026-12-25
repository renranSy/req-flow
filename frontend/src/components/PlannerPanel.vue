<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, reactive, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  AlertCircle,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Copy,
  ExternalLink,
  Loader2,
  MessageSquarePlus,
  Play,
  Plus,
  RefreshCw,
  RotateCcw,
  Send,
  Settings2,
  Square,
  Terminal,
  Trash2,
  X,
} from 'lucide-vue-next'
import { api, IS_DEMO_MODE } from '@/api/client'
import MarkdownView from '@/components/MarkdownView.vue'
import { useWorkspaceStore } from '@/stores/workspace'
import type { FlowDraft, PlannerMessage } from '@/types/reqflow'

const emit = defineEmits<{
  openPiConfig: []
  playActiveFlow: []
}>()

const store = useWorkspaceStore()
const promptText = ref('')
const listRef = ref<HTMLDivElement | null>(null)
const expandedFlows = reactive<Record<string, boolean>>({})
const nowTick = ref(Date.now())

let abortController: AbortController | null = null
let tickTimer: number | null = null

const targetModeOptions = [
  { label: '调整当前流程', value: 'refine' },
  { label: '新建流程', value: 'create' },
]

const refineQuickPrompts = [
  '把当前流程精简到 10 步以内，保留最核心的演示路径',
  '把每一步的讲解备注改得更口语化，适合评审会直接照着讲',
  '检查当前流程是否缺少异常或边界场景，并补充对应步骤',
]

const genericCreatePrompts = [
  '结合当前原型与需求文档，规划一条核心主流程演示',
  '规划一条包含表单填写、提交反馈与结果核验的完整交互流程',
  '检查当前原型是否遗漏需求文档中的异常或边界分支，并生成建议演示流',
]

const isRefineMode = computed(
  () => store.plannerTargetMode === 'refine' && Boolean(store.activeFlow),
)

const activeQuickPrompts = computed(() => {
  if (isRefineMode.value) return refineQuickPrompts
  return store.suggestedPrompts.length > 0 ? store.suggestedPrompts : genericCreatePrompts
})

const inputPlaceholder = computed(() => {
  if (store.citedStep) {
    return `针对第 ${store.citedStep.index + 1} 步输入修改要求...`
  }
  if (isRefineMode.value && store.activeFlow) {
    return `直接描述对「${store.activeFlow.name}」的调整要求...`
  }
  return '描述你想演示的新业务流程...'
})

function startTicker() {
  stopTicker()
  nowTick.value = Date.now()
  tickTimer = window.setInterval(() => {
    nowTick.value = Date.now()
  }, 120)
}

function stopTicker() {
  if (tickTimer !== null) {
    window.clearInterval(tickTimer)
    tickTimer = null
  }
}

function formatSeconds(ms?: number): string {
  if (!ms || ms < 0) return '0.0s'
  return `${(ms / 1000).toFixed(1)}s`
}

function liveElapsed(msg: PlannerMessage): string {
  if (msg.streaming && msg.startedAt) {
    return formatSeconds(nowTick.value - msg.startedAt)
  }
  return formatSeconds(msg.elapsedMs)
}

function formatToolLabel(name: string): string {
  if (name === 'submit_flow_script') return '生成并核验操作步骤'
  if (name === 'read') return '查阅原型与需求文档'
  if (name === 'grep' || name === 'find' || name === 'ls') return '检索需求上下文'
  if (name.startsWith('mcp__')) return `查询 ${name.replace(/^mcp__/, '').replace(/__/g, ' / ')}`
  return name
}

function visibleSteps(msg: PlannerMessage) {
  const steps = msg.plannedFlow?.steps ?? []
  if (expandedFlows[msg.id] || steps.length <= 8) return steps
  return steps.slice(0, 8)
}

function getRefineSummary(msg: PlannerMessage): string {
  const nextCount = msg.plannedFlow?.steps.length ?? 0
  if (msg.targetMode === 'refine' && store.activeFlow) {
    const prevCount = store.activeFlow.steps.length
    if (prevCount !== nextCount) {
      return `${prevCount} → ${nextCount} 步`
    }
    return `共 ${nextCount} 步`
  }
  return `${nextCount} 步`
}

function scrollToBottom() {
  void nextTick(() => {
    if (listRef.value) {
      listRef.value.scrollTop = listRef.value.scrollHeight
    }
  })
}

async function handleSelectSession(sessionId: string) {
  if (!sessionId || store.isPlanning) return
  await store.selectSession(sessionId)
  scrollToBottom()
}

async function handleCreateSession() {
  if (store.isPlanning) return
  await store.createNewSession()
}

async function handleDeleteCurrentSession() {
  if (!store.activeSessionId || store.isPlanning) return
  try {
    await ElMessageBox.confirm('确认删除当前会话及其对话记录吗？', '删除会话', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning',
    })
    await store.deleteSession(store.activeSessionId)
    ElMessage.success('已删除会话')
  } catch {
    // cancelled
  }
}

async function sendPrompt(customPrompt?: string) {
  const instruction = (customPrompt ?? promptText.value).trim()
  if (!instruction || !store.activeProject || store.isPlanning) return

  const mode = isRefineMode.value ? 'refine' : 'create'
  const targetFlowId = mode === 'refine' ? store.activeFlow?.id ?? null : null
  const focusStep =
    mode === 'refine' && store.citedStep && store.citedStep.flowId === targetFlowId
      ? store.citedStep
      : null

  promptText.value = ''
  store.clearCitedStep()

  const startedAt = Date.now()
  const userMsg: PlannerMessage = {
    id: `msg_${startedAt}_u`,
    role: 'user',
    content: instruction,
    targetMode: mode,
    targetFlowId,
    focusStepIndex: focusStep?.index ?? null,
    focusStepTitle: focusStep?.title ?? null,
    createdAt: new Date(startedAt).toISOString(),
  }
  const assistantMsg: PlannerMessage = {
    id: `msg_${startedAt}_a`,
    role: 'assistant',
    content: '',
    targetMode: mode,
    targetFlowId,
    focusStepIndex: focusStep?.index ?? null,
    focusStepTitle: focusStep?.title ?? null,
    statusText: mode === 'refine' ? '正在分析调整要求...' : '正在准备演示规划...',
    streaming: true,
    startedAt,
    elapsedMs: 0,
    toolRuns: [],
    plannedFlow: null,
    createdAt: new Date(startedAt).toISOString(),
  }

  store.plannerMessages.push(userMsg, assistantMsg)
  store.isPlanning = true
  startTicker()
  scrollToBottom()

  abortController = new AbortController()
  const targetRef = store.plannerMessages[store.plannerMessages.length - 1]

  try {
    await api.streamPiPlan(
      store.activeProject.id,
      {
        instruction,
        sessionId: store.activeSessionId,
        targetMode: mode,
        targetFlowId,
        focusStepIndex: focusStep?.index ?? null,
        domElements: store.domElements,
        includeMcpIds: store.mcpServers.filter((s) => s.enabled).map((s) => s.id),
      },
      {
        onSession(data) {
          store.activeSessionId = data.sessionId
          void store.refreshSessions()
        },
        onStatus(data) {
          if (targetRef) targetRef.statusText = data.message
          scrollToBottom()
        },
        onToken(delta) {
          if (targetRef) {
            targetRef.content += delta
            if (targetRef.content.trim().length > 0) {
              targetRef.statusText = ''
            }
          }
          scrollToBottom()
        },
        onTool(data) {
          if (!targetRef) return
          const runs = targetRef.toolRuns ?? []
          if (data.status === 'start') {
            runs.push({
              id: `tr_${Date.now()}_${runs.length}`,
              name: data.name,
              status: 'running',
              startedAt: Date.now(),
            })
            targetRef.toolRuns = [...runs]
            targetRef.statusText =
              data.name === 'submit_flow_script'
                ? '正在核验操作步骤...'
                : `正在${formatToolLabel(data.name)}...`
          } else {
            const openIdx = [...runs]
              .reverse()
              .findIndex((r) => r.name === data.name && r.status === 'running')
            if (openIdx !== -1) {
              const realIdx = runs.length - 1 - openIdx
              const item = runs[realIdx]
              if (item) {
                item.status = data.status === 'error' ? 'error' : 'done'
                item.durationMs = Date.now() - item.startedAt
                targetRef.toolRuns = [...runs]
              }
            }
            if (data.name === 'submit_flow_script' && data.status === 'error') {
              targetRef.statusText = '正在微调步骤以确保准确回放...'
            } else if (data.name === 'submit_flow_script' && data.status === 'end') {
              targetRef.statusText = '步骤已就绪，正在整理总结说明...'
            } else if (data.status === 'end') {
              targetRef.statusText = '正在结合原型信息规划步骤...'
            }
          }
          scrollToBottom()
        },
        onFlow(flow) {
          if (targetRef) targetRef.plannedFlow = flow
          scrollToBottom()
        },
        onError(message) {
          if (targetRef) {
            targetRef.statusText = ''
            targetRef.error = message
          }
          scrollToBottom()
        },
        onDone(data) {
          if (targetRef) {
            targetRef.statusText = ''
            if (!targetRef.content && data.text) targetRef.content = data.text
          }
          scrollToBottom()
        },
      },
      abortController.signal,
    )
  } catch (err) {
    if ((err as Error).name !== 'AbortError' && targetRef) {
      targetRef.statusText = ''
      targetRef.error = err instanceof Error ? err.message : String(err)
    }
  } finally {
    if (targetRef) {
      targetRef.streaming = false
      targetRef.elapsedMs = Date.now() - startedAt
      for (const r of targetRef.toolRuns ?? []) {
        if (r.status === 'running') {
          r.status = 'done'
          r.durationMs = Date.now() - r.startedAt
        }
      }
    }
    store.isPlanning = false
    stopTicker()
    abortController = null
    await store.refreshSessions()
  }
}

function stopPlanning() {
  abortController?.abort()
  store.isPlanning = false
  stopTicker()
}

async function applyToCurrentFlow(draft: FlowDraft, autoPlay: boolean) {
  const ok = await store.applyDraftToActiveFlow(draft)
  if (!ok) {
    await saveAsNewFlow(draft, autoPlay)
    return
  }
  ElMessage.success(`已更新当前流程（共 ${draft.steps.length} 步），上方可随时撤销`)
  if (autoPlay) {
    setTimeout(() => emit('playActiveFlow'), 180)
  }
}

async function saveAsNewFlow(draft: FlowDraft, autoPlay: boolean) {
  const created = await store.createFlow(draft)
  if (!created) return
  store.rightTab = 'steps'
  ElMessage.success(`已保存为新流程「${created.name}」（共 ${created.steps.length} 步）`)
  if (autoPlay) {
    setTimeout(() => emit('playActiveFlow'), 180)
  }
}

async function handleUndoApply() {
  const ok = await store.undoLastFlowApply()
  if (ok) {
    ElMessage.success('已撤销上次流程修改')
  }
}

watch(
  () => store.activeFlowId,
  (id) => {
    if (!id) store.plannerTargetMode = 'create'
  },
)

const demoLocalCommands = `git clone https://github.com/renranSy/req-flow.git
cd req-flow/backend && uv sync
cd pi-runtime && pnpm install
cd ../../frontend && pnpm install`

async function copyLocalCommands() {
  try {
    await navigator.clipboard.writeText(demoLocalCommands)
    ElMessage.success('已复制本地启动命令')
  } catch {
    ElMessage.info('请手动选中复制命令')
  }
}

onBeforeUnmount(() => {
  stopTicker()
})
</script>

<template>
  <!-- Static GitHub Pages Demo Mode Guide -->
  <div v-if="IS_DEMO_MODE" class="flex h-full flex-col overflow-y-auto p-4 space-y-4">
    <div class="rounded-lg border border-[var(--rf-border)] bg-[var(--rf-canvas)] p-3.5 space-y-2">
      <div class="flex items-center gap-1.5 text-xs font-semibold text-[var(--rf-ink)]">
        <Terminal :size="14" />
        <span>当前为静态在线演示版</span>
      </div>
      <p class="text-xs leading-relaxed text-[var(--rf-ink-secondary)]">
        你现在可以直接在浏览器中体验 <strong>虚拟鼠标回放、暂停接管原型、上一步回退、手动录制、上传本地 HTML 原型</strong> 以及 <strong>导出独立演示 HTML</strong>（数据仅保存在当前浏览器本地）。
      </p>
    </div>

    <div class="rounded-lg border border-[var(--rf-border)] bg-white p-3.5 space-y-3">
      <div class="text-xs font-semibold text-[var(--rf-ink)]">
        开启完整对话规划与通用 MCP
      </div>
      <p class="text-xs leading-relaxed text-[var(--rf-ink-secondary)]">
        对话式流程规划、增量微调与通用 MCP 工具调用依赖项目内置的本地 Pi 运行时与 FastAPI 后端，克隆后本地启动即可使用：
      </p>
      <pre class="font-mono-num overflow-x-auto rounded-md border border-[var(--rf-border)] bg-[var(--rf-canvas)] p-2.5 text-[11px] leading-relaxed text-[var(--rf-ink)]">{{ demoLocalCommands }}</pre>
      <div class="flex items-center gap-2">
        <el-button size="small" class="flex-1" @click="copyLocalCommands">
          <Copy :size="12" class="mr-1" />
          <span>复制命令</span>
        </el-button>
        <a
          href="https://github.com/renranSy/req-flow"
          target="_blank"
          rel="noopener noreferrer"
          class="flex-1"
        >
          <el-button type="primary" size="small" class="!w-full">
            <ExternalLink :size="12" class="mr-1" />
            <span>查看仓库</span>
          </el-button>
        </a>
      </div>
    </div>
  </div>

  <div v-else class="flex h-full flex-col overflow-hidden">
    <!-- Session Switcher Header -->
    <div
      class="flex h-10 shrink-0 items-center justify-between gap-1.5 border-b border-[var(--rf-border)] bg-[var(--rf-canvas)]/70 px-2.5"
    >
      <el-select
        :model-value="store.activeSessionId ?? ''"
        size="small"
        placeholder="新会话"
        fit-input-width
        popper-class="rf-session-popper"
        :disabled="store.isPlanning || store.sessions.length === 0"
        class="flex-1 min-w-0"
        @change="(val: string) => handleSelectSession(val)"
      >
        <el-option
          v-for="s in store.sessions"
          :key="s.id"
          :label="s.title"
          :value="s.id"
        >
          <div class="flex w-full items-center justify-between gap-2 leading-none">
            <span class="truncate">{{ s.title }}</span>
            <span
              v-if="s.messageCount > 0"
              class="font-mono-num shrink-0 text-[10px] font-normal text-[var(--rf-ink-muted)]"
            >
              {{ s.messageCount }} 条
            </span>
          </div>
        </el-option>
      </el-select>

      <div class="flex shrink-0 items-center gap-0.5">
        <el-tooltip content="新建会话" placement="bottom" :show-after="350">
          <el-button
            text
            size="small"
            :disabled="store.isPlanning"
            class="rf-icon-btn"
            @click="handleCreateSession"
          >
            <MessageSquarePlus :size="14" />
          </el-button>
        </el-tooltip>

        <el-tooltip
          v-if="store.activeSessionId"
          content="删除当前会话"
          placement="bottom"
          :show-after="350"
        >
          <el-button
            text
            size="small"
            :disabled="store.isPlanning"
            class="rf-icon-btn rf-icon-btn-danger"
            @click="handleDeleteCurrentSession"
          >
            <Trash2 :size="13" />
          </el-button>
        </el-tooltip>
      </div>
    </div>

    <!-- Undo Bar (shown only immediately after applying an AI refinement) -->
    <div
      v-if="store.lastFlowUndoSnapshot"
      class="flex shrink-0 items-center justify-between gap-2 border-b border-green-200 bg-[var(--rf-success-soft)] px-3 py-1.5 text-xs text-[var(--rf-success)]"
    >
      <span class="truncate">已应用修改到当前流程</span>
      <div class="flex shrink-0 items-center gap-1.5">
        <el-button link size="small" class="rf-link-accent" @click="handleUndoApply">
          <RotateCcw :size="11" class="mr-1" />
          <span>撤销</span>
        </el-button>
        <el-button
          text
          size="small"
          class="rf-icon-btn !w-5 !h-5"
          @click="store.lastFlowUndoSnapshot = null"
        >
          <X :size="11" />
        </el-button>
      </div>
    </div>

    <!-- Engine Status Notice (only when unconfigured) -->
    <div
      v-if="store.piStatus && !store.piStatus.available"
      class="shrink-0 border-b border-amber-200 bg-[var(--rf-warn-soft)] px-3 py-2.5 text-xs text-[var(--rf-warn)]"
    >
      <div class="flex items-start justify-between gap-2">
        <div class="flex items-start gap-1.5">
          <AlertCircle :size="14" class="mt-0.5 shrink-0" />
          <div class="leading-relaxed">
            <div class="font-medium">尚未配置模型参数</div>
            <div class="mt-0.5 text-[11px] opacity-90 line-clamp-2">
              {{ store.piStatus.error }}
            </div>
          </div>
        </div>
        <el-button size="small" class="shrink-0" @click="emit('openPiConfig')">
          <Settings2 :size="12" class="mr-1" />
          <span>去配置</span>
        </el-button>
      </div>
    </div>

    <!-- Conversation Area -->
    <div ref="listRef" class="flex-1 overflow-y-auto p-3 space-y-3">
      <div v-if="store.plannerMessages.length === 0" class="space-y-3 pt-1">
        <p class="text-xs leading-relaxed text-[var(--rf-ink-secondary)]">
          {{
            isRefineMode && store.activeFlow
              ? `当前已关联「${store.activeFlow.name}」，可直接对话增删步骤、润色讲解词或精简路径。`
              : '用自然语言描述你想演示的业务路径，系统会结合当前原型与需求文档生成可直接回放的操作流程。'
          }}
        </p>

        <div class="space-y-1.5">
          <div
            v-if="!isRefineMode"
            class="flex items-center justify-between text-[11px] text-[var(--rf-ink-muted)]"
          >
            <span>{{ store.loadingSuggestions ? '正在结合当前原型生成推荐...' : '推荐演示路径' }}</span>
            <el-tooltip content="重新生成推荐" placement="top" :show-after="350">
              <el-button
                text
                size="small"
                :disabled="store.loadingSuggestions"
                class="rf-icon-btn !w-5 !h-5"
                @click="store.loadProjectSuggestions(true)"
              >
                <RefreshCw
                  :size="11"
                  :class="{ 'animate-spin': store.loadingSuggestions }"
                />
              </el-button>
            </el-tooltip>
          </div>

          <template v-if="!isRefineMode && store.loadingSuggestions">
            <div
              v-for="n in 3"
              :key="n"
              class="space-y-1.5 rounded-md border border-[var(--rf-border)] bg-[var(--rf-canvas)]/50 px-3 py-2.5"
            >
              <div class="rf-skeleton-line w-11/12" />
              <div class="rf-skeleton-line w-2/3" />
            </div>
          </template>

          <template v-else>
            <button
              v-for="q in activeQuickPrompts"
              :key="q"
              type="button"
              class="block w-full rounded-md border border-[var(--rf-border)] bg-[var(--rf-canvas)]/60 px-3 py-2 text-left text-xs leading-relaxed text-[var(--rf-ink-secondary)] transition-colors hover:border-[var(--rf-border-strong)] hover:bg-white hover:text-[var(--rf-ink)] cursor-pointer"
              @click="sendPrompt(q)"
            >
              {{ q }}
            </button>
          </template>
        </div>
      </div>

      <TransitionGroup name="rf-msg-fade" tag="div" class="space-y-3">
        <div v-for="msg in store.plannerMessages" :key="msg.id" class="space-y-2">
          <!-- User bubble -->
          <div v-if="msg.role === 'user'" class="ml-8 space-y-1">
            <div
              v-if="msg.focusStepTitle"
              class="text-right text-[10px] text-[var(--rf-ink-muted)]"
            >
              针对第 {{ (msg.focusStepIndex ?? 0) + 1 }} 步 · {{ msg.focusStepTitle }}
            </div>
            <div class="rounded-lg bg-[var(--rf-ink)] px-3 py-2 text-xs leading-relaxed text-white">
              {{ msg.content }}
            </div>
          </div>

          <!-- Assistant card -->
          <div
            v-else
            class="overflow-hidden rounded-lg border bg-white transition-colors"
            :class="
              msg.streaming
                ? 'border-[var(--rf-border-strong)] shadow-2xs'
                : 'border-[var(--rf-border)]'
            "
          >
            <!-- Live progress bar & status strip: shown ONLY while actively streaming -->
            <template v-if="msg.streaming">
              <div class="rf-indeterminate-bar" />
              <div
                class="flex items-center justify-between border-b border-[var(--rf-border)] bg-[var(--rf-canvas)]/70 px-3 py-1.5 text-[11px]"
              >
                <div class="flex items-center gap-1.5 min-w-0">
                  <Loader2 :size="12" class="shrink-0 animate-spin text-[var(--rf-ink)]" />
                  <span class="truncate font-medium text-[var(--rf-ink-secondary)]">
                    {{ msg.statusText || '正在整理演示说明...' }}
                  </span>
                </div>
                <span class="font-mono-num shrink-0 text-[10px] text-[var(--rf-ink-muted)]">
                  {{ liveElapsed(msg) }}
                </span>
              </div>
            </template>

            <div class="p-3 space-y-2.5">
              <!-- Error Box -->
              <div
                v-if="msg.error"
                class="rounded-md border border-red-200 bg-[var(--rf-record-soft)] p-2.5 text-[11px] leading-relaxed text-[var(--rf-record)]"
              >
                {{ msg.error }}
              </div>

              <!-- Skeleton shimmer before first visible text token arrives -->
              <div
                v-if="msg.streaming && !msg.content.trim() && !msg.error"
                class="space-y-2 py-1"
              >
                <div class="rf-skeleton-line w-11/12" />
                <div class="rf-skeleton-line w-4/5" />
                <div class="rf-skeleton-line w-3/5" />
              </div>

              <!-- Rendered Markdown Content -->
              <MarkdownView
                v-if="msg.content.trim()"
                :content="msg.content"
                :streaming="Boolean(msg.streaming)"
              />

              <!-- Structured Planned / Refined Flow Card -->
              <Transition name="rf-card-rise">
                <div
                  v-if="msg.plannedFlow"
                  class="rounded-md border border-[var(--rf-border-strong)] bg-[var(--rf-canvas)] p-2.5"
                >
                  <div class="flex items-center justify-between gap-2">
                    <div class="flex items-center gap-1.5 font-semibold text-xs text-[var(--rf-ink)] min-w-0">
                      <CheckCircle2 :size="14" class="shrink-0 text-[var(--rf-success)]" />
                      <span class="truncate">{{ msg.plannedFlow.name }}</span>
                    </div>
                    <span class="font-mono-num shrink-0 text-[11px] text-[var(--rf-ink-muted)]">
                      {{ getRefineSummary(msg) }}
                    </span>
                  </div>

                  <ol class="mt-2 space-y-1 border-t border-[var(--rf-border)] pt-2">
                    <li
                      v-for="(s, idx) in visibleSteps(msg)"
                      :key="s.id || idx"
                      class="flex items-baseline gap-1.5 text-[11px] text-[var(--rf-ink-secondary)]"
                    >
                      <span class="font-mono-num text-[10px] text-[var(--rf-ink-muted)]">
                        {{ String(idx + 1).padStart(2, '0') }}
                      </span>
                      <span class="truncate">{{ s.title }}</span>
                    </li>
                  </ol>

                  <el-button
                    v-if="msg.plannedFlow.steps.length > 8"
                    link
                    size="small"
                    class="mt-1.5"
                    @click="expandedFlows[msg.id] = !expandedFlows[msg.id]"
                  >
                    <ChevronUp v-if="expandedFlows[msg.id]" :size="12" class="mr-1" />
                    <ChevronDown v-else :size="12" class="mr-1" />
                    <span>
                      {{
                        expandedFlows[msg.id]
                          ? '收起步骤预览'
                          : `展开剩余 ${msg.plannedFlow.steps.length - 8} 步`
                      }}
                    </span>
                  </el-button>

                  <!-- Refine mode actions vs Create mode actions -->
                  <div
                    v-if="msg.targetMode === 'refine' && store.activeFlow"
                    class="mt-2.5 flex items-center gap-2"
                  >
                    <el-button
                      type="primary"
                      size="small"
                      class="flex-1"
                      @click="applyToCurrentFlow(msg.plannedFlow, false)"
                    >
                      <Check :size="12" class="mr-1" />
                      <span>应用到当前流程</span>
                    </el-button>
                    <el-button
                      size="small"
                      class="!ml-0"
                      @click="saveAsNewFlow(msg.plannedFlow, false)"
                    >
                      <Plus :size="12" class="mr-1" />
                      <span>另存为新流程</span>
                    </el-button>
                  </div>

                  <div v-else class="mt-2.5 flex items-center gap-2">
                    <el-button
                      type="primary"
                      size="small"
                      class="flex-1"
                      @click="saveAsNewFlow(msg.plannedFlow, false)"
                    >
                      <Plus :size="12" class="mr-1" />
                      <span>保存为流程剧本</span>
                    </el-button>
                    <el-button
                      size="small"
                      class="!ml-0"
                      @click="saveAsNewFlow(msg.plannedFlow, true)"
                    >
                      <Play :size="11" class="mr-1" />
                      <span>保存并播放</span>
                    </el-button>
                  </div>
                </div>
              </Transition>
            </div>
          </div>
        </div>
      </TransitionGroup>
    </div>

    <!-- Prompt Composer Footer -->
    <div class="shrink-0 space-y-2 border-t border-[var(--rf-border)] bg-[var(--rf-surface)] p-2.5">
      <!-- Cited Step Pill (only when user clicked "对话调整此步骤") -->
      <div
        v-if="store.citedStep"
        class="flex items-center justify-between gap-2 rounded-md border border-[var(--rf-border-strong)] bg-[var(--rf-canvas)] px-2.5 py-1 text-[11px] text-[var(--rf-ink-secondary)]"
      >
        <span class="truncate">
          针对第 {{ store.citedStep.index + 1 }} 步：{{ store.citedStep.title }}
        </span>
        <el-button
          text
          size="small"
          class="rf-icon-btn !w-5 !h-5 shrink-0"
          @click="store.clearCitedStep()"
        >
          <X :size="11" />
        </el-button>
      </div>

      <div
        class="rounded-lg border border-[var(--rf-border-strong)] bg-[var(--rf-canvas)] p-2 transition-colors focus-within:border-[var(--rf-ink)] focus-within:bg-white"
      >
        <el-input
          v-model="promptText"
          type="textarea"
          :autosize="{ minRows: 2, maxRows: 5 }"
          resize="none"
          :placeholder="inputPlaceholder"
          class="rf-chat-input"
          @keydown.enter.exact.prevent="sendPrompt()"
        />

        <div class="mt-1.5 flex items-center justify-between gap-2">
          <el-segmented
            v-if="store.activeFlow"
            v-model="store.plannerTargetMode"
            :options="targetModeOptions"
            size="small"
            class="rf-segmented rf-segmented-compact"
          />
          <span v-else />

          <el-button
            v-if="store.isPlanning"
            type="danger"
            size="small"
            @click="stopPlanning"
          >
            <Square :size="11" fill="currentColor" class="mr-1" />
            <span>停止</span>
          </el-button>
          <el-button
            v-else
            type="primary"
            size="small"
            :disabled="!promptText.trim()"
            @click="sendPrompt()"
          >
            <Send :size="12" class="mr-1" />
            <span>{{ isRefineMode ? '发送调整' : '规划流程' }}</span>
          </el-button>
        </div>
      </div>
    </div>
  </div>
</template>
