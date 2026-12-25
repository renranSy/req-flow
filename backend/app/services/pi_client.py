from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
import shutil
import subprocess
import threading
import time
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx

from app.config import settings
from app.models import (
    ApiTestResponse,
    ChatMessageRecord,
    DomElementInfo,
    ElementLocator,
    Flow,
    FlowCreate,
    FlowStep,
    McpServerConfig,
    PiApiProtocol,
    PiRuntimeConfig,
    PiRuntimeConfigPublic,
    PiStatusResponse,
    Project,
)

_cached_bundled_version: str | None = None


def mask_api_key(key: str) -> str:
    trimmed = (key or "").strip()
    if not trimmed:
        return ""
    if len(trimmed) <= 8:
        return "*" * len(trimmed)
    return f"{trimmed[:4]}••••{trimmed[-4:]}"


def to_public_config(config: PiRuntimeConfig) -> PiRuntimeConfigPublic:
    return PiRuntimeConfigPublic(
        apiProtocol=config.apiProtocol,
        apiBaseUrl=config.apiBaseUrl,
        hasApiKey=bool(config.apiKey.strip()),
        apiKeyMasked=mask_api_key(config.apiKey),
        apiModel=config.apiModel,
    )


def get_bundled_pi_extension() -> Path | None:
    ext = settings.pi_runtime_dir / "extensions" / "reqflow-planner.ts"
    return ext if ext.is_file() else None


def get_bundled_pi_cli() -> Path | None:
    """Resolve the project-bundled Pi CLI script inside backend/pi-runtime (never global PATH)."""
    candidates = [
        settings.pi_runtime_dir / "node_modules" / "@earendil-works" / "pi-coding-agent" / "dist" / "cli.js",
        settings.pi_runtime_dir / "node_modules" / "@mariozechner" / "pi-coding-agent" / "dist" / "cli.js",
    ]
    for path in candidates:
        if path.is_file():
            return path
    return None


def _get_node_bin() -> str | None:
    return shutil.which("node")


