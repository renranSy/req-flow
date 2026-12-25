export type ActionType = 'click' | 'input' | 'select' | 'wait' | 'highlight' | 'scroll'

export interface ElementLocator {
  css: string
  text: string
  tag: string
  testId: string
  ariaLabel: string
  placeholder: string
  name: string
}

export interface FlowStep {
  id: string
  type: ActionType
  title: string
  narration: string
  locator: ElementLocator
  value: string
  delayMs: number
}

export interface Flow {
  id: string
  name: string
  description: string
  source: 'manual' | 'ai' | 'mixed'
  steps: FlowStep[]
  createdAt: string
  updatedAt: string
}

export interface FlowDraft {
  name: string
  description: string
  source: 'manual' | 'ai' | 'mixed'
  steps: FlowStep[]
  schemaValidated?: boolean
}

export interface RequirementDoc {
  id: string
  title: string
  content: string
  sourceType: 'markdown' | 'text' | 'mcp'
  updatedAt: string
}

export interface Project {
  id: string
  name: string
  description: string
  prototypeName: string
  prototypeHtml: string
  requirements: RequirementDoc[]
  flows: Flow[]
  suggestedPrompts?: string[]
  createdAt: string
  updatedAt: string
}

export interface ProjectSummary {
  id: string
  name: string
  description: string
  prototypeName: string
  flowCount: number
  requirementCount: number
  updatedAt: string
}

export interface McpServerConfig {
  id: string
  name: string
  transport: 'stdio' | 'http' | 'sse'
  command: string
  args: string[]
  url: string
  description: string
  enabled: boolean
  env: Record<string, string>
  headers: Record<string, string>
  createdAt: string
}

export interface McpToolInfo {
  name: string
  description: string
  inputSchema: Record<string, unknown>
}

export interface McpProbeResponse {
  ok: boolean
  message: string
  serverName: string
  serverVersion: string
  tools: McpToolInfo[]
}

export interface DomElementInfo {
  tag: string
  text: string
  css: string
  testId: string
  ariaLabel: string
  placeholder: string
  name: string
  type: string
  options: string[]
}

export type PiApiProtocol =
  | 'openai-completions'
  | 'openai-responses'
  | 'anthropic-messages'
  | 'google-generative-ai'

export interface PiRuntimeConfigPublic {
  apiProtocol: PiApiProtocol
  apiBaseUrl: string
  hasApiKey: boolean
  apiKeyMasked: string
  apiModel: string
}

export interface PiConfigUpdate {
  apiProtocol: PiApiProtocol
  apiBaseUrl: string
  apiKey?: string | null
  clearApiKey?: boolean
  apiModel: string
}

export interface PiStatusResponse {
  available: boolean
  bundledReady: boolean
  piVersion: string | null
  error: string | null
  config: PiRuntimeConfigPublic
}

export interface ApiTestResponse {
  ok: boolean
  message: string
  latencyMs: number | null
}

export interface SuggestionsResponse {
  prompts: string[]
  source: 'ai' | 'cached' | 'fallback'
}

export type PlanTargetMode = 'create' | 'refine'

export interface PlannerToolRun {
  id: string
  name: string
  status: 'running' | 'done' | 'error'
  startedAt: number
  durationMs?: number
}

export interface PlannerMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  targetMode?: PlanTargetMode
  targetFlowId?: string | null
  focusStepIndex?: number | null
  focusStepTitle?: string | null
  statusText?: string
  streaming?: boolean
  startedAt?: number
  elapsedMs?: number
  toolRuns?: PlannerToolRun[]
  plannedFlow?: FlowDraft | null
  error?: string | null
  createdAt: string
}

export interface ChatSessionSummary {
  id: string
  projectId: string
  title: string
  messageCount: number
  updatedAt: string
}

export interface ChatSession {
  id: string
  projectId: string
  title: string
  messages: PlannerMessage[]
  createdAt: string
  updatedAt: string
}

export interface CitedStepRef {
  flowId: string
  index: number
  title: string
}

export interface FlowUndoSnapshot {
  flowId: string
  name: string
  description: string
  source: Flow['source']
  steps: FlowStep[]
}
