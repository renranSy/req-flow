import { buildDemoProject } from '@/demo/demoData'
import type {
  ChatSession,
  ChatSessionSummary,
  Flow,
  FlowDraft,
  McpServerConfig,
  PiStatusResponse,
  Project,
  ProjectSummary,
  SuggestionsResponse,
} from '@/types/reqflow'

const STORAGE_KEY = 'reqflow_demo_projects_v1'

function uid(prefix: string): string {
  return `${prefix}_${Math.random().toString(36).slice(2, 10)}`
}

function loadProjects(): Project[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (raw) {
      const parsed = JSON.parse(raw) as Project[]
      if (Array.isArray(parsed) && parsed.length > 0) return parsed
    }
  } catch {
    // ignore storage parse failure
  }
  const initial = [buildDemoProject()]
  saveProjects(initial)
  return initial
}

function saveProjects(projects: Project[]) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(projects))
  } catch {
    // ignore quota error in static demo
  }
}

function clone<T>(val: T): T {
  return JSON.parse(JSON.stringify(val)) as T
}

export const demoApi = {
  async listProjects(): Promise<ProjectSummary[]> {
    return loadProjects().map((p) => ({
      id: p.id,
      name: p.name,
      description: p.description,
      prototypeName: p.prototypeName,
      flowCount: p.flows.length,
      requirementCount: p.requirements.length,
      updatedAt: p.updatedAt,
    }))
  },

  async getProject(projectId: string): Promise<Project> {
    const found = loadProjects().find((p) => p.id === projectId)
    if (!found) throw new Error('项目不存在')
    return clone(found)
  },

  async createProject(payload: {
    name: string
    description?: string
    prototypeName?: string
    prototypeHtml?: string
  }): Promise<Project> {
    const list = loadProjects()
    const now = new Date().toISOString()
    const created: Project = {
      id: uid('proj'),
      name: payload.name.trim(),
      description: (payload.description ?? '').trim(),
      prototypeName: payload.prototypeName || 'prototype.html',
      prototypeHtml: payload.prototypeHtml ?? '',
      requirements: [],
      flows: [],
      createdAt: now,
      updatedAt: now,
    }
    list.unshift(created)
    saveProjects(list)
    return clone(created)
  },

  async updateProject(
    projectId: string,
    payload: { name?: string; description?: string },
  ): Promise<Project> {
    const list = loadProjects()
    const target = list.find((p) => p.id === projectId)
    if (!target) throw new Error('项目不存在')
    if (payload.name !== undefined) target.name = payload.name.trim()
    if (payload.description !== undefined) target.description = payload.description.trim()
    target.updatedAt = new Date().toISOString()
    saveProjects(list)
    return clone(target)
  },

  async deleteProject(projectId: string): Promise<{ deleted: boolean }> {
    const list = loadProjects().filter((p) => p.id !== projectId)
    saveProjects(list.length > 0 ? list : [buildDemoProject()])
    return { deleted: true }
  },

  async uploadPrototypeFile(projectId: string, file: File): Promise<Project> {
    const html = await file.text()
    return this.updatePrototypeHtml(projectId, {
      prototypeName: file.name || 'prototype.html',
      prototypeHtml: html,
    })
  },

  async updatePrototypeHtml(
    projectId: string,
    payload: { prototypeName: string; prototypeHtml: string },
  ): Promise<Project> {
    const list = loadProjects()
    const target = list.find((p) => p.id === projectId)
    if (!target) throw new Error('项目不存在')
    target.prototypeName = payload.prototypeName
    target.prototypeHtml = payload.prototypeHtml
    target.updatedAt = new Date().toISOString()
    saveProjects(list)
    return clone(target)
  },

  async addRequirement(
    projectId: string,
    payload: { title: string; content: string; sourceType?: 'markdown' | 'text' | 'mcp' },
  ): Promise<Project> {
    const list = loadProjects()
    const target = list.find((p) => p.id === projectId)
    if (!target) throw new Error('项目不存在')
    target.requirements.push({
      id: uid('doc'),
      title: payload.title.trim(),
      content: payload.content,
      sourceType: payload.sourceType ?? 'markdown',
      updatedAt: new Date().toISOString(),
    })
    target.updatedAt = new Date().toISOString()
    saveProjects(list)
    return clone(target)
  },

  async uploadRequirementFile(projectId: string, file: File): Promise<Project> {
    const content = await file.text()
    return this.addRequirement(projectId, {
      title: file.name || '需求文档.md',
      content,
      sourceType: file.name.toLowerCase().endsWith('.md') ? 'markdown' : 'text',
    })
  },

  async updateRequirement(
    projectId: string,
    docId: string,
    payload: { title?: string; content?: string },
  ): Promise<Project> {
    const list = loadProjects()
    const target = list.find((p) => p.id === projectId)
    if (!target) throw new Error('项目不存在')
    const doc = target.requirements.find((d) => d.id === docId)
    if (!doc) throw new Error('需求文档不存在')
    if (payload.title !== undefined) doc.title = payload.title.trim()
    if (payload.content !== undefined) doc.content = payload.content
    doc.updatedAt = new Date().toISOString()
    target.updatedAt = new Date().toISOString()
    saveProjects(list)
    return clone(target)
  },

  async deleteRequirement(projectId: string, docId: string): Promise<Project> {
    const list = loadProjects()
    const target = list.find((p) => p.id === projectId)
    if (!target) throw new Error('项目不存在')
    target.requirements = target.requirements.filter((d) => d.id !== docId)
    target.updatedAt = new Date().toISOString()
    saveProjects(list)
    return clone(target)
  },

  async createFlow(projectId: string, payload: FlowDraft): Promise<Flow> {
    const list = loadProjects()
    const target = list.find((p) => p.id === projectId)
    if (!target) throw new Error('项目不存在')
    const now = new Date().toISOString()
    const created: Flow = {
      id: uid('flow'),
      name: payload.name.trim(),
      description: (payload.description ?? '').trim(),
      source: payload.source,
      steps: clone(payload.steps),
      createdAt: now,
      updatedAt: now,
    }
    target.flows.push(created)
    target.updatedAt = now
    saveProjects(list)
    return clone(created)
  },

  async updateFlow(
    projectId: string,
    flowId: string,
    payload: Partial<FlowDraft>,
  ): Promise<Flow> {
    const list = loadProjects()
    const target = list.find((p) => p.id === projectId)
    if (!target) throw new Error('项目不存在')
    const flow = target.flows.find((f) => f.id === flowId)
    if (!flow) throw new Error('流程不存在')
    if (payload.name !== undefined) flow.name = payload.name.trim()
    if (payload.description !== undefined) flow.description = payload.description.trim()
    if (payload.source !== undefined) flow.source = payload.source
    if (payload.steps !== undefined) flow.steps = clone(payload.steps)
    flow.updatedAt = new Date().toISOString()
    target.updatedAt = flow.updatedAt
    saveProjects(list)
    return clone(flow)
  },

  async deleteFlow(projectId: string, flowId: string): Promise<{ deleted: boolean }> {
    const list = loadProjects()
    const target = list.find((p) => p.id === projectId)
    if (!target) throw new Error('项目不存在')
    target.flows = target.flows.filter((f) => f.id !== flowId)
    target.updatedAt = new Date().toISOString()
    saveProjects(list)
    return { deleted: true }
  },

  async listMcpServers(): Promise<McpServerConfig[]> {
    return []
  },

  async listSessions(): Promise<ChatSessionSummary[]> {
    return []
  },

  async createSession(projectId: string, title = '新会话'): Promise<ChatSession> {
    const now = new Date().toISOString()
    return { id: uid('sess'), projectId, title, messages: [], createdAt: now, updatedAt: now }
  },

  async getSession(projectId: string, sessionId: string): Promise<ChatSession> {
    const now = new Date().toISOString()
    return { id: sessionId, projectId, title: '新会话', messages: [], createdAt: now, updatedAt: now }
  },

  async deleteSession(): Promise<{ deleted: boolean }> {
    return { deleted: true }
  },

  async getPiStatus(): Promise<PiStatusResponse> {
    return {
      available: false,
      bundledReady: false,
      piVersion: null,
      error: '当前为 GitHub Pages 静态演示环境，本地启动后可启用内置 Pi 与通用 MCP。',
      config: {
        apiProtocol: 'openai-completions',
        apiBaseUrl: 'https://api.openai.com/v1',
        hasApiKey: false,
        apiKeyMasked: '',
        apiModel: 'gpt-4o-mini',
      },
    }
  },

  async getProjectSuggestions(): Promise<SuggestionsResponse> {
    return { prompts: [], source: 'fallback' }
  },

  resetDemoStorage() {
    saveProjects([buildDemoProject()])
  },
}
