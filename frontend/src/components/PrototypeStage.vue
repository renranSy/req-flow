<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import {
  ChevronLeft,
  ChevronRight,
  Circle,
  MessageSquareText,
  Monitor,
  Pause,
  Play,
  RotateCcw,
  Smartphone,
  Square,
  Tablet,
} from 'lucide-vue-next'
import { injectBridgeIntoHtml } from '@/bridge/prototypeBridge'
import { useWorkspaceStore } from '@/stores/workspace'
import type { DomElementInfo, ElementLocator, FlowStep } from '@/types/reqflow'

const store = useWorkspaceStore()

const iframeRef = ref<HTMLIFrameElement | null>(null)
const iframeKey = ref(0)
const isRunningStep = ref(false)
const lastStageHint = ref('')

let playTimer: number | null = null
let runGeneration = 0
let readyWaiters: Array<() => void> = []
const pendingStepRequests = new Map<
  string,
  { resolve: (res: { ok: boolean; error?: string }) => void }
>()

const iframeSrcdoc = computed(() =>
  injectBridgeIntoHtml(store.activeProject?.prototypeHtml ?? ''),
)

const stageMaxWidth = computed(() => {
  if (store.viewportSize === 'mobile') return '390px'
  if (store.viewportSize === 'tablet') return '768px'
  return '100%'
})

const viewportOptions = [
  { label: '桌面端', value: 'desktop' },
  { label: '平板 (768px)', value: 'tablet' },
  { label: '移动端 (390px)', value: 'mobile' },
]

const speedOptions = [
  { label: '0.75x', value: 0.75 },
  { label: '1x', value: 1 },
  { label: '1.5x', value: 1.5 },
]

const activeStep = computed<FlowStep | null>(() => {
  if (store.currentStepIndex < 0) return null
  return store.activeSteps[store.currentStepIndex] ?? null
})

function toCloneable<T>(value: T): T {
  if (value === undefined) return value
  return JSON.parse(JSON.stringify(value)) as T
}

function postToBridge(type: string, payload?: unknown) {
  const win = iframeRef.value?.contentWindow
  if (!win) return
  win.postMessage({ source: 'reqflow-host', type, payload: toCloneable(payload) }, '*')
}

function clearPlayTimer() {
  if (playTimer !== null) {
    window.clearTimeout(playTimer)
    playTimer = null
  }
}

function waitForIframeReady(timeoutMs = 3500): Promise<void> {
  return new Promise((resolve) => {
    let settled = false
    const done = () => {
      if (settled) return
      settled = true
      resolve()
    }
    readyWaiters.push(done)
    window.setTimeout(done, timeoutMs)
  })
}

async function resetPrototypeFrame(): Promise<void> {
  clearPlayTimer()
  runGeneration++
  isRunningStep.value = false
  pendingStepRequests.clear()
  const readyPromise = waitForIframeReady()
  iframeKey.value++
  await readyPromise
  postToBridge('SET_SHOW_CALLOUT', { enabled: store.showCallout })
  postToBridge('SET_RECORDING', { enabled: store.isRecording })
}

function execStepInBridge(
  step: FlowStep,
  stepIndex: number,
  silent: boolean,
): Promise<{ ok: boolean; error?: string }> {
  return new Promise((resolve) => {
    const requestId = `req_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`
    pendingStepRequests.set(requestId, { resolve })
    try {
      postToBridge('EXEC_STEP', {
        requestId,
        step,
        stepIndex,
        silent,
        speed: store.playbackSpeed,
      })
    } catch (err) {
      pendingStepRequests.delete(requestId)
      resolve({ ok: false, error: err instanceof Error ? err.message : String(err) })
      return
    }
    window.setTimeout(() => {
      if (pendingStepRequests.has(requestId)) {
        pendingStepRequests.delete(requestId)
        resolve({ ok: false, error: '执行超时，请点击重置后重试' })
      }
    }, 8000)
  })
}

