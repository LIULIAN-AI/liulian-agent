# Nbanker Agent — Documentation Index and Reading Guide

> **Design principle**: Single source of truth (MASTER_PLAN.md) + multi-audience views. Audience documents are reorganized by reader needs. All documents are bilingual (`*.md` Chinese + `*.en.md` English).

---

## Directory Structure (Complete)

```
docs/
├── README.md                          ← This file: documentation index + reading guide
│
├── _source/                           ← Single source of truth (merged into MASTER_PLAN)
│   └── milestones.md                  ← [Merged] → workspace/plans/MASTER_PLAN.md
│
├── _archive/                          ← Historical backups (read-only reference, no longer maintained)
│   └── milestones-2026-04-16.md       ← milestones.md original complete backup
│
├── audiences/                         ← Packaged by audience (each in CN + EN)
│   ├── ceo/                           ← CEO / Investors
│   │   ├── ceo-investor-briefing-2026-04-16.md   ← Quarterly baseline (Netherlands Embassy version)
│   │   ├── ceo-investor-briefing-2026-04-21.md   ← Weekly report (one new file per week)
│   │   └── ceo-strategy-briefing-2026-04-16.md   ← Internal strategy discussion draft
│   ├── engineering/                   ← Engineering Team
│   │   └── README.md                  ← Engineering operations manual (Swagger / audit logs / testing methods)
│   ├── marketing/                     ← Marketing / BD
│   │   └── demo-playbook.md           ← Demo script + talking points + FAQ + customer segmentation + competitive responses
│   ├── user/                          ← End Users (Financial Clients)
│   │   └── user-guide.md              ← Product operations manual (purely for non-technical users)
│   └── compliance/                    ← Compliance / Legal
│       └── compliance-brief.md        ← HKMA mapping + data flows + audit capabilities
│
├── developer-updates/                 ← Developer updates (weekly archives)
│   ├── weekly-2026-04-27.md           ← This week's dev log
│   └── weekly-2026-04-19.md           ← Last week's dev log
├── developer-updates.md               ← Dev log index (points to developer-updates/)
│
├── standards/                         ← Cross-project mandatory standards (10+ rule categories)
│   ├── README.md                      ← Standards index
│   ├── ai-authoring-rules.md          ← AI document authoring rules (weekly cadence / audience writing rules)
│   ├── test-discipline.md             ← Test discipline (regression tests required)
│   └── templates/                     ← Document templates
│       ├── ceo-weekly-briefing-template.md  ← CEO weekly report template
│       └── weekly-report-template.md        ← Other audience weekly report template
│
├── workspace/                         ← Workspace (session-level artifacts)
│   └── plans/                         ← Plan documents
│       ├── MASTER_PLAN.md             ← Overall roadmap (H/M/G/T v3 schema)
│       └── 2026-04-20-R10.md          ← Current round plan
│
├── releases/                          ← Monthly release notes
│   └── 2026-04.md                     ← Current month summary
│
├── architecture.md                    ← System architecture (mermaid diagrams + module index)
├── api-reference.md                   ← API documentation (hand-written, migrating to auto-generated)
├── environment-setup.md               ← Environment configuration (local / server / CI)
├── deployment.md                      ← Server deployment (systemd / GitHub Actions)
├── development.md                     ← Local development quickstart
├── llm-strategy.md                    ← LLM multi-model routing strategy
├── client-demo-guide.md               ← Client demo master guide (engineering internal, comprehensive version)
├── configuration.md                   ← [Merged] → see environment-setup.md
├── demo-guide.md                      ← [Merged] → see client-demo-guide.md
└── index.md                           ← MkDocs entry page
```

---

## Who Reads What — Quick Reference by Role

### CEO / Investors

