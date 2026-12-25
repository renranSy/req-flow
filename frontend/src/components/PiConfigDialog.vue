<script setup lang="ts">
import { reactive, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import {
  CheckCircle2,
  Code2,
  Pencil,
  Plug,
  Plus,
  Trash2,
  Wrench,
  XCircle,
} from 'lucide-vue-next'
import { api, IS_DEMO_MODE } from '@/api/client'
import { demoApi } from '@/demo/demoAdapter'
import { useWorkspaceStore } from '@/stores/workspace'
import type {
  ApiTestResponse,
  McpProbeResponse,
  McpServerConfig,
  PiApiProtocol,
} from '@/types/reqflow'

const props = defineProps<{
  modelValue: boolean
  initialTab?: 'engine' | 'mcp'
}>()

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
}>()

const store = useWorkspaceStore()
const activeTab = ref<'engine' | 'mcp'>('engine')
const saving = ref(false)
const testing = ref(false)
const testResult = ref<ApiTestResponse | null>(null)

// --- Project-Bundled Pi Model Config ---
const form = reactive({
  apiProtocol: 'openai-completions' as PiApiProtocol,
  apiBaseUrl: 'https://api.openai.com/v1',
  apiKey: '',
  clearApiKey: false,
  apiModel: 'gpt-4o-mini',
})

const apiPresets: Array<{
  label: string
  protocol: PiApiProtocol
  baseUrl: string
  model: string
}> = [
  {
    label: 'OpenAI',
    protocol: 'openai-completions',
    baseUrl: 'https://api.openai.com/v1',
    model: 'gpt-4o-mini',
  },
  {
    label: 'DeepSeek',
    protocol: 'openai-completions',
    baseUrl: 'https://api.deepseek.com/v1',
    model: 'deepseek-chat',
  },
  {
    label: '通义千问',
    protocol: 'openai-completions',
    baseUrl: 'https://dashscope.aliyuncs.com/compatible-mode/v1',
    model: 'qwen-plus',
  },
  {
    label: '智谱 GLM',
    protocol: 'openai-completions',
    baseUrl: 'https://open.bigmodel.cn/api/paas/v4',
    model: 'glm-4-plus',
  },
  {
    label: 'Anthropic',
    protocol: 'anthropic-messages',
    baseUrl: 'https://api.anthropic.com/v1',
    model: 'claude-sonnet-4-5',
  },
  {
    label: 'OpenRouter',
    protocol: 'openai-completions',
    baseUrl: 'https://openrouter.ai/api/v1',
    model: 'anthropic/claude-sonnet-4',
  },
  {
    label: '本地 Ollama',
    protocol: 'openai-completions',
    baseUrl: 'http://127.0.0.1:11434/v1',
    model: 'qwen2.5:14b',
  },
]

// --- Generic MCP Form & State ---
const mcpAddMode = ref<'form' | 'json'>('form')
const mcpModeOptions = [
  { label: '表单配置', value: 'form' },
  { label: 'JSON 导入', value: 'json' },
]
const editingMcpId = ref<string | null>(null)
const mcpJsonText = ref('')
const importingMcp = ref(false)
const probingId = ref<string | null>(null)
const probeResults = reactive<Record<string, McpProbeResponse>>({})

const mcpForm = reactive({
  name: '',
  transport: 'stdio' as 'stdio' | 'http' | 'sse',
  command: '',
  argsText: '',
  url: '',
  envText: '',
  headersText: '',
  description: '',
})

function resetMcpForm() {
  editingMcpId.value = null
  mcpForm.name = ''
  mcpForm.transport = 'stdio'
  mcpForm.command = ''
  mcpForm.argsText = ''
  mcpForm.url = ''
  mcpForm.envText = ''
  mcpForm.headersText = ''
  mcpForm.description = ''
}