def get_bundled_pi_version() -> tuple[bool, str | None, str | None]:
    global _cached_bundled_version
    cli_path = get_bundled_pi_cli()
    if not cli_path:
        return (
            False,
            None,
            "项目内置 Pi 运行时缺失，请在 backend/pi-runtime 目录执行 pnpm install 安装依赖。",
        )
    node_bin = _get_node_bin()
    if not node_bin:
        return False, None, "未检测到 Node.js 运行环境，无法启动项目内置 Pi 引擎。"

    if _cached_bundled_version:
        return True, _cached_bundled_version, None

    try:
        proc = subprocess.run(
            [node_bin, str(cli_path), "--version"],
            capture_output=True,
            text=True,
            timeout=10,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode == 0:
            lines = (proc.stdout or proc.stderr or "").strip().splitlines()
            ver = lines[0] if lines else "bundled"
            _cached_bundled_version = ver
            return True, ver, None
        err = (proc.stderr or proc.stdout or f"退出码 {proc.returncode}").strip()
        return False, None, f"项目内置 Pi 启动异常：{err[:300]}"
    except Exception as exc:
        return False, None, f"检测项目内置 Pi 失败：{exc}"


def check_pi_status(config: PiRuntimeConfig) -> PiStatusResponse:
    pub = to_public_config(config)
    bundled_ok, version, runtime_err = get_bundled_pi_version()
    if not bundled_ok:
        return PiStatusResponse(
            available=False,
            bundledReady=False,
            piVersion=None,
            error=runtime_err,
            config=pub,
        )

    base = config.apiBaseUrl.strip()
    model = config.apiModel.strip()
    has_key = bool(config.apiKey.strip())
    is_local = any(h in base.lower() for h in ("localhost", "127.0.0.1", "0.0.0.0"))

    if not base or not model:
        return PiStatusResponse(
            available=False,
            bundledReady=True,
            piVersion=version,
            error="请填写 Base URL 和模型名称（Model）。",
            config=pub,
        )

    if not has_key and not is_local:
        return PiStatusResponse(
            available=False,
            bundledReady=True,
            piVersion=version,
            error="请配置 API Key（本地 Ollama/vLLM 地址可留空）。",
            config=pub,
        )

    return PiStatusResponse(
        available=True,
        bundledReady=True,
        piVersion=version,
        error=None,
        config=pub,
    )


async def test_api_connection(
    protocol: PiApiProtocol,
    base_url: str,
    api_key: str,
    model: str,
) -> ApiTestResponse:
    cleaned = base_url.strip().rstrip("/")
    model_id = model.strip()
    key = api_key.strip()
    start = time.perf_counter()

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            if protocol == "anthropic-messages":
                url = cleaned if cleaned.endswith("/messages") else f"{cleaned}/messages"
                headers = {
                    "Content-Type": "application/json",
                    "anthropic-version": "2023-06-01",
                }
                if key:
                    headers["x-api-key"] = key
                body = {
                    "model": model_id,
                    "max_tokens": 8,
                    "messages": [{"role": "user", "content": "Reply OK"}],
                }
                resp = await client.post(url, headers=headers, json=body)
            elif protocol == "openai-responses":
                url = cleaned if cleaned.endswith("/responses") else f"{cleaned}/responses"
                headers = {"Content-Type": "application/json"}
                if key:
                    headers["Authorization"] = f"Bearer {key}"
                body = {"model": model_id, "input": "Reply OK", "max_output_tokens": 16}
                resp = await client.post(url, headers=headers, json=body)
            elif protocol == "google-generative-ai":
                url = f"{cleaned}/models/{model_id}:generateContent"
                headers = {"Content-Type": "application/json"}
                if key:
                    headers["x-goog-api-key"] = key
                body = {"contents": [{"parts": [{"text": "Reply OK"}]}]}
                resp = await client.post(url, headers=headers, json=body)
            else:
                url = (
                    cleaned
                    if cleaned.endswith("/chat/completions")
                    else f"{cleaned}/chat/completions"
                )
                headers = {"Content-Type": "application/json"}
                if key:
                    headers["Authorization"] = f"Bearer {key}"
                body = {
                    "model": model_id,
                    "messages": [{"role": "user", "content": "Reply with OK"}],
                    "max_tokens": 8,
                    "temperature": 0,
                }
                resp = await client.post(url, headers=headers, json=body)

        elapsed_ms = int((time.perf_counter() - start) * 1000)
        if resp.status_code == 200:
            return ApiTestResponse(
                ok=True,
                message=f"连接成功，模型 {model_id} 响应正常。",
                latencyMs=elapsed_ms,
            )
        return ApiTestResponse(
            ok=False,
            message=f"接口返回 HTTP {resp.status_code}：{resp.text[:300]}",
            latencyMs=elapsed_ms,
        )
    except Exception as exc:
        return ApiTestResponse(ok=False, message=f"请求失败：{exc}")


GENERIC_FALLBACK_PROMPTS = [
    "结合当前原型与需求文档，规划一条核心主流程演示",
    "规划一条包含表单填写、提交反馈与结果核验的完整交互流程",
    "检查当前原型是否遗漏需求文档中的异常或边界分支，并生成建议演示流",
]


def compute_project_context_fingerprint(project: Project) -> str:
    hasher = hashlib.sha256()
    hasher.update((project.name or "").encode("utf-8"))
    hasher.update(b"\x00")
    hasher.update((project.prototypeHtml or "").encode("utf-8"))
    for doc in project.requirements:
        hasher.update(b"\x00")
        hasher.update((doc.title + "\n" + doc.content).encode("utf-8"))
    return hasher.hexdigest()[:16]


def _extract_readable_html_summary(html: str, limit: int = 5000) -> str:
    if not html:
        return ""
    cleaned = re.sub(r"<style[\s\S]*?</style>", " ", html, flags=re.IGNORECASE)
    cleaned = re.sub(r"<script[\s\S]*?</script>", " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"<[^>]+>", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned[:limit]


def _parse_prompts_from_text(text: str) -> list[str]:
    candidates: list[str] = []
    for match in re.finditer(r"```(?:json)?\s*(\[[\s\S]*?\])\s*```", text, re.IGNORECASE):
        candidates.append(match.group(1))
    first_bracket = text.find("[")
    last_bracket = text.rfind("]")
    if first_bracket != -1 and last_bracket > first_bracket:
        candidates.append(text[first_bracket : last_bracket + 1])

    for raw in candidates:
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, list):
            cleaned = [str(item).strip() for item in parsed if isinstance(item, str) and str(item).strip()]
            if len(cleaned) >= 3:
                return cleaned[:3]
    return []


async def generate_project_suggestions(
    project: Project,
    config: PiRuntimeConfig,
) -> tuple[list[str], str]:
    """Generate 3 concise, project-specific recommended demo flow prompts using the configured model."""
    status = check_pi_status(config)
    has_context = bool((project.prototypeHtml or "").strip() or project.requirements)
    if not status.available or not has_context:
        return list(GENERIC_FALLBACK_PROMPTS), "fallback"

    html_text = _extract_readable_html_summary(project.prototypeHtml or "", limit=4500)
    req_parts = [f"【{d.title}】{d.content[:1500]}" for d in project.requirements[:4]]
    req_summary = "\n".join(req_parts) if req_parts else "（暂无单独需求文档）"

    prompt = f"""你是资深产品经理助手。请阅读以下项目原型文本与需求文档，为产品经理推荐 **3 条最值得在需求评审会上演示的业务流程规划指令**。

项目名称：{project.name}
原型文件：{project.prototypeName}

原型页面核心内容摘要：
{html_text or "（暂无原型内容）"}

需求文档摘要：
{req_summary}

要求：
1. 必须严格紧扣当前项目的实际模块、页面角色或业务场景，不要编造与当前项目无关的业务；
2. 3 条推荐应覆盖不同角度（例如：主业务流程、管理/配置或角色协作路径、异常/状态流转或边界校验）；
3. 每条用简洁自然的中文祈使句表达，控制在 18~36 个字之间，便于直接作为提问指令点击发送；
4. 仅返回一个 JSON 字符串数组，格式如：["指令1", "指令2", "指令3"]，不要附加多余解释。"""

    cleaned_base = config.apiBaseUrl.strip().rstrip("/")
    model_id = config.apiModel.strip()
    key = config.apiKey.strip()
    protocol = config.apiProtocol

    try:
        async with httpx.AsyncClient(timeout=25.0) as client:
            if protocol == "anthropic-messages":
                url = cleaned_base if cleaned_base.endswith("/messages") else f"{cleaned_base}/messages"
                headers = {"Content-Type": "application/json", "anthropic-version": "2023-06-01"}
                if key:
                    headers["x-api-key"] = key
                resp = await client.post(
                    url,
                    headers=headers,
                    json={
                        "model": model_id,
                        "max_tokens": 360,
                        "temperature": 0.4,
                        "messages": [{"role": "user", "content": prompt}],
                    },
                )
                if resp.status_code != 200:
                    return list(GENERIC_FALLBACK_PROMPTS), "fallback"
                blocks = resp.json().get("content") or []
                text = "\n".join(b.get("text", "") for b in blocks if isinstance(b, dict))
            elif protocol == "openai-responses":
                url = cleaned_base if cleaned_base.endswith("/responses") else f"{cleaned_base}/responses"
                headers = {"Content-Type": "application/json"}
                if key:
                    headers["Authorization"] = f"Bearer {key}"
                resp = await client.post(
                    url,
                    headers=headers,
                    json={"model": model_id, "input": prompt, "max_output_tokens": 360},
                )
                if resp.status_code != 200:
                    return list(GENERIC_FALLBACK_PROMPTS), "fallback"
                data = resp.json()
                text = str(data.get("output_text") or "")
                if not text:
                    parts: list[str] = []
                    for item in data.get("output") or []:
                        for c in item.get("content") or []:
                            if isinstance(c, dict) and c.get("text"):
                                parts.append(str(c["text"]))
                    text = "\n".join(parts)
            elif protocol == "google-generative-ai":
                url = f"{cleaned_base}/models/{model_id}:generateContent"
                headers = {"Content-Type": "application/json"}
                if key:
                    headers["x-goog-api-key"] = key
                resp = await client.post(
                    url,
                    headers=headers,
                    json={"contents": [{"parts": [{"text": prompt}]}]},
                )
                if resp.status_code != 200:
                    return list(GENERIC_FALLBACK_PROMPTS), "fallback"
                cands = resp.json().get("candidates") or []
                parts = (cands[0].get("content") or {}).get("parts") or [] if cands else []
                text = "\n".join(str(p.get("text") or "") for p in parts if isinstance(p, dict))
            else:
                url = (
                    cleaned_base
                    if cleaned_base.endswith("/chat/completions")
                    else f"{cleaned_base}/chat/completions"
                )
                headers = {"Content-Type": "application/json"}
                if key:
                    headers["Authorization"] = f"Bearer {key}"
                resp = await client.post(
                    url,
                    headers=headers,
                    json={
                        "model": model_id,
                        "temperature": 0.4,
                        "max_tokens": 360,
                        "messages": [{"role": "user", "content": prompt}],
                    },
                )
                if resp.status_code != 200:
                    return list(GENERIC_FALLBACK_PROMPTS), "fallback"
                choices = resp.json().get("choices") or []
                text = str((choices[0].get("message") or {}).get("content") or "") if choices else ""

        parsed = _parse_prompts_from_text(text)
        if parsed:
            return parsed, "ai"
    except Exception:
        pass

    return list(GENERIC_FALLBACK_PROMPTS), "fallback"


def build_planning_prompt(
    project: Project,
    instruction: str,
    dom_elements: list[DomElementInfo],
    mcp_servers: list[McpServerConfig],
    *,
    target_mode: str = "create",
    current_flow: Flow | None = None,
    focus_step_index: int | None = None,
    session_history: list[ChatMessageRecord] | None = None,
) -> str:
    req_sections = []
    for doc in project.requirements:
        req_sections.append(f"### 文档：{doc.title}\n{doc.content[:4000]}")
    req_text = "\n\n".join(req_sections) if req_sections else "（暂未上传需求文档，请结合原型和产品指令规划）"

    dom_preview = json.dumps(
        [el.model_dump() for el in dom_elements[:120]],
        ensure_ascii=False,
        indent=2,
    )

    mcp_names = [f"- {m.name} ({m.transport}): {m.description}" for m in mcp_servers if m.enabled]
    mcp_text = "\n".join(mcp_names) if mcp_names else "（当前未启用外部 MCP 服务）"

    html_excerpt = (project.prototypeHtml or "")[:14000]

    # Build recent conversation context from current session
    history_block = ""
    if session_history:
        recent = session_history[-10:]
        lines: list[str] = []
        for msg in recent:
            role_name = "产品经理" if msg.role == "user" else "助手"
            snippet = (msg.content or "").strip()[:800]
            if msg.role == "assistant" and msg.plannedFlow:
                pf_name = msg.plannedFlow.get("name", "")
                pf_steps = len(msg.plannedFlow.get("steps") or [])
                snippet += f"\n（该轮曾输出流程「{pf_name}」，共 {pf_steps} 步）"
            if snippet:
                lines.append(f"- **{role_name}**：{snippet}")
        if lines:
            history_block = "\n## 本会话近期对话记录\n" + "\n".join(lines) + "\n"

    # Build current flow context when refining an existing flow
    flow_context_block = ""
    mode_instructions = ""
    if target_mode == "refine" and current_flow is not None:
        flow_json = json.dumps(
            {
                "name": current_flow.name,
                "description": current_flow.description,
                "steps": [
                    {
                        "index": i + 1,
                        "type": s.type,
                        "title": s.title,
                        "narration": s.narration,
                        "value": s.value,
                        "delayMs": s.delayMs,
                        "locator": s.locator.model_dump(),
                    }
                    for i, s in enumerate(current_flow.steps)
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
        focus_note = ""
        if focus_step_index is not None and 0 <= focus_step_index < len(current_flow.steps):
            fs = current_flow.steps[focus_step_index]
            focus_note = (
                f"\n> **本次重点关注第 {focus_step_index + 1} 步**（{fs.title}）："
                "请优先围绕该步骤及其上下游衔接执行修改。\n"
            )
        flow_context_block = f"""
## 当前正在调整的已有流程（请在此基础上修改）
{focus_note}```json
{flow_json}
```
"""
        mode_instructions = (
            "1. 本次任务是**基于上述已有流程进行对话式修改**。请保留产品未要求改动的部分，精准执行增删改、重排或文案润色，然后调用 `submit_flow_script` 提交**完整的修改后流程**。\n"
        )
    else:
        mode_instructions = (
            "1. 本次任务是**规划一条新的完整业务演示流程**，请调用 `submit_flow_script` 提交结构化操作集合。\n"
        )

    return f"""你是 ReqFlow 的交互式需求流程编排助手。你的任务是根据产品经理的业务描述、HTML 原型代码、页面可交互元素清单、需求文档以及可用的 MCP 工具上下文，设计或修改可直接回放的「业务流程操作集合」。

当前工作区已落盘以下只读参考文件（如需查看完整内容可直接读取，请勿修改这些文件）：
- `prototype.html`：完整 HTML 原型
- `dom_catalog.json`：实时提取的可交互元素清单
- `requirements/*.md`：需求文档

## 项目信息
- 项目名称：{project.name}
- 原型文件：{project.prototypeName}

## 需求文档摘要
{req_text}

## 已启用的 MCP 服务
{mcp_text}

## 当前页面可交互元素（实时提取）
```json
{dom_preview}
```

## 原型 HTML 源码片段（包含交互脚本）
```html
{html_excerpt}
```
{flow_context_block}{history_block}
## 产品经理的本次指令
{instruction}

## 执行与输出要求
{mode_instructions}2. 如果 `submit_flow_script` 返回校验错误，请根据错误提示查阅工作区中的 `prototype.html` 与 `dom_catalog.json` 并修正后重新调用，直到校验通过。
3. 严禁编造原型中不存在的 `data-testid` 或 `id`；动态弹窗内的表单元素请核对 HTML 源码里的真实属性；关键业务规则节点建议穿插 `highlight` 步骤。
4. 工具提交通过后，用 2-4 句面向产品经理的简明中文总结本次规划或修改的要点（若为修改流程，请简述改了哪些地方；若发现原型遗漏需求分支请直接指出）；**不要提及 Schema、选择器或工具名称等技术实现细节，也无需在正文粘贴 JSON 代码块**。
"""


def extract_flow_from_text(text: str) -> FlowCreate | None:
    """Extract and validate a FlowCreate JSON object from Pi's output."""
    candidates: list[str] = []
    for match in re.finditer(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", text, re.IGNORECASE):
        candidates.append(match.group(1))

    if not candidates:
        first_brace = text.find("{")
        last_brace = text.rfind("}")
        if first_brace != -1 and last_brace > first_brace:
            candidates.append(text[first_brace : last_brace + 1])

    for raw in reversed(candidates):
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if not isinstance(parsed, dict) or not isinstance(parsed.get("steps"), list):
            continue

        steps: list[FlowStep] = []
        for idx, step_raw in enumerate(parsed["steps"], start=1):
            if not isinstance(step_raw, dict):
                continue
            step_type = step_raw.get("type", "click")
            if step_type not in ("click", "input", "select", "wait", "highlight", "scroll"):
                step_type = "click"
            loc_raw = step_raw.get("locator") or {}
            if not isinstance(loc_raw, dict):
                loc_raw = {}
            locator = ElementLocator(
                css=str(loc_raw.get("css") or ""),
                text=str(loc_raw.get("text") or ""),
                tag=str(loc_raw.get("tag") or ""),
                testId=str(loc_raw.get("testId") or loc_raw.get("test_id") or ""),
                ariaLabel=str(loc_raw.get("ariaLabel") or loc_raw.get("aria_label") or ""),
                placeholder=str(loc_raw.get("placeholder") or ""),
                name=str(loc_raw.get("name") or ""),
            )
            delay_ms = step_raw.get("delayMs", 950)
            try:
                delay_ms = max(250, min(6000, int(delay_ms)))
            except (TypeError, ValueError):
                delay_ms = 950
            steps.append(
                FlowStep(
                    type=step_type,
                    title=str(step_raw.get("title") or f"步骤 {idx}"),
                    narration=str(step_raw.get("narration") or ""),
                    locator=locator,
                    value=str(step_raw.get("value") or ""),
                    delayMs=delay_ms,
                )
            )

        if steps:
            return FlowCreate(
                name=str(parsed.get("name") or "Pi 规划业务流程")[:120],
                description=str(parsed.get("description") or ""),
                source="ai",
                steps=steps,
            )
    return None


async def stream_bundled_pi_plan(
    workspace_dir: Path,
    agent_dir: Path,
    prompt: str,
    config: PiRuntimeConfig,
) -> AsyncIterator[dict[str, Any]]:
    """Run the project-bundled Pi CLI in isolated RPC mode (`pi --mode rpc`)."""
    cli_path = get_bundled_pi_cli()
    node_bin = _get_node_bin()
    if not cli_path or not node_bin:
        yield {
            "event": "error",
            "data": {"message": "项目内置 Pi 运行时不可用，请检查 backend/pi-runtime 依赖与 Node.js 环境。"},
        }
        return

    model_id = config.apiModel.strip()
    if not model_id or not config.apiBaseUrl.strip():
        yield {
            "event": "error",
            "data": {"message": "请先在右上角「Pi 引擎配置」中填写 Base URL、API Key 与模型名称。"},
        }
        return

    cmd = [
        node_bin,
        str(cli_path),
        "--mode",
        "rpc",
        "--no-session",
        "--agent-dir",
        str(agent_dir),
        "--provider",
        "reqflow",
        "--model",
        model_id,
    ]
    ext_path = get_bundled_pi_extension()
    if ext_path:
        cmd.extend(["-e", str(ext_path)])

    sub_env = os.environ.copy()
    sub_env["PI_CODING_AGENT_DIR"] = str(agent_dir)
    sub_env["PI_OFFLINE"] = "1"
    sub_env["REQFLOW_API_KEY"] = config.apiKey.strip() or "ollama"

    yield {
        "event": "status",
        "data": {"phase": "starting", "message": "正在准备演示规划..."},
    }

    try:
        # Use subprocess.Popen + reader threads so it works reliably on Windows under uvicorn --reload (SelectorEventLoop)
        process = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=str(workspace_dir),
            env=sub_env,
        )
    except Exception as exc:
        yield {"event": "error", "data": {"message": f"启动内置 Pi 子进程失败：{type(exc).__name__}: {exc}"}}
        return

    assert process.stdin is not None
    assert process.stdout is not None
    assert process.stderr is not None

    loop = asyncio.get_running_loop()
    stdout_queue: asyncio.Queue[bytes | None] = asyncio.Queue()
    stderr_chunks: list[str] = []

    def _read_stdout_thread() -> None:
        assert process.stdout is not None
        try:
            while True:
                # Strict LF line reading on raw binary stream (does not split on U+2028/U+2029)
                raw_line = process.stdout.readline()
                if not raw_line:
                    break
                loop.call_soon_threadsafe(stdout_queue.put_nowait, raw_line)
        finally:
            loop.call_soon_threadsafe(stdout_queue.put_nowait, None)

    def _read_stderr_thread() -> None:
        assert process.stderr is not None
        while True:
            chunk = process.stderr.read(4096)
            if not chunk:
                break
            stderr_chunks.append(chunk.decode("utf-8", errors="replace"))

    stdout_thread = threading.Thread(target=_read_stdout_thread, daemon=True)
    stderr_thread = threading.Thread(target=_read_stderr_thread, daemon=True)
    stdout_thread.start()
    stderr_thread.start()

    req_id = f"plan-{uuid4().hex[:8]}"
    command_line = json.dumps(
        {"id": req_id, "type": "prompt", "message": prompt},
        ensure_ascii=False,
    ) + "\n"

    try:
        process.stdin.write(command_line.encode("utf-8"))
        process.stdin.flush()
    except Exception as exc:
        process.terminate()
        yield {"event": "error", "data": {"message": f"向 Pi RPC 发送指令失败：{type(exc).__name__}: {exc}"}}
        return

    full_text_parts: list[str] = []
    final_assistant_text = ""
    validated_tool_flow: FlowCreate | None = None
    done = False

    try:
        while not done:
            try:
                raw_line = await asyncio.wait_for(
                    stdout_queue.get(),
                    timeout=settings.pi_timeout_seconds,
                )
            except TimeoutError:
                yield {"event": "error", "data": {"message": "Pi 规划响应超时，已中止本次会话。"}}
                break

            if raw_line is None:
                break

            line = raw_line.rstrip(b"\r\n").decode("utf-8", errors="replace").strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue

            rec_type = record.get("type")

            if rec_type == "response" and record.get("id") == req_id:
                if not record.get("success", True):
                    err = record.get("error") or "Pi RPC 返回失败"
                    yield {"event": "error", "data": {"message": str(err)}}
                    done = True
                    break
                yield {
                    "event": "status",
                    "data": {"phase": "running", "message": "正在梳理原型与业务流程..."},
                }

            elif rec_type == "message_update":
                evt = record.get("assistantMessageEvent") or {}
                evt_type = evt.get("type")
                if evt_type == "text_delta":
                    delta = evt.get("delta", "")
                    if delta:
                        full_text_parts.append(delta)
                        yield {"event": "token", "data": {"delta": delta}}
                elif evt_type == "thinking_start":
                    yield {
                        "event": "status",
                        "data": {"phase": "thinking", "message": "正在梳理业务路径与步骤..."},
                    }
                elif evt_type == "toolcall_start":
                    tc_name = str(evt.get("toolName") or "")
                    if tc_name == "submit_flow_script":
                        msg_text = "正在生成演示步骤与讲解备注..."
                    elif tc_name == "read":
                        msg_text = "正在查阅原型与需求文档..."
                    elif tc_name.startswith("mcp__"):
                        msg_text = "正在查询外部 MCP 上下文..."
                    else:
                        msg_text = "正在整理原型信息..."
                    yield {
                        "event": "status",
                        "data": {"phase": "toolcall", "message": msg_text},
                    }

            elif rec_type == "tool_execution_start":
                tool_name = str(record.get("toolName") or record.get("tool") or "tool")
                yield {"event": "tool", "data": {"status": "start", "name": tool_name}}

            elif rec_type == "tool_execution_end":
                tool_name = str(record.get("toolName") or record.get("tool") or "tool")
                is_error = bool(record.get("isError", False))
                result_obj = record.get("result") or {}
                details = result_obj.get("details") if isinstance(result_obj, dict) else {}

                if tool_name == "submit_flow_script" and not is_error and isinstance(details, dict):
                    raw_flow = details.get("flow")
                    if details.get("validated") and isinstance(raw_flow, dict):
                        try:
                            validated_tool_flow = FlowCreate.model_validate(raw_flow)
                        except Exception:
                            validated_tool_flow = None

                yield {
                    "event": "tool",
                    "data": {
                        "status": "error" if is_error else "end",
                        "name": tool_name,
                    },
                }

            elif rec_type == "message_end":
                msg = record.get("message") or {}
                if msg.get("role") == "assistant":
                    if msg.get("errorMessage"):
                        yield {"event": "error", "data": {"message": str(msg["errorMessage"])}}
                    content = msg.get("content") or []
                    texts = [
                        block.get("text", "")
                        for block in content
                        if isinstance(block, dict) and block.get("type") == "text"
                    ]
                    if texts:
                        final_assistant_text = "\n".join(texts)

            elif rec_type == "agent_settled":
                done = True
                break

        combined_text = final_assistant_text or "".join(full_text_parts)
        flow = validated_tool_flow or (extract_flow_from_text(combined_text) if combined_text else None)

        if not combined_text and not flow:
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                pass
            stderr_thread.join(timeout=0.5)
            stderr_text = "".join(stderr_chunks).strip()
            yield {
                "event": "error",
                "data": {
                    "message": (
                        f"Pi 规划未返回内容（exit={process.returncode}）：{stderr_text[:500]}"
                        if stderr_text
                        else "Pi 未返回有效内容，请检查模型配置或 API 连通性。"
                    )
                },
            }
            return

        if flow:
            flow_payload = flow.model_dump()
            flow_payload["schemaValidated"] = validated_tool_flow is not None
            yield {"event": "flow", "data": flow_payload}

        yield {
            "event": "done",
            "data": {
                "text": combined_text or (f"已生成业务演示流程「{flow.name}」（共 {len(flow.steps)} 步）。" if flow else ""),
                "hasFlow": flow is not None,
                "schemaValidated": validated_tool_flow is not None,
            },
        }
    finally:
        try:
            if process.stdin and not process.stdin.closed:
                process.stdin.close()
        except Exception:
            pass
        if process.poll() is None:
            process.terminate()
            try:
                await asyncio.to_thread(process.wait, 3)
            except Exception:
                process.kill()
