<script setup lang="ts">
import { watch } from 'vue'
import { ElMessage } from 'element-plus'
import {
  ArrowDown,
  ArrowUp,
  Clock,
  Crosshair,
  Eye,
  Keyboard,
  ListChecks,
  MessageSquare,
  MousePointerClick,
  Play,
  Plus,
  Trash2,
} from 'lucide-vue-next'
import { useWorkspaceStore } from '@/stores/workspace'
import type { ActionType } from '@/types/reqflow'

const emit = defineEmits<{
  jumpToStep: [index: number]
}>()

const store = useWorkspaceStore()

const actionLabels: Record<ActionType, string> = {
  click: '点击',
  input: '输入',
  select: '选择',
  highlight: '说明',
  wait: '等待',
  scroll: '滚动',
}

function toggleSelectStep(stepId: string) {
  store.selectedStepId = store.selectedStepId === stepId ? null : stepId
}

function triggerPickElement() {
  store.isPickingElement = !store.isPickingElement
}

watch(
  () => store.pickedLocator,
  (picked) => {
    if (!picked || !store.selectedStepId || !store.activeFlow) return
    const target = store.activeFlow.steps.find((s) => s.id === store.selectedStepId)
    if (target) {
      target.locator = { ...picked.locator }
      void store.saveActiveFlow()
      ElMessage.success('已更新该步骤的目标元素')
    }
  },
)
</script>