| Order | File | Purpose |
|---|---|---|
| 1 | `audiences/ceo/ceo-investor-briefing-2026-04-16.md` | Quarterly baseline: product panorama + roadmap + 6 demos + decision items |
| 2 | `audiences/ceo/ceo-investor-briefing-2026-04-21.md` | Latest weekly: this week's deliveries + strategic impact + pending CEO decisions |
| 3 | `audiences/ceo/ceo-strategy-briefing-2026-04-16.md` | Internal strategy discussion draft (not external-facing) |

### Engineering Team

| Order | File | Purpose |
|---|---|---|
| 1 | `audiences/engineering/README.md` | Engineering ops manual: Swagger / audit logs / testing methods / roadmap index |
| 2 | `workspace/plans/MASTER_PLAN.md` | Overall roadmap (H/M/G/T 4 levels) |
| 3 | `developer-updates/weekly-*.md` | This week's / historical dev logs |
| 4 | `architecture.md` | System architecture diagrams + module index |
| 5 | `environment-setup.md` | Environment config (config.yaml + .env + deployment variables) |
| 6 | `api-reference.md` | API endpoint documentation |
| 7 | `client-demo-guide.md` | Client demo comprehensive script (engineering perspective) |
| 8 | `standards/` directory | All mandatory standards |

### Marketing / BD / Sales

| Order | File | Purpose |
|---|---|---|
| 1 | `audiences/marketing/demo-playbook.md` | Demo script + talking points + customer segmentation + competitive responses + FAQ |
| 2 | `audiences/ceo/ceo-investor-briefing-2026-04-16.md` | Investor-level product introduction (shareable with partners) |

### End Users (Financial Clients)

| Order | File | Purpose |
|---|---|---|
| 1 | `audiences/user/user-guide.md` | Product operations manual: feature descriptions + where to try + FAQ |

### Compliance / Legal

| Order | File | Purpose |
|---|---|---|
| 1 | `audiences/compliance/compliance-brief.md` | HKMA mapping + data flows + LLM routing + audit capabilities |
| 2 | `audiences/engineering/README.md` | Audit log query commands + technical details |

---

## Detailed File Descriptions

### Audience Documents (`audiences/`)

Each audience directory contains a **baseline document** (overall planning, quarterly review) and **weekly reports** (weekly increments, finalized on Sundays). Rules in `standards/ai-authoring-rules.md` §10.

| Audience | Baseline Document | Weekly Naming | Writing Style |
|---|---|---|---|
| **CEO** | `ceo-investor-briefing-YYYY-MM-DD.md` | Same pattern (by Sunday date) | Zero technical jargon, bullet lists, business decisions |
| **Engineering** | `README.md` | `weekly-YYYY-MM-DD.md` | Technical details OK, includes test commands / manual config |
| **User** | `user-guide.md` | `weekly-YYYY-MM-DD.md` | Purely end-user facing, no code/CLI |
| **Compliance** | `compliance-brief.md` | `weekly-YYYY-MM-DD.md` | Compliance impact + risk changes |
| **Marketing** | `demo-playbook.md` | `weekly-YYYY-MM-DD.md` | Demo scripts + talking points + customer segmentation |

### Developer Updates (`developer-updates/`)

Weekly-archived engineering change records. Each file contains detailed background, changes, verification results, risks, and next steps for all changes within a week.

