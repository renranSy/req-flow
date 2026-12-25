from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex[:10]}"


ActionType = Literal["click", "input", "select", "wait", "highlight", "scroll"]


class ElementLocator(BaseModel):
    css: str = ""
    text: str = ""
    tag: str = ""
    testId: str = ""
    ariaLabel: str = ""
    placeholder: str = ""
    name: str = ""


class FlowStep(BaseModel):
    id: str = Field(default_factory=lambda: new_id("step"))
    type: ActionType = "click"
    title: str = ""
    narration: str = ""
    locator: ElementLocator = Field(default_factory=ElementLocator)
    value: str = ""
    delayMs: int = 900


class Flow(BaseModel):
    id: str = Field(default_factory=lambda: new_id("flow"))
    name: str
    description: str = ""
    source: Literal["manual", "ai", "mixed"] = "manual"
    steps: list[FlowStep] = Field(default_factory=list)
    createdAt: str = Field(default_factory=utc_now_iso)
    updatedAt: str = Field(default_factory=utc_now_iso)


class RequirementDoc(BaseModel):
    id: str = Field(default_factory=lambda: new_id("doc"))
    title: str
    content: str
    sourceType: Literal["markdown", "text", "mcp"] = "markdown"
    updatedAt: str = Field(default_factory=utc_now_iso)


class Project(BaseModel):
    id: str = Field(default_factory=lambda: new_id("proj"))
    name: str
    description: str = ""
    prototypeName: str = "prototype.html"
    prototypeHtml: str = ""
    requirements: list[RequirementDoc] = Field(default_factory=list)
    flows: list[Flow] = Field(default_factory=list)
    suggestedPrompts: list[str] = Field(default_factory=list)
    suggestionsFingerprint: str = ""
    createdAt: str = Field(default_factory=utc_now_iso)
    updatedAt: str = Field(default_factory=utc_now_iso)


class ProjectSummary(BaseModel):
    id: str
    name: str
    description: str
    prototypeName: str
    flowCount: int
    requirementCount: int
    updatedAt: str


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = ""
    prototypeName: str = "prototype.html"
    prototypeHtml: str = ""


class ProjectUpdate(BaseModel):
    name: str | None = None
    description: str | None = None


class PrototypeUpdate(BaseModel):
    prototypeName: str = "prototype.html"
    prototypeHtml: str


