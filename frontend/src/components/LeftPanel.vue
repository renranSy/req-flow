<script setup lang="ts">
import { ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  BookOpen,
  Copy,
  FileCode2,
  FileText,
  GitBranch,
  Plug,
  Plus,
  Settings2,
  Trash2,
  Upload,
} from 'lucide-vue-next'
import { useWorkspaceStore } from '@/stores/workspace'
import type { Flow, RequirementDoc } from '@/types/reqflow'

const emit = defineEmits<{
  openDocEditor: [doc: RequirementDoc | null]
  openPiConfig: []
}>()

const store = useWorkspaceStore()
const htmlInputRef = ref<HTMLInputElement | null>(null)
const docInputRef = ref<HTMLInputElement | null>(null)

const leftTabOptions = [
  { label: '流程剧本', value: 'flows' },
  { label: '需求资料', value: 'context' },
]

async function handleCreateEmptyFlow() {
  if (!store.activeProject) return
  const index = store.activeProject.flows.length + 1
  await store.createFlow({
    name: `业务流程 ${index}`,
    description: '',
    source: 'manual',
    steps: [],
  })
  ElMessage.success('已新建空白流程，可点击底部「手动录制」或在右侧规划')
}

async function handleDeleteFlow(flow: Flow) {
  try {
    await ElMessageBox.confirm(`确认删除流程「${flow.name}」吗？`, '删除确认', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning',
    })
    await store.deleteFlow(flow.id)
    ElMessage.success('已删除流程')
  } catch {
    // cancelled
  }
}

async function onHtmlFileChange(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  try {
    await store.uploadPrototypeFile(file)
  } finally {
    input.value = ''
  }
}

async function onDocFileChange(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  try {
    await store.uploadRequirementFile(file)
  } finally {
    input.value = ''
  }
}

async function handleDeleteDoc(doc: RequirementDoc) {
  try {
    await ElMessageBox.confirm(`确认删除需求文档「${doc.title}」吗？`, '删除确认', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning',
    })
    await store.deleteRequirement(doc.id)
    ElMessage.success('已移除文档')
  } catch {
    // cancelled
  }
}
</script>