function parseKvLines(text: string, sep: '=' | ':'): Record<string, string> {
  const out: Record<string, string> = {}
  for (const rawLine of text.split('\n')) {
    const line = rawLine.trim()
    if (!line || line.startsWith('#')) continue
    const idx = line.indexOf(sep)
    if (idx <= 0) continue
    const k = line.slice(0, idx).trim()
    const v = line.slice(idx + 1).trim()
    if (k) out[k] = v
  }
  return out
}

function formatKvLines(map: Record<string, string> | undefined, sep: '=' | ':'): string {
  if (!map) return ''
  return Object.entries(map)
    .map(([k, v]) => (sep === ':' ? `${k}: ${v}` : `${k}=${v}`))
    .join('\n')
}

function startEditMcp(srv: McpServerConfig) {
  mcpAddMode.value = 'form'
  editingMcpId.value = srv.id
  mcpForm.name = srv.name
  mcpForm.transport = srv.transport
  mcpForm.command = srv.command
  mcpForm.argsText = (srv.args ?? []).join(' ')
  mcpForm.url = srv.url
  mcpForm.envText = formatKvLines(srv.env, '=')
  mcpForm.headersText = formatKvLines(srv.headers, ':')
  mcpForm.description = srv.description
}

watch(
  () => props.modelValue,
  (open) => {
    if (open) {
      activeTab.value = props.initialTab ?? 'engine'
      if (store.piStatus?.config) {
        const cfg = store.piStatus.config
        form.apiProtocol = cfg.apiProtocol || 'openai-completions'
        form.apiBaseUrl = cfg.apiBaseUrl || 'https://api.openai.com/v1'
        form.apiKey = ''
        form.clearApiKey = false
        form.apiModel = cfg.apiModel || 'gpt-4o-mini'
        testResult.value = null
      }
    }
  },
)

function applyPreset(preset: { protocol: PiApiProtocol; baseUrl: string; model: string }) {
  form.apiProtocol = preset.protocol
  form.apiBaseUrl = preset.baseUrl
  form.apiModel = preset.model
  testResult.value = null
}

async function handleTestApi() {
  if (!form.apiBaseUrl.trim() || !form.apiModel.trim()) {
    ElMessage.warning('请先填写 Base URL 和模型名称')
    return
  }
  testing.value = true
  testResult.value = null
  try {
    testResult.value = await api.testApiConnection({
      apiProtocol: form.apiProtocol,
      apiBaseUrl: form.apiBaseUrl.trim(),
      apiKey: form.apiKey.trim() || null,
      apiModel: form.apiModel.trim(),
    })
  } catch (err) {
    testResult.value = {
      ok: false,
      message: err instanceof Error ? err.message : String(err),
      latencyMs: null,
    }
  } finally {
    testing.value = false
  }
}

async function saveConfig() {
  saving.value = true
  try {
    await store.updatePiConfig({
      apiProtocol: form.apiProtocol,
      apiBaseUrl: form.apiBaseUrl.trim() || 'https://api.openai.com/v1',
      apiKey: form.apiKey.trim() ? form.apiKey.trim() : null,
      clearApiKey: form.clearApiKey,
      apiModel: form.apiModel.trim() || 'gpt-4o-mini',
    })
    form.apiKey = ''
    form.clearApiKey = false
    if (store.piStatus?.available) {
      ElMessage.success('Pi 引擎配置已保存并同步')
    } else {
      ElMessage.warning(store.piStatus?.error || '配置已保存，请补全必填项')
    }
  } finally {
    saving.value = false
  }
}

