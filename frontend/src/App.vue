<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ListOrdered, RefreshCw, Terminal } from 'lucide-vue-next'
import DocEditorDialog from '@/components/DocEditorDialog.vue'
import LeftPanel from '@/components/LeftPanel.vue'
import PiConfigDialog from '@/components/PiConfigDialog.vue'
import PlannerPanel from '@/components/PlannerPanel.vue'
import ProjectModal from '@/components/ProjectModal.vue'
import PrototypeStage from '@/components/PrototypeStage.vue'
import StepsPanel from '@/components/StepsPanel.vue'
import TopBar from '@/components/TopBar.vue'
import { useWorkspaceStore } from '@/stores/workspace'
import type { RequirementDoc } from '@/types/reqflow'

const store = useWorkspaceStore()

const stageRef = ref<InstanceType<typeof PrototypeStage> | null>(null)
const showNewProject = ref(false)
const showPiConfig = ref(false)
const configInitialTab = ref<'engine' | 'mcp'>('engine')
const showDocEditor = ref(false)
const editingDoc = ref<RequirementDoc | null>(null)

const rightTabOptions = [
  { label: '步骤编排', value: 'steps' },
  { label: '流程规划', value: 'planner' },
]

function openConfig(tab: 'engine' | 'mcp') {
  configInitialTab.value = tab
  showPiConfig.value = true
}

function openDocEditor(doc: RequirementDoc | null) {
  editingDoc.value = doc
  showDocEditor.value = true
}

function handleJumpToStep(idx: number) {
  void stageRef.value?.jumpToStep(idx)
}

function handlePlayActiveFlow() {
  void stageRef.value?.handleReset().then(() => {
    void stageRef.value?.handlePlayPause()
  })
}

onMounted(() => {
  void store.bootstrap()
})
</script>

<template>
  <div class="flex h-screen w-screen flex-col overflow-hidden bg-[var(--rf-canvas)]">
    <TopBar
      @open-new-project="showNewProject = true"
      @open-pi-config="openConfig('engine')"
    />

    <!-- Backend Connection Error Banner -->
    <div
      v-if="store.backendError"
      class="flex items-center justify-between border-b border-red-200 bg-[var(--rf-record-soft)] px-4 py-2 text-xs text-[var(--rf-record)]"
    >
      <span>
        后端服务暂未连接（{{ store.backendError }}）。请在 backend 目录执行
        <code class="font-mono-num rounded bg-white/80 px-1.5 py-0.5">
          uv run uvicorn app.main:app --reload
        </code>
      </span>
      <el-button size="small" @click="store.bootstrap()">
        <RefreshCw :size="12" class="mr-1" />
        <span>重试连接</span>
      </el-button>
    </div>

    <!-- Main Workbench Body -->
    <main class="flex flex-1 overflow-hidden">
      <!-- Left Sidebar (Hidden in Presentation Mode) -->
      <LeftPanel
        v-if="store.viewMode === 'author'"
        @open-doc-editor="openDocEditor"
        @open-pi-config="openConfig('mcp')"
      />

      <!-- Center Interactive Prototype Stage -->
      <section class="flex-1 min-w-0 overflow-hidden">
        <PrototypeStage ref="stageRef" />
      </section>

      <!-- Right Sidebar: Steps Editor & Planner (Hidden in Presentation Mode) -->
      <aside
        v-if="store.viewMode === 'author'"
        class="flex h-full w-88 shrink-0 flex-col border-l border-[var(--rf-border)] bg-[var(--rf-surface)]"
      >
        <div class="border-b border-[var(--rf-border)] bg-[var(--rf-surface)] p-1.5">
          <el-segmented
            v-model="store.rightTab"
            :options="rightTabOptions"
            block
            class="rf-segmented"
          >
            <template #default="{ item }">
              <span class="inline-flex items-center gap-1.5">
                <ListOrdered v-if="item.value === 'steps'" :size="13" :stroke-width="1.75" />
                <Terminal v-else :size="13" :stroke-width="1.75" />
                <span>{{ item.label }}</span>
                <span
                  v-if="item.value === 'steps'"
                  class="font-mono-num text-[11px] text-[var(--rf-ink-muted)]"
                >
                  {{ store.activeSteps.length }}
                </span>
              </span>
            </template>
          </el-segmented>
        </div>

        <div class="flex-1 overflow-hidden">
          <StepsPanel
            v-if="store.rightTab === 'steps'"
            @jump-to-step="handleJumpToStep"
          />
          <PlannerPanel
            v-else
            @open-pi-config="openConfig('engine')"
            @play-active-flow="handlePlayActiveFlow"
          />
        </div>
      </aside>
    </main>

    <!-- Modals -->
    <ProjectModal v-model="showNewProject" />
    <PiConfigDialog v-model="showPiConfig" :initial-tab="configInitialTab" />
    <DocEditorDialog v-model="showDocEditor" :doc="editingDoc" />
  </div>
</template>
