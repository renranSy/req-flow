# ReqFlow

[![CI](https://github.com/renranSy/req-flow/actions/workflows/ci.yml/badge.svg)](https://github.com/renranSy/req-flow/actions/workflows/ci.yml)
[![Pages Demo](https://github.com/renranSy/req-flow/actions/workflows/deploy-pages.yml/badge.svg)](https://renranSy.github.io/req-flow/)
[![License: MIT](https://img.shields.io/badge/License-MIT-18181b.svg)](./LICENSE)

**HTML 原型交互流程编排与演示工作台**

> **在线演示**：https://renranSy.github.io/req-flow/  
> （纯前端静态演示版，可直接体验虚拟鼠标回放、暂停接管、手动录制、上传本地 HTML 原型与导出独立演示 HTML；如需完整内置 Pi 对话规划与通用 MCP 工具接入，请按下方说明本地启动。）

面向产品经理与产研协作的开源工具。上传任意 HTML 原型与需求文档（PRD），通过项目内置的 **Pi (`pi.dev`)** 对话式规划或手动录制，将每条业务路径沉淀为可回放的操作集合；评审时像放 PPT 一样通过虚拟鼠标步进演示、随时暂停接管页面答疑，并支持一键导出自带播放器的独立单文件 HTML 交付给研发与测试。

---

## 核心特性

- **虚拟鼠标与业务解说气泡**
  - 在隔离的 Shadow DOM 覆盖层中呈现平滑移动的虚拟光标、点击波纹与自动避让的业务规则解说气泡；
  - 虚拟光标落到目标元素时自动淡出引导高亮框，避免遮挡表单与按钮内容。
- **可控的评审演示体验**
  - 支持 **自动播放 / 暂停播放 / 下一步 / 确定性上一步（静默重放精准回退）/ 倍速切换 / 演示全屏模式**；
  - 暂停时可直接接管原型自由点击答疑，答疑后继续播放。
- **手动录制 + 对话式流程规划与微调**
  - **手动录制**：直接在原型中点击、输入、选择，自动合并连续键入并生成多策略元素定位；
  - **内置隔离 Pi 引擎**：项目自带独立 Pi 运行时（`backend/pi-runtime`），通过 TypeBox 强 Schema 工具（`submit_flow_script`）校验原型选择器并支持自动修正；
  - **多会话与增量调整**：支持按项目持久化多轮会话、基于当前流程对话增删改步骤、单步引用微调与一键撤销。
- **通用 MCP 服务接入**
  - 支持 `stdio`、`Streamable HTTP` 与 `SSE` 协议，支持表单配置与标准 `mcpServers` JSON 一键导入，支持实时探测可用工具列表。
- **零门槛离线交付**
  - 支持一键导出 **自带虚拟鼠标播放器的独立 HTML 文件**（双击即可离线回放，无需安装插件或部署服务），以及流程集合 JSON 导出。

---

## 技术栈

| 层级 | 选型 |
| --- | --- |
| 前端 | Vue 3 (TypeScript) · Vite · Pinia · Tailwind CSS v4 · Element Plus · Lucide Icons · markdown-it + DOMPurify |
| 后端 | Python 3.11+ · FastAPI · Uvicorn · Pydantic v2 · uv |
| 编排引擎 | 项目内置 `@earendil-works/pi-coding-agent`（RPC 模式 + 自定义 TypeBox Extension） |
| 存储 | 本地 JSON 文件存储（`backend/data/`，零外部数据库依赖） |

---

## 目录结构

```text
req-flow/
├── frontend/                   # Vue 3 工作台前端
│   ├── public/favicon.svg      # 品牌 SVG 图标
│   └── src/
│       ├── api/                # REST 与 SSE 客户端
│       ├── bridge/             # 原型 iframe 沙箱桥接与虚拟鼠标运行时
│       ├── components/         # 工作台、舞台、步骤编排、多会话规划、配置弹窗
│       ├── stores/             # Pinia 状态管理
│       └── styles/             # Tailwind v4 与 Element Plus 设计变量
└── backend/                    # FastAPI 后端
    ├── app/
    │   ├── routers/            # projects / sessions / pi_agent / mcp
    │   └── services/           # 本地存储、内置 Pi RPC、通用 MCP 客户端、单文件 HTML 导出
    └── pi-runtime/             # 项目独立内置的 Pi 运行时与强 Schema 扩展
        └── extensions/reqflow-planner.ts
```

---

## 快速开始

### 环境要求
- **Node.js** `>= 22.18`（推荐 `24.x`）与 **pnpm**
- **Python** `>= 3.11` 与 **[uv](https://docs.astral.sh/uv/)**

### 1. 安装依赖

```bash
# 1) 安装后端 Python 依赖
cd backend
uv sync

# 2) 安装项目内置 Pi 运行时
cd pi-runtime
pnpm install

# 3) 安装前端依赖
cd ../../frontend
pnpm install
```

### 2. 启动开发服务

在两个终端中分别启动后端（`8000`）与前端（`5173`）：

```bash
# 终端 1：启动 FastAPI 后端
cd backend
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

```bash
# 终端 2：启动 Vue 前端
cd frontend
pnpm dev --host 127.0.0.1 --port 5173
```

浏览器访问 **http://127.0.0.1:5173/** 即可打开工作台（首次启动内置「企业采购审批工作台 v1.2」示例项目与 22 步演示流程，可直接播放体验）。

### 3. 配置模型接口（启用对话规划）

点击右上角 **「设置」**，选择接口协议（OpenAI Completions / Responses / Anthropic / Google），填写 `Base URL`、`API Key` 与 `Model`，点击 **「测试连通性」** 并保存即可使用对话规划与流程微调。

---

## 隐私与安全说明

- **原型沙箱隔离**：上传的 HTML 原型运行在受控 `iframe` 沙箱中，与工作台主站仅通过 `postMessage` 通信；
- **凭证仅存本地**：你在页面配置的模型 API Key、MCP 鉴权信息仅保存在本地 `backend/data/` 目录（已在 `.gitignore` 中排除），不会上传至任何第三方服务；
- **内置 Pi 环境隔离**：项目内置 Pi 通过 `PI_CODING_AGENT_DIR` 隔离在 `backend/data/pi-agent/`，不读写宿主机的 `~/.pi` 配置；规划阶段对工作区文件实行只读拦截。

---

## 参与贡献

欢迎提交 Issue 与 Pull Request，贡献规范请参阅 [CONTRIBUTING.md](./CONTRIBUTING.md)。

## 开源协议

本项目基于 [MIT License](./LICENSE) 开源。