async function saveMcpServer() {
  if (!mcpForm.name.trim()) {
    ElMessage.warning('请填写 MCP 服务名称')
    return
  }
  if (mcpForm.transport === 'stdio' && !mcpForm.command.trim()) {
    ElMessage.warning('stdio 模式请填写可执行命令（如 npx / uvx / node）')
    return
  }
  if (mcpForm.transport !== 'stdio' && !mcpForm.url.trim()) {
    ElMessage.warning('HTTP / SSE 模式请填写服务 URL')
    return
  }

  const payload = {
    name: mcpForm.name.trim(),
    transport: mcpForm.transport,
    command: mcpForm.transport === 'stdio' ? mcpForm.command.trim() : '',
    args:
      mcpForm.transport === 'stdio'
        ? mcpForm.argsText
            .split(/\s+/)
            .map((s) => s.trim())
            .filter(Boolean)
        : [],
    url: mcpForm.transport !== 'stdio' ? mcpForm.url.trim() : '',
    description: mcpForm.description.trim(),
    enabled: true,
    env: mcpForm.transport === 'stdio' ? parseKvLines(mcpForm.envText, '=') : {},
    headers: mcpForm.transport !== 'stdio' ? parseKvLines(mcpForm.headersText, ':') : {},
  }

  if (editingMcpId.value) {
    await store.updateMcpServer(editingMcpId.value, payload)
    ElMessage.success(`已更新 MCP 服务：${payload.name}`)
  } else {
    await store.createMcpServer(payload)
    ElMessage.success(`已接入 MCP 服务：${payload.name}`)
  }
  resetMcpForm()
}

async function handleImportJson() {
  if (!mcpJsonText.value.trim()) {
    ElMessage.warning('请粘贴标准 mcpServers JSON 配置')
    return
  }
  importingMcp.value = true
  try {
    await store.importMcpJson(mcpJsonText.value)
    mcpJsonText.value = ''
    mcpAddMode.value = 'form'
    ElMessage.success('已导入 MCP 服务配置')
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : String(err))
  } finally {
    importingMcp.value = false
  }
}

async function handleProbeMcp(srv: McpServerConfig) {
  probingId.value = srv.id
  try {
    probeResults[srv.id] = await api.probeMcpServer(srv.id)
  } catch (err) {
    probeResults[srv.id] = {
      ok: false,
      message: err instanceof Error ? err.message : String(err),
      serverName: srv.name,
      serverVersion: '',
      tools: [],
    }
  } finally {
    probingId.value = null
  }
}

async function handleResetDemo() {
  demoApi.resetDemoStorage()
  await store.bootstrap()
  ElMessage.success('已恢复内置示例数据')
  emit('update:modelValue', false)
}
</script>

