from __future__ import annotations

import asyncio
import json
import os
import shutil
import subprocess
import threading
from typing import Any
from urllib.parse import urljoin

import httpx

from app.models import McpProbeResponse, McpServerConfig, McpToolInfo

MCP_PROTOCOL_VERSION = "2024-11-05"


def _init_params() -> dict[str, Any]:
    return {
        "protocolVersion": MCP_PROTOCOL_VERSION,
        "capabilities": {},
        "clientInfo": {"name": "req-flow", "version": "0.1.0"},
    }


def _parse_sse_json_payloads(text: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for block in text.split("\n\n"):
        data_lines = [
            line[5:].strip()
            for line in block.splitlines()
            if line.startswith("data:")
        ]
        if not data_lines:
            continue
        raw = "\n".join(data_lines)
        try:
            obj = json.loads(raw)
            if isinstance(obj, dict):
                results.append(obj)
        except json.JSONDecodeError:
            continue
    return results


async def _stdio_session(
    server: McpServerConfig,
    actions: list[tuple[str, dict[str, Any]]],
    timeout_seconds: float = 18.0,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    cmd_bin = server.command.strip()
    if not cmd_bin:
        raise ValueError("stdio 模式下必须填写可执行命令（command）")
    resolved = shutil.which(cmd_bin) or cmd_bin

    env = os.environ.copy()
    env.update(server.env or {})

    proc = subprocess.Popen(
        [resolved, *(server.args or [])],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
    )
    assert proc.stdin is not None
    assert proc.stdout is not None
    assert proc.stderr is not None

    loop = asyncio.get_running_loop()
    line_queue: asyncio.Queue[bytes | None] = asyncio.Queue()

    def _reader() -> None:
        assert proc.stdout is not None
        try:
            while True:
                raw_line = proc.stdout.readline()
                if not raw_line:
                    break
                loop.call_soon_threadsafe(line_queue.put_nowait, raw_line)
        finally:
            loop.call_soon_threadsafe(line_queue.put_nowait, None)

    threading.Thread(target=_reader, daemon=True).start()

    def send(obj: dict[str, Any]) -> None:
        assert proc.stdin is not None
        line = (json.dumps(obj, ensure_ascii=False) + "\n").encode("utf-8")
        proc.stdin.write(line)
        proc.stdin.flush()

    async def read_response(expected_id: int) -> dict[str, Any]:
        while True:
            raw_line = await asyncio.wait_for(line_queue.get(), timeout=timeout_seconds)
            if raw_line is None:
                err_text = proc.stderr.read().decode("utf-8", errors="replace").strip() if proc.stderr else ""
                raise RuntimeError(err_text[:400] or "MCP 进程提前退出，未返回 JSON-RPC 响应")
            line = raw_line.rstrip(b"\r\n").decode("utf-8", errors="replace").strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(msg, dict) and msg.get("id") == expected_id:
                return msg

    try:
        send({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": _init_params()})
        init_res = await read_response(1)
        if "error" in init_res:
            raise RuntimeError(str(init_res["error"]))
        send({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}})

        outputs: list[dict[str, Any]] = []
        next_id = 2
        for method, params in actions:
            send({"jsonrpc": "2.0", "id": next_id, "method": method, "params": params})
            res = await read_response(next_id)
            if "error" in res:
                raise RuntimeError(str(res["error"]))
            outputs.append(res.get("result") or {})
            next_id += 1

        return init_res.get("result") or {}, outputs
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                await asyncio.to_thread(proc.wait, 2)
            except Exception:
                proc.kill()


async def _http_session(
    server: McpServerConfig,
    actions: list[tuple[str, dict[str, Any]]],
    timeout_seconds: float = 20.0,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    url = server.url.strip()
    if not url:
        raise ValueError("HTTP / SSE 模式下必须填写服务 URL")

    base_headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        **(server.headers or {}),
    }

    async with httpx.AsyncClient(timeout=timeout_seconds) as client:
        session_id: str | None = None

        async def rpc_post(target_url: str, payload: dict[str, Any]) -> dict[str, Any]:
            nonlocal session_id
            headers = dict(base_headers)
            if session_id:
                headers["Mcp-Session-Id"] = session_id
            resp = await client.post(target_url, headers=headers, json=payload)
            if resp.headers.get("Mcp-Session-Id"):
                session_id = resp.headers["Mcp-Session-Id"]
            if resp.status_code >= 400:
                raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:300]}")
            if not resp.text.strip():
                return {}
            ctype = resp.headers.get("content-type", "")
            if "text/event-stream" in ctype:
                events = _parse_sse_json_payloads(resp.text)
                for ev in reversed(events):
                    if "result" in ev or "error" in ev:
                        return ev
                return {}
            return resp.json()

        if server.transport == "sse":
            # Classic MCP SSE transport: GET SSE stream to receive endpoint URL, then POST JSON-RPC
            post_endpoint: str | None = None
            sse_headers = {"Accept": "text/event-stream", **(server.headers or {})}
            responses: dict[int, dict[str, Any]] = {}
            endpoint_ready = asyncio.Event()
            response_event = asyncio.Event()

            async def listen_sse() -> None:
                nonlocal post_endpoint
                async with client.stream("GET", url, headers=sse_headers) as stream:
                    if stream.status_code >= 400:
                        body = (await stream.aread()).decode("utf-8", errors="replace")
                        raise RuntimeError(f"SSE 连接失败 HTTP {stream.status_code}: {body[:300]}")
                    event_type = "message"
                    async for line in stream.aiter_lines():
                        if line.startswith("event:"):
                            event_type = line[6:].strip()
                        elif line.startswith("data:"):
                            data_val = line[5:].strip()
                            if event_type == "endpoint" and not post_endpoint:
                                post_endpoint = urljoin(url, data_val)
                                endpoint_ready.set()
                            else:
                                try:
                                    msg = json.loads(data_val)
                                    if isinstance(msg, dict) and "id" in msg:
                                        responses[int(msg["id"])] = msg
                                        response_event.set()
                                except (json.JSONDecodeError, ValueError):
                                    pass
                        elif line == "":
                            event_type = "message"

            listener = asyncio.create_task(listen_sse())
            try:
                await asyncio.wait_for(endpoint_ready.wait(), timeout=10.0)
                assert post_endpoint is not None

                async def sse_rpc(req_id: int, method: str, params: dict[str, Any]) -> dict[str, Any]:
                    response_event.clear()
                    direct = await rpc_post(
                        post_endpoint,
                        {"jsonrpc": "2.0", "id": req_id, "method": method, "params": params},
                    )
                    if direct and ("result" in direct or "error" in direct):
                        return direct
                    while req_id not in responses:
                        await asyncio.wait_for(response_event.wait(), timeout=timeout_seconds)
                        response_event.clear()
                    return responses.pop(req_id)

                init_res = await sse_rpc(1, "initialize", _init_params())
                if "error" in init_res:
                    raise RuntimeError(str(init_res["error"]))
                await rpc_post(
                    post_endpoint,
                    {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}},
                )
                outputs: list[dict[str, Any]] = []
                next_id = 2
                for method, params in actions:
                    res = await sse_rpc(next_id, method, params)
                    if "error" in res:
                        raise RuntimeError(str(res["error"]))
                    outputs.append(res.get("result") or {})
                    next_id += 1
                return init_res.get("result") or {}, outputs
            finally:
                listener.cancel()
                try:
                    await listener
                except BaseException:
                    pass

        # Streamable HTTP transport
        init_res = await rpc_post(
            url,
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": _init_params()},
        )
        if "error" in init_res:
            raise RuntimeError(str(init_res["error"]))
        try:
            await rpc_post(
                url,
                {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}},
            )
        except Exception:
            pass

        outputs = []
        next_id = 2
        for method, params in actions:
            res = await rpc_post(
                url,
                {"jsonrpc": "2.0", "id": next_id, "method": method, "params": params},
            )
            if "error" in res:
                raise RuntimeError(str(res["error"]))
            outputs.append(res.get("result") or {})
            next_id += 1
        return init_res.get("result") or {}, outputs