<template>
  <div class="flex h-full flex-col overflow-hidden">
    <!-- Active Flow Metadata Header -->
    <div
      v-if="store.activeFlow"
      class="shrink-0 space-y-1 border-b border-[var(--rf-border)] bg-[var(--rf-canvas)]/70 px-3 py-2"
    >
      <el-input
        v-model="store.activeFlow.name"
        size="small"
        placeholder="输入业务流程名称"
        class="rf-inline-input font-semibold"
        @blur="store.saveActiveFlow()"
      />
      <el-input
        v-model="store.activeFlow.description"
        size="small"
        placeholder="补充此流程的业务目标或评审背景..."
        class="rf-inline-input"
        @blur="store.saveActiveFlow()"
      />
    </div>

    <!-- Step List -->
    <div class="flex-1 overflow-y-auto p-2.5 space-y-1.5">
      <div
        v-if="!store.activeFlow || store.activeSteps.length === 0"
        class="rounded-lg border border-dashed border-[var(--rf-border-strong)] p-6 text-center"
      >
        <p class="text-xs font-medium text-[var(--rf-ink-secondary)]">暂无操作步骤</p>
        <p class="mt-1.5 text-[11px] leading-relaxed text-[var(--rf-ink-muted)]">
          点击底部「手动录制」直接操作原型，或切至「流程规划」自动生成
        </p>
      </div>

      <div
        v-for="(step, idx) in store.activeSteps"
        :key="step.id"
        class="group rounded-lg border transition-colors"
        :class="
          idx === store.currentStepIndex
            ? 'border-[var(--rf-accent)] bg-[var(--rf-accent-soft)]/50'
            : store.selectedStepId === step.id
              ? 'border-[var(--rf-border-strong)] bg-[var(--rf-canvas)]'
              : 'border-[var(--rf-border)] bg-[var(--rf-surface)] hover:border-[var(--rf-border-strong)]'
        "
      >
        <!-- Step Card Header -->
        <div
          class="relative flex items-start gap-2.5 p-2.5 cursor-pointer"
          @click="toggleSelectStep(step.id)"
        >
          <span
            class="font-mono-num mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded text-[11px] font-medium"
            :class="
              idx === store.currentStepIndex
                ? 'bg-[var(--rf-accent)] text-white'
                : 'bg-[var(--rf-subtle)] text-[var(--rf-ink-secondary)]'
            "
          >
            {{ String(idx + 1).padStart(2, '0') }}
          </span>

          <div class="min-w-0 flex-1">
            <div class="flex items-center gap-1.5">
              <span
                class="inline-flex shrink-0 items-center gap-1 rounded bg-[var(--rf-subtle)] px-1.5 py-0.5 text-[10px] font-medium text-[var(--rf-ink-secondary)]"
              >
                <MousePointerClick v-if="step.type === 'click'" :size="10" />
                <Keyboard v-else-if="step.type === 'input'" :size="10" />
                <ListChecks v-else-if="step.type === 'select'" :size="10" />
                <Eye v-else-if="step.type === 'highlight'" :size="10" />
                <Clock v-else :size="10" />
                {{ actionLabels[step.type] }}
              </span>
              <span class="truncate text-xs font-medium text-[var(--rf-ink)]">
                {{ step.title || '未命名步骤' }}
              </span>
            </div>

            <p
              v-if="step.narration"
              class="mt-1 text-[11px] leading-relaxed text-[var(--rf-ink-secondary)] line-clamp-2"
            >
              {{ step.narration }}
            </p>

            <div
              v-if="step.value"
              class="mt-1.5 inline-block max-w-full truncate rounded border border-[var(--rf-border)] bg-[var(--rf-canvas)] px-1.5 py-0.5 text-[11px] text-[var(--rf-ink-secondary)]"
            >
              {{ step.type === 'select' ? '选中' : '输入' }}：{{ step.value }}
            </div>
          </div>

          <!-- Floating Hover Action Bar (occupies zero layout width when hidden) -->
          <div
            class="pointer-events-none absolute right-2 top-2 flex items-center gap-0.5 rounded-md border border-[var(--rf-border)] bg-white/95 px-1 py-0.5 opacity-0 shadow-2xs backdrop-blur-xs transition-opacity group-hover:pointer-events-auto group-hover:opacity-100"
            :class="{ '!pointer-events-auto !opacity-100': store.selectedStepId === step.id }"
          >
            <el-tooltip content="对话调整此步骤" placement="top" :show-after="350">
              <el-button
                text
                size="small"
                class="rf-icon-btn"
                @click.stop="store.citeStepForAi(idx, step)"
              >
                <MessageSquare :size="12" />
              </el-button>
            </el-tooltip>
            <el-tooltip content="运行到此步骤" placement="top" :show-after="350">
              <el-button
                text
                size="small"
                class="rf-icon-btn"
                @click.stop="emit('jumpToStep', idx)"
              >
                <Play :size="12" />
              </el-button>
            </el-tooltip>
            <el-tooltip content="上移" placement="top" :show-after="350">
              <el-button
                text
                size="small"
                :disabled="idx === 0"
                class="rf-icon-btn"
                @click.stop="store.moveStep(idx, -1)"
              >
                <ArrowUp :size="12" />
              </el-button>
            </el-tooltip>
            <el-tooltip content="下移" placement="top" :show-after="350">
              <el-button
                text
                size="small"
                :disabled="idx === store.activeSteps.length - 1"
                class="rf-icon-btn"
                @click.stop="store.moveStep(idx, 1)"
              >
                <ArrowDown :size="12" />
              </el-button>
            </el-tooltip>
            <el-tooltip content="删除步骤" placement="top" :show-after="350">
              <el-button
                text
                size="small"
                class="rf-icon-btn rf-icon-btn-danger"
                @click.stop="store.deleteStep(step.id)"
              >
                <Trash2 :size="12" />
              </el-button>
            </el-tooltip>
          </div>
        </div>

        <!-- Inline Step Editor (100% Element Plus controls) -->
        <div
          v-if="store.selectedStepId === step.id"
          class="space-y-2.5 rounded-b-lg border-t border-[var(--rf-border)] bg-white p-3"
        >
          <div class="grid grid-cols-2 gap-2">
            <div>
              <label class="mb-1 block text-[11px] font-medium text-[var(--rf-ink-muted)]">
                动作类型
              </label>
              <el-select
                v-model="step.type"
                size="small"
                class="w-full"
                @change="store.saveActiveFlow()"
              >
                <el-option label="点击" value="click" />
                <el-option label="输入" value="input" />
                <el-option label="下拉选择" value="select" />
                <el-option label="高亮说明" value="highlight" />
                <el-option label="滚动定位" value="scroll" />
                <el-option label="停顿等待" value="wait" />
              </el-select>
            </div>
            <div>
              <label class="mb-1 block text-[11px] font-medium text-[var(--rf-ink-muted)]">
                停留时长 (ms)
              </label>
              <el-input-number
                v-model="step.delayMs"
                :min="250"
                :max="6000"
                :step="100"
                size="small"
                controls-position="right"
                class="!w-full font-mono-num"
                @change="store.saveActiveFlow()"
              />
            </div>
          </div>

          <div>
            <label class="mb-1 block text-[11px] font-medium text-[var(--rf-ink-muted)]">
              步骤标题
            </label>
            <el-input
              v-model="step.title"
              size="small"
              placeholder="步骤标题"
              @blur="store.saveActiveFlow()"
            />
          </div>

          <div>
            <label class="mb-1 block text-[11px] font-medium text-[var(--rf-ink-muted)]">
              讲解备注
            </label>
            <el-input
              v-model="step.narration"
              type="textarea"
              :rows="2"
              size="small"
              resize="none"
              placeholder="补充演示时需要强调的业务规则或注意事项..."
              @blur="store.saveActiveFlow()"
            />
          </div>

          <div v-if="step.type === 'input' || step.type === 'select'">
            <label class="mb-1 block text-[11px] font-medium text-[var(--rf-ink-muted)]">
              {{ step.type === 'select' ? '选中选项' : '输入内容' }}
            </label>
            <el-input
              v-model="step.value"
              size="small"
              @blur="store.saveActiveFlow()"
            />
          </div>

          <div v-if="step.type !== 'wait'">
            <div class="mb-1 flex items-center justify-between">
              <label class="text-[11px] font-medium text-[var(--rf-ink-muted)]">
                页面元素定位
              </label>
              <el-button
                link
                size="small"
                :type="store.isPickingElement ? 'danger' : 'primary'"
                :class="store.isPickingElement ? '' : 'rf-link-accent'"
                @click="triggerPickElement"
              >
                <Crosshair :size="11" class="mr-1" />
                <span>{{ store.isPickingElement ? '取消点选' : '在原型中点选' }}</span>
              </el-button>
            </div>
            <el-input
              v-model="step.locator.css"
              size="small"
              class="font-mono-num"
              placeholder="例如 [data-testid=&quot;btn-submit&quot;] 或 #submitBtn"
              @blur="store.saveActiveFlow()"
            />
          </div>
        </div>
      </div>
    </div>

    <!-- Footer Actions -->
    <div class="flex shrink-0 items-center gap-2 border-t border-[var(--rf-border)] bg-[var(--rf-surface)] p-2.5">
      <el-button class="flex-1 !h-8" @click="store.addHighlightStep()">
        <Plus :size="13" :stroke-width="2" class="mr-1" />
        <span>插入讲解</span>
      </el-button>
      <el-button
        v-if="store.activeFlow"
        class="flex-1 !h-8 !ml-0"
        @click="store.openRefineInPlanner()"
      >
        <MessageSquare :size="13" :stroke-width="1.75" class="mr-1" />
        <span>对话调整</span>
      </el-button>
    </div>
  </div>
</template>