async function playSingleStep(index: number, autoContinue: boolean) {
  const steps = store.activeSteps
  if (index < 0 || index >= steps.length) {
    store.playbackStatus = 'idle'
    return
  }

  const gen = ++runGeneration
  const step = steps[index]
  if (!step) return

  isRunningStep.value = true
  store.currentStepIndex = index
  lastStageHint.value = ''

  const res = await execStepInBridge(step, index, false)
  if (gen !== runGeneration) return
  isRunningStep.value = false

  if (!res.ok) {
    store.playbackStatus = 'paused'
    lastStageHint.value = res.error ?? '未能定位到页面元素'
    ElMessage.warning(lastStageHint.value)
    return
  }

  if (autoContinue && store.playbackStatus === 'playing') {
    if (index + 1 < steps.length) {
      const waitMs = Math.max(250, Math.round((step.delayMs || 900) / store.playbackSpeed))
      clearPlayTimer()
      playTimer = window.setTimeout(() => {
        if (store.playbackStatus === 'playing' && gen === runGeneration) {
          void playSingleStep(index + 1, true)
        }
      }, waitMs)
    } else {
      store.playbackStatus = 'idle'
      lastStageHint.value = '流程演示已完成'
    }
  }
}

/**
 * Deterministic jump / step-back: reloads iframe and fast-forwards 0..targetIndex-1 silently,
 * then animates targetIndex cleanly.
 */
async function jumpToStep(targetIndex: number) {
  const steps = store.activeSteps
  if (steps.length === 0) return

  clearPlayTimer()
  store.playbackStatus = 'paused'
  store.isRecording = false

  if (targetIndex < 0) {
    await resetPrototypeFrame()
    store.currentStepIndex = -1
    lastStageHint.value = '原型已重置到初始状态'
    return
  }

  const clamped = Math.min(targetIndex, steps.length - 1)
  await resetPrototypeFrame()
  const gen = ++runGeneration
  isRunningStep.value = true

  for (let i = 0; i < clamped; i++) {
    const s = steps[i]
    if (!s) continue
    const res = await execStepInBridge(s, i, true)
    if (gen !== runGeneration) return
    if (!res.ok) {
      isRunningStep.value = false
      store.currentStepIndex = i
      lastStageHint.value = `快进至第 ${i + 1} 步失败：${res.error ?? ''}`
      ElMessage.warning(lastStageHint.value)
      return
    }
  }

  isRunningStep.value = false
  await playSingleStep(clamped, false)
}

async function handlePlayPause() {
  if (store.activeSteps.length === 0) {
    ElMessage.info('当前流程暂无步骤，可先点击「录制」或在右侧用 Pi 规划流程')
    return
  }
  if (store.isRecording) {
    toggleRecording()
  }

  if (store.playbackStatus === 'playing') {
    clearPlayTimer()
    runGeneration++
    isRunningStep.value = false
    store.playbackStatus = 'paused'
    postToBridge('HIDE_OVERLAYS')
    lastStageHint.value = '已暂停 · 可直接在原型中自由点击答疑，再点继续播放'
    return
  }

  // Starting or resuming
  let nextIdx = store.currentStepIndex + 1
  if (nextIdx >= store.activeSteps.length) {
    await resetPrototypeFrame()
    nextIdx = 0
  }
  store.playbackStatus = 'playing'
  await playSingleStep(nextIdx, true)
}

async function handleNextStep() {
  if (store.activeSteps.length === 0 || isRunningStep.value) return
  if (store.isRecording) toggleRecording()
  clearPlayTimer()
  store.playbackStatus = 'paused'
  const nextIdx = store.currentStepIndex + 1
  if (nextIdx >= store.activeSteps.length) {
    ElMessage.info('已经是最后一步，点击重置可重新演示')
    return
  }
  await playSingleStep(nextIdx, false)
}

async function handlePrevStep() {
  if (store.activeSteps.length === 0 || isRunningStep.value) return
  if (store.isRecording) toggleRecording()
  await jumpToStep(store.currentStepIndex - 1)
}

async function handleReset() {
  store.playbackStatus = 'idle'
  store.currentStepIndex = -1
  lastStageHint.value = ''
  await resetPrototypeFrame()
}

function toggleRecording() {
  clearPlayTimer()
  store.playbackStatus = 'idle'
  store.isPickingElement = false
  store.isRecording = !store.isRecording
  postToBridge('SET_PICKING', { enabled: false })
  postToBridge('SET_RECORDING', { enabled: store.isRecording })
  if (store.isRecording) {
    store.rightTab = 'steps'
    lastStageHint.value = '正在录制：直接在下方原型中点击或输入，操作将自动记录到右侧步骤列表'
  } else {
    lastStageHint.value = ''
  }
}