<template>
  <el-dialog
    :model-value="modelValue"
    :title="IS_DEMO_MODE ? '在线演示说明' : 'Pi 引擎与通用 MCP 配置'"
    :width="IS_DEMO_MODE ? '500px' : '680px'"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <div v-if="IS_DEMO_MODE" class="space-y-3 text-xs leading-relaxed text-[var(--rf-ink-secondary)]">
      <p>
        当前页面托管于 GitHub Pages 纯静态环境，所有项目、原型与录制步骤均存储在浏览器本地 <code class="font-mono-num">localStorage</code> 中，不会上传至任何服务器。
      </p>
      <p>
        如需配置模型 API Key、启用内置 Pi 对话式规划与通用 MCP 工具接入，请克隆仓库并在本地启动前后端服务。
      </p>
      <div class="flex items-center justify-between pt-2">
        <el-button size="small" @click="handleResetDemo">恢复初始示例数据</el-button>
        <a
          href="https://github.com/renranSy/req-flow"
          target="_blank"
          rel="noopener noreferrer"
        >
          <el-button type="primary" size="small">前往 GitHub 查看部署说明</el-button>
        </a>
      </div>
    </div>

    <el-tabs v-else v-model="activeTab">
      <!-- Tab 1: Bundled Pi Engine -->
      <el-tab-pane label="Pi 引擎配置" name="engine">
        <!-- Bundled Pi Runtime Status Strip -->
        <div
          class="mb-4 flex items-center justify-between rounded-lg border px-3 py-2 text-xs"
          :class="
            store.piStatus?.bundledReady
              ? 'border-[var(--rf-border)] bg-[var(--rf-canvas)] text-[var(--rf-ink-secondary)]'
              : 'border-red-200 bg-[var(--rf-record-soft)] text-[var(--rf-record)]'
          "
        >
          <div class="flex items-center gap-2">
            <span
              class="h-2 w-2 rounded-full"
              :class="
                store.piStatus?.bundledReady ? 'bg-[var(--rf-success)]' : 'bg-[var(--rf-record)]'
              "
            />
            <span class="font-medium text-[var(--rf-ink)]">
              {{
                store.piStatus?.bundledReady
                  ? `项目内置 Pi 运行时 v${store.piStatus.piVersion}`
                  : '项目内置 Pi 运行时未安装'
              }}
            </span>
          </div>
          <span class="text-[11px] text-[var(--rf-ink-muted)]">
            独立沙箱配置，与本机全局环境隔离
          </span>
        </div>

        <div class="space-y-3">
          <div>
            <div class="mb-1.5 text-[11px] font-medium text-[var(--rf-ink-muted)]">
              常用模型服务快捷填充（可按需修改为任意中转或自建地址）
            </div>
            <div class="flex flex-wrap gap-1.5">
              <el-button
                v-for="p in apiPresets"
                :key="p.label"
                size="small"
                class="!ml-0"
                @click="applyPreset(p)"
              >
                {{ p.label }}
              </el-button>
            </div>
          </div>

          <el-form label-position="top">
            <div class="grid grid-cols-3 gap-3">
              <el-form-item label="接口协议">
                <el-select v-model="form.apiProtocol" class="w-full">
                  <el-option label="OpenAI Completions（最通用）" value="openai-completions" />
                  <el-option label="OpenAI Responses" value="openai-responses" />
                  <el-option label="Anthropic Messages" value="anthropic-messages" />
                  <el-option label="Google Generative AI" value="google-generative-ai" />
                </el-select>
              </el-form-item>
              <el-form-item label="Base URL" class="col-span-2">
                <el-input
                  v-model="form.apiBaseUrl"
                  placeholder="例如 https://api.openai.com/v1 或 https://api.deepseek.com/v1"
                />
              </el-form-item>
            </div>

            <el-form-item>
              <template #label>
                <div class="flex w-full items-center justify-between">
                  <span>API Key</span>
                  <span
                    v-if="store.piStatus?.config.hasApiKey && !form.clearApiKey"
                    class="flex items-center gap-2 text-[11px] font-normal text-[var(--rf-ink-muted)]"
                  >
                    <span class="font-mono-num">
                      当前已保存：{{ store.piStatus.config.apiKeyMasked }}
                    </span>
                    <el-button
                      link
                      type="danger"
                      size="small"
                      @click="form.clearApiKey = true; form.apiKey = ''"
                    >
                      清除
                    </el-button>
                  </span>
                </div>
              </template>
              <el-input
                v-model="form.apiKey"
                type="password"
                show-password
                :placeholder="
                  store.piStatus?.config.hasApiKey && !form.clearApiKey
                    ? '已保存密钥，留空保持不变；输入新 Key 将覆盖'
                    : '输入 API Key（如 sk-...），仅保存在项目目录 backend/data'
                "
              />
            </el-form-item>

            <el-form-item label="模型名称 (Model)">
              <el-input
                v-model="form.apiModel"
                placeholder="例如 gpt-4o-mini / deepseek-chat / qwen-plus / claude-sonnet-4-5"
              />
            </el-form-item>
          </el-form>

          <div
            v-if="testResult"
            class="flex items-start gap-2 rounded-md border p-2.5 text-xs"
            :class="
              testResult.ok
                ? 'border-green-200 bg-[var(--rf-success-soft)] text-[var(--rf-success)]'
                : 'border-red-200 bg-[var(--rf-record-soft)] text-[var(--rf-record)]'
            "
          >
            <CheckCircle2 v-if="testResult.ok" :size="15" class="mt-0.5 shrink-0" />
            <XCircle v-else :size="15" class="mt-0.5 shrink-0" />
            <div class="break-all">
              <span>{{ testResult.message }}</span>
              <span v-if="testResult.latencyMs" class="font-mono-num ml-1.5 opacity-80">
                ({{ testResult.latencyMs }}ms)
              </span>
            </div>
          </div>

          <div class="flex items-center justify-end gap-2 pt-1">
            <el-button :loading="testing" @click="handleTestApi">测试连通性</el-button>
            <el-button type="primary" :loading="saving" @click="saveConfig">保存并同步至 Pi</el-button>
          </div>
        </div>
      </el-tab-pane>

      <!-- Tab 2: Generic MCP Servers -->
      <el-tab-pane label="通用 MCP 接入" name="mcp">
        <div class="mb-4 space-y-2">
          <div
            v-if="store.mcpServers.length === 0"
            class="rounded-md border border-dashed border-[var(--rf-border-strong)] bg-[var(--rf-canvas)] p-4 text-center text-xs text-[var(--rf-ink-muted)]"
          >
            尚未接入任何 MCP 服务。可在下方通过表单添加，或直接粘贴标准 mcpServers JSON 一键导入（将自动同步至项目内置 Pi）。
          </div>

          <div
            v-for="srv in store.mcpServers"
            :key="srv.id"
            class="rounded-md border border-[var(--rf-border)] bg-[var(--rf-canvas)] px-3 py-2.5"
          >
            <div class="flex items-center justify-between gap-3">
              <div class="min-w-0">
                <div class="flex items-center gap-2 text-xs font-medium text-[var(--rf-ink)]">
                  <Plug :size="13" class="shrink-0 text-[var(--rf-ink-muted)]" />
                  <span>{{ srv.name }}</span>
                  <span
                    class="font-mono-num rounded border border-[var(--rf-border)] bg-white px-1.5 py-0.5 text-[10px] text-[var(--rf-ink-muted)]"
                  >
                    {{ srv.transport }}
                  </span>
                </div>
                <div class="font-mono-num mt-0.5 truncate text-[11px] text-[var(--rf-ink-muted)]">
                  {{ srv.transport === 'stdio' ? `${srv.command} ${srv.args.join(' ')}` : srv.url }}
                </div>
              </div>

              <div class="flex shrink-0 items-center gap-1.5">
                <el-button
                  size="small"
                  :loading="probingId === srv.id"
                  @click="handleProbeMcp(srv)"
                >
                  <Wrench :size="12" class="mr-1" />
                  检测工具
                </el-button>
                <el-switch
                  :model-value="srv.enabled"
                  size="small"
                  @change="store.toggleMcpServer(srv)"
                />
                <el-tooltip content="编辑" placement="top" :show-after="350">
                  <el-button
                    text
                    size="small"
                    class="rf-icon-btn"
                    @click="startEditMcp(srv)"
                  >
                    <Pencil :size="13" />
                  </el-button>
                </el-tooltip>
                <el-tooltip content="删除" placement="top" :show-after="350">
                  <el-button
                    text
                    size="small"
                    class="rf-icon-btn rf-icon-btn-danger"
                    @click="store.deleteMcpServer(srv.id)"
                  >
                    <Trash2 :size="13" />
                  </el-button>
                </el-tooltip>
              </div>
            </div>

            <div
              v-if="probeResults[srv.id]"
              class="mt-2 rounded border px-2.5 py-2 text-[11px]"
              :class="
                probeResults[srv.id]?.ok
                  ? 'border-green-200 bg-[var(--rf-success-soft)] text-[var(--rf-success)]'
                  : 'border-red-200 bg-[var(--rf-record-soft)] text-[var(--rf-record)]'
              "
            >
              <div class="font-medium">{{ probeResults[srv.id]?.message }}</div>
              <div
                v-if="probeResults[srv.id]?.tools.length"
                class="mt-1.5 flex flex-wrap gap-1"
              >
                <span
                  v-for="tool in probeResults[srv.id]?.tools"
                  :key="tool.name"
                  :title="tool.description"
                  class="font-mono-num rounded border border-green-200 bg-white px-1.5 py-0.5 text-[10px] text-[var(--rf-ink)]"
                >
                  {{ tool.name }}
                </span>
              </div>
            </div>
          </div>
        </div>

        <div class="rounded-lg border border-[var(--rf-border)] p-3">
          <div class="mb-3 flex items-center justify-between">
            <span class="text-xs font-semibold text-[var(--rf-ink)]">
              {{ editingMcpId ? '编辑 MCP 服务' : '接入新 MCP 服务' }}
            </span>
            <el-segmented
              v-model="mcpAddMode"
              :options="mcpModeOptions"
              size="small"
              class="rf-segmented rf-segmented-compact"
              @change="(v: string) => { if (v === 'json') editingMcpId = null }"
            >
              <template #default="{ item }">
                <span class="inline-flex items-center gap-1">
                  <Code2 v-if="item.value === 'json'" :size="11" />
                  <span>{{ item.label }}</span>
                </span>
              </template>
            </el-segmented>
          </div>

          <div v-if="mcpAddMode === 'form'" class="space-y-2.5">
            <div class="grid grid-cols-2 gap-2.5">
              <el-input v-model="mcpForm.name" placeholder="服务名称（英文字母/数字/_/-），如 docs" />
              <el-select v-model="mcpForm.transport" class="w-full">
                <el-option label="stdio（本地进程）" value="stdio" />
                <el-option label="http（Streamable HTTP）" value="http" />
                <el-option label="sse（Server-Sent Events）" value="sse" />
              </el-select>
            </div>

            <template v-if="mcpForm.transport === 'stdio'">
              <div class="grid grid-cols-3 gap-2.5">
                <el-input v-model="mcpForm.command" placeholder="命令，如 npx / uvx / node" />
                <el-input
                  v-model="mcpForm.argsText"
                  class="col-span-2"
                  placeholder="启动参数（空格分隔），如 -y @modelcontextprotocol/server-..."
                />
              </div>
              <el-input
                v-model="mcpForm.envText"
                type="textarea"
                :rows="2"
                placeholder="环境变量（可选，每行一条 KEY=VALUE）"
              />
            </template>

            <template v-else>
              <el-input
                v-model="mcpForm.url"
                placeholder="MCP 服务地址，例如 https://example.com/mcp"
              />
              <el-input
                v-model="mcpForm.headersText"
                type="textarea"
                :rows="2"
                placeholder="自定义请求头（可选，每行一条 Header: Value，如 Authorization: Bearer xxx）"
              />
            </template>

            <div class="flex items-center gap-2">
              <el-input v-model="mcpForm.description" placeholder="用途备注（可选）" />
              <el-button v-if="editingMcpId" @click="resetMcpForm">取消</el-button>
              <el-button type="primary" @click="saveMcpServer">
                <Plus v-if="!editingMcpId" :size="14" class="mr-1" />
                {{ editingMcpId ? '保存修改' : '添加服务' }}
              </el-button>
            </div>
          </div>

          <div v-else class="space-y-2.5">
            <el-input
              v-model="mcpJsonText"
              type="textarea"
              :rows="7"
              placeholder='粘贴标准 MCP JSON，例如：
{
  "mcpServers": {
    "my-server": {
      "command": "npx",
      "args": ["-y", "..."],
      "env": { "TOKEN": "..." }
    }
  }
}'
            />
            <div class="flex items-center justify-between">
              <span class="text-[11px] text-[var(--rf-ink-muted)]">
                兼容标准 mcpServers 格式，自动同步至内置 Pi
              </span>
              <el-button type="primary" :loading="importingMcp" @click="handleImportJson">
                解析并导入
              </el-button>
            </div>
          </div>
        </div>
      </el-tab-pane>
    </el-tabs>
  </el-dialog>
</template>