class RequirementDocCreate(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    content: str = ""
    sourceType: Literal["markdown", "text", "mcp"] = "markdown"


class RequirementDocUpdate(BaseModel):
    title: str | None = None
    content: str | None = None


class FlowCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = ""
    source: Literal["manual", "ai", "mixed"] = "manual"
    steps: list[FlowStep] = Field(default_factory=list)


class FlowUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    source: Literal["manual", "ai", "mixed"] | None = None
    steps: list[FlowStep] | None = None


class McpServerConfig(BaseModel):
    id: str = Field(default_factory=lambda: new_id("mcp"))
    name: str = Field(min_length=1, max_length=100)
    transport: Literal["stdio", "http", "sse"] = "stdio"
    command: str = ""
    args: list[str] = Field(default_factory=list)
    url: str = ""
    description: str = ""
    enabled: bool = True
    env: dict[str, str] = Field(default_factory=dict)
    headers: dict[str, str] = Field(default_factory=dict)
    createdAt: str = Field(default_factory=utc_now_iso)


class McpServerCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    transport: Literal["stdio", "http", "sse"] = "stdio"
    command: str = ""
    args: list[str] = Field(default_factory=list)
    url: str = ""
    description: str = ""
    enabled: bool = True
    env: dict[str, str] = Field(default_factory=dict)
    headers: dict[str, str] = Field(default_factory=dict)


class McpServerUpdate(BaseModel):
    name: str | None = None
    transport: Literal["stdio", "http", "sse"] | None = None
    command: str | None = None
    args: list[str] | None = None
    url: str | None = None
    description: str | None = None
    enabled: bool | None = None
    env: dict[str, str] | None = None
    headers: dict[str, str] | None = None


class McpImportRequest(BaseModel):
    rawJson: str = Field(min_length=2)


class McpToolInfo(BaseModel):
    name: str
    description: str = ""
    inputSchema: dict[str, Any] = Field(default_factory=dict)


class McpProbeResponse(BaseModel):
    ok: bool
    message: str
    serverName: str = ""
    serverVersion: str = ""
    tools: list[McpToolInfo] = Field(default_factory=list)


class DomElementInfo(BaseModel):
    tag: str
    text: str = ""
    css: str = ""
    testId: str = ""
    ariaLabel: str = ""
    placeholder: str = ""
    name: str = ""
    type: str = ""
    options: list[str] = Field(default_factory=list)


class ChatMessageRecord(BaseModel):
    id: str = Field(default_factory=lambda: new_id("msg"))
    role: Literal["user", "assistant"]
    content: str = ""
    targetMode: Literal["create", "refine"] = "create"
    targetFlowId: str | None = None
    focusStepIndex: int | None = None
    focusStepTitle: str | None = None
    plannedFlow: dict[str, Any] | None = None
    error: str | None = None
    createdAt: str = Field(default_factory=utc_now_iso)


class ChatSession(BaseModel):
    id: str = Field(default_factory=lambda: new_id("sess"))
    projectId: str
    title: str = "新会话"
    messages: list[ChatMessageRecord] = Field(default_factory=list)
    createdAt: str = Field(default_factory=utc_now_iso)
    updatedAt: str = Field(default_factory=utc_now_iso)


class ChatSessionSummary(BaseModel):
    id: str
    projectId: str
    title: str
    messageCount: int
    updatedAt: str


class ChatSessionCreate(BaseModel):
    title: str = "新会话"


class ChatSessionUpdate(BaseModel):
    title: str = Field(min_length=1, max_length=100)


class PlanRequest(BaseModel):
    instruction: str = Field(min_length=1, max_length=4000)
    sessionId: str | None = None
    targetMode: Literal["create", "refine"] = "create"
    targetFlowId: str | None = None
    focusStepIndex: int | None = None
    domElements: list[DomElementInfo] = Field(default_factory=list)
    includeMcpIds: list[str] = Field(default_factory=list)
    history: list[dict[str, Any]] = Field(default_factory=list)


PiApiProtocol = Literal[
    "openai-completions",
    "openai-responses",
    "anthropic-messages",
    "google-generative-ai",
]


class PiRuntimeConfig(BaseModel):
    apiProtocol: PiApiProtocol = "openai-completions"
    apiBaseUrl: str = "https://api.openai.com/v1"
    apiKey: str = ""
    apiModel: str = "gpt-4o-mini"


class PiRuntimeConfigPublic(BaseModel):
    apiProtocol: PiApiProtocol = "openai-completions"
    apiBaseUrl: str = "https://api.openai.com/v1"
    hasApiKey: bool = False
    apiKeyMasked: str = ""
    apiModel: str = "gpt-4o-mini"


class PiConfigUpdate(BaseModel):
    apiProtocol: PiApiProtocol = "openai-completions"
    apiBaseUrl: str = "https://api.openai.com/v1"
    apiKey: str | None = None
    clearApiKey: bool = False
    apiModel: str = "gpt-4o-mini"


class PiStatusResponse(BaseModel):
    available: bool
    bundledReady: bool = False
    piVersion: str | None = None
    error: str | None = None
    config: PiRuntimeConfigPublic


class ApiTestRequest(BaseModel):
    apiProtocol: PiApiProtocol = "openai-completions"
    apiBaseUrl: str
    apiKey: str | None = None
    apiModel: str


class ApiTestResponse(BaseModel):
    ok: bool
    message: str
    latencyMs: int | None = None


class SuggestionsRequest(BaseModel):
    force: bool = False


class SuggestionsResponse(BaseModel):
    prompts: list[str]
    source: Literal["ai", "cached", "fallback"] = "ai"