async def probe_mcp_server(server: McpServerConfig) -> McpProbeResponse:
    try:
        runner = _stdio_session if server.transport == "stdio" else _http_session
        init_result, results = await runner(server, [("tools/list", {})])
        server_info = init_result.get("serverInfo") or {}
        raw_tools = (results[0].get("tools") if results else []) or []
        tools = [
            McpToolInfo(
                name=str(t.get("name") or ""),
                description=str(t.get("description") or ""),
                inputSchema=t.get("inputSchema") if isinstance(t.get("inputSchema"), dict) else {},
            )
            for t in raw_tools
            if isinstance(t, dict) and t.get("name")
        ]
        return McpProbeResponse(
            ok=True,
            message=f"连接成功，发现 {len(tools)} 个可用工具。",
            serverName=str(server_info.get("name") or server.name),
            serverVersion=str(server_info.get("version") or ""),
            tools=tools,
        )
    except Exception as exc:
        return McpProbeResponse(ok=False, message=f"连接失败：{exc}")


async def call_mcp_tool(
    server: McpServerConfig,
    tool_name: str,
    arguments: dict[str, Any],
) -> str:
    runner = _stdio_session if server.transport == "stdio" else _http_session
    _, results = await runner(
        server,
        [("tools/call", {"name": tool_name, "arguments": arguments})],
        timeout_seconds=30.0,
    )
    result = results[0] if results else {}
    content = result.get("content")
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, dict):
                if item.get("type") == "text":
                    parts.append(str(item.get("text") or ""))
                else:
                    parts.append(json.dumps(item, ensure_ascii=False))
        return "\n".join(parts)[:12000]
    return json.dumps(result, ensure_ascii=False)[:12000]