- **Index**: `developer-updates.md` (points to weekly files under `developer-updates/`)
- **Naming**: `weekly-YYYY-MM-DD.md` (YYYY-MM-DD = this week's Sunday)
- **Cadence**: Monday create → weekday continuous updates → Sunday finalize

### Standards (`standards/`)

Mandatory rules across the frontend / backend / agent repos. Full index at `standards/README.md`.

| File | Key Purpose |
|---|---|
| `ai-authoring-rules.md` | AI document authoring rules — absolute path ban / weekly cadence / audience writing rules |
| `test-discipline.md` | Test discipline — bug fixes must include regression test cases |
| `dev-tooling-discipline.md` | Swagger / Storybook must be permanently available |
| `claude-code-enforcement.md` | Claude Code hooks / skills / slash commands overview |
| `privacy-and-data-handling.md` | PII / credentials / absolute paths comprehensive ban |
| `code-quality-and-security-tools.md` | Lighthouse / bandit / pip-audit / llm-guard baselines |
| `templates/` | CEO weekly template + other audience weekly templates + ADR / changelog etc. |

### Plan Documents (`workspace/plans/`)

| File | Purpose |
|---|---|
| `MASTER_PLAN.md` | Overall roadmap — H/M/G/T v3 schema, H0-H5 fully expanded |
| `2026-04-20-R10.md` | Current round plan — R10-A through R10-N phase details |

### Other Technical Documents (`docs/` root)

| File | Purpose | Reader |
|---|---|---|
| `architecture.md` | System architecture — three-tier services + Agent pipeline + LLM routing + module index | Engineering |
| `api-reference.md` | API endpoint documentation (hand-written, migrating to auto-generated) | Engineering |
| `environment-setup.md` | Environment config — config.yaml + .env + deployment variables + demo switches | Engineering |
| `deployment.md` | Server deployment — systemd + GitHub Actions + /etc/ env | Engineering/Ops |
| `development.md` | Local development quickstart — init + pytest + uvicorn | Engineering |
| `llm-strategy.md` | LLM multi-model routing strategy — region + complexity + fallback | Engineering/Compliance |
| `client-demo-guide.md` | Client demo master guide — engineering internal comprehensive version (~80K) | Engineering/BD |

### Merged/Redirected Files

| File | Status | Points To |
|---|---|---|
| `configuration.md` | Merged | `environment-setup.md` |
| `demo-guide.md` | Merged | `client-demo-guide.md` + `audiences/marketing/demo-playbook.md` |

---

## Key Terminology

| Term | Meaning |
|---|---|
| **Creuset Studio** (璞炼) | Data Refinement & Knowledge Production Center — three pillars: Retrieval / Verification / Publication |
| **H** | Horizon — quarterly/semi-annual major phase (H0-H5) |
| **M** | Milestone — 2-7 day concrete deliverable |
| **G** | Goal — sub-objective within a Milestone |
| **T** | Task — minimum executable unit |
| **Résonance Studio** (灵犀) | AI Intelligence Workstation; Phase 0 = embedded chatbot; Phase 1 = `/assistant` full-page workbench |

> ⚠ Legacy terms **IDP** (Integrated Data Platform), **DRP** (Data Refinery Platform), and **Smart Analyst Desktop** are deprecated. All new content must use **Creuset Studio / 璞炼** (data platform) and **Résonance Studio / 灵犀** (AI workstation).

> 📦 **Creuset Studio has moved to its own repo** — All data platform design, prototypes, and documentation are now maintained in [`liulian-ai/creuset-studio`](https://github.com/liulian-ai/creuset-studio). References in this repo (§8 roadmap, §9 three-pillar architecture, naming docs) are kept as context.

---

## Maintenance Rules

1. **Technical details** maintained only in `_source/`; audience documents rephrase in business language
2. **New config** must sync to: `environment-setup.md` + `deployment.md` + `llm-strategy.md`
3. **Both CN and EN versions** updated simultaneously (`*.md` + `*.en.md`)
4. **Weekly cadence**: Monday create → weekday update → Sunday finalize (see `standards/ai-authoring-rules.md` §10)
5. **Baseline documents** reviewed quarterly; update date on revision
6. **Monthly release notes** `releases/YYYY-MM.md` refreshed at month end
7. **Long documents (>100 lines) must have nested TOC**: multi-level bullet list at file top with one-line descriptions per section
8. **Every code/feature change** must be reflected in relevant documentation:
   - `developer-updates/weekly-*.md` — current week's dev log
   - `workspace/plans/MASTER_PLAN.md` — if change affects Milestone/Goal status
   - Corresponding audience weekly reports — if change affects user-visible features

---

*This file is maintained by the engineering team; adding new audiences or restructuring requires CEO confirmation.*
*Last updated: 2026-04-21.*
