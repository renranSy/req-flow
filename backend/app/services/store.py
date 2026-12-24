from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.config import settings
from app.models import (
    ChatSession,
    ChatSessionSummary,
    DomElementInfo,
    McpServerConfig,
    PiRuntimeConfig,
    Project,
    ProjectSummary,
    utc_now_iso,
)
from app.sample_data import build_default_project


class LocalStore:
    """File-backed JSON store for projects, MCP configs, and Pi workspaces."""

    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = data_dir or settings.data_dir
        self.projects_dir = self.data_dir / "projects"
        self.sessions_dir = self.data_dir / "sessions"
        self.workspaces_dir = self.data_dir / "workspaces"
        self.pi_agent_dir = self.data_dir / "pi-agent"
        self.mcp_file = self.data_dir / "mcp_servers.json"
        self.pi_config_file = self.data_dir / "pi_config.json"
        self._ensure_dirs()
        self._seed_if_empty()

    def _ensure_dirs(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.projects_dir.mkdir(parents=True, exist_ok=True)
        self.sessions_dir.mkdir(parents=True, exist_ok=True)
        self.workspaces_dir.mkdir(parents=True, exist_ok=True)
        self.pi_agent_dir.mkdir(parents=True, exist_ok=True)

    def _seed_if_empty(self) -> None:
        if not list(self.projects_dir.glob("*.json")):
            self.save_project(build_default_project())
        if not self.mcp_file.exists():
            self.save_mcp_servers([])

    def _project_path(self, project_id: str) -> Path:
        safe_id = "".join(c for c in project_id if c.isalnum() or c in ("-", "_"))
        return self.projects_dir / f"{safe_id}.json"

    def list_projects(self) -> list[ProjectSummary]:
        summaries: list[ProjectSummary] = []
        for path in sorted(self.projects_dir.glob("*.json")):
            try:
                proj = Project.model_validate_json(path.read_text(encoding="utf-8"))
                summaries.append(
                    ProjectSummary(
                        id=proj.id,
                        name=proj.name,
                        description=proj.description,
                        prototypeName=proj.prototypeName,
                        flowCount=len(proj.flows),
                        requirementCount=len(proj.requirements),
                        updatedAt=proj.updatedAt,
                    )
                )
            except Exception:
                continue
        summaries.sort(key=lambda item: item.updatedAt, reverse=True)
        return summaries

    def get_project(self, project_id: str) -> Project | None:
        path = self._project_path(project_id)
        if not path.exists():
            return None
        return Project.model_validate_json(path.read_text(encoding="utf-8"))

    def save_project(self, project: Project) -> Project:
        project.updatedAt = utc_now_iso()
        path = self._project_path(project.id)
        path.write_text(project.model_dump_json(indent=2), encoding="utf-8")
        return project

    def delete_project(self, project_id: str) -> bool:
        path = self._project_path(project_id)
        if path.exists():
            path.unlink()
            # Also clean up sessions for this project
            sess_dir = self._project_sessions_dir(project_id)
            if sess_dir.exists():
                for f in sess_dir.glob("*.json"):
                    f.unlink(missing_ok=True)
            return True
        return False

    # --- Chat Sessions (per project) ---

    def _project_sessions_dir(self, project_id: str) -> Path:
        safe_id = "".join(c for c in project_id if c.isalnum() or c in ("-", "_"))
        d = self.sessions_dir / safe_id
        d.mkdir(parents=True, exist_ok=True)
        return d

    def _session_path(self, project_id: str, session_id: str) -> Path:
        safe_sid = "".join(c for c in session_id if c.isalnum() or c in ("-", "_"))
        return self._project_sessions_dir(project_id) / f"{safe_sid}.json"

    def list_sessions(self, project_id: str) -> list[ChatSessionSummary]:
        sess_dir = self._project_sessions_dir(project_id)
        summaries: list[ChatSessionSummary] = []
        for path in sess_dir.glob("*.json"):
            try:
                sess = ChatSession.model_validate_json(path.read_text(encoding="utf-8"))
                summaries.append(
                    ChatSessionSummary(
                        id=sess.id,
                        projectId=sess.projectId,
                        title=sess.title,
                        messageCount=len(sess.messages),
                        updatedAt=sess.updatedAt,
                    )
                )
            except Exception:
                continue
        summaries.sort(key=lambda item: item.updatedAt, reverse=True)
        return summaries

    def get_session(self, project_id: str, session_id: str) -> ChatSession | None:
        path = self._session_path(project_id, session_id)
        if not path.exists():
            return None
        return ChatSession.model_validate_json(path.read_text(encoding="utf-8"))

    def save_session(self, session: ChatSession) -> ChatSession:
        session.updatedAt = utc_now_iso()
        path = self._session_path(session.projectId, session.id)
        path.write_text(session.model_dump_json(indent=2), encoding="utf-8")
        return session

    def delete_session(self, project_id: str, session_id: str) -> bool:
        path = self._session_path(project_id, session_id)
        if path.exists():
            path.unlink()
            return True
        return False

    # --- MCP Servers ---

    def list_mcp_servers(self) -> list[McpServerConfig]:
        if not self.mcp_file.exists():
            return []
        raw = json.loads(self.mcp_file.read_text(encoding="utf-8"))
        return [McpServerConfig.model_validate(item) for item in raw]

    def save_mcp_servers(self, servers: list[McpServerConfig]) -> list[McpServerConfig]:
        payload = [server.model_dump() for server in servers]
        self.mcp_file.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return servers

    # --- Pi Runtime Config ---

    def get_pi_config(self) -> PiRuntimeConfig:
        if self.pi_config_file.exists():
            try:
                raw = json.loads(self.pi_config_file.read_text(encoding="utf-8"))
                return PiRuntimeConfig(
                    apiProtocol=raw.get("apiProtocol") or "openai-completions",
                    apiBaseUrl=raw.get("apiBaseUrl") or "https://api.openai.com/v1",
                    apiKey=raw.get("apiKey") or "",
                    apiModel=raw.get("apiModel") or "gpt-4o-mini",
                )
            except Exception:
                pass
        return PiRuntimeConfig()

    def save_pi_config(self, config: PiRuntimeConfig) -> PiRuntimeConfig:
        self.pi_config_file.write_text(config.model_dump_json(indent=2), encoding="utf-8")
        self.sync_pi_agent_dir(config=config)
        return config

    def sync_pi_agent_dir(
        self,
        config: PiRuntimeConfig | None = None,
        mcp_servers: list[McpServerConfig] | None = None,
    ) -> Path:
        """Write isolated models.json and mcp.json inside backend/data/pi-agent for the bundled Pi runtime."""
        self.pi_agent_dir.mkdir(parents=True, exist_ok=True)
        cfg = config or self.get_pi_config()
        servers = mcp_servers if mcp_servers is not None else self.list_mcp_servers()

        # 1. models.json for Pi's custom 'reqflow' provider
        model_id = cfg.apiModel.strip() or "gpt-4o-mini"
        base_url = cfg.apiBaseUrl.strip().rstrip("/") or "https://api.openai.com/v1"
        models_payload: dict[str, Any] = {
            "$schema": "https://pi.dev/schemas/models.schema.json",
            "providers": {
                "reqflow": {
                    "name": "ReqFlow",
                    "baseUrl": base_url,
                    "api": cfg.apiProtocol,
                    "apiKey": "$REQFLOW_API_KEY" if cfg.apiKey.strip() else "ollama",
                    "authHeader": cfg.apiProtocol in ("openai-completions", "openai-responses"),
                    "models": [
                        {
                            "id": model_id,
                            "name": model_id,
                            "contextWindow": 128000,
                            "maxTokens": 16384,
                            "input": ["text"],
                        }
                    ],
                }
            },
        }
        (self.pi_agent_dir / "models.json").write_text(
            json.dumps(models_payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        # 2. mcp.json in Pi's isolated agent directory (names restricted to [A-Za-z0-9_-])
        pi_mcp_entries: dict[str, Any] = {}
        for idx, srv in enumerate(servers):
            if not srv.enabled:
                continue
            safe_name = "".join(c if (c.isalnum() or c in ("_", "-")) else "_" for c in srv.name).strip("_")
            if not safe_name:
                safe_name = f"mcp_server_{idx + 1}"
            if srv.transport == "stdio":
                entry: dict[str, Any] = {
                    "command": srv.command,
                    "args": srv.args,
                    "enabled": True,
                }
                if srv.env:
                    entry["env"] = srv.env
                if srv.description:
                    entry["description"] = srv.description
                pi_mcp_entries[safe_name] = entry
            elif srv.transport == "http":
                entry = {
                    "type": "http",
                    "url": srv.url,
                    "enabled": True,
                }
                if srv.headers:
                    entry["headers"] = srv.headers
                if srv.description:
                    entry["description"] = srv.description
                pi_mcp_entries[safe_name] = entry

        (self.pi_agent_dir / "mcp.json").write_text(
            json.dumps(
                {
                    "$schema": "https://pi.dev/schemas/mcp.schema.json",
                    "mcpServers": pi_mcp_entries,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        return self.pi_agent_dir

    # --- Pi Workspace Materialization ---

    def materialize_workspace(
        self,
        project: Project,
        dom_elements: list[DomElementInfo],
        mcp_servers: list[McpServerConfig],
    ) -> Path:
        """Write prototype HTML, requirements, DOM catalog, and MCP registry into a workspace folder for Pi."""
        safe_id = "".join(c for c in project.id if c.isalnum() or c in ("-", "_"))
        ws = self.workspaces_dir / safe_id
        req_dir = ws / "requirements"
        ws.mkdir(parents=True, exist_ok=True)
        req_dir.mkdir(parents=True, exist_ok=True)

        (ws / "prototype.html").write_text(project.prototypeHtml or "", encoding="utf-8")

        for old in req_dir.glob("*.md"):
            old.unlink()
        for idx, doc in enumerate(project.requirements, start=1):
            filename = f"{idx:02d}_{doc.id}.md"
            header = f"# {doc.title}\n\n"
            (req_dir / filename).write_text(header + doc.content, encoding="utf-8")

        catalog_payload: list[dict[str, Any]] = [el.model_dump() for el in dom_elements]
        (ws / "dom_catalog.json").write_text(
            json.dumps(catalog_payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        mcp_payload = {
            "mcpServers": {
                srv.name: (
                    {"command": srv.command, "args": srv.args, "env": srv.env}
                    if srv.transport == "stdio"
                    else {
                        "url": srv.url,
                        "transport": srv.transport,
                        "headers": srv.headers,
                    }
                )
                for srv in mcp_servers
                if srv.enabled
            }
        }
        (ws / "mcp.json").write_text(
            json.dumps(mcp_payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return ws


store = LocalStore()
