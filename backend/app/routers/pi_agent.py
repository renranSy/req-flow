from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.models import (
    ApiTestRequest,
    ApiTestResponse,
    ChatMessageRecord,
    ChatSession,
    PiConfigUpdate,
    PiRuntimeConfig,
    PiStatusResponse,
    PlanRequest,
    SuggestionsRequest,
    SuggestionsResponse,
)
from app.services.pi_client import (
    build_planning_prompt,
    check_pi_status,
    compute_project_context_fingerprint,
    generate_project_suggestions,
    stream_bundled_pi_plan,
    test_api_connection,
)
from app.services.store import store

router = APIRouter(prefix="/api/pi", tags=["pi"])


@router.get("/status", response_model=PiStatusResponse)
def get_pi_status() -> PiStatusResponse:
    config = store.get_pi_config()
    return check_pi_status(config)


@router.put("/config", response_model=PiStatusResponse)
def update_pi_config(payload: PiConfigUpdate) -> PiStatusResponse:
    current = store.get_pi_config()
    if payload.clearApiKey:
        next_key = ""
    elif payload.apiKey is not None and payload.apiKey.strip() != "":
        next_key = payload.apiKey.strip()
    else:
        next_key = current.apiKey

    merged = PiRuntimeConfig(
        apiProtocol=payload.apiProtocol,
        apiBaseUrl=payload.apiBaseUrl.strip() or "https://api.openai.com/v1",
        apiKey=next_key,
        apiModel=payload.apiModel.strip() or "gpt-4o-mini",
    )
    saved = store.save_pi_config(merged)
    return check_pi_status(saved)


@router.post("/test-api", response_model=ApiTestResponse)
async def test_pi_api(payload: ApiTestRequest) -> ApiTestResponse:
    current = store.get_pi_config()
    key = payload.apiKey.strip() if payload.apiKey and payload.apiKey.strip() else current.apiKey
    return await test_api_connection(
        protocol=payload.apiProtocol,
        base_url=payload.apiBaseUrl,
        api_key=key,
        model=payload.apiModel,
    )


@router.post("/projects/{project_id}/suggestions", response_model=SuggestionsResponse)
async def get_project_suggestions(
    project_id: str,
    payload: SuggestionsRequest | None = None,
) -> SuggestionsResponse:
    proj = store.get_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="项目不存在")

    force = bool(payload.force) if payload else False
    fingerprint = compute_project_context_fingerprint(proj)

    if (
        not force
        and proj.suggestedPrompts
        and len(proj.suggestedPrompts) >= 3
        and proj.suggestionsFingerprint == fingerprint
    ):
        return SuggestionsResponse(prompts=proj.suggestedPrompts[:3], source="cached")

    config = store.get_pi_config()
    prompts, source = await generate_project_suggestions(proj, config)
    if source == "ai":
        proj.suggestedPrompts = prompts
        proj.suggestionsFingerprint = fingerprint
        store.save_project(proj)

    return SuggestionsResponse(prompts=prompts, source=source)


@router.post("/projects/{project_id}/plan")
async def plan_flow_with_pi(project_id: str, payload: PlanRequest) -> StreamingResponse:
    proj = store.get_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="项目不存在")

    # Resolve or create chat session for multi-turn persistence
    session: ChatSession | None = None
    if payload.sessionId:
        session = store.get_session(project_id, payload.sessionId)
    if session is None:
        session = ChatSession(projectId=project_id, title="新会话")

    prior_history = list(session.messages)

    # Resolve target flow if refining
    current_flow = None
    focus_step_title: str | None = None
    if payload.targetMode == "refine" and payload.targetFlowId:
        current_flow = next((f for f in proj.flows if f.id == payload.targetFlowId), None)
        if (
            current_flow is not None
            and payload.focusStepIndex is not None
            and 0 <= payload.focusStepIndex < len(current_flow.steps)
        ):
            focus_step_title = current_flow.steps[payload.focusStepIndex].title

    # Auto-title new session from first user prompt
    if not session.messages or session.title == "新会话":
        clean_title = payload.instruction.strip().replace("\n", " ")
        session.title = (clean_title[:22] + "…") if len(clean_title) > 22 else clean_title

    user_record = ChatMessageRecord(
        role="user",
        content=payload.instruction.strip(),
        targetMode=payload.targetMode if current_flow else "create",
        targetFlowId=current_flow.id if current_flow else None,
        focusStepIndex=payload.focusStepIndex,
        focusStepTitle=focus_step_title,
    )
    session.messages.append(user_record)
    store.save_session(session)

    all_mcps = store.list_mcp_servers()
    if payload.includeMcpIds:
        selected_mcps = [m for m in all_mcps if m.id in payload.includeMcpIds and m.enabled]
    else:
        selected_mcps = [m for m in all_mcps if m.enabled]

    config = store.get_pi_config()
    agent_dir = store.sync_pi_agent_dir(config=config, mcp_servers=selected_mcps)
    workspace_dir = store.materialize_workspace(
        project=proj,
        dom_elements=payload.domElements,
        mcp_servers=selected_mcps,
    )
    prompt = build_planning_prompt(
        project=proj,
        instruction=payload.instruction,
        dom_elements=payload.domElements,
        mcp_servers=selected_mcps,
        target_mode="refine" if current_flow else "create",
        current_flow=current_flow,
        focus_step_index=payload.focusStepIndex,
        session_history=prior_history,
    )

    async def event_stream() -> AsyncIterator[str]:
        # Notify client of authoritative session id & title
        meta = {"sessionId": session.id, "title": session.title}
        yield f"event: session\ndata: {json.dumps(meta, ensure_ascii=False)}\n\n"

        captured_text = ""
        captured_flow: dict[str, Any] | None = None
        captured_error: str | None = None

        async for evt in stream_bundled_pi_plan(workspace_dir, agent_dir, prompt, config):
            event_name = evt["event"]
            data = evt["data"]
            if event_name == "flow":
                captured_flow = data
            elif event_name == "error":
                captured_error = str(data.get("message") or "规划失败")
            elif event_name == "done":
                captured_text = str(data.get("text") or "")

            data_str = json.dumps(data, ensure_ascii=False)
            yield f"event: {event_name}\ndata: {data_str}\n\n"

        # Persist assistant turn into session
        assistant_record = ChatMessageRecord(
            role="assistant",
            content=captured_text,
            targetMode="refine" if current_flow else "create",
            targetFlowId=current_flow.id if current_flow else None,
            focusStepIndex=payload.focusStepIndex,
            focusStepTitle=focus_step_title,
            plannedFlow=captured_flow,
            error=captured_error,
        )
        latest = store.get_session(project_id, session.id) or session
        latest.messages.append(assistant_record)
        store.save_session(latest)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
