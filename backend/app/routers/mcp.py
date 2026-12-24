from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, HTTPException

from app.models import (
    McpImportRequest,
    McpProbeResponse,
    McpServerConfig,
    McpServerCreate,
    McpServerUpdate,
)
from app.services.mcp_client import probe_mcp_server
from app.services.store import store

router = APIRouter(prefix="/api/mcp", tags=["mcp"])


@router.get("/servers", response_model=list[McpServerConfig])
def list_mcp_servers() -> list[McpServerConfig]:
    return store.list_mcp_servers()


@router.post("/servers", response_model=McpServerConfig, status_code=201)
def create_mcp_server(payload: McpServerCreate) -> McpServerConfig:
    servers = store.list_mcp_servers()
    server = McpServerConfig(**payload.model_dump())
    servers.append(server)
    store.save_mcp_servers(servers)
    store.sync_pi_agent_dir(mcp_servers=servers)
    return server


@router.post("/import", response_model=list[McpServerConfig])
def import_mcp_json(payload: McpImportRequest) -> list[McpServerConfig]:
    """Import standard mcpServers JSON (compatible with Claude Desktop / Cursor / Windsurf)."""
    try:
        parsed: Any = json.loads(payload.rawJson)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail=f"JSON 解析失败：{exc}") from exc

    if not isinstance(parsed, dict):
        raise HTTPException(status_code=400, detail="请提供 JSON 对象，例如 {\"mcpServers\": {...}}")

    entries = parsed.get("mcpServers") if isinstance(parsed.get("mcpServers"), dict) else parsed
    if not isinstance(entries, dict) or not entries:
        raise HTTPException(status_code=400, detail="未找到有效的 mcpServers 条目")

    servers = store.list_mcp_servers()
    imported: list[McpServerConfig] = []

    for name, cfg in entries.items():
        if not isinstance(cfg, dict):
            continue
        url = str(cfg.get("url") or cfg.get("serverUrl") or "").strip()
        command = str(cfg.get("command") or "").strip()
        raw_transport = str(cfg.get("transport") or cfg.get("type") or "").strip().lower()
        if raw_transport in ("stdio", "http", "sse"):
            transport = raw_transport
        elif url:
            transport = "sse" if "/sse" in url.lower() else "http"
        else:
            transport = "stdio"

        raw_args = cfg.get("args") or []
        args = [str(a) for a in raw_args] if isinstance(raw_args, list) else []
        raw_env = cfg.get("env") or {}
        env = {str(k): str(v) for k, v in raw_env.items()} if isinstance(raw_env, dict) else {}
        raw_headers = cfg.get("headers") or {}
        headers = (
            {str(k): str(v) for k, v in raw_headers.items()}
            if isinstance(raw_headers, dict)
            else {}
        )

        # Upsert by server name
        existing_idx = next((i for i, s in enumerate(servers) if s.name == name), -1)
        new_server = McpServerConfig(
            name=str(name)[:100],
            transport=transport,  # type: ignore[arg-type]
            command=command,
            args=args,
            url=url,
            description=str(cfg.get("description") or ""),
            enabled=not bool(cfg.get("disabled", False)),
            env=env,
            headers=headers,
        )
        if existing_idx != -1:
            new_server.id = servers[existing_idx].id
            servers[existing_idx] = new_server
        else:
            servers.append(new_server)
        imported.append(new_server)

    if not imported:
        raise HTTPException(status_code=400, detail="未能解析出任何有效的 MCP 服务条目")

    store.save_mcp_servers(servers)
    store.sync_pi_agent_dir(mcp_servers=servers)
    return servers


@router.patch("/servers/{server_id}", response_model=McpServerConfig)
def update_mcp_server(server_id: str, payload: McpServerUpdate) -> McpServerConfig:
    servers = store.list_mcp_servers()
    for idx, server in enumerate(servers):
        if server.id == server_id:
            updated = server.model_copy(
                update={k: v for k, v in payload.model_dump().items() if v is not None}
            )
            servers[idx] = updated
            store.save_mcp_servers(servers)
            store.sync_pi_agent_dir(mcp_servers=servers)
            return updated
    raise HTTPException(status_code=404, detail="MCP 服务配置不存在")


@router.delete("/servers/{server_id}")
def delete_mcp_server(server_id: str) -> dict[str, bool]:
    servers = store.list_mcp_servers()
    remaining = [s for s in servers if s.id != server_id]
    if len(remaining) == len(servers):
        raise HTTPException(status_code=404, detail="MCP 服务配置不存在")
    store.save_mcp_servers(remaining)
    store.sync_pi_agent_dir(mcp_servers=remaining)
    return {"deleted": True}


@router.post("/servers/{server_id}/probe", response_model=McpProbeResponse)
async def probe_server(server_id: str) -> McpProbeResponse:
    servers = store.list_mcp_servers()
    target = next((s for s in servers if s.id == server_id), None)
    if not target:
        raise HTTPException(status_code=404, detail="MCP 服务配置不存在")
    return await probe_mcp_server(target)