function onBridgeMessage(event: MessageEvent) {
  const msg = event.data
  if (!msg || msg.source !== 'reqflow-bridge') return

  switch (msg.type) {
    case 'READY': {
      const elements = (msg.payload?.domElements ?? []) as DomElementInfo[]
      store.domElements = elements
      postToBridge('SET_SHOW_CALLOUT', { enabled: store.showCallout })
      postToBridge('SET_RECORDING', { enabled: store.isRecording })
      const waiters = readyWaiters
      readyWaiters = []
      waiters.forEach((fn) => fn())
      break
    }
    case 'DOM_CATALOG':
      store.domElements = (msg.payload ?? []) as DomElementInfo[]
      break
    case 'STEP_RESULT': {
      const { requestId, ok, error } = msg.payload as {
        requestId: string
        ok: boolean
        error?: string
      }
      const pending = pendingStepRequests.get(requestId)
      if (pending) {
        pendingStepRequests.delete(requestId)
        pending.resolve({ ok, error })
      }
      break
    }
    case 'RECORDED_ACTION': {
      const raw = msg.payload as Omit<FlowStep, 'id'>
      void store.appendRecordedStep(raw)
      break
    }
    case 'ELEMENT_PICKED': {
      store.isPickingElement = false
      const payload = msg.payload as { locator: ElementLocator; label: string }
      store.pickedLocator = payload
      lastStageHint.value = `已拾取元素：${payload.locator.testId ? `[data-testid="${payload.locator.testId}"]` : payload.locator.css}`
      break
    }
  }
}

function onKeyDown(e: KeyboardEvent) {
  const target = e.target as HTMLElement | null
  if (
    target &&
    (target.tagName === 'INPUT' ||
      target.tagName === 'TEXTAREA' ||
      target.tagName === 'SELECT' ||
      target.isContentEditable)
  ) {
    return
  }

  if (e.code === 'ArrowRight') {
    e.preventDefault()
    void handleNextStep()
  } else if (e.code === 'ArrowLeft') {
    e.preventDefault()
    void handlePrevStep()
  } else if (e.code === 'Escape' && store.viewMode === 'present') {
    store.viewMode = 'author'
  }
}

watch(
  () => store.showCallout,
  (val) => {
    postToBridge('SET_SHOW_CALLOUT', { enabled: val })
  },
)

watch(
  () => store.isPickingElement,
  (val) => {
    if (val && store.isRecording) toggleRecording()
    postToBridge('SET_PICKING', { enabled: val })
    lastStageHint.value = val ? '请在原型中点击需要定位的元素' : ''
  },
)

watch(
  () => store.activeFlowId,
  () => {
    void handleReset()
  },
)

watch(
  () => store.activeProject?.prototypeHtml,
  () => {
    clearPlayTimer()
    store.playbackStatus = 'idle'
    store.currentStepIndex = -1
    iframeKey.value++
  },
)

onMounted(() => {
  window.addEventListener('message', onBridgeMessage)
  window.addEventListener('keydown', onKeyDown)
})

onBeforeUnmount(() => {
  clearPlayTimer()
  window.removeEventListener('message', onBridgeMessage)
  window.removeEventListener('keydown', onKeyDown)
})

defineExpose({
  jumpToStep,
  handleReset,
  handlePlayPause,
  refreshDomCatalog: () => postToBridge('EXTRACT_DOM'),
})
</script>

