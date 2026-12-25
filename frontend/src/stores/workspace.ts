import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { ElMessage } from 'element-plus'
import { api } from '@/api/client'
import type {
  ChatSessionSummary,
  CitedStepRef,
  DomElementInfo,
  ElementLocator,
  Flow,
  FlowDraft,
  FlowStep,
  FlowUndoSnapshot,
  McpServerConfig,
  PiConfigUpdate,
  PiStatusResponse,
  PlannerMessage,
  PlanTargetMode,
  Project,
  ProjectSummary,
} from '@/types/reqflow'

export type ViewMode = 'author' | 'present'
export type PlaybackStatus = 'idle' | 'playing' | 'paused'
export type ViewportSize = 'desktop' | 'tablet' | 'mobile'

function uid(prefix: string): string {
  return `${prefix}_${Math.random().toString(36).slice(2, 10)}`
}

export const useWorkspaceStore = defineStore('workspace', () => {
  // --- Server & Project state ---
  const loading = ref(false)
  const backendError = ref<string | null>(null)
  const projects = ref<ProjectSummary[]>([])
  const activeProject = ref<Project | null>(null)
  const activeFlowId = ref<string | null>(null)

  // --- UI layout state ---
  const viewMode = ref<ViewMode>('author')
  const leftTab = ref<'flows' | 'context'>('flows')
  const rightTab = ref<'steps' | 'planner'>('steps')
  const viewportSize = ref<ViewportSize>('desktop')
  const showCallout = ref(true)

  // --- Prototype Stage & Playback state ---
  const playbackStatus = ref<PlaybackStatus>('idle')
  const isRecording = ref(false)
  const isPickingElement = ref(false)
  const currentStepIndex = ref(-1)
  const playbackSpeed = ref(1)
  const domElements = ref<DomElementInfo[]>([])
  const selectedStepId = ref<string | null>(null)
  const pickedLocator = ref<{ locator: ElementLocator; label: string } | null>(null)

  // --- Pi, Sessions & MCP state ---
  const piStatus = ref<PiStatusResponse | null>(null)
  const mcpServers = ref<McpServerConfig[]>([])
  const sessions = ref<ChatSessionSummary[]>([])
  const activeSessionId = ref<string | null>(null)
  const plannerMessages = ref<PlannerMessage[]>([])
  const plannerTargetMode = ref<PlanTargetMode>('refine')
  const citedStep = ref<CitedStepRef | null>(null)
  const lastFlowUndoSnapshot = ref<FlowUndoSnapshot | null>(null)
  const suggestedPrompts = ref<string[]>([])
  const loadingSuggestions = ref(false)
  const isPlanning = ref(false)

  // --- Computed ---
  const activeFlow = computed<Flow | null>(() => {
    if (!activeProject.value || !activeFlowId.value) return null
    return activeProject.value.flows.find((f) => f.id === activeFlowId.value) ?? null
  })

  const activeSteps = computed<FlowStep[]>(() => activeFlow.value?.steps ?? [])

  const enabledMcpCount = computed(() => mcpServers.value.filter((s) => s.enabled).length)

  // --- Actions ---
  async function bootstrap() {
    loading.value = true
    backendError.value = null
    try {
      const [projList, mcps, pi] = await Promise.all([
        api.listProjects(),
        api.listMcpServers(),
        api.getPiStatus(),
      ])
      projects.value = projList
      mcpServers.value = mcps
      piStatus.value = pi

      if (projList.length > 0 && projList[0]) {
        await selectProject(projList[0].id)
      }
    } catch (err) {
      backendError.value = err instanceof Error ? err.message : String(err)
    } finally {
      loading.value = false
    }
  }

  async function refreshProjectList() {
    projects.value = await api.listProjects()
  }

  async function selectProject(projectId: string) {
    loading.value = true
    try {
      const [proj, sessList] = await Promise.all([
        api.getProject(projectId),
        api.listSessions(projectId),
      ])
      activeProject.value = proj
      activeFlowId.value = proj.flows[0]?.id ?? null
      plannerTargetMode.value = proj.flows.length > 0 ? 'refine' : 'create'
      currentStepIndex.value = -1
      playbackStatus.value = 'idle'
      isRecording.value = false
      selectedStepId.value = null
      citedStep.value = null
      lastFlowUndoSnapshot.value = null

      sessions.value = sessList
      if (sessList.length > 0 && sessList[0]) {
        await selectSession(sessList[0].id)
      } else {
        activeSessionId.value = null
        plannerMessages.value = []
      }

      suggestedPrompts.value = proj.suggestedPrompts ?? []
      void loadProjectSuggestions(false)
    } finally {
      loading.value = false
    }
  }

  async function loadProjectSuggestions(force = false) {
    const projectId = activeProject.value?.id
    if (!projectId) return
    loadingSuggestions.value = true
    try {
      const res = await api.getProjectSuggestions(projectId, force)
      if (activeProject.value?.id === projectId && Array.isArray(res.prompts)) {
        suggestedPrompts.value = res.prompts
        activeProject.value.suggestedPrompts = res.prompts
      }
    } catch {
      // keep existing or fallback prompts silently
    } finally {
      if (activeProject.value?.id === projectId) {
        loadingSuggestions.value = false
      }
    }
  }

  async function refreshSessions() {
    if (!activeProject.value) return
    sessions.value = await api.listSessions(activeProject.value.id)
  }

  async function selectSession(sessionId: string) {
    if (!activeProject.value) return
    const full = await api.getSession(activeProject.value.id, sessionId)
    activeSessionId.value = full.id
    plannerMessages.value = full.messages ?? []
  }

  async function createNewSession() {
    if (!activeProject.value) return
    // Reuse current empty session instead of stacking duplicate empty sessions
    if (activeSessionId.value && plannerMessages.value.length === 0) {
      citedStep.value = null
      ElMessage.info('当前已是空白会话，可直接开始对话')
      return
    }
    const existingEmpty = sessions.value.find((s) => s.messageCount === 0)
    if (existingEmpty) {
      await selectSession(existingEmpty.id)
      citedStep.value = null
      return
    }
    const created = await api.createSession(activeProject.value.id, '新会话')
    await refreshSessions()
    activeSessionId.value = created.id
    plannerMessages.value = []
    citedStep.value = null
  }

  async function deleteSession(sessionId: string) {
    if (!activeProject.value) return
    await api.deleteSession(activeProject.value.id, sessionId)
    await refreshSessions()
    if (activeSessionId.value === sessionId) {
      if (sessions.value[0]) {
        await selectSession(sessions.value[0].id)
      } else {
        activeSessionId.value = null
        plannerMessages.value = []
      }
    }
  }

  function citeStepForAi(index: number, step: FlowStep) {
    if (!activeFlow.value) return
    citedStep.value = {
      flowId: activeFlow.value.id,
      index,
      title: step.title || `步骤 ${index + 1}`,
    }
    plannerTargetMode.value = 'refine'
    rightTab.value = 'planner'
  }

  function openRefineInPlanner() {
    if (activeFlow.value) {
      plannerTargetMode.value = 'refine'
    }
    citedStep.value = null
    rightTab.value = 'planner'
  }

  function clearCitedStep() {
    citedStep.value = null
  }

  async function applyDraftToActiveFlow(draft: FlowDraft): Promise<boolean> {
    if (!activeProject.value || !activeFlow.value) return false
    // Save undo snapshot before overwriting
    lastFlowUndoSnapshot.value = {
      flowId: activeFlow.value.id,
      name: activeFlow.value.name,
      description: activeFlow.value.description,
      source: activeFlow.value.source,
      steps: activeFlow.value.steps.map((s) => ({ ...s, locator: { ...s.locator } })),
    }
    const nextSteps = draft.steps.map((s) => ({
      ...s,
      id: s.id || uid('step'),
      locator: { ...s.locator },
    }))
    await saveActiveFlow({
      name: draft.name || activeFlow.value.name,
      description: draft.description ?? activeFlow.value.description,
      source: activeFlow.value.source === 'manual' ? 'mixed' : 'ai',
      steps: nextSteps,
    })
    currentStepIndex.value = -1
    playbackStatus.value = 'idle'
    return true
  }

  async function undoLastFlowApply(): Promise<boolean> {
    const snap = lastFlowUndoSnapshot.value
    if (!snap || !activeProject.value) return false
    const target = activeProject.value.flows.find((f) => f.id === snap.flowId)
    if (!target) return false
    activeFlowId.value = snap.flowId
    await saveActiveFlow({
      name: snap.name,
      description: snap.description,
      source: snap.source,
      steps: snap.steps,
    })
    lastFlowUndoSnapshot.value = null
    currentStepIndex.value = -1
    playbackStatus.value = 'idle'
    return true
  }

  async function createProject(payload: {
    name: string
    description?: string
    prototypeName?: string
    prototypeHtml?: string
  }) {
    const created = await api.createProject(payload)
    await refreshProjectList()
    activeProject.value = created
    activeFlowId.value = created.flows[0]?.id ?? null
    plannerTargetMode.value = 'create'
    sessions.value = []
    activeSessionId.value = null
    plannerMessages.value = []
    citedStep.value = null
    lastFlowUndoSnapshot.value = null
    suggestedPrompts.value = []
    currentStepIndex.value = -1
    playbackStatus.value = 'idle'
    void loadProjectSuggestions(false)
    return created
  }

  async function deleteProject(projectId: string) {
    await api.deleteProject(projectId)
    await refreshProjectList()
    if (activeProject.value?.id === projectId) {
      if (projects.value[0]) {
        await selectProject(projects.value[0].id)
      } else {
        activeProject.value = null
        activeFlowId.value = null
      }
    }
  }

  async function uploadPrototypeFile(file: File) {
    if (!activeProject.value) return
    const updated = await api.uploadPrototypeFile(activeProject.value.id, file)
    activeProject.value = updated
    currentStepIndex.value = -1
    playbackStatus.value = 'idle'
    await refreshProjectList()
    ElMessage.success(`已更新原型：${updated.prototypeName}`)
    void loadProjectSuggestions(false)
  }

  // --- Requirements ---
  async function addRequirement(title: string, content: string) {
    if (!activeProject.value) return
    activeProject.value = await api.addRequirement(activeProject.value.id, {
      title,
      content,
      sourceType: 'markdown',
    })
    await refreshProjectList()
    void loadProjectSuggestions(false)
  }

  async function uploadRequirementFile(file: File) {
    if (!activeProject.value) return
    activeProject.value = await api.uploadRequirementFile(activeProject.value.id, file)
    await refreshProjectList()
    ElMessage.success(`已导入需求文档：${file.name}`)
    void loadProjectSuggestions(false)
  }

  async function updateRequirement(docId: string, title: string, content: string) {
    if (!activeProject.value) return
    activeProject.value = await api.updateRequirement(activeProject.value.id, docId, {
      title,
      content,
    })
    void loadProjectSuggestions(false)
  }

  async function deleteRequirement(docId: string) {
    if (!activeProject.value) return
    activeProject.value = await api.deleteRequirement(activeProject.value.id, docId)
    await refreshProjectList()
    void loadProjectSuggestions(false)
  }

  // --- Flows ---
  function selectFlow(flowId: string) {
    activeFlowId.value = flowId
    currentStepIndex.value = -1
    playbackStatus.value = 'idle'
    selectedStepId.value = null
    if (citedStep.value && citedStep.value.flowId !== flowId) {
      citedStep.value = null
    }
  }

  async function createFlow(draft: FlowDraft): Promise<Flow | null> {
    if (!activeProject.value) return null
    const created = await api.createFlow(activeProject.value.id, draft)
    activeProject.value.flows.push(created)
    activeFlowId.value = created.id
    currentStepIndex.value = -1
    playbackStatus.value = 'idle'
    await refreshProjectList()
    return created
  }

  async function saveActiveFlow(patch?: Partial<FlowDraft>) {
    if (!activeProject.value || !activeFlow.value) return
    const payload: Partial<FlowDraft> = {
      name: patch?.name ?? activeFlow.value.name,
      description: patch?.description ?? activeFlow.value.description,
      source: patch?.source ?? activeFlow.value.source,
      steps: patch?.steps ?? activeFlow.value.steps,
    }
    const updated = await api.updateFlow(activeProject.value.id, activeFlow.value.id, payload)
    const idx = activeProject.value.flows.findIndex((f) => f.id === updated.id)
    if (idx !== -1) activeProject.value.flows[idx] = updated
  }

  async function deleteFlow(flowId: string) {
    if (!activeProject.value) return
    await api.deleteFlow(activeProject.value.id, flowId)
    activeProject.value.flows = activeProject.value.flows.filter((f) => f.id !== flowId)
    if (activeFlowId.value === flowId) {
      activeFlowId.value = activeProject.value.flows[0]?.id ?? null
      currentStepIndex.value = -1
      playbackStatus.value = 'idle'
    }
    await refreshProjectList()
  }

  async function duplicateFlow(flow: Flow) {
    const clonedSteps = flow.steps.map((s) => ({
      ...s,
      id: uid('step'),
      locator: { ...s.locator },
    }))
    await createFlow({
      name: `${flow.name}（副本）`,
      description: flow.description,
      source: flow.source,
      steps: clonedSteps,
    })
  }

  async function appendRecordedStep(step: Omit<FlowStep, 'id'>) {
    if (!activeProject.value) return
    if (!activeFlow.value) {
      await createFlow({
        name: `录制流程 ${activeProject.value.flows.length + 1}`,
        description: '通过页面交互手动录制生成',
        source: 'manual',
        steps: [],
      })
    }
    if (!activeFlow.value) return

    const newStep: FlowStep = { ...step, id: uid('step') }
    const steps = activeFlow.value.steps

    // Merge consecutive inputs on the exact same field
    const last = steps[steps.length - 1]
    if (
      last &&
      last.type === 'input' &&
      newStep.type === 'input' &&
      last.locator.css &&
      last.locator.css === newStep.locator.css
    ) {
      last.value = newStep.value
      last.title = newStep.title
    } else {
      steps.push(newStep)
    }

    if (activeFlow.value.source === 'ai') {
      activeFlow.value.source = 'mixed'
    }
    currentStepIndex.value = steps.length - 1
    await saveActiveFlow()
  }

  async function addHighlightStep() {
    if (!activeFlow.value) {
      await createFlow({
        name: '新建业务演示流程',
        description: '',
        source: 'manual',
        steps: [],
      })
    }
    if (!activeFlow.value) return
    const step: FlowStep = {
      id: uid('step'),
      type: 'highlight',
      title: '高亮业务规则说明',
      narration: '在此补充需要向研发或测试重点强调的业务规则。',
      locator: {
        css: '',
        text: '',
        tag: '',
        testId: '',
        ariaLabel: '',
        placeholder: '',
        name: '',
      },
      value: '',
      delayMs: 1200,
    }
    activeFlow.value.steps.push(step)
    selectedStepId.value = step.id
    await saveActiveFlow()
  }

  async function moveStep(index: number, delta: -1 | 1) {
    if (!activeFlow.value) return
    const target = index + delta
    if (target < 0 || target >= activeFlow.value.steps.length) return
    const list = [...activeFlow.value.steps]
    const [item] = list.splice(index, 1)
    if (!item) return
    list.splice(target, 0, item)
    activeFlow.value.steps = list
    await saveActiveFlow()
  }

  async function deleteStep(stepId: string) {
    if (!activeFlow.value) return
    activeFlow.value.steps = activeFlow.value.steps.filter((s) => s.id !== stepId)
    if (selectedStepId.value === stepId) selectedStepId.value = null
    await saveActiveFlow()
  }

  // --- Pi & MCP ---
  async function refreshPiStatus() {
    piStatus.value = await api.getPiStatus()
  }

  async function updatePiConfig(config: PiConfigUpdate) {
    piStatus.value = await api.updatePiConfig(config)
  }

  async function createMcpServer(payload: Omit<McpServerConfig, 'id' | 'createdAt'>) {
    const created = await api.createMcpServer(payload)
    mcpServers.value.push(created)
  }

  async function updateMcpServer(
    serverId: string,
    payload: Partial<Omit<McpServerConfig, 'id' | 'createdAt'>>,
  ) {
    const updated = await api.updateMcpServer(serverId, payload)
    const idx = mcpServers.value.findIndex((s) => s.id === serverId)
    if (idx !== -1) mcpServers.value[idx] = updated
  }

  async function importMcpJson(rawJson: string) {
    mcpServers.value = await api.importMcpJson(rawJson)
  }

  async function toggleMcpServer(server: McpServerConfig) {
    const updated = await api.updateMcpServer(server.id, { enabled: !server.enabled })
    const idx = mcpServers.value.findIndex((s) => s.id === server.id)
    if (idx !== -1) mcpServers.value[idx] = updated
  }

  async function deleteMcpServer(serverId: string) {
    await api.deleteMcpServer(serverId)
    mcpServers.value = mcpServers.value.filter((s) => s.id !== serverId)
  }

  return {
    loading,
    backendError,
    projects,
    activeProject,
    activeFlowId,
    activeFlow,
    activeSteps,
    viewMode,
    leftTab,
    rightTab,
    viewportSize,
    showCallout,
    playbackStatus,
    isRecording,
    isPickingElement,
    currentStepIndex,
    playbackSpeed,
    domElements,
    selectedStepId,
    pickedLocator,
    piStatus,
    mcpServers,
    enabledMcpCount,
    sessions,
    activeSessionId,
    plannerMessages,
    plannerTargetMode,
    citedStep,
    lastFlowUndoSnapshot,
    suggestedPrompts,
    loadingSuggestions,
    isPlanning,
    bootstrap,
    refreshProjectList,
    selectProject,
    loadProjectSuggestions,
    refreshSessions,
    selectSession,
    createNewSession,
    deleteSession,
    citeStepForAi,
    openRefineInPlanner,
    clearCitedStep,
    applyDraftToActiveFlow,
    undoLastFlowApply,
    createProject,
    deleteProject,
    uploadPrototypeFile,
    addRequirement,
    uploadRequirementFile,
    updateRequirement,
    deleteRequirement,
    selectFlow,
    createFlow,
    saveActiveFlow,
    deleteFlow,
    duplicateFlow,
    appendRecordedStep,
    addHighlightStep,
    moveStep,
    deleteStep,
    refreshPiStatus,
    updatePiConfig,
    createMcpServer,
    updateMcpServer,
    importMcpJson,
    toggleMcpServer,
    deleteMcpServer,
  }
})
