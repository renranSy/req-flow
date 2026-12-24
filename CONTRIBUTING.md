# 参与贡献（Contributing）

感谢你对 **ReqFlow** 的兴趣！无论是 Bug 修复、交互优化、MCP 适配还是文档改进，都非常欢迎提交 Issue 或 Pull Request。

## 开发环境准备

1. Fork 本仓库并克隆到本地；
2. 分别安装后端、内置 Pi 运行时与前端依赖：
   ```bash
   cd backend && uv sync
   cd pi-runtime && pnpm install
   cd ../../frontend && pnpm install
   ```
3. 启动前后端开发服务并验证改动。

## 提交前检查

请在发起 PR 前确保以下命令通过：

```bash
# 前端类型检查、构建与单元测试
cd frontend
pnpm run type-check
pnpm run build-only
pnpm run test:unit -- --run
```

```bash
# 后端导入与接口冒烟检查
cd backend
uv run python -c "from app.main import app; print(app.title)"
```

## 注意事项

- **切勿提交敏感信息**：不要将 `backend/data/`、`.env` 或任何真实 API Key / Token 提交到 Git 历史中；
- **UI 组件一致性**：前端通用表单与按钮优先使用 Element Plus 与 Lucide Icons，保持简洁克制的工具风格；
- **Commit 信息**：建议使用清晰简洁的约定式提交（如 `feat: ...`、`fix: ...`、`docs: ...`、`refactor: ...`）。
