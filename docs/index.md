# Neobanker Agent 文档首页

Neobanker Agent 是一个基于 FastAPI 的银行业智能分析助手，支持多模型路由（GLM / Gemini / Anthropic）、5 阶段 AI 流水线、卡片注入、5 级可信度系统。

## 快速开始

````bash
# 克隆并初始化
git clone git@github.com:neo-banker/neobanker-agent.git
cd neobanker-agent
uv sync

# 运行测试
uv run pytest -v

# 本地启动
uv run uvicorn main:app --reload --port 8000

# 健康检查
curl http://localhost:8000/health
````

## 文档导航

### 按角色入口

| 你是谁 | 从哪里开始 |
|---|---|
| **CEO / 投资人** | [`audiences/ceo/`](audiences/ceo/) — 季度基线 + 周报 |
| **工程师** | [`audiences/engineering/README.md`](audiences/engineering/README.md) — 工程操作手册 |
| **市场 / BD** | [`audiences/marketing/demo-playbook.md`](audiences/marketing/demo-playbook.md) — 演示话术 |
| **终端用户** | [`audiences/user/user-guide.md`](audiences/user/user-guide.md) — 产品操作手册 |
| **合规 / 法务** | [`audiences/compliance/compliance-brief.md`](audiences/compliance/compliance-brief.md) — HKMA 对照 |

### 技术文档

- [系统架构](architecture.md) — 三层服务 + Agent 流水线 + 模块索引
- [环境配置](environment-setup.md) — config.yaml + .env + 部署变量
- [API 参考](api-reference.md) — 端点文档（运行时: `/docs` Swagger UI）
- [LLM 策略](llm-strategy.md) — 多模型路由 + 地域限制
- [部署指南](deployment.md) — systemd + GitHub Actions
- [开发指南](development.md) — 本地开发快速启动
- [开发日志](developer-updates.md) — 按周归档的变更记录

### 规划与规范

- [总体路线图](workspace/plans/MASTER_PLAN.md) — H/M/G/T v3 schema
- [跨项目规范](standards/README.md) — 10+ 类强制规则
- [文档索引](README.md) — 完整文件结构 + 谁读什么

## 英文副本

每个页面都提供独立英文副本（`*.en.md`）。