<template>
  <aside
    class="flex h-full w-64 shrink-0 flex-col border-r border-[var(--rf-border)] bg-[var(--rf-surface)]"
  >
    <!-- Two-tab Header -->
    <div class="border-b border-[var(--rf-border)] bg-[var(--rf-surface)] p-1.5">
      <el-segmented v-model="store.leftTab" :options="leftTabOptions" block class="rf-segmented">
        <template #default="{ item }">
          <span class="inline-flex items-center gap-1.5">
            <GitBranch v-if="item.value === 'flows'" :size="13" :stroke-width="1.75" />
            <BookOpen v-else :size="13" :stroke-width="1.75" />
            <span>{{ item.label }}</span>
          </span>
        </template>
      </el-segmented>
    </div>

    <!-- Tab 1: Business Flows -->
    <div v-if="store.leftTab === 'flows'" class="flex flex-1 flex-col overflow-hidden">
      <div class="flex-1 overflow-y-auto p-2.5 space-y-1.5">
        <div
          v-if="!store.activeProject || store.activeProject.flows.length === 0"
          class="rounded-md border border-dashed border-[var(--rf-border-strong)] p-5 text-center"
        >
          <p class="text-xs text-[var(--rf-ink-secondary)]">暂无演示流程</p>
          <p class="mt-1 text-[11px] leading-relaxed text-[var(--rf-ink-muted)]">
            可新建流程手动录制，或在右侧「流程规划」中生成
          </p>
        </div>

        <div
          v-for="flow in store.activeProject?.flows ?? []"
          :key="flow.id"
          class="group relative rounded-md border p-2.5 transition-colors cursor-pointer"
          :class="
            store.activeFlowId === flow.id
              ? 'border-[var(--rf-ink)] bg-[var(--rf-canvas)]'
              : 'border-transparent bg-transparent hover:border-[var(--rf-border)] hover:bg-[var(--rf-hover)]'
          "
          @click="store.selectFlow(flow.id)"
        >
          <div class="text-xs font-medium leading-snug text-[var(--rf-ink)] line-clamp-2">
            {{ flow.name }}
          </div>

          <div class="pointer-events-none absolute right-1.5 top-1.5 flex items-center gap-0.5 rounded-md border border-[var(--rf-border)] bg-white/95 px-0.5 py-0.5 opacity-0 shadow-2xs backdrop-blur-xs transition-opacity group-hover:pointer-events-auto group-hover:opacity-100">
            <el-tooltip content="复制流程" placement="top" :show-after="350">
              <el-button
                text
                size="small"
                class="rf-icon-btn"
                @click.stop="store.duplicateFlow(flow)"
              >
                <Copy :size="12" />
              </el-button>
            </el-tooltip>
            <el-tooltip content="删除流程" placement="top" :show-after="350">
              <el-button
                text
                size="small"
                class="rf-icon-btn rf-icon-btn-danger"
                @click.stop="handleDeleteFlow(flow)"
              >
                <Trash2 :size="12" />
              </el-button>
            </el-tooltip>
          </div>

          <div class="mt-1.5 flex items-center justify-between gap-2 text-[11px] text-[var(--rf-ink-muted)]">
            <span class="truncate">{{ flow.description || '点击回放或编辑步骤' }}</span>
            <span class="font-mono-num shrink-0">{{ flow.steps.length }} 步</span>
          </div>
        </div>
      </div>

      <div class="shrink-0 border-t border-[var(--rf-border)] p-2.5">
        <el-button class="!w-full !h-8" @click="handleCreateEmptyFlow">
          <Plus :size="13" :stroke-width="2" class="mr-1.5" />
          <span>新建流程</span>
        </el-button>
      </div>
    </div>

    <!-- Tab 2: Prototype, Requirements & MCP -->
    <div v-else class="flex flex-1 flex-col overflow-y-auto p-3 space-y-5">
      <!-- Prototype HTML -->
      <section>
        <div class="mb-2 flex items-center justify-between">
          <span class="text-xs font-medium text-[var(--rf-ink-secondary)]">HTML 原型</span>
          <el-button link size="small" class="rf-link-accent" @click="htmlInputRef?.click()">
            <Upload :size="12" class="mr-1" />
            <span>替换</span>
          </el-button>
          <input
            ref="htmlInputRef"
            type="file"
            accept=".html,.htm"
            class="hidden"
            @change="onHtmlFileChange"
          />
        </div>
        <div class="flex items-center gap-2 rounded-md border border-[var(--rf-border)] bg-[var(--rf-canvas)] px-2.5 py-2">
          <FileCode2 :size="14" class="shrink-0 text-[var(--rf-ink-muted)]" />
          <span class="truncate text-xs text-[var(--rf-ink)]">
            {{ store.activeProject?.prototypeName || '未上传原型' }}
          </span>
        </div>
      </section>

      <!-- Requirement Docs -->
      <section>
        <div class="mb-2 flex items-center justify-between">
          <span class="text-xs font-medium text-[var(--rf-ink-secondary)]">需求文档</span>
          <div class="flex items-center gap-2">
            <el-button link size="small" @click="docInputRef?.click()">
              <Upload :size="12" class="mr-1" />
              <span>上传</span>
            </el-button>
            <el-button link size="small" class="rf-link-accent" @click="emit('openDocEditor', null)">
              <Plus :size="12" class="mr-0.5" />
              <span>新建</span>
            </el-button>
          </div>
          <input
            ref="docInputRef"
            type="file"
            accept=".md,.txt,.markdown"
            class="hidden"
            @change="onDocFileChange"
          />
        </div>

        <div class="space-y-1.5">
          <div
            v-if="!store.activeProject || store.activeProject.requirements.length === 0"
            class="rounded-md border border-dashed border-[var(--rf-border-strong)] p-3 text-center text-[11px] text-[var(--rf-ink-muted)]"
          >
            上传 PRD 后，规划流程将结合业务规则生成
          </div>

          <div
            v-for="doc in store.activeProject?.requirements ?? []"
            :key="doc.id"
            class="group flex items-center justify-between gap-2 rounded-md border border-[var(--rf-border)] bg-[var(--rf-surface)] px-2.5 py-2 hover:border-[var(--rf-border-strong)] cursor-pointer"
            @click="emit('openDocEditor', doc)"
          >
            <div class="flex items-center gap-1.5 min-w-0">
              <FileText :size="13" class="shrink-0 text-[var(--rf-ink-muted)]" />
              <span class="truncate text-xs text-[var(--rf-ink)]">
                {{ doc.title }}
              </span>
            </div>
            <el-tooltip content="删除文档" placement="top" :show-after="350">
              <el-button
                text
                size="small"
                class="rf-icon-btn rf-icon-btn-danger shrink-0 opacity-0 group-hover:opacity-100"
                @click.stop="handleDeleteDoc(doc)"
              >
                <Trash2 :size="12" />
              </el-button>
            </el-tooltip>
          </div>
        </div>
      </section>

      <!-- Generic MCP Services -->
      <section>
        <div class="mb-2 flex items-center justify-between">
          <span class="text-xs font-medium text-[var(--rf-ink-secondary)]">MCP 服务</span>
          <el-button link size="small" @click="emit('openPiConfig')">
            <Settings2 :size="12" class="mr-1" />
            <span>管理</span>
          </el-button>
        </div>

        <div class="space-y-1.5">
          <el-button
            v-if="store.mcpServers.length === 0"
            class="!w-full !h-8 !border-dashed"
            @click="emit('openPiConfig')"
          >
            <Plus :size="12" class="mr-1" />
            <span>接入 MCP 服务</span>
          </el-button>

          <div
            v-for="srv in store.mcpServers"
            :key="srv.id"
            class="flex items-center justify-between gap-2 rounded-md border border-[var(--rf-border)] bg-[var(--rf-surface)] px-2.5 py-2"
          >
            <div class="flex items-center gap-1.5 min-w-0">
              <Plug :size="13" class="shrink-0 text-[var(--rf-ink-muted)]" />
              <span class="truncate text-xs text-[var(--rf-ink)]">{{ srv.name }}</span>
            </div>
            <el-switch
              :model-value="srv.enabled"
              size="small"
              @change="store.toggleMcpServer(srv)"
            />
          </div>
        </div>
      </section>
    </div>
  </aside>
</template>
