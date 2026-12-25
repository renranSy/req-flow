<script setup lang="ts">
import { computed } from 'vue'
import { ElMessage } from 'element-plus'
import {
  ChevronDown,
  Download,
  FileCode2,
  FolderPlus,
  Presentation,
  Settings2,
  SlidersHorizontal,
} from 'lucide-vue-next'
import { api, IS_DEMO_MODE } from '@/api/client'
import ReqFlowLogo from '@/components/ReqFlowLogo.vue'
import { buildClientStandaloneHtml } from '@/demo/demoData'
import { useWorkspaceStore } from '@/stores/workspace'

const emit = defineEmits<{
  openNewProject: []
  openPiConfig: []
}>()

const store = useWorkspaceStore()

const modeOptions = [
  { label: '编排', value: 'author' },
  { label: '演示', value: 'present' },
]

const settingsTooltip = computed(() => {
  if (IS_DEMO_MODE) return '当前为静态在线演示版（本地启动后可配置模型与 MCP）'
  if (!store.piStatus) return '引擎与 MCP 设置'
  if (store.piStatus.available) {
    return `模型已就绪：${store.piStatus.config.apiModel}`
  }
  return '尚未配置模型参数，点击设置'
})

function handleSelectProject(projectId: string) {
  void store.selectProject(projectId)
}

function handleExportCommand(command: string) {
  if (!store.activeProject) return
  if (command === 'html') {
    if (IS_DEMO_MODE) {
      const html = buildClientStandaloneHtml(store.activeProject)
      const blob = new Blob([html], { type: 'text/html;charset=utf-8' })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `${store.activeProject.name}-demo.html`
      a.click()
      URL.revokeObjectURL(url)
      ElMessage.success('已导出自带播放器的独立演示 HTML')
      return
    }
    window.open(api.exportStandaloneHtmlUrl(store.activeProject.id), '_blank')
    ElMessage.success('正在导出自带播放器的独立 HTML 文件')
  } else if (command === 'json') {
    const payload = {
      project: store.activeProject.name,
      prototypeName: store.activeProject.prototypeName,
      flows: store.activeProject.flows,
    }
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `${store.activeProject.name}-flows.json`
    a.click()
    URL.revokeObjectURL(url)
    ElMessage.success('已导出流程集合 JSON')
  }
}
</script>

<template>
  <header
    class="grid h-12 shrink-0 grid-cols-[1fr_auto_1fr] items-center gap-3 border-b border-[var(--rf-border)] bg-[var(--rf-surface)] px-4"
  >
    <!-- Left: Brand + Project Selector -->
    <div class="flex items-center gap-3 min-w-0">
      <div class="flex items-center gap-2 shrink-0">
        <ReqFlowLogo :size="28" />
        <span class="text-sm font-semibold tracking-tight text-[var(--rf-ink)]">ReqFlow</span>
      </div>

      <span class="h-4 w-px shrink-0 bg-[var(--rf-border)]" />

      <div class="flex items-center gap-1.5 min-w-0">
        <el-select
          v-if="store.projects.length > 0"
          :model-value="store.activeProject?.id ?? ''"
          size="default"
          placeholder="选择项目"
          class="rf-topbar-select shrink-0"
          style="width: 220px"
          @change="(val: string) => handleSelectProject(val)"
        >
          <el-option
            v-for="p in store.projects"
            :key="p.id"
            :label="p.name"
            :value="p.id"
          />
        </el-select>

        <el-tooltip content="新建项目" placement="bottom" :show-after="350">
          <el-button class="!h-8 !w-8 !p-0 shrink-0" @click="emit('openNewProject')">
            <FolderPlus :size="15" :stroke-width="1.75" />
          </el-button>
        </el-tooltip>
      </div>
    </div>

    <!-- Center: Mode Switcher -->
    <el-segmented v-model="store.viewMode" :options="modeOptions" class="rf-segmented shrink-0">
      <template #default="{ item }">
        <span class="inline-flex items-center gap-1.5">
          <SlidersHorizontal v-if="item.value === 'author'" :size="13" :stroke-width="1.75" />
          <Presentation v-else :size="13" :stroke-width="1.75" />
          <span>{{ item.label }}</span>
        </span>
      </template>
    </el-segmented>

    <!-- Right: Settings + Export -->
    <div class="flex items-center justify-end gap-2">
      <el-tooltip :content="settingsTooltip" placement="bottom" :show-after="350">
        <el-button class="!h-8 !px-2.5" @click="emit('openPiConfig')">
          <span
            v-if="!IS_DEMO_MODE"
            class="mr-1.5 h-1.5 w-1.5 rounded-full"
            :class="
              store.piStatus?.available
                ? 'bg-[var(--rf-success)]'
                : 'bg-[var(--rf-warn)]'
            "
          />
          <Settings2 :size="14" :stroke-width="1.75" class="mr-1" />
          <span>{{ IS_DEMO_MODE ? '在线演示' : '设置' }}</span>
        </el-button>
      </el-tooltip>

      <el-dropdown trigger="click" @command="handleExportCommand">
        <el-button type="primary" :disabled="!store.activeProject" class="!h-8 !px-3">
          <Download :size="13" :stroke-width="1.8" class="mr-1.5" />
          <span>导出</span>
          <ChevronDown :size="13" :stroke-width="1.8" class="ml-1" />
        </el-button>
        <template #dropdown>
          <el-dropdown-menu>
            <el-dropdown-item command="html">
              <div class="flex items-center gap-2">
                <FileCode2 :size="14" />
                <div>
                  <div class="text-xs font-medium">导出独立演示 HTML</div>
                  <div class="text-[11px] text-[var(--rf-ink-muted)]">
                    内置虚拟鼠标播放器，双击即可离线回放
                  </div>
                </div>
              </div>
            </el-dropdown-item>
            <el-dropdown-item command="json">
              <div class="flex items-center gap-2">
                <Download :size="14" />
                <div>
                  <div class="text-xs font-medium">导出流程 JSON</div>
                  <div class="text-[11px] text-[var(--rf-ink-muted)]">
                    便于版本留档或转化为自动化用例
                  </div>
                </div>
              </div>
            </el-dropdown-item>
          </el-dropdown-menu>
        </template>
      </el-dropdown>
    </div>
  </header>
</template>
