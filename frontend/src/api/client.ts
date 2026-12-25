import { demoApi } from '@/demo/demoAdapter'
import type {
  ApiTestResponse,
  ChatSession,
  ChatSessionSummary,
  DomElementInfo,
  Flow,
  FlowDraft,
  McpProbeResponse,
  McpServerConfig,
  PiApiProtocol,
  PiConfigUpdate,
  PiStatusResponse,
  PlanTargetMode,
  Project,
  ProjectSummary,
  SuggestionsResponse,
} from '@/types/reqflow'

export const IS_DEMO_MODE = import.meta.env.VITE_DEMO_MODE === 'true'
const API_BASE = '/api'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      ...(init?.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }),
      ...(init?.headers ?? {}),
    },
  })
  if (!res.ok) {
    let detail = `HTTP ${res.status}`
    try {
      const json = (await res.json()) as { detail?: string }
      if (json.detail) detail = json.detail
    } catch {
      // ignore non-json body
    }
    throw new Error(detail)
  }
  return (await res.json()) as T
}

export const api = {
  // Projects
  listProjects(): Promise<ProjectSummary[]> {
    if (IS_DEMO_MODE) return demoApi.listProjects()
    return request<ProjectSummary[]>('/projects')
  },
  getProject(projectId: string): Promise<Project> {
    if (IS_DEMO_MODE) return demoApi.getProject(projectId)
    return request<Project>(`/projects/${projectId}`)
  },
  createProject(payload: {
    name: string
    description?: string
    prototypeName?: string
    prototypeHtml?: string
  }): Promise<Project> {
    if (IS_DEMO_MODE) return demoApi.createProject(payload)
    return request<Project>('/projects', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },
  updateProject(projectId: string, payload: { name?: string; description?: string }): Promise<Project> {
    if (IS_DEMO_MODE) return demoApi.updateProject(projectId, payload)
    return request<Project>(`/projects/${projectId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
  },
  deleteProject(projectId: string): Promise<{ deleted: boolean }> {
    if (IS_DEMO_MODE) return demoApi.deleteProject(projectId)
    return request<{ deleted: boolean }>(`/projects/${projectId}`, {
      method: 'DELETE',
    })
  },

  // Prototype
  uploadPrototypeFile(projectId: string, file: File): Promise<Project> {
    if (IS_DEMO_MODE) return demoApi.uploadPrototypeFile(projectId, file)
    const form = new FormData()
    form.append('file', file)
    return request<Project>(`/projects/${projectId}/prototype/upload`, {
      method: 'POST',
      body: form,
    })
  },
  updatePrototypeHtml(
    projectId: string,
    payload: { prototypeName: string; prototypeHtml: string },
  ): Promise<Project> {
    if (IS_DEMO_MODE) return demoApi.updatePrototypeHtml(projectId, payload)
    return request<Project>(`/projects/${projectId}/prototype`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    })
  },

  // Requirements
  addRequirement(
    projectId: string,
    payload: { title: string; content: string; sourceType?: 'markdown' | 'text' | 'mcp' },
  ): Promise<Project> {
    if (IS_DEMO_MODE) return demoApi.addRequirement(projectId, payload)
    return request<Project>(`/projects/${projectId}/requirements`, {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },
  uploadRequirementFile(projectId: string, file: File): Promise<Project> {
    if (IS_DEMO_MODE) return demoApi.uploadRequirementFile(projectId, file)
    const form = new FormData()
    form.append('file', file)
    return request<Project>(`/projects/${projectId}/requirements/upload`, {
      method: 'POST',
      body: form,
    })
  },
  updateRequirement(
    projectId: string,
    docId: string,
    payload: { title?: string; content?: string },
  ): Promise<Project> {
    if (IS_DEMO_MODE) return demoApi.updateRequirement(projectId, docId, payload)
    return request<Project>(`/projects/${projectId}/requirements/${docId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
  },
  deleteRequirement(projectId: string, docId: string): Promise<Project> {
    if (IS_DEMO_MODE) return demoApi.deleteRequirement(projectId, docId)
    return request<Project>(`/projects/${projectId}/requirements/${docId}`, {
      method: 'DELETE',
    })
  },

  // Flows
  createFlow(projectId: string, payload: FlowDraft): Promise<Flow> {
    if (IS_DEMO_MODE) return demoApi.createFlow(projectId, payload)
    return request<Flow>(`/projects/${projectId}/flows`, {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },
  updateFlow(projectId: string, flowId: string, payload: Partial<FlowDraft>): Promise<Flow> {
    if (IS_DEMO_MODE) return demoApi.updateFlow(projectId, flowId, payload)
    return request<Flow>(`/projects/${projectId}/flows/${flowId}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    })
  },
  deleteFlow(projectId: string, flowId: string): Promise<{ deleted: boolean }> {
    if (IS_DEMO_MODE) return demoApi.deleteFlow(projectId, flowId)
    return request<{ deleted: boolean }>(`/projects/${projectId}/flows/${flowId}`, {
      method: 'DELETE',
    })
  },

  exportStandaloneHtmlUrl(projectId: string): string {
    return `${API_BASE}/projects/${projectId}/export/html`
  },

  // MCP Servers
  listMcpServers(): Promise<McpServerConfig[]> {
    if (IS_DEMO_MODE) return demoApi.listMcpServers()
    return request<McpServerConfig[]>('/mcp/servers')
  },
  createMcpServer(payload: Omit<McpServerConfig, 'id' | 'createdAt'>): Promise<McpServerConfig> {
    return request<McpServerConfig>('/mcp/servers', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },
  importMcpJson(rawJson: string): Promise<McpServerConfig[]> {
    return request<McpServerConfig[]>('/mcp/import', {
      method: 'POST',
      body: JSON.stringify({ rawJson }),
    })
  },
  updateMcpServer(
    serverId: string,
    payload: Partial<Omit<McpServerConfig, 'id' | 'createdAt'>>,
  ): Promise<McpServerConfig> {
    return request<McpServerConfig>(`/mcp/servers/${serverId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
  },
  deleteMcpServer(serverId: string): Promise<{ deleted: boolean }> {
    return request<{ deleted: boolean }>(`/mcp/servers/${serverId}`, {
      method: 'DELETE',
    })
  },
  probeMcpServer(serverId: string): Promise<McpProbeResponse> {
    return request<McpProbeResponse>(`/mcp/servers/${serverId}/probe`, {
      method: 'POST',
    })
  },

  // Pi RPC & Model Engine
  getPiStatus(): Promise<PiStatusResponse> {
    if (IS_DEMO_MODE) return demoApi.getPiStatus()
    return request<PiStatusResponse>('/pi/status')
  },
  updatePiConfig(payload: PiConfigUpdate): Promise<PiStatusResponse> {
    return request<PiStatusResponse>('/pi/config', {
      method: 'PUT',
      body: JSON.stringify(payload),
    })
  },
  testApiConnection(payload: {
    apiProtocol: PiApiProtocol
    apiBaseUrl: string
    apiKey?: string | null
    apiModel: string
  }): Promise<ApiTestResponse> {
    return request<ApiTestResponse>('/pi/test-api', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },
  getProjectSuggestions(projectId: string, force = false): Promise<SuggestionsResponse> {
    if (IS_DEMO_MODE) return demoApi.getProjectSuggestions()
    return request<SuggestionsResponse>(`/pi/projects/${projectId}/suggestions`, {
      method: 'POST',
      body: JSON.stringify({ force }),
    })
  },

  // Chat Sessions
  listSessions(projectId: string): Promise<ChatSessionSummary[]> {
    if (IS_DEMO_MODE) return demoApi.listSessions()
    return request<ChatSessionSummary[]>(`/projects/${projectId}/sessions`)
  },
  createSession(projectId: string, title = '新会话'): Promise<ChatSession> {
    if (IS_DEMO_MODE) return demoApi.createSession(projectId, title)
    return request<ChatSession>(`/projects/${projectId}/sessions`, {
      method: 'POST',
      body: JSON.stringify({ title }),
    })
  },
  getSession(projectId: string, sessionId: string): Promise<ChatSession> {
    if (IS_DEMO_MODE) return demoApi.getSession(projectId, sessionId)
    return request<ChatSession>(`/projects/${projectId}/sessions/${sessionId}`)
  },
  renameSession(projectId: string, sessionId: string, title: string): Promise<ChatSession> {
    return request<ChatSession>(`/projects/${projectId}/sessions/${sessionId}`, {
      method: 'PATCH',
      body: JSON.stringify({ title }),
    })
  },
  deleteSession(projectId: string, sessionId: string): Promise<{ deleted: boolean }> {
    if (IS_DEMO_MODE) return demoApi.deleteSession()
    return request<{ deleted: boolean }>(`/projects/${projectId}/sessions/${sessionId}`, {
      method: 'DELETE',
    })
  },

  async streamPiPlan(
    projectId: string,
    payload: {
      instruction: string
      sessionId?: string | null
      targetMode?: PlanTargetMode
      targetFlowId?: string | null
      focusStepIndex?: number | null
      domElements: DomElementInfo[]
      includeMcpIds?: string[]
    },
    handlers: {
      onSession?: (data: { sessionId: string; title: string }) => void
      onStatus?: (data: { phase: string; message: string }) => void
      onToken?: (delta: string) => void
      onTool?: (data: { status: string; name: string }) => void
      onFlow?: (flow: FlowDraft) => void
      onError?: (message: string) => void
      onDone?: (data: { text: string; hasFlow: boolean }) => void
    },
    signal?: AbortSignal,
  ): Promise<void> {
    const res = await fetch(`${API_BASE}/pi/projects/${projectId}/plan`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
      signal,
    })

    if (!res.ok || !res.body) {
      let msg = `请求失败（HTTP ${res.status}）`
      try {
        const j = (await res.json()) as { detail?: string }
        if (j.detail) msg = j.detail
      } catch {
        // ignore
      }
      handlers.onError?.(msg)
      return
    }

    const reader = res.body.getReader()
    const decoder = new TextDecoder('utf-8')
    let buffer = ''

    while (true) {
      const { value, done } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })

      const frames = buffer.split('\n\n')
      buffer = frames.pop() ?? ''

      for (const frame of frames) {
        if (!frame.trim()) continue
        let eventName = 'message'
        let dataLine = ''
        for (const line of frame.split('\n')) {
          if (line.startsWith('event:')) eventName = line.slice(6).trim()
          else if (line.startsWith('data:')) dataLine += line.slice(5).trim()
        }
        if (!dataLine) continue
        try {
          const parsed = JSON.parse(dataLine) as Record<string, unknown>
          if (eventName === 'session') {
            handlers.onSession?.(parsed as { sessionId: string; title: string })
          } else if (eventName === 'status') {
            handlers.onStatus?.(parsed as { phase: string; message: string })
          } else if (eventName === 'token') {
            handlers.onToken?.(String(parsed.delta ?? ''))
          } else if (eventName === 'tool') {
            handlers.onTool?.(parsed as { status: string; name: string })
          } else if (eventName === 'flow') {
            handlers.onFlow?.(parsed as unknown as FlowDraft)
          } else if (eventName === 'error') {
            handlers.onError?.(String(parsed.message ?? 'Pi 执行失败'))
          } else if (eventName === 'done') {
            handlers.onDone?.(parsed as { text: string; hasFlow: boolean })
          }
        } catch {
          // ignore malformed event chunk
        }
      }
    }
  },
}
