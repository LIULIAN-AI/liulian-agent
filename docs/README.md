# Nbanker Agent — 文档索引与阅读指南

> **设计原则**：单一事实源（MASTER_PLAN.md）+ 多受众视图。各受众文档按读者需求重新组织。所有文档中英双语（`*.md` 中文 + `*.en.md` 英文）。

---

## 目录结构（完整）

```
docs/
├── README.md                          ← 本文件：文档索引 + 阅读指南
│
├── _source/                           ← 单一事实源（已合并到 MASTER_PLAN）
│   └── milestones.md                  ← [已合并] → workspace/plans/MASTER_PLAN.md
│
├── _archive/                          ← 历史备份（只读参考,不再维护）
│   └── milestones-2026-04-16.md       ← milestones.md 原始完整备份
│
├── audiences/                         ← 按受众打包（每份 CN + EN）
│   ├── ceo/                           ← CEO / 投资人
│   │   ├── ceo-investor-briefing-2026-04-16.md   ← 季度基线（荷兰大使馆版）
│   │   ├── ceo-investor-briefing-2026-04-21.md   ← 周报（每周一份新文件）
│   │   └── ceo-strategy-briefing-2026-04-16.md   ← 内部策略讨论稿
│   ├── engineering/                   ← 工程团队
│   │   └── README.md                  ← 工程操作手册（Swagger / 审计日志 / 测试方法）
│   ├── marketing/                     ← 市场 / BD
│   │   └── demo-playbook.md           ← 演示话术 + FAQ + 客户分群 + 竞品反击
│   ├── user/                          ← 终端用户（金融客户）
│   │   └── user-guide.md              ← 产品操作手册（纯面向非技术用户）
│   └── compliance/                    ← 合规 / 法务
│       └── compliance-brief.md        ← HKMA 对照 + 数据流 + 审计能力
│
├── developer-updates/                 ← 开发更新（按周归档）
│   ├── weekly-2026-04-27.md           ← 本周开发日志
│   └── weekly-2026-04-19.md           ← 上周开发日志
├── developer-updates.md               ← 开发日志索引（指向 developer-updates/）
│
├── standards/                         ← 跨项目强制规范（10+ 类规则）
│   ├── README.md                      ← 规范索引
│   ├── ai-authoring-rules.md          ← AI 生成文档守则（周报节奏 / 受众写作规则）
│   ├── test-discipline.md             ← 测试纪律（回归测试必须）
│   └── templates/                     ← 文档模板
│       ├── ceo-weekly-briefing-template.md  ← CEO 周报模板
│       └── weekly-report-template.md        ← 其他受众周报模板
│
├── workspace/                         ← 工作空间（session 级工件）
│   └── plans/                         ← 计划文档
│       ├── MASTER_PLAN.md             ← 总体路线图（H/M/G/T v3 schema）
│       └── 2026-04-20-R10.md          ← 当前 Round 计划
│
├── releases/                          ← 月度发布说明
│   └── 2026-04.md                     ← 当月汇总
│
├── architecture.md                    ← 系统架构（mermaid 图 + 模块索引）
├── api-reference.md                   ← API 文档（手写,将迁移到自动生成）
├── environment-setup.md               ← 环境配置（本地 / 服务器 / CI）
├── deployment.md                      ← 服务器部署（systemd / GitHub Actions）
├── development.md                     ← 本地开发快速启动
├── llm-strategy.md                    ← LLM 多模型路由策略
├── client-demo-guide.md               ← 客户演示主指南（工程内部用,详尽版）
├── configuration.md                   ← [已合并] → 见 environment-setup.md
├── demo-guide.md                      ← [已合并] → 见 client-demo-guide.md
└── index.md                           ← MkDocs 入口页
```

---

## 谁读什么 — 按角色速查

### CEO / 投资人

| 顺序 | 文件 | 用途 |
|---|---|---|
| 1 | `audiences/ceo/ceo-investor-briefing-2026-04-16.md` | 季度基线：产品全景 + 路线图 + 6 个 Demo + 决策项 |
| 2 | `audiences/ceo/ceo-investor-briefing-2026-04-21.md` | 最新周报：本周交付 + 战略影响 + 待 CEO 决策 |
| 3 | `audiences/ceo/ceo-strategy-briefing-2026-04-16.md` | 内部策略讨论稿（不对外） |