<template>
  <div class="flex h-full flex-col bg-[var(--rf-canvas)]">
    <!-- Top Stage Utility Strip (hidden in clean presentation mode unless recording) -->
    <div
      v-if="store.viewMode === 'author' || store.isRecording"
      class="flex h-10 shrink-0 items-center justify-between border-b border-[var(--rf-border)] bg-[var(--rf-surface)] px-3"
    >
      <div class="flex items-center gap-2 min-w-0">
        <span
          v-if="store.isRecording"
          class="inline-flex items-center gap-1.5 rounded border border-red-200 bg-[var(--rf-record-soft)] px-2 py-0.5 text-xs font-medium text-[var(--rf-record)]"
        >
          <span class="h-1.5 w-1.5 rounded-full bg-[var(--rf-record)] animate-pulse" />
          正在录制交互
        </span>
        <span
          v-else-if="store.activeFlow"
          class="truncate text-xs font-medium text-[var(--rf-ink)]"
        >
          {{ store.activeFlow.name }}
        </span>
        <span v-else class="text-xs text-[var(--rf-ink-muted)]">未选择演示流程</span>

        <span
          v-if="lastStageHint"
          class="hidden xl:inline-block truncate border-l border-[var(--rf-border)] pl-2 text-xs text-[var(--rf-ink-secondary)]"
        >
          {{ lastStageHint }}
        </span>
      </div>

      <div class="flex items-center gap-1.5">
        <!-- Viewport size switch -->
        <el-segmented
          v-model="store.viewportSize"
          :options="viewportOptions"
          size="small"
          class="rf-segmented rf-segmented-compact"
        >
          <template #default="{ item }">
            <el-tooltip :content="item.label" placement="bottom" :show-after="350">
              <span class="inline-flex items-center py-0.5">
                <Monitor v-if="item.value === 'desktop'" :size="13" :stroke-width="1.75" />
                <Tablet v-else-if="item.value === 'tablet'" :size="13" :stroke-width="1.75" />
                <Smartphone v-else :size="13" :stroke-width="1.75" />
              </span>
            </el-tooltip>
          </template>
        </el-segmented>

        <el-button
          size="small"
          :class="store.showCallout ? '!bg-[var(--rf-subtle)] !border-[var(--rf-border-strong)] !text-[var(--rf-ink)]' : ''"
          @click="store.showCallout = !store.showCallout"
        >
          <MessageSquareText :size="13" :stroke-width="1.75" class="mr-1" />
          <span>解说气泡</span>
        </el-button>

        <el-button size="small" @click="handleReset">
          <RotateCcw :size="13" :stroke-width="1.75" class="mr-1" />
          <span>重置</span>
        </el-button>
      </div>
    </div>

    <!-- Prototype Canvas Area -->
    <div class="relative flex flex-1 items-stretch justify-center overflow-hidden p-3">
      <div
        class="relative flex h-full w-full flex-col overflow-hidden rounded-lg border bg-white transition-all duration-200"
        :class="
          store.isRecording
            ? 'border-[var(--rf-record)] ring-2 ring-red-100'
            : 'border-[var(--rf-border)] shadow-xs'
        "
        :style="{ maxWidth: stageMaxWidth }"
      >
        <iframe
          :key="iframeKey"
          ref="iframeRef"
          :srcdoc="iframeSrcdoc"
          sandbox="allow-scripts allow-forms allow-modals allow-popups"
          title="HTML 原型舞台"
          class="h-full w-full border-0 bg-white"
        />
      </div>

      <!-- Presentation Mode Subtle Active Narration Bar (when paused or showing current step) -->
      <div
        v-if="store.viewMode === 'present' && activeStep"
        class="pointer-events-none absolute top-5 left-1/2 -translate-x-1/2 max-w-xl rounded-lg border border-[var(--rf-border-strong)] bg-white/95 px-4 py-2 shadow-sm backdrop-blur-xs"
      >
        <div class="flex items-center gap-2 text-xs">
          <span class="font-mono-num rounded bg-[var(--rf-subtle)] px-1.5 py-0.5 font-medium text-[var(--rf-ink)]">
            {{ String(store.currentStepIndex + 1).padStart(2, '0') }} / {{ String(store.activeSteps.length).padStart(2, '0') }}
          </span>
          <span class="font-semibold text-[var(--rf-ink)]">{{ activeStep.title }}</span>
        </div>
        <p v-if="activeStep.narration" class="mt-1 text-xs leading-relaxed text-[var(--rf-ink-secondary)]">
          {{ activeStep.narration }}
        </p>
      </div>
    </div>

    <!-- Bottom Playback & Recording Dock -->
    <div class="shrink-0 border-t border-[var(--rf-border)] bg-[var(--rf-surface)] px-4 py-2.5">
      <div class="mx-auto flex max-w-4xl items-center justify-between gap-3">
        <!-- Left: Record & Flow switcher in present mode -->
        <div class="flex items-center gap-2">
          <el-button
            v-if="store.viewMode === 'author'"
            :type="store.isRecording ? 'danger' : 'default'"
            class="!h-8"
            @click="toggleRecording"
          >
            <Square v-if="store.isRecording" :size="12" fill="currentColor" class="mr-1.5" />
            <Circle
              v-else
              :size="10"
              class="mr-1.5 text-[var(--rf-record)]"
              fill="currentColor"
            />
            <span>{{ store.isRecording ? '停止录制' : '手动录制' }}</span>
          </el-button>

          <el-select
            v-else-if="store.activeProject && store.activeProject.flows.length > 0"
            :model-value="store.activeFlowId ?? ''"
            size="default"
            placeholder="切换演示流程"
            class="rf-topbar-select shrink-0"
            style="width: 224px"
            @change="(val: string) => store.selectFlow(val)"
          >
            <el-option
              v-for="flow in store.activeProject.flows"
              :key="flow.id"
              :label="`${flow.name} (${flow.steps.length} 步)`"
              :value="flow.id"
            />
          </el-select>

          <el-button
            v-if="store.viewMode === 'present'"
            class="!h-8"
            @click="handleReset"
          >
            <RotateCcw :size="13" class="mr-1" />
            <span>重置</span>
          </el-button>
        </div>

        <!-- Center: Transport Controls + Step Progress -->
        <div class="flex items-center gap-2">
          <el-button
            :disabled="store.activeSteps.length === 0 || store.currentStepIndex < 0 || isRunningStep"
            class="!h-8 !px-2.5"
            @click="handlePrevStep"
          >
            <ChevronLeft :size="14" :stroke-width="1.8" class="mr-0.5" />
            <span>上一步</span>
          </el-button>

          <el-button
            type="primary"
            :disabled="store.activeSteps.length === 0"
            class="!h-8 !min-w-24 !ml-0"
            :class="store.playbackStatus === 'playing' ? 'rf-btn-playing' : ''"
            @click="handlePlayPause"
          >
            <Pause v-if="store.playbackStatus === 'playing'" :size="13" :stroke-width="2" class="mr-1.5" />
            <Play v-else :size="13" :stroke-width="2" class="mr-1.5" />
            <span>
              {{
                store.playbackStatus === 'playing'
                  ? '暂停播放'
                  : store.playbackStatus === 'paused' && store.currentStepIndex >= 0
                    ? '继续播放'
                    : '自动播放'
              }}
            </span>
          </el-button>

          <el-button
            :disabled="
              store.activeSteps.length === 0 ||
              store.currentStepIndex >= store.activeSteps.length - 1 ||
              isRunningStep
            "
            class="!h-8 !px-2.5 !ml-0"
            @click="handleNextStep"
          >
            <span>下一步</span>
            <ChevronRight :size="14" :stroke-width="1.8" class="ml-0.5" />
          </el-button>

          <!-- Step Progress (dots for <=12 steps, sleek bar for >12 steps) -->
          <div
            v-if="store.activeSteps.length > 0"
            class="hidden sm:flex items-center gap-1 border-l border-[var(--rf-border)] pl-3"
          >
            <template v-if="store.activeSteps.length <= 12">
              <el-tooltip
                v-for="(s, idx) in store.activeSteps"
                :key="s.id"
                :content="`${idx + 1}. ${s.title}`"
                placement="top"
                :show-after="250"
              >
                <button
                  type="button"
                  class="h-2 rounded-full transition-all cursor-pointer"
                  :class="
                    idx === store.currentStepIndex
                      ? 'w-5 bg-[var(--rf-accent)]'
                      : idx < store.currentStepIndex
                        ? 'w-2 bg-[var(--rf-ink)]'
                        : 'w-2 bg-[var(--rf-border-strong)] hover:bg-[var(--rf-ink-muted)]'
                  "
                  @click="jumpToStep(idx)"
                />
              </el-tooltip>
            </template>
            <div
              v-else
              class="h-1.5 w-24 overflow-hidden rounded-full bg-[var(--rf-subtle)]"
            >
              <div
                class="h-full rounded-full bg-[var(--rf-accent)] transition-all duration-200"
                :style="{
                  width: `${Math.round(((store.currentStepIndex + 1) / store.activeSteps.length) * 100)}%`,
                }"
              />
            </div>
            <span class="font-mono-num ml-1.5 text-xs text-[var(--rf-ink-muted)]">
              {{ Math.max(0, store.currentStepIndex + 1) }}/{{ store.activeSteps.length }}
            </span>
          </div>
        </div>

        <!-- Right: Speed -->
        <el-segmented
          v-model="store.playbackSpeed"
          :options="speedOptions"
          size="small"
          class="rf-segmented rf-segmented-compact font-mono-num"
        />
      </div>
    </div>
  </div>
</template>
