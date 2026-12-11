# 一方隅（Vamos v2）

极简轻量级个人网站：**Vue 3 + Tailwind CSS（纯静态） + Python FastAPI + SQLite (WAL)**。
视觉采用「新中式纸墨杂志 × 水墨画意境」，支持宣纸昼境 / 徽墨夜境双模式。

## 目录结构

- `backend/` — FastAPI 后端（单人登录、文章/文档/归档、Markdown 批量拖拽导入、和风天气 + AI 天气提醒、聚合老黄历）
- `frontend/` — Vue 3 + Vite + TypeScript + Tailwind CSS 前端
- `scripts/` — MySQL → SQLite 迁移脚本与一键部署脚本

## 本地开发

```powershell
# 1. 启动后端（8080）
cd backend
copy .env.example .env
uv sync
uv run uvicorn app.main:app --reload --port 8080

# 2. 启动前端（5173，自动代理 /api 与 /uploads）
cd frontend
pnpm.cmd install
pnpm.cmd dev
```

## 一键部署到线上服务器

```powershell
.\scripts\deploy.ps1
```