### 工程团队

| 顺序 | 文件 | 用途 |
|---|---|---|
| 1 | `audiences/engineering/README.md` | 工程操作手册：Swagger / 审计日志 / 测试方法 / 路线图索引 |
| 2 | `workspace/plans/MASTER_PLAN.md` | 总体路线图（H/M/G/T 4 级） |
| 3 | `developer-updates/weekly-*.md` | 本周/历史开发日志 |
| 4 | `architecture.md` | 系统架构图 + 模块索引 |
| 5 | `environment-setup.md` | 环境配置（config.yaml + .env + 部署变量） |
| 6 | `api-reference.md` | API 端点文档 |
| 7 | `client-demo-guide.md` | 客户演示详尽脚本（工程视角） |
| 8 | `standards/` 目录 | 全部强制规范 |

### 市场 / BD / 销售

| 顺序 | 文件 | 用途 |
|---|---|---|
| 1 | `audiences/marketing/demo-playbook.md` | 演示脚本 + 话术 + 客户分群 + 竞品反击 + FAQ |
| 2 | `audiences/ceo/ceo-investor-briefing-2026-04-16.md` | 投资人级产品介绍（可共享给合作伙伴） |

### 终端用户（金融客户）

| 顺序 | 文件 | 用途 |
|---|---|---|
| 1 | `audiences/user/user-guide.md` | 产品操作手册：功能说明 + 在哪里体验 + FAQ |

### 合规 / 法务

| 顺序 | 文件 | 用途 |
|---|---|---|
| 1 | `audiences/compliance/compliance-brief.md` | HKMA 对照 + 数据流 + LLM 路由 + 审计能力 |
| 2 | `audiences/engineering/README.md` | 审计日志查询命令 + 技术细节 |

---

## 文件详细说明

### 受众文档（`audiences/`）

每个受众目录包含**基线文档**（整体规划,季度审查）和**周报**（每周增量,周日定版）。规则见 `standards/ai-authoring-rules.md` §10。

| 受众 | 基线文档 | 周报命名 | 写作风格 |
|---|---|---|---|
| **CEO** | `ceo-investor-briefing-YYYY-MM-DD.md` | 同名（按周日日期） | 零技术术语,bullet list,业务决策 |
| **Engineering** | `README.md` | `weekly-YYYY-MM-DD.md` | 技术细节 OK,含测试命令 / 手动配置 |
| **User** | `user-guide.md` | `weekly-YYYY-MM-DD.md` | 纯面向终端用户,无代码/命令行 |
| **Compliance** | `compliance-brief.md` | `weekly-YYYY-MM-DD.md` | 合规影响 + 风险变化 |
| **Marketing** | `demo-playbook.md` | `weekly-YYYY-MM-DD.md` | 演示脚本 + 话术 + 客户分群 |

### 开发日志（`developer-updates/`）

按周归档的工程变更记录。每个文件包含一周内所有变更的详细背景、变更内容、验证结果、风险和下一步方向。

- **索引**：`developer-updates.md`（指向 `developer-updates/` 下的周文件）
- **命名**：`weekly-YYYY-MM-DD.md`（YYYY-MM-DD = 本周周日）
- **节奏**：周一新建 → 周内持续更新 → 周日定版

### 规范文档（`standards/`）

跨 frontend / backend / agent 三仓的强制规则。完整索引见 `standards/README.md`。

| 文件 | 关键作用 |
|---|---|
| `ai-authoring-rules.md` | AI 生成文档守则 — 绝对路径禁令 / 周报节奏 / 受众写作规则 |
| `test-discipline.md` | 测试纪律 — bug 修复必须留回归用例 |
| `dev-tooling-discipline.md` | Swagger / Storybook 必须长期可用 |
| `claude-code-enforcement.md` | Claude Code hooks / skills / slash commands 总览 |
| `privacy-and-data-handling.md` | PII / 凭证 / 绝对路径全面禁令 |
| `code-quality-and-security-tools.md` | Lighthouse / bandit / pip-audit / llm-guard 基线 |
| `templates/` | CEO 周报模板 + 其他受众周报模板 + ADR / changelog 等 |

### 计划文档（`workspace/plans/`）

| 文件 | 用途 |
|---|---|
| `MASTER_PLAN.md` | 总体路线图 — H/M/G/T v3 schema, H0-H5 全展开 |
| `2026-04-20-R10.md` | 当前 Round 计划 — R10-A 到 R10-N 阶段详情 |

### 其他技术文档（`docs/` 根目录）

| 文件 | 用途 | 读者 |
|---|---|---|
| `architecture.md` | 系统架构 — 三层服务 + Agent 流水线 + LLM 路由 + 模块索引 | 工程 |
| `api-reference.md` | API 端点文档（手写,将迁移到自动生成） | 工程 |
| `environment-setup.md` | 环境配置 — config.yaml + .env + 部署变量 + demo 开关 | 工程 |
| `deployment.md` | 服务器部署 — systemd + GitHub Actions + /etc/ env | 工程/运维 |
| `development.md` | 本地开发快速启动 — init + pytest + uvicorn | 工程 |
| `llm-strategy.md` | LLM 多模型路由策略 — 地域 + 复杂度 + fallback | 工程/合规 |
| `client-demo-guide.md` | 客户演示主指南 — 工程内部详尽版(~80K) | 工程/BD |

### 已合并/重定向文件

| 文件 | 状态 | 指向 |
|---|---|---|
| `configuration.md` | 已合并 | `environment-setup.md` |
| `demo-guide.md` | 已合并 | `client-demo-guide.md` + `audiences/marketing/demo-playbook.md` |

---

## 关键术语

| 术语 | 含义 |
|---|---|
| **璞炼 Studio** | 数据淬炼与知识生产中心 — 三支柱:检索 (Retrieval) / 验证 (Verification) / 发布 (Publication) |
| **H** | Horizon — 季度/半年级大阶段（H0-H5） |
| **M** | Milestone — 2-7 天具体交付 |
| **G** | Goal — Milestone 下的子目标 |
| **T** | Task — 最小可执行单元 |
| **灵犀 Studio** | AI 情报工作站；Phase 0 = 嵌入式 chatbot；Phase 1 = `/assistant` 全页面工作台 |

> ⚠ 历史术语 **IDP** (Integrated Data Platform)、**DRP** (Data Refinery Platform)、**Smart Analyst Desktop** 已弃用。新内容一律用 **璞炼 Studio**（数据平台）和 **灵犀 Studio**（AI 工作站）。

> 📦 **璞炼 Studio 已迁移至独立仓库** — 所有与数据平台相关的设计、原型和文档现在维护在 [`liulian-ai/creuset-studio`](https://github.com/liulian-ai/creuset-studio)。本仓库中的 §8 路线图、§9 三支柱架构、命名文档等保留作为上下文参考。

---

## 维护规则

1. **技术细节**只在 `_source/` 里维护,受众文档用业务语言重述
2. **新增配置**时同步: `environment-setup.md` + `deployment.md` + `llm-strategy.md`
3. **中英双版**同时更新（`*.md` + `*.en.md`）
4. **周报节奏**：周一新建 → 周内更新 → 周日定版（详见 `standards/ai-authoring-rules.md` §10）
5. **基线文档**季度审查,修订时更新日期
6. **月度发布说明** `releases/YYYY-MM.md` 每月末刷新
7. **长文档（>100 行）必须有嵌套目录**：文件顶部用多层 bullet list 列出各段落及一句话说明
8. **每次代码/功能变更**必须同步反映到相关文档：
   - `developer-updates/weekly-*.md` — 当周开发日志
   - `workspace/plans/MASTER_PLAN.md` — 如果变更影响 Milestone/Goal 状态
   - 对应受众周报 — 如果变更影响用户可见功能

---

*本文件由工程团队维护;新增受众或调整结构需要 CEO 确认。*
*Last updated: 2026-04-21.*
