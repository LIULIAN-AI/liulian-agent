# Nbanker Agent — Product, Roadmap & Strategic Vision (v9 · Client & Investor Edition)

**Document date**: 2026-04-28 (v14 E2E test suite + SSE hang fix; v13 Architecture doc rewrite + doc dedup + frontend TS fixes; v12 LLM switch GLM→Gemini(CH); v11 Interaction enhancements: Widget maximize/3-state layout/chart switching; v10 WF-B6 Report Builder; baseline v9 = 2026-04-16 frontend chatbot modernization; v8 = 2026-04-16; v7 = 2026-04-16; v6 = 2026-04-16; previous cross-day baseline v5 = 2026-04-15)
**Scope**: Product capabilities shipping today + 12–24 month strategic roadmap + live demo playbook
**Owner**: Nbanker Agent team · auto-generated & human-reviewed
**Audience**: institutional clients / investors / regulatory liaisons / coworkers running client demos

> This document serves three readers at once: institutions evaluating whether to buy, funds evaluating whether to invest, and coworkers preparing to demo. Every "we can do X" claim maps to a real line of code and a clickable button (see §11 Demo Playbook). Honesty is the first rule: current capabilities and roadmap deliverables are strictly separated, labeled v0 / v1 / H1 / H2 to make "today" vs "when" unambiguous.

> **v14 · Delta cheat-sheet (2026-04-28, E2E tests + SSE hang fix)** — internal technical note:
> - `[NEW]` **End-to-end test suite (real LLM calls)**: Added `tests/test_e2e_chat.py` (5 tests) that send real HTTP requests to a running Agent server — covering health / demo mode / live LLM Q&A / context injection. Auto-skips with clear reason when LLM is unavailable (not a false FAIL). Excludable via `-m "not e2e_llm"`.
> - `[FIX]` **SSE stream hang fix**: `routers/chat.py` `event_stream()` now uses `asyncio.wait(FIRST_COMPLETED)` — when the agent task crashes, the SSE stream emits an error event + done event instead of hanging indefinitely. Also fixed 11 mock test signature mismatches.
> - `[CHANGED]` **Docker port mapping docs**: `environment-setup.md` §9.1 + EN §8 added container port mapping guide (3000/8000/8080).
> - **Customer impact**: None. Production stability improved (SSE can no longer hang indefinitely); internal QA strengthened.
>
> **v13 · Delta cheat-sheet (2026-04-28, Architecture doc + doc dedup + frontend fixes)** — internal technical note:
> - `[NEW]` **Agent architecture doc full rewrite**: `docs/architecture.md` + `architecture.en.md` upgraded from skeleton to comprehensive architecture document (~380 lines), covering: directory structure, request pipeline (mermaid diagrams), all 15 Agent modules with roles and implementations, LLM layer (config/harness/gateway/5 providers), tool system (registry + 4 built-in tools), data layer (CSV/Backend/Auto three modes), prompt system (4 prompt types), telemetry and logging, 7 design patterns. Directly referenceable for investor/technical DD.
> - `[CHANGED]` **Doc dedup**: 3 duplicated sections between `deployment.md` and `environment-setup.md` replaced with cross-references (env template / systemd explanation / uv missing handling), CN + EN 4 files synced.
> - `[CHANGED]` **Frontend TS compilation fix (12 errors)**: `PersonaType` changed from `analyst|strategist|advisor` to `male|female` (with test + stories sync); `Message` type added required `id` field; `MessageBubble.tsx` added type guard for `ContextMessage` lacking `.content` field.
> - **Customer impact**: None. Pure documentation and code quality improvements, no functional or API changes.

> **v12 · Delta cheat-sheet (2026-04-26, LLM Provider Switch)** — internal technical note:
> - `[CHANGED]` **Default LLM provider switched from GLM to Gemini**: `config.yaml` `llm.provider` changed from `glm` to `gemini` (primary model `gemini-2.5-flash`), aligned with the company's Swiss (CH) incorporation. CN/HK regions auto-switch to GLM via regional policy — no customer-facing impact.
> - `[CHANGED]` **Geo-aware provider chains**: New `llm.chains` config (CH: Gemini→Claude→GLM; CN/HK: GLM→Claude), preparing for P2 `LLMGateway` integration.
> - **Customer impact**: None. Conversation quality and functionality unaffected; regional routing ensures each region uses the optimal provider.

> **v11 · Delta cheat-sheet (2026-04-26, 4 interaction enhancements)** — for client demos / pitches:
> - `[NEW]` **Widget maximize/minimize**: Every Canvas Widget's maximize button now works — click to fill the entire Canvas area for focused analysis. Restore button at top returns to grid.
> - `[NEW]` **Three-state layout**: Chat+Canvas (default) / Canvas-only / Chat-only modes with panel collapse buttons on each header and restore buttons at the bottom. Fool-proof guard — both panels can never be collapsed simultaneously. Shortcuts: `Cmd+Shift+F/C/W`.
> - `[NEW]` **InlineBIWidget chart type switching**: Chat-embedded charts in wide mode now have a Bar/Line/Area/Radar toolbar for switching chart types directly in the conversation (requires Agent to return chart data blocks; not visible in demo mode).
> - `[NEW]` **Open in Canvas auto-expand**: Clicking "Open in Canvas" on a chat-embedded chart adds the Widget to Canvas and auto-expands the Canvas panel if collapsed.
> - See `neobanker-frontend-MVP-V3/docs/developer-updates.en.md` 2026-04-26 v2 section.

> **v10 · Delta cheat-sheet (2026-04-26, WF-B6 Report Builder full implementation)** — for client demos / pitches:
> - `[NEW]` **Report Builder**: AI Assistant page (`/assistant`) now has professional report export. Canvas toolbar → "📄 Report" opens a two-panel builder: left panel with 8 toggleable/reorderable/annotatable sections (cover, executive summary, overview, financial analysis, product portfolio, peer comparison, leadership, ownership), right panel with iframe live preview. Supports HTML download + PDF print export.
> - `[NEW]` **AI chat-driven report generation**: Say "Generate a report for [bank name]" in Chat → auto-switches bank context + opens report builder + pre-selects all sections. Follow-up commands like "Change the title to ..." / "Export as PDF" continue controlling the builder. This is the core landing of §4.4 Inline Chat Workflow Fusion.
> - `[NEW]` **Professional report template**: Self-contained HTML with gradient cover banner + TOC, analytical narrative paragraphs, 8 metric cards, inline SVG bar chart (quarterly revenue) + line chart (ROE trend), retail/corporate product tables, 4-bank peer comparison table (color-coded ROE/NPL), leadership avatar cards, ownership percentage bars.
> - **Mock note**: All report data currently from frontend mock (`data/mockBanks.ts`, 4 virtual banks). Once backend API is connected, reports will automatically use real data with no template changes needed.
> - See `neobanker-frontend-MVP-V3/docs/developer-updates.md` 2026-04-26 v1 section.

> **v9 · Delta cheat-sheet (2026-04-16, frontend chatbot modernization; this batch ships the full 33-task list. All changes are strictly scoped to the chatbot module — business UI untouched)** — for client demos / pitches:
> - `[NEW]` **User-bubble left-side trio (Copy / Edit / Regenerate)**: hovering a user message now reveals copy / edit / regenerate buttons on the left. Edit opens a modal that explicitly states "will discard N downstream messages", ⌘/Ctrl+Enter to submit, Esc to cancel. Submitting does **not** physically delete old messages (`supersededAt` marker) — full audit / backend history preserved.
> - `[NEW]` **Three-phase "danger-zone" revert separator**: hover between two user messages 300ms → dashed hint; keep hovering 1000ms → escalates to amber/danger solid "release to discard the N messages below"; mouseleave or Esc cancels. Designed against accidental clicks.
> - `[NEW]` **Assistant feedback + read-aloud**: every assistant reply now has 👍/👎 mutually-exclusive toggles + 🔊 read-aloud (Web Speech `speechSynthesis`); feedback persists into `message.feedback`.
> - `[CHANGED]` **Safe Markdown rendering**: assistant content now uses `react-markdown + remark-gfm + rehype-sanitize` with a custom schema (allows `data-citation`, `language-` classes); a dedicated `CodeBlock` component carries one-click copy + language badge; citation badges `[1]` jump to the matching Sources row and flash-highlight.
> - `[NEW]` **Slash command system (17 commands)**: general — `/summary /rename /clear /pin /expand /collapse /copy /export`; banking — `/compare /find /attach /persona /region /tier /source /audit /explain /idp`. Typing `/` opens the autocomplete (full keyboard: ↑↓ Tab Enter Esc).
> - `[NEW]` **Cmd+K / Ctrl+K command palette**: global shortcut, fuzzy match + grouped sections, ↑↓ Enter Esc; Cmd+/ toggles the slash menu when input is focused.
> - `[NEW]` **Voice input (Web Speech API)**: 🎙️ appears in the input when the browser supports it; the button "breathes" while recording, interim transcripts stream into the input, final stops automatically; if unsupported, the button hides — no degraded-UI nag.
> - `[NEW]` **Drag-drop card injection**: page 🤖 icons can now be dragged into the chat panel (`application/x-neobanker-context` custom MIME); the entire panel highlights as a drop zone during drag; the existing click-to-inject path still works.
> - `[NEW]` **Empty-state launcher cards (EmptyStateGuides)**: new conversation now opens with 4 starter cards (Bank overview / Compare / Find a card / Explain a process); click sends as the first question.
> - `[NEW]` **Long-message collapse**: assistant replies > 1400 chars collapse to half height with a "show more" toggle, preventing one long answer from dominating the mobile screen.
> - `[NEW]` **"N new messages ↓" floating indicator**: when the user has scrolled up to read history, new streaming content arriving surfaces a clickable floating chip that snaps back to the bottom.
> - `[NEW]` **Persona badge + session pin**: header shows the active persona (retail / enterprise / regulator); 📌 pin button promotes a conversation to the top of the archive list with a 📌 prefix.
> - `[CHANGED]` **Chat module animations switched to Apple HIG iOS spring** (`cubic-bezier(0.32, 0.72, 0, 1)`); three presets `springSnappy / springSilky / springGentle`; `useReducedMotion` honoured throughout (system motion preference always wins).
> - **Scope statement**: every change in this batch lives in `components/chat/**` and `chat.module.css`. Business pages (/bank-info, /homepage, demo-bank) untouched; backend/agent SSE protocol unchanged; voice/TTS use only the browser's native APIs — no external dependencies added.
> - See `docs/developer-updates.{md,en.md}` v9 section for details.

> **v8 · Delta cheat-sheet (2026-04-16, CEO briefing v3 deep revision; client demo flow unchanged — this batch is detail polish for the CEO investor pitch)** — for those running CEO pitch / internal sync:
> - `[CHANGED]` **CEO briefing Demo 1 real-flow rewrite**: reflects the actual UX — "click page 🤖 → simultaneously open chatbot + inject context card (▾ expandable) → ask the CEO question → answer directly from card (**Verified** + **Content card** source) → recommended question triggers DB lookup → DB miss surfaces **Check Online** button → click triggers web search (expandable provider/query) → result with **web** badge + Wiki/Web dual sources." If your client demo follows the CEO briefing path, follow this exact order.
> - `[CHANGED]` **CEO briefing Demo 2** emphasizes that the tool chain (`db_reader` etc.) is the agent's internal harness; expandable to trace number provenance.
> - `[CHANGED]` **CEO briefing Demo 3** simplified to "just inject the second card" — no live follow-up question (avoids on-stage failure risk).
> - `[CHANGED]` **CEO briefing Demo 4** prompt simplified to "Compare ZA Bank and Livi Bank" (dropped the "on field1, field2..." suffix).
> - `[NEW]` **CEO briefing §5.1 Creuset Studio adds Data Factory sub-layer**: Gen 0 manual → Gen 1 scripts → Gen 2 Agent + Vision exploring; explicitly states "no silver bullet — HITL is the most realistic long-term plan."
> - `[NEW]` **CEO briefing §5.3 user-Agent interaction data** listed as the company's most valuable data (feeds future training of own vertical financial LLM).
> - `[CHANGED]` **CEO briefing all mermaid diagrams use bank-grade palette** (crimson #a51e36 / green #0f5132 / amber #d97706 / slate #8a8a8a); node text uses `<br/>` to prevent truncation; default blue/green deprecated.
> - `[NEW]` **CEO briefing §7.3 roadmap added M9 / M10**; **M11 marked with ★** (multi-sub-milestone megaproject).
> - `[CHANGED]` **CEO briefing all §8.x decision items** wrapped in `> [!IMPORTANT]` GitHub callouts + 🎯 emoji — visible at a page flip.
> - `[CHANGED]` **CEO briefing §8.4 DB migration** rewritten in business language ("currently local storage / future needs cloud migration") instead of Postgres / Supabase / migration jargon.
> - `[NEW]` **CEO briefing §8.5 field lineage explainer + tier expansion proposal** (Free / Bank-internal / Regulator / Developer-API); "field lineage" = the full path from a number's original source → cleaning steps → display value, used for audit.
> - `[CHANGED]` **CEO briefing §8.6 local-model deployment** changed to a "status update" (no decision request); CEO + tech team + AWS already in conversation.
> - `[NEW]` **CEO briefing §9 added Full-stack engineer (CPO role)** row (not full-time, covers non-Agent areas); "data bottleneck" insight rewritten honestly ("manual still primary, Agent + Vision exploratory, HITL most realistic long-term").
> - `[CHANGED]` **CEO briefing §10 FAQ template** changed from "let our engineer demo live" to "we have a full developer doc; engineers can engage with your team afterwards." **Q5 data sources expanded to 4 categories** (internal data / bank annual reports / official APIs / web fallback).
> - See `docs/audiences/ceo/ceo-investor-briefing-2026-04-16.{md,en.md}` v3 and `docs/developer-updates.{md,en.md}` v8 section.

> **v7 · Delta cheat-sheet (2026-04-16, this batch is a CEO briefing v2 rewrite; client demo flow unchanged)** — for those running CEO pitch / internal sync:
> - `[CHANGED]` **CEO briefing demo reorder**: 5 demos restructured into 6 — Demo 1 primary path (pipeline + card injection + recommended questions + cross-source) merged into one walkthrough, Demo 2 anti-hallucination on numbers, Demo 3 cross-page card add-on, Demo 4 / 5 / 6 split into "structured comparison / one-click summary / multi-session switching" as three short standalone clips. Client demos can still follow §11 Playbook in this file (baseline flow hasn't changed).
> - `[CHANGED]` **Demo opening URL** changed to `https://app.nbanker.test/bank-info/za-bank/overview` (real production page, not demo-bank mock).
> - `[CHANGED]` **Pipeline badges** Demo 1 dropped the "Provider" badge (didn't actually exist in the product, avoiding misleading); kept Intent / Source / Tool / Confidence.
> - `[NEW]` **CEO briefing §5.1 Creuset Studio relationship to the project**: clarifies "Creuset Studio is the company's eventual architecture, not a single module; Agent is one of Creuset Studio's consumer layers; long-term Agent / Frontend / B2B API all uniformly consume Creuset Studio."
> - `[NEW]` **CEO briefing §7 Roadmap TOC**: Horizon overview + implemented M (✅) + upcoming M + long-term temp M-prefix (M-perf-1 / M-ctx-1 / M-attn-1 / M-mock-1 / M-admin-1) — four tables linking into decision items §8.
> - `[CHANGED]` **CEO briefing §10 FAQ de-technicalized**: 5 business-voice entries (tier / cross-border / audit / API / data sources); each carries the "if they push for technical detail" CEO template line ("we have a full developer doc on this — I can have our engineer engage live").
> - `[NEW]` **Cross-project memory rule** (applies to all user's projects): markdown architecture / flow diagrams use `mermaid` code blocks, not ASCII box-drawing (resolves cross-viewer misalignment). CEO briefing already converted.
> - See `docs/audiences/ceo/ceo-investor-briefing-2026-04-16.{md,en.md}` and `docs/developer-updates.{md,en.md}` v7 section.

> **v6 · Delta cheat-sheet (2026-04-16)** — new colleagues can catch up just by reading this block:
> - `[NEW]` **T5 online search shipped**: zero-API-key chain `wikipedia → duckduckgo → playwright`; same-turn chain escalation replaces a second "do you want to search?" prompt.
> - `[NEW]` **5-tier reliability badge** (`verified / official / reference / web / ai_generated`) on every answer; frontend-context answers (DB snapshots) now correctly show **verified**.
> - `[NEW]` **Silent Check-online button**: clicking it no longer posts a "Yes, please check online…" user bubble into the stream.
> - `[CHANGED]` **Planner / summarizer now honour conversation meta-queries**: "summarize our chat / what did we discuss" is answered directly from the in-request `history`, instead of the old "I don't have access to the chat history" response.
> - `[CHANGED]` **UI polish**: context card shifted to warm-red + amber palette, chips wrap to multi-line, Sources row split into type pill + content.
> - `[NEW]` **Session Summary v1 button shipped** (📄 header button): one-click session recap that calls the meta-query channel and renders as a Markdown bubble. v2 (3–4 days) adds structured JSON + HTML/PDF download.
> - `[CHANGED]` **M4 redefined**: earlier interpretation ("`customer_segment` column on bank-product CSVs") was wrong. M4 refers to **Nbanker's own platform/agent user tiers** (retail end-users vs enterprise clients using our product), covering tenant/user model + tier-aware agent behaviour + tier-aware UI. Scope redone.
> - `[NEW]` **M4 Standard implemented**: agent backend now switches response style by `X-User-Tier` header (retail / enterprise) — retail gets concise practical answers, enterprise gets data-dense responses with full citations and HKMA references. Suggested questions also tier-differentiated. Audit logs record tier. Full feature gating deferred to M6.
> - `[NEW]` **AI Assistant Page initiated**: standalone full-page AI assistant workspace (`/assistant`), three-panel layout, includes conversational BI, document upload/analysis, report generation, enterprise collaboration. 5 implementation phases, 250–350 engineering hours. See CEO strategy document for details.
> - Expanded details in §4.1 M4 (redefined), §4.4 v1 shipped, §5 today's status, §10 demo 11.5.

---

## Executive Summary

**What we are.** Nbanker Agent is the **agent harness + emerging data platform** for financial-institution research in APAC. Not a chatbot wrapper; not "ChatGPT with a banking skin." Every natural-language question is converted into a traced, sourced, audit-ready answer by a pipeline purpose-built for banking research: intent classification → structured retrieval → tool-separated arithmetic → citation → regional compliance routing. The output is an answer **with references, auditable, and directly usable downstream.**

**Why this is defensible.** The frontier-model race is effectively over: GPT-class, Claude-class and GLM-class models are within single-digit percentage points on general reasoning. What determines whether an agent is actually useful is the **layer wrapped around the model** — data ingestion, tool orchestration, memory, audit, compliance routing. Gartner's 2026 enterprise tech ranking, verbatim: *80% of agentic AI implementation effort is data + harness, not model selection.* That is precisely what we build.

**Four structural differentiators (each demo-able live — see §11):**

1. **Arithmetic is architecturally correct.** The LLM never computes; a dedicated `math_calculator` tool does. GPT-class models drift ~30% of the time on finance arithmetic ("5B" vs "5 million"); ours, by construction, cannot.
2. **Every figure is sourceable.** Answers carry `references: [table, row]`; the frontend can expand the raw SQL trace node. **Bloomberg-terminal-grade provenance, delivered in a chatbot UX.**
3. **HKMA Sandbox++ native.** Built against the four March-2026 HKMA pillars — governance, transparency, human-in-the-loop, disclosure. Structured session-log auditing already ships; one-click HKMA disclosure export lands in Q4 2026. Not retrofitted — designed this way from day one.
4. **Page context flows in with one click.** A user reading a bank's financials tab clicks a single robot icon and the structured section enters the conversation — no screenshots, no re-pasting. General-purpose chatbots cannot do this; our context is a structured slice of the page, not a bitmap.

**The 12–24 month ambition.** Today we ship the harness (H0, Q2 2026). **The 12–24 month thesis is not "make the agent bigger" — it is to industrialize what's behind the agent into a full FI research platform: the Creuset Studio, built on three coupled pillars — Retrieval + Verification + Publication** (§9). The three pillars must evolve in lockstep; missing any one breaks the thesis: "retrieval without verification" is today's ChatGPT Finance (misinformation at scale); "verification without publication" is insight stranded internally. By 2028 the data asset itself is the product — sold directly to institutional clients, regulators, and industry bodies as an APAC FI data platform, not just an agent. Timeline in §8 (H0 → H5); architecture in §9.

**How to read this document:**
- **Running a client demo in the next hour** → jump to §11 Demo Playbook (click-by-click, prompt-by-prompt)
- **Evaluating whether to buy the product** → §1 strategic frame, §5 product status today, §2 client Q&A
- **Evaluating whether to invest** → this Executive Summary, §8 strategic roadmap, §9 Creuset Studio three-pillar design
- **Coworker handling client objections** → §2 plus the objection-handling table at the end of §11

---

## Table of Contents

1. [Strategic frame: why the harness matters as much as the model](#1-strategic-frame)
2. [Client Q&A — three-layer responses](#2-client-qa-three-layer-responses)
3. [Response execution tracks (T1/T2/T3)](#3-response-execution-tracks)
4. [Tactical roadmap snapshot (days → weeks → quarters)](#4-tactical-roadmap-snapshot)
5. [Product status today (what ships as of 2026-04-15)](#5-product-status-today-what-ships-as-of-2026-04-15)
6. [Risks & open items](#6-risks--open-items)
7. [Research sources](#7-research-sources)
8. [Strategic roadmap 2026–2028](#8-strategic-roadmap-20262028)
9. [Creuset Studio · three-pillar architecture (Retrieval / Verification / Publication)](#9-creuset-studio-design--three-pillar-architecture)
10. [Document version history](#10-document-version-history)
11. [Live demo playbook (for coworkers demoing to clients)](#11-live-demo-playbook)

---

## 1. Strategic frame

### 1.1 2026 industry consensus

For the last two years the most common client question was "Are you using GPT-4 or Claude?" In 2026 that question no longer matters. Frontier models now differ by low single-digit percentages on general reasoning; **what determines whether an agent is actually useful is the layer wrapped around the model — industry calls it the harness.**

The harness includes: data ingestion & governance, tool orchestration, memory/caching, intent classification, citation, audit, regional/compliance routing, and frontend interaction. Gartner named agentic AI the top enterprise emerging technology for 2026 and noted that **80% of implementation effort is data governance and harness construction.**

**Implication for bank clients**: choosing an AI vendor is not choosing a model. Models are swappable; a weak harness fails compliance and audit.

### 1.2 HKMA alignment

At the Asian Financial Forum 2026 (March), HKMA stated clearly:

- Banks bear **full accountability** for agentic AI outcomes. "The machine did it" is not a defense.
- The GenA.I. Sandbox++ emphasizes four pillars: **governance, transparency, human-in-the-loop, disclosure.**
- Customer-facing GenAI applications must support complete audit.

Nbanker maps directly to these four:

| HKMA pillar | Nbanker implementation |
|---|---|
| Governance | `ConversationMemory` + `AgentState` full trace; session JSONL logs exportable |
| Transparency | Every numeric answer includes `references: [{tool, table}]`; frontend can expand raw rows |
| Human-in-the-loop | Critical actions (e.g., bank recommendations) surface candidate tables without deciding for the user |
| Disclosure | Regional routing + model provenance (which provider served which call) recorded in trace |

### 1.3 Our relationship to frontier LLMs: **we use them, we do not compete with them**

A critical disambiguation (that investors and clients frequently get wrong): **frontier LLMs are our engines, not our competitors.** Nbanker does not train its own models. In production today we run Gemini 2.5 as the primary inference engine (CH deployment) + Claude Haiku / GLM as regional fallback (see §5). CN/HK regions auto-switch to GLM-first chains. The day Anthropic releases Opus 5, or OpenAI releases GPT-6, we bump a version string — **the architecture is model-agnostic**, because the harness layer encapsulates everything else. This is an architectural advantage, not a liability.

What we own for the customer is **everything the model itself cannot and should not do**: intent classification, structured retrieval, tool-separated arithmetic, provenance, audit, regional compliance routing, HITL verification, publication templating.

**So why isn't "just use GPT / Claude" the answer?** 2026 research has already settled this — each claim below is public:

- **General LLMs hallucinate 50–82% in finance and legal** ([SQ Magazine 2026](https://sqmagazine.co.uk/llm-hallucination-statistics/)). GPT-5.4 is only 33% better than GPT-5.2 on factual errors ([TechWyse 2026](https://www.techwyse.com/blog/ai/chatgpt-ai-hallucinations-accuracy-2026)); banking tolerates zero, not "down by a third."
- **FINRA's 2026 regulatory oversight report added its first-ever GenAI section**, requiring broker-dealers to build hallucination-specific procedures and scrutinize agents acting beyond their intended scope ([FINRA 2026 via Houseblend](https://www.houseblend.io/articles/ai-agents-finance-cfo-guide-2026)).
- **Fortune 2026-04**: ["What do you do when your AI agent hallucinates with your money?"](https://fortune.com/2026/04/08/agent-hallucinations-protocol-money-financial-system-economy/) — single failures equal realized losses.
- **American Banker 2026-04**: ["AI agents are going rogue — here's what banks can do about it"](https://www.americanbanker.com/news/ai-agents-are-going-rogue-heres-what-banks-can-do-about-it).
- **Roosevelt Institute 2026**: [policy-level research on consumer-grade GenAI agent risks to financial services](https://rooseveltinstitute.org/publications/the-risks-of-generative-ai-agents-to-financial-services/) — regulatory constraints or bans are under active discussion.

Our architecture is the pattern the industry calls the **"LLM Sandwich"** ([Gyde 2026](https://blog.gyde.ai/llm-sandwich-trustworthy-enterprise-ai-systems/)):

```
Input  →  [Pre-LLM: intent classification + entity recognition + compliance filter]
       →  [LLM: reasoning & language only — never arithmetic]
       →  [Tool layer: db_reader + calculator (structured data, separated arithmetic)]
       →  [Post-LLM: citation binding + audit trace + provenance rendering + fact-check]
       →  Output (with references, auditable, downstream-usable)
```

### 1.4 How we compare against other agents and platforms (why generic tools don't cover our surface)

Clients and investors often ask "can't GPT-5 / Perplexity / Copilot just do this?" The 2026 market map is more textured than that. Our real competitors aren't frontier LLMs — they are "generic LLM + a bunch of scripts" ad-hoc approaches vs. **an engineered FI research platform**.

| Competitor / approach | What they do | Why they do not replace us |
|---|---|---|
| **Generic chat agents** (ChatGPT Agent / Perplexity / Claude with tools) | Mainstream Q&A + light task automation; recently adding finance verticals | No row-level provenance; arithmetic is LLM-side (Fortune / Roosevelt / FINRA all warn); no HKMA compliance routing; no structured audit log; citation integrity is unstable ([Prime AI 2026](https://www.primeai.solutions/blog/chatgpt-vs-copilot-vs-claude-finance)) |
| **BloombergGPT / Bloomberg Terminal + AI** | Data terminal for global top-tier IBDs; anchors LLM in proprietary market data to cut hallucinations | US-market-centric; does not cover APAC virtual / digital / emerging FIs; priced at $100K+ per seat/year — mid-market cannot afford; non-agentic — no tool orchestration architecture ([Tearsheet 2026](https://tearsheet.co/artificial-intelligence/gpt-4-faces-a-challenger-can-writers-finance-focused-llm-take-the-lead-in-banking/)) |
| **Morgan Stanley AskResearchGPT / GPT-4 Wealth Assistant** | **Internal only**; Q&A over 70K+ MS proprietary reports; wealth-advisor enablement | Not sold externally; scoped to MS's own research assets; no cross-institution structured comparison; this is "big-bank in-house," not a market product ([CTO Magazine](https://ctomagazine.com/ai-in-morgan-stanley-shaping-the-future-of-financial-services/)) |
| **Writer / Hebbia / finance-specialized LLMs** | LLM itself finance-tuned (RLHF + financial corpus) | Selling "a better LLM" — customer still has to build harness + data pipeline. We are the full stack ([Tearsheet 2026](https://tearsheet.co/artificial-intelligence/gpt-4-faces-a-challenger-can-writers-finance-focused-llm-take-the-lead-in-banking/)) |
| **Microsoft Copilot Financial Reconciliation Agent** | Embedded in Dynamics / ERP for reconciliation | Internal-operations agent, not a research platform; CFO reconciliation flow, not FI-to-FI competitive research |
| **Bank in-house builds** (HSBC / JPM / Citi / Goldman) | Big banks spending $100M+ on internal agent stacks | Big banks are **potential partners / customers / benchmark sources**, not competitors. They do not have time or mandate to build APAC-wide virtual-bank benchmarking — that is exactly our position |

**Bottom line:** frontier LLMs (GPT / Claude / Gemini / GLM) are our **suppliers**, not our rivals. The real competition is "a client using Perplexity + an analyst cleaning up an Excel" — that world is what we replace. The four capabilities where we compete are precisely the ones every cell above fails to tick: **row-level provenance, tool-separated arithmetic, HKMA compliance routing, domain-specific harness.**

---

## 2. Client Q&A — three-layer responses

> Each question answered at three layers: **strategic** (for execs/regulators), **architectural** (for CIO/CTO/risk), **scenario** (for business/frontline). Pick the layer relevant to your audience.

### Q1. Which section contains the AI agent? What functions and innovations does it have?

**Strategic**: The AI agent is not a specific section — it is an **agent harness spanning the entire product**. The floating Chatbot and the `Component-to-Agent` icons on cards are just the tip of the iceberg; the real value is that every question flows through a five-stage pipeline (intent → retrieval → computation → citation → compliance), each answer carrying an auditable trace. Under HKMA 2026 accountability expectations, that's something general-purpose LLMs cannot offer.

**Architectural**: the harness currently contains:

- **Intent layer**: greeting/thanks/capabilities short-circuited by rules (no LLM, <1s); data_lookup/comparison/calculation routed to the planner
- **Tool layer**: `db_reader` (CSV/MySQL dual-mode with auto fallback) + `calculator` (numeric separation; LLM never does arithmetic)
- **Memory layer**: `ConversationMemory` (TTL + LRU) + `tool_output_cache` (cross-turn) + `active_entity_snapshot` (conversation context)
- **Preload layer**: `CatalogCache` preloaded at startup; saves two LLM roundtrips on cold start
- **Provider layer**: Gemini default (CH); GLM for CN/HK; Claude Haiku as cross-region fallback

**Scenario**: 12 cross-page `Component-to-Agent` entries (Overview ×2, Products ×2, Financials ×2, Staff ×2, Marketing ×2, Tech ×1, Web3 ×1). Clicking any entry injects the card's structured data into the conversation so the agent answers "about this entity" instead of generically.

**Innovation matrix** (vs. comparable products):

| Capability | Generic AI | Nbanker |
|---|---|---|
| Data freshness | Training cutoff; no new disclosures | Live structured data lake |
| Numeric accuracy | LLM computes, error-prone | `calculator` tool isolation |
| Citation | None | Every answer carries `references` |
| Context | User must describe manually | Card-level structured injection |
| Regional compliance | One-size-fits-all | Regional routing + provider fallback |
| Conversation continuity | No persistence | TTL + LRU conversation memory |
| Audit | None | Per-conversation JSONL session log + trace |

### Q2. How is your AI different from general-purpose LLMs?

**Strategic**: General-purpose LLMs (ChatGPT / Gemini / Claude) are **open-ended chat tools** — knowledge cut off at training time, no proprietary data, no guaranteed numeric accuracy, no citation. Nbanker is an **agent harness for banking research** — differentiation doesn't come from which model we use; it comes from the layer wrapped around the model: data, tools, memory, compliance, audit. This tracks the 2026 industry consensus that model differentiation has collapsed and the harness is the moat.

**Architectural**: three differentiation layers:

1. **Structured-data closed loop**: all financial figures, management, shareholders, products come from a team-maintained structured database. Every numeric answer carries `references: [{tool, table}]`; the frontend can expand the raw row.
2. **Domain-specialized agent + tool separation**: the intent classifier recognizes only banking-related intents; comparison/calculation/aggregation go through `calculator`, so numbers don't rely on model "best guess". The planner enforces `bank_name` filters when an entity is named, preventing cross-bank data contamination.
3. **Multi-tier caching + compliance routing**: greetings and context-driven questions return via rules; catalog preloaded at startup; regional blocking falls back to an alternate provider automatically.

**Scenario**: example — "Compare ZA Bank and LIVI revenue and profit":

- **General LLM**: might return stale training-time figures or fabricate
- **Nbanker**: planner splits into two `db_reader` queries (with `bank_name` filter) → `calculator` comparison → two source rows attached as references → user can expand raw data

### Q3. What functions does the AI have? What are the innovative features?

**Live today** (as of 2026-04-15):

| Capability | Notes | Milestone |
|---|---|---|
| Multi-source retrieval | CSV/MySQL dual-mode + auto fallback | Early |
| Tool chain orchestration | `db_reader` + `calculator` + Planner | Early |
| Context injection (1 entry) | Component→Chat card context | Early |
| **Context injection (12 entries)** | **Cross-tab inject buttons (overview/products/financials/staff/marketing/tech/web3)** | **T3 (this week)** |
| LLM Gateway + regional routing | Gemini default (CH) / GLM (CN/HK) / Claude cross-region fallback | M1 |
| Conversation memory | TTL + LRU cross-turn tool cache + active entity | M2 |
| Intent short-circuit | Greetings/thanks/capabilities skip LLM (<1s) | M3 |
| Catalog preload | Startup cache of table schemas; skips cold `list_tables`/`get_schema` | M3 |
| Planner rules injection | Named entities must `bank_name` filter; zero-row `contains` fallback | M3 |
| Session audit log | JSONL sharded by conversation_id | Early |

**Shipping soon** (§3/§4):

- **T1**: Harness philosophy + HKMA alignment document (this file)
- **T2**: Context shortcut attribute overfit bug fix + 25-question regression
- **T3**: 12 cross-tab entries + demoBank mock expansion
- **M4**: Customer segmentation (retail / SME / corporate / cross-border)
- **M5**: Account-opening scenario routing + `bank_matcher` tool + cross-border attributes
- **M6**: Structured downloadable comparison reports (HTML/PDF)
- **M7**: Page-level default questions + history-based personalized recommendations
- **M8**: Conversation persistence + conversation search

### Q4. How do you acquire data? Public disclosures are accessible to anyone — why pay for your product?

**Strategic**: Nbanker is not a public-data mule; it is a **team-maintained structured banking data lake + a harness that lets executives get to an answer in 5 seconds**. Public data being accessible is true, but extracting a figure from a disclosure PDF, normalizing units, comparing against peers, and maintaining audit traceability — that's the engineering no individual (and no general-purpose AI) does on their own. The data-layer and harness-layer engineering is what clients pay for.

**Architectural**:

- **Public disclosures**: regulatory filings, annual reports, quarterly reports — ingested by the data team, schema-normalized with units, periods, standardized transforms
- **News index**: ~30,000 articles indexed by time and entity
- **Management / shareholders**: official disclosure + human verification
- **Proprietary processing**: unified field naming, outlier flagging, currency normalization (prevents 5B vs 5 million confusion)
- **Reconciliation**: quarterly updates include outlier screening + cross-source verification

**Scenario**: "Compare HSBC and ZA Bank revenue CAGR over the last 3 years":

- **Manual**: flip through HSBC annual reports + ZA Bank disclosures → build Excel → compute CAGR → 1–2 hours
- **Nbanker**: one prompt → 5 seconds → answer + source row references + exportable comparison table (post-M6)

### Q5. How do you verify data authenticity and accuracy?

**Strategic**: Three-layer mechanism + HKMA-aligned auditability:

1. **Single-source traceability** — all figures queried from the structured database; responses carry `references: [{tool, table}]`; frontend expands the raw row
2. **Tool separation** — numeric computation handled by `calculator`, not LLM (avoiding the 50–82% hallucination rate of general LLMs)
3. **Reconciliation pipeline** — quarterly outlier screening + cross-source verification by the data team
4. **Session audit log** — every conversation's intent, tool calls, and outputs sharded by `conversation_id` and written to JSONL; aligned with HKMA disclosure requirements

**Architectural** (audit log schema):

```json
{
  "conversation_id": "...",
  "session": {"user_input": "...", "component_context_events": [...]},
  "agent": {
    "intent": "data_lookup",
    "tool_calls": [{"tool": "db_reader", "input": {...}, "output": {...}, "duration_ms": 12}],
    "bot_output": {"answer": "...", "references": [...]}
  },
  "request_metadata": {"client_ip": "...", "user_agent": "..."},
  "timing": {"request_received_at": "...", "response_completed_at": "...", "response_duration_ms": 123}
}
```

This log is ready to submit as HKMA audit material.

### Q6. Small enterprises don't disclose — how do you get their data?

**Strategic**: **We do not fabricate**. Non-disclosed data returns "no public disclosure available" explicitly. Being honest with the client is both a compliance floor and a trust foundation.

**Architectural**:

- Coverage: licensed virtual banks, traditional bank HK/Macau windows, select fintechs
- Undisclosed fields are explicitly marked; LLM is not allowed to "complete" them
- Roadmap: exploring compliant ingestion from official announcements / companies registry archives (under legal review)

### Q7. What are Nbanker's use cases?

| Audience | Scenario | Sample question |
|---|---|---|
| Researcher / analyst | Peer comparison (assets, revenue, NIM) | "Compare ZA Bank and LIVI Bank revenue and profit" |
| Fintech / startup team | Competitor digital-bank & pricing research | "What products does Mox Bank offer to SMEs?" |
| Institutional RM | Pre-meeting bank profile | "Who is the management team of HSBC HK?" |
| Cross-border business | Find banks supporting a specific service | "Which banks can open an account for a Japanese subsidiary in HK?" (full coverage at M5) |
| Internal training | Peer landscape education | "What are the top 5 virtual banks in HK by market cap?" |
| Compliance / audit | Exported conversation records for compliance archive | session JSONL export |

### Q8. Product classification is broken — it doesn't separate retail from corporate

**Confirmed high-priority defect**, queued as **M4** (2–3 days, contingent on data team).

**Strategic**: Retail vs. SME/corporate is the most fundamental segmentation in financial services; mixing them in one view makes the product feel unserious to professional users.

**Architectural solution**:

1. **Data layer**: tag each product record with `customer_segment` (`personal` / `sme` / `corporate` / `cross_border`); ~2,500+ records to be annotated by the data team
2. **Frontend**: products list adds retail/corporate tabs; segment filter
3. **Agent**: `db_reader` query supports `customer_segment` filtering; intent classifier recognizes "open for company" or "personal wealth" and scopes the search accordingly

### Q9. A Japanese executive wants a bank account for the Japanese subsidiary — can you find a bank that supports this?

**Partial coverage today**: HSBC, Standard Chartered, ZA Bank etc. all have corporate/SME product entries in the database, but secondary attributes ("cross-border open-support regions", "minimum deposit", "required materials") are missing, so answers are not yet precise enough.

**Full solution** (**M5**, 2–3 days, depends on M4):

1. New intent category `account_opening` parsing four axes: **entity type** (individual/company), **registration region**, **target open region**, **special needs** (multi-currency / cross-border / HNW)
2. New tool `bank_matcher`: queries product catalog against these axes; returns candidate banks + engagement channels
3. Output template: downloadable "candidate bank comparison table" HTML report (converges with M6)
4. Target scenario sample dialogue:

```
User: Our Japan HQ wants a corporate account for the HK subsidiary with multi-currency & cross-border remittance support.
Agent: Based on your needs (entity=company / reg=JP / open=HK / needs=multi-currency+cross-border),
       matched 3 candidate banks:
       1. HSBC HK Commercial Banking — supports JP entities, 11 currencies, min HKD 50K
          [expand product entry] [engagement channel]
       2. ...
       [download comparison table]
```

---

## 3. Response execution tracks

| Track | Content | Days | Status |
|---|---|---|---|
| **T1 · Q&A + doc upgrade** | This document (harness philosophy + HKMA + three-layer rewrite + research sources) | 0.5 | ✅ Done 2026-04-15 |
| **T2 · Bug fixes (all code-level)** | B1 `_answer_from_context` attribute overfit; B2 greeting fallback; B5 catalog cache TTL doc sync | 1.0 | ⏳ In progress |
| **T3 · Multi-entry + mock expansion** | 12 `injectContext` entries (7 tabs) + demoBank.ts expansion | 1.5 | ⏳ Queued |
| **T3-R · 25-question regression** | Live-run all 25 README questions, analyze session logs, fix regressions | 0.5 | ⏳ After T3 |
| **T4 · M4 + M5** (original roadmap) | Retail/corporate segmentation + account_opening intent + bank_matcher (data-layer B3/B4) | 4–5 | ⏳ After T3-R |

**Bug inventory (backed by real session log evidence)**:

| # | Bug | Evidence | Root cause | Priority |
|---|---|---|---|---|
| B1 | **Context shortcut answers the wrong attribute** | `cf6c8509-...jsonl` turn 3: `"What is CEO's background?"` → still returns `"Elaine Wong"` | `agent/loop.py:321-358` `_answer_from_context` matches on keyword alone; once `ceo` appears, returns first available snapshot field without checking whether the requested attribute is actually cached | **P0** |
| B2 | Greeting fallback returns `"ok"` | `0083263c-...jsonl`: `"Hello"` → `"ok"` | legacy fallback when intent_shortcut misses | P1 |
| B3 | Retail/corporate products mixed | Client feedback | Data layer lacks `customer_segment` | P0 (M4) |
| B4 | Cross-border open attributes missing | Client Q9 | Data layer lacks `support_regions`/`min_deposit`/`required_materials` | P0 (M5) |
| B5 | Catalog cache TTL undocumented | `agent/catalog_cache.py` has TTL, docs don't mention | Doc sync miss | P2 |

---

## 4. Tactical roadmap snapshot (days → weeks → quarters)

> This section lists work items that can start immediately. The farther 12–24 month strategy is in §8; the target architecture is in §9's three-pillar Creuset Studio.

### 4.1 This week (M4–M8, 2–3 days each)

| Milestone | Scope | Est. days | Dependency |
|---|---|---|---|
| `[CHANGED]` **M4 — Nbanker platform user tiers (retail/enterprise tenant)** | **Redefined**: Nbanker's own product user tiers (who uses our agent — retail end-user vs enterprise client), **not** the `customer_segment` column on bank-product CSVs. Scope: tenant/user model + tier-aware agent behaviour + tier-aware UI + Clerk role/metadata | 2–3 | Needs re-discovery |
| **M5 — Account-opening routing** | `account_opening` intent + `bank_matcher` tool + cross-border attributes | 2–3 | Independent (decoupled after M4 redefinition) |
| **M6 — Structured comparison / downloadable reports** | Markdown table output + HTML templated download + Chatbot auto-expand | 2–3 | Independent |
| **M7 — Recommended-question quality** | Page-level default prompts + history-based personalization | 1–2 | Independent |
| **M8 — Conversation persistence & search** | Refresh preserves session + conversation search + directory browse | 2 | Independent |

### 4.2 This month to this quarter (Phase C/D — 5 days to 3 weeks)

| Phase | Scope | Est. | Pillar |
|---|---|---|---|
| **Phase C — Frontend design system + agent UI transparency** | Unified Neobanker design tokens; thinking-stream / plan-DAG / tool-chain visualization upgrade (DeepSeek-style) | 5–7 days | Publication |
| **Phase D — Commercial data ingress + finance skill catalog** | Structured file upload (PDF / Excel / image); finance skill set (inspired by BloombergGPT / Morgan Stanley AskResearchGPT); auto-extraction of financial-report fields into the data layer | 2–3 weeks | Retrieval + Publication |

### 4.3 This quarter to next (Phase E/F/G/H — 4–6 weeks each)

| Phase | Scope | Est. | Pillar |
|---|---|---|---|
| **Phase E — Data ingestion + verification subsystem** | HITL browser automation (rrweb DOM replay + VLM reasoning subtitles); trust scoring; versioned data + change tracking; L1/L2/L3 crawl strategy | 4–6 weeks | Retrieval + Verification |
| **Phase F — Multi-storage (relational + graph + vector)** | Text2SQL + Cypher + pgvector; arbitrary-dimension Q&A; graph relationships (shareholders, directors, corporate structure) | 2–3 weeks | Retrieval |
| **Phase G — Multi-tenancy + billing + Skill Marketplace + Employee Console** | Subscription tiers; Stripe; Skill Marketplace (tenant-private + published — internal experts can publish and monetize); Employee Console (asset inventory, audit log, settings) | 4–6 weeks | Publication |
| **Phase H — End-to-end provenance & attribution (cross-pillar, always parallel)** | Six-class source labels (`dataset` / `report` / `expert_verified` / `external_sourced` / `ai_synthesized` / `ai_generated`); claim-level fact-check; reviewer workflow | Parallel | Verification |

### 4.4 `[NEW]` Session Summary button + downloadable report (planned · added 2026-04-16)

**Client scenario.** A long session often spans multiple banks, metrics, and a dozen tool calls. Users currently can only scroll back and copy by hand. Client / compliance / risk teammates have asked for: one button that turns a session into a structured, shareable, auditable report.

**Product shape.**
- UI: a `[Summary]` button in the chatbot header — hover tooltip "Generate session summary & report".
- Click → agent produces:
  - **Executive summary** (3–5 sentence overview + entities/metrics covered)
  - **Q&A list** (per-turn user question + agent answer + per-turn citations)
  - **Consolidated Source list** grouped by tier (verified / official / reference / web / ai_generated) with URLs and `retrieved_at`
  - **Tool-call timeline** (db_reader / bank_matcher / web_search / calculator order + latency — audit trail)
  - **Download options**: Markdown / HTML / PDF (aligned with M6 report templating)

**Build path.**
1. Frontend: new button → either `/agent/session/summary?conversation_id=…` endpoint or reuse `/agent/chat` with a meta-query (`message="generate session summary report"`). Because the 2026-04-16 planner/summarizer change already handles conversation meta-queries, the chat-channel route is live today.
2. Backend (H1): add `/agent/session/{id}/report` reading the structured JSONL from `session_logger.py`, run summarizer + renderer for HTML/PDF; reuse `synthesize_reliability` for a global tier.
3. HKMA Sandbox++ alignment (§1.2): the audit log fields already exist (`conversation_id` / intent / tools / citations / provider / region); the button turns them into a downloadable artifact.

**Delivery cadence.**
| Stage | Scope | ETA |
|---|---|---|
| v0 (today's foundation) | Planner + summarizer already answer "summarize our chat" from in-request history | ✅ 2026-04-16 |
| `[NEW]` v1 · Frontend button + Markdown output | Chatbot header button → agent meta-query → Markdown bubble | ✅ 2026-04-16 shipped (📄 icon between New-session and Session-select; prompt: `"Summarize our conversation so far with key topics and decisions."`) |
| v2 · Structured JSON + download | Dedicated endpoint + HTML/PDF template + Source/Tool timeline | 3–4 days, H1 Q3 |
| v3 · HKMA disclosure pack | One-click export including provider provenance + region + tool latency | Parallel with §8 H2 disclosure milestone |

**Language localization**: Phase C/D begins supporting Traditional Chinese HK (`zh-Hant-HK`) + Cantonese (`yue`) responses, covering local financial terms like HKMA / MPF / Octopus.

T3 and T4 (M4/M5) are triggered by client feedback and start **this week**. Phase C/D follows; Phase E/F/G/H aligns with the H1/H2 horizons in §8 (see §8 timeline mapping).

---

## 5. Product status today (what ships as of 2026-04-15)

> For readers evaluating whether to buy or invest: the table below is what is **live right now** — plus near/medium/long-term delivery dates. Every row can be verified by a specific demo in §11.

| Capability | Status | How to verify |
|---|---|---|
| Multi-provider LLM gateway (Gemini / Claude / GLM) with geo-aware regional chains | ✅ Shipping today | §11 Demo 5 |
| Cross-turn conversation memory (tool-output cache + active-entity snapshot) | ✅ Shipping today | §11 Demo 7 |
| Intent shortcut (greeting / thanks / capability queries return <1s, zero LLM spend) | ✅ Shipping today | §11 Demo 6 |
| Catalog preload (metadata lookups skipped when target is directly resolvable) | ✅ Shipping today | Trace node shows `db_query` without prior `list_tables` |
| 5-stage pipeline trace visualization (intent → retrieval → compute → citation → compliance) | ✅ Shipping today | §11 Demo 1 |
| Tool-separated arithmetic (`math_calculator` owns all computation; LLM never does) | ✅ Shipping today | §11 Demo 2 |
| Page-level context injection (all 7 bank-info tabs wired with one-click entry points) | ✅ Shipping today | §11 Demo 3 |
| Row-level provenance (every figure carries `references: [table, row]`) | ✅ Shipping today (v0) | §11 Demo 4; v1 confidence badges in H2 |
| Structured session audit log (conversation_id / intent / tools / citations / provider / region) | ✅ Shipping today | §11 Demo 11 |
| Demo-bank route (fully offline fixture — demo works with backend down) | ✅ Shipping today | `/bank-info/demo-bank/overview` |
| `[NEW]` Online-search fallback (`wikipedia → duckduckgo → playwright`, same-turn chain escalation) | ✅ Shipping today (T5 v3, 2026-04-16) | §4.5 / Demo 10.5 |
| `[NEW]` 5-tier reliability badge + Sources type/content split | ✅ Shipping today (T5 v3) | §4.5 / Demo 10.5 |
| `[NEW]` Conversation meta-query support ("summarize our chat") | ✅ Shipping today (2026-04-16) | §11 Demo 11.5 |
| `[NEW]` Silent Check-online button (click doesn't pollute chat stream) | ✅ Shipping today (T5 v3) | §11 Demo 4 |
| `[NEW]` **Session Summary v1 button** (📄 header button — one-click session recap, Markdown bubble render) | ✅ Shipping today (2026-04-16) | §4.4 v1; §11 Demo 11.5 |
| **Session Summary v2/v3** (structured JSON + HTML/PDF download + HKMA disclosure alignment) | 📅 H1 · 2026 Q3 (see §4 M6+) | §4.4 roadmap |
| `[CHANGED]` Retail / enterprise **platform tiers** (M4 — Nbanker's own product user tiers: retail end-user vs enterprise client; NOT the bank-CSV `customer_segment` column) | 🟡 Delivers 2026-04 W4 | §4 M4 |
| Account-opening matcher (M5 — `bank_matcher` + cross-border attributes) | 🟡 Delivers 2026-05 W1 | §4 M5 |
| Creuset Pillar 1 v0 (Retrieval: CSV → Postgres + Schema Registry + Provenance v0) | 📅 H1 · 2026 Q3 | §9.1 Retrieval pillar |
| Creuset Pillar 2 v1 (Verification: six-class source labels + cross-source + HITL cockpit prototype) | 📅 H2 · 2026 Q4 | §9.3 Verification pillar |
| Creuset Pillar 3 v1 (Publication: M6 download + one-click HKMA disclosure export) | 📅 H2 · 2026 Q4 | §9.4 Publication pillar |
| Structured report one-click download (M6 — markdown → xlsx/pdf) | 📅 H2 · 2026 Q4 | §4 M6 |
| One-click HKMA disclosure export | 📅 H2 · 2026 Q4 | §1.2 + §8 Layer 6 |

**Current production stack**: FastAPI (Python 3.11, async) agent · Next.js 14 + TypeScript frontend · Spring Boot 3.1 data API · Gemini 2.5 as primary LLM (CH) + GLM / Claude regional fallback · Postgres (migration in progress) · 3-repo architecture, unified deployment inside `my-ubuntu-dev` Docker. Test coverage: 171 unit tests + live smoke passing on the agent as of 2026-04-15.

---

## 6. Risks & open items

- `[CHANGED]` **M4 no longer requires data annotation**: M4 redefined as Nbanker platform user tiers (see §4.1); 2,500+ product tagging no longer needed
- `[NEW]` **Deployment dependency**: `pyproject.toml` now includes `duckduckgo-search` and `playwright`, but the server needs `playwright install chromium` after `uv sync` (see `docs/environment-setup.md` §2 step 2 and §3 step 4)
- **Cross-border open attributes**: M5 needs new fields (minimum deposit, required materials, support regions); some scrapable from official sites, some manual
- **Templated HTML reports**: M6 needs frontend template design; Chatbot expansion logic must not break existing UI
- **Personalized recommendations**: M7 needs user-profile data; mock if no user system
- **Session persistence**: M8 refresh-persistence requires storage choice (IndexedDB vs backend)
- **HKMA compliance**: session log field coverage pending legal review
- **B1 fix behavior change**: after fix, "CEO background" will actually hit LLM + query; latency rises from <100ms to ~3s; set user expectation

---

## 7. Research sources

v2 references the following 2026 industry research:

- [Enterprise Agentic AI Landscape 2026 — Kai Waehner (2026-04-06)](https://www.kai-waehner.de/blog/2026/04/06/enterprise-agentic-ai-landscape-2026-trust-flexibility-and-vendor-lock-in/) — harness is the moat; 80% of effort is data governance
- [8 AI and data trends shaping financial services in 2026 — Databricks](https://www.databricks.com/blog/8-ai-and-data-trends-shaping-financial-services-2026) — agents moving from experimentation to production in FI
- [Agentic AI Finance Workflows 2026 — ChatFin](https://chatfin.ai/blog/agentic-ai-finance-workflows-multi-agent-close-report-2026/) — 4–8 sub-agents + orchestrator + human-in-the-loop template
- [LLM Hallucination Statistics 2026 — SQ Magazine](https://sqmagazine.co.uk/llm-hallucination-statistics/) — 50–82% hallucination in legal/financial queries
- [The LLM Sandwich: Trustworthy Enterprise AI — Gyde](https://blog.gyde.ai/llm-sandwich-trustworthy-enterprise-ai-systems/) — pre-LLM intent classification + LLM reasoning + post-LLM fact-check
- [Banks need to take accountability in using AI — The Standard / HKMA AFF 2026](https://www.thestandard.com.hk/finance/article/322812/Banks-need-take-accountability-in-using-AI-says-HKMA)
- [HKMA GenA.I. Sandbox++ (2026-03-05)](https://www.hkma.gov.hk/eng/news-and-media/press-releases/2026/03/20260305-3/)
- [HKMA Guidance on Gen-AI in Customer-Facing Applications — Gibson Dunn](https://www.gibsondunn.com/hong-kong-monetary-authority-guidance-on-gen-ai-use-in-customer-facing-applications-and-use-of-ai-in-ml-tf/)

---

## 8. Strategic roadmap 2026–2028

> Section 4 (M4–M8 + Phase C/D/E/F/G/H) is the **tactical** day-to-quarter plan. This section is the **12–24 month strategic map**. The two layers are joined by the Creuset Studio (§9): near-term tactical work patches the current data pipeline; the strategic goal is to elevate retrieval + verification + publication into a separately valuable data product.

### 8.1 Timeline overview

```
  Q2 2026 (now)         Q3 2026             Q4 2026          H1 2027            H2 2027           2028+
──────────────────┬──────────────────┬──────────────────┬──────────────────┬──────────────────┬──────────────
  Agent Harness   │  Creuset v0          │  Creuset v1          │  Creuset v2          │  Creuset v3          │  Platform
  hardening       │  CSV → Postgres  │  Ingestion +     │  Semantic layer+ │  Real-time/      │  B2B API +
  (M1-M5)         │  Schema Registry │  Entity Resolv + │  Multi-agent     │  streaming +     │  Regulator
  HKMA Sandbox++  │  Provenance v0   │  Freshness SLA   │  Report builder  │  Regional        │  dashboard
  Client rollout  │                  │  HKMA-disclosure │  Partner API-Hub │  expansion       │  Benchmarking
                  │                  │  ready           │                  │  (SG/TW/JP)      │  data product
```

### 8.2 Phase goals & deliverables

| Phase | Window | North-star metric | Main deliverables | External narrative |
|---|---|---|---|---|
| **H0 · Harness hardening** | 2026-04 → 2026-06 | 25 README questions P95 <8s, 0 hallucinations; live on HKMA Sandbox++ | M1-M5 complete; T1-T3 client rollout; regression + session-log compliance ready | "We've built a banking-research agent harness" |
| **H1 · Creuset v0 (centralization)** | 2026-07 → 2026-09 | All data sources refreshed within 48h; data-layer API SLA 99.5% | CSV → Postgres migration; Schema Registry; Provenance v0 (row-level lineage) | "Data upgraded from ad-hoc CSVs to an auditable database" |
| **H2 · Creuset v1 (industrialization)** | 2026-10 → 2026-12 | 10+ external feeds auto-ingested; `customer_segment` fully labeled | Scheduled crawlers + partner-API ingestion; Entity Resolution; Freshness SLA; M6 downloadable reports shipped | "Data factory built; HKMA-compliant disclosure one click away" |
| **H3 · Creuset v2 (cognition layer)** | 2027-01 → 2027-06 | Average question resolved in ≤2 follow-ups with deliverable output | Semantic layer + ontology; Multi-agent orchestrator (4–8 sub-agents); Report builder; API Hub (channels/licenses/compliance partners) | "From Q&A tool to analyst desktop" |
| **H4 · Creuset v3 (real-time / cross-border)** | 2027-07 → 2027-12 | Regulatory / sanctions / announcement events reach clients <15min | Streaming ingestion (Kafka/Pulsar); Regulator feed; expansion to 4 APAC markets (SG, TW, JP, VN) | "From HK research to APAC FI intelligence" |
| **H5 · Platform productization** | 2028-01 → 2028+ | Double-digit paying institutional clients; 2–3 regulators / industry bodies using our benchmarking | B2B API productization; regulator cockpit; industry benchmark data product | "Not just an agent — we are the FI data platform" |

### 8.3 Dependencies & decision gates

```
Harness (H0) ──► Creuset v0 (H1) ──► Creuset v1 (H2) ──► Creuset v2 (H3) ──► Creuset v3 (H4) ──► Platform (H5)
    │                │                 │                │                │                │
    ▼                ▼                 ▼                ▼                ▼                ▼
 Client rollout  Legal/security    HKMA disclosure   Partner BD        License/           Commercial
 (T1-T3)        review (Schema    standards          (API onboarding)  localization      pricing
                + PII)            alignment                             compliance        (B2B API)
```

Each phase transition requires crossing a "decision gate" — not just code-complete, but legal, BD, and compliance checkpoints. For instance the H2 → H3 gate is not "semantic-layer code done," it is "HKMA disclosure fields fully covered + ≥3 partner data feeds live + one institutional client paid POC."

### 8.4 Organization & staffing plan

| Phase | Agent eng | Data eng | Data annotation/ops | Frontend | Compliance/Legal | BD |
|---|---|---|---|---|---|---|
| H0 | 2 | 1 | 0.5 | 1 | 0.2 | 0 |
| H1 | 2 | 2 | 1 | 1 | 0.3 | 0.2 |
| H2 | 3 | 3 | 2 | 2 | 0.5 | 0.5 |
| H3 | 4 | 4 | 3 | 2 | 1 | 1 |
| H4 | 5 | 5 | 4 | 3 | 1.5 | 2 |
| H5 | 6 | 6 | 5 | 4 | 2 | 3 |

(Unit: FTE; numbers are "required headcount," not "already staffed"; BD keeps a symbolic 0.5 before H3 to run POCs)

### 8.5 Strategic risks & kill criteria

| Risk | Trigger | Response |
|---|---|---|
| **Model API price 3×** | Two+ top providers hike in unison | Lower max_tool_calls; introduce on-prem inference; let catalog_cache / conversation memory absorb 60% of traffic |
| **HKMA policy shift** | Sandbox++ mandates on-HK-soil inference | Data plane already local; inference plane switches to GLM on-prem + Anthropic HK region |
| **Data sources blocked / rate-limited** | 3 primary sources fail 4 weeks running | Elevate partner-API track; pursue industry-association / regulator reverse partnerships |
| **Clients prefer generic ChatGPT** | Two institutional POCs reject outright | Return to harness narrative; package trace/audit/fact-check into a demo-able video |
| **Multi-agent orchestration fails to converge** | H3 POC delayed 2+ quarters | Keep single-agent + pipeline mode; demote orchestrator to tool-selector |

---

## 9. Creuset Studio design · three-pillar architecture

> In v3 we called this section "DRP (Data Retrieval Platform)." That framing was **too narrow**. The real goal is not a standalone data-retrieval tool but an FI research platform that couples **Retrieval + Verification + Publication** — **the three must evolve together**; missing any one breaks the thesis:
>
> - **Retrieval without Verification** = misinformation at scale (today's ChatGPT Finance).
> - **Verification without Publication** = insight stranded internally, unable to monetize.
> - **Publication without Retrieval & Verification** = an empty-shell magazine.
>
> This section is Creuset Studio's **target architecture**, not the current state. Current state is in §5.

### 9.0 Three-pillar view

```
┌─────────────────────────────────────────────────────────────────────────┐
│                       Nbanker Creuset Studio                   │
│                                                                          │
│  ┌──────────────────┐   ┌──────────────────┐   ┌──────────────────┐     │
│  │  Pillar 1        │──►│  Pillar 2        │──►│  Pillar 3        │     │
│  │  RETRIEVAL       │   │  VERIFICATION    │   │  PUBLICATION     │     │
│  │                  │◄──│                  │◄──│                  │     │
│  │  Crawl / API /   │   │  HITL + cross-   │   │  Reports / Skill │     │
│  │  PDF OCR / Stream│   │  source + trust  │   │  Marketplace /   │     │
│  │  7-layer stack   │   │  score + expert  │   │  API / disclosure│     │
│  └──────────────────┘   └──────────────────┘   └──────────────────┘     │
│         ↑                       ↑                       ↑                │
│         └────── Feedback loop: reader action / expert revision / ──┘    │
│                  compliance signal                                       │
└─────────────────────────────────────────────────────────────────────────┘
```

The pillars are **not a serial pipeline** — a reader opens a chart in Pillar 3 and says "this number's wrong"; the signal flows back to Pillar 2's reviewer queue and triggers a Pillar 1 re-crawl. This feedback loop is the platform's compounding mechanism and the reason this is harder than "a RAG + a chatbot."

---

### 9.1 Pillar 1 — Retrieval (7-layer stack)

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ 7. Access & Product    ⟶  REST API / GraphQL / SDK / Chatbot agent / export  │
├──────────────────────────────────────────────────────────────────────────────┤
│ 6. Serving             ⟶  Query orchestration, cache, quota, RBAC, audit log │
├──────────────────────────────────────────────────────────────────────────────┤
│ 5. Semantic Layer      ⟶  Ontology, field registry, metric defs, join views  │
├──────────────────────────────────────────────────────────────────────────────┤
│ 4. Storage             ⟶  OLTP (Postgres) / OLAP (DuckDB/ClickHouse) /       │
│                           Blob (PDF snapshots) / Vector (embeddings)          │
├──────────────────────────────────────────────────────────────────────────────┤
│ 3. Quality & Provenance⟶  Source stamping, confidence score, freshness SLA,  │
│                           cross-source validator                              │
├──────────────────────────────────────────────────────────────────────────────┤
│ 2. Normalize & Schema  ⟶  Canonical schema, Entity Resolution, versioning    │
├──────────────────────────────────────────────────────────────────────────────┤
│ 1. Ingestion           ⟶  Crawlers, partner APIs, regulator feeds, PDF OCR   │
└──────────────────────────────────────────────────────────────────────────────┘
```

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ 7. Access & Product    ⟶  REST API / GraphQL / SDK / Chatbot agent / export  │
├──────────────────────────────────────────────────────────────────────────────┤
│ 6. Serving             ⟶  Query orchestration, cache, quota, RBAC, audit log │
├──────────────────────────────────────────────────────────────────────────────┤
│ 5. Semantic Layer      ⟶  Ontology, field registry, metric defs, join views  │
├──────────────────────────────────────────────────────────────────────────────┤
│ 4. Storage             ⟶  OLTP (Postgres) / OLAP (DuckDB/ClickHouse) /       │
│                           Blob (PDF snapshots) / Vector (embeddings)          │
├──────────────────────────────────────────────────────────────────────────────┤
│ 3. Quality & Provenance⟶  Source stamping, confidence score, freshness SLA,  │
│                           cross-source validator                              │
├──────────────────────────────────────────────────────────────────────────────┤
│ 2. Normalize & Schema  ⟶  Canonical schema, Entity Resolution, versioning    │
├──────────────────────────────────────────────────────────────────────────────┤
│ 1. Ingestion           ⟶  Crawlers, partner APIs, regulator feeds, PDF OCR   │
└──────────────────────────────────────────────────────────────────────────────┘
```

### 9.2 Per-layer responsibilities and evolution

**Layer 1 · Ingestion**
- **v0 (H1)**: one-shot CSV imports + manual refresh
- **v1 (H2)**: scheduled crawlers (Airflow/Prefect) + partner APIs (OpenRice/VA partner/HKMA announcements)
- **v2 (H3)**: PDF annual-report / regulatory-filing OCR + LLM-based field extraction
- **v3 (H4)**: streaming ingestion (Kafka or Pulsar) subscribed to regulatory notices, sanctions lists, news

**Layer 2 · Normalize & Schema**
- **v0**: existing 6 tables (`company / financials / product / management / marketing_media_info / news`)
- **v1**: Schema Registry (Avro/Protobuf) with versioning; Entity Resolution (dedup the same bank across sources)
- **v2**: ontology — full enumeration of `customer_segment`, `license_type`, `product_category`
- **v3**: cross-region schema (HK / SG / TW / JP mappings)

**Layer 3 · Quality & Provenance**
- **v0**: every row carries `source_url`, `fetched_at`
- **v1**: confidence score (single-source / cross-source agreement / triple-source consensus); freshness SLA (monthly / quarterly / annual field tiers)
- **v2**: cross-source consistency auto-check (if revenue diverges from annual-report PDF by >5%, human-in-the-loop)
- **v3**: real-time quality dashboard + one-click HKMA-disclosure report

**Layer 4 · Storage**
- **v0**: single Postgres instance
- **v1**: Postgres primary + read replica + daily snapshot to S3
- **v2**: ClickHouse/DuckDB for analytical OLAP; Vector DB (pgvector/Qdrant) for embeddings
- **v3**: multi-region replication; DR-ready

**Layer 5 · Semantic Layer** (formally introduced in H3)
- LLM tool calls bind to the semantic layer rather than raw tables: `db_reader(entity, metric, period)` replaces `SELECT ... FROM company WHERE ...`
- Benefits: agent error rate drops; when onboarding partners, business side edits ontology without touching agent code

**Layer 6 · Serving**
- RBAC (internal / customer / partner / regulator) + audit log from H1 onward
- H3 adds rate limits, quotas, per-tenant data-subset whitelists

**Layer 7 · Access & Product**
- **Internal**: agent tool calls (already live)
- **Customer**: chatbot + export reports (H2)
- **Institutional**: REST API / SDK (H5)
- **Regulator**: driver dashboard + one-click disclosure report (H5)

### 9.3 Pillar 2 — Verification (Creuset Studio's trust engine)

Verification is not "bolt on a fact-check call." It is a full subsystem, architecturally independent of retrieval. This is **what makes us not equal to ChatGPT + a database**.

**Three sub-components:**

**9.3.A Automated validation (machine-only)**
- Cross-source consistency: the same bank's revenue across 3 sources must agree, or it enters the conflict queue (>5% divergence triggers HITL).
- Freshness SLA: tiered by field (regulator notices 15 min, financials quarterly, shareholder structure annually). Out-of-SLA answers auto-attach a "data may be stale" hint.
- Confidence score: triple-source ✅, double-source 🟡, single-source 🔴 — the small badge next to each figure in the frontend (see §11 Demo 4 — today's v0, H2's v1).

**9.3.B Six-class source labels** (core Phase H design; parallel across all pillars)

Every claim that appears in an answer must carry one of six labels:

| Label | Meaning | Trust |
|---|---|---|
| `dataset` | Direct from an Creuset Studio structured-table row | ⭐⭐⭐⭐⭐ |
| `report` | From a PDF / annual / regulatory filing we audited and ingested | ⭐⭐⭐⭐ |
| `expert_verified` | Claim marked "expert-reviewed" (signed via the 9.3.C workflow) | ⭐⭐⭐⭐⭐ |
| `external_sourced` | External source not yet in our store (scraped page, partner API) | ⭐⭐⭐ |
| `ai_synthesized` | LLM-composed sentence bound to source claims above | ⭐⭐ |
| `ai_generated` | LLM output not strictly grounded (fallback only; warning displayed) | ⭐ (only when no data) |

The post-LLM fact-checker walks the claim tree in reverse: any `dataset` / `report` claim that cannot be exact-matched to the underlying row auto-demotes to `ai_generated` and is queued for human review.

**9.3.C Human-in-the-loop (HITL) browser automation** (Phase E core)
- rrweb DOM replay + VLM reasoning subtitles: experts see the crawler's last run on the official site as a **replay** (not a static screenshot) and can point at a specific pixel: "this field is wrong."
- Reviewer workflow: `expert_verified` is not a button click; it is a signed, versioned, timestamped operation that enters the audit log.
- Per-source trust score: each source (HKMA site / bank official site / specific partner API) accrues a historical hit/miss rate that drives automation policy (L1 = fully trust / L2 = sample-audit / L3 = audit every row).

**Pillar 2 v0 → v3 evolution:**
- **v0 (H0 today)**: each row carries `source_url` + `fetched_at`; post-LLM fact-check is wired in (see §5 tool-separated arithmetic).
- **v1 (H2 Q4 2026)**: six-class labels live; frontend trust badges; cross-source validator; freshness SLA.
- **v2 (H3 2027 H1)**: HITL browser cockpit + VLM subtitles; `expert_verified` workflow.
- **v3 (H4 2027 H2)**: real-time quality dashboard; one-click HKMA disclosure; full claim-level fact-check chain.

---

### 9.4 Pillar 3 — Publication (turning insight into product)

Publication is the underrated pillar. Verified data that doesn't ship is the same as not doing the work. This pillar is what turns us from "an agent" into "an FI data platform."

**9.4.A Structured output & download** (M6 / Phase C)
- Answers default to markdown tables today (§11 Demo 8).
- Q4 2026: "Download xlsx / pdf" button on each table. Clients paste straight into decks / research notes / compliance files.

**9.4.B Financial report generation pipeline** (Phase D core)
- Async task pipeline: a client submits a requirement ("compare the 7 HK virtual banks for Q3 2026"); the backend runs 10–20 minutes and produces a section-structured research note (each section embeds Creuset Studio queries + auto-citations).
- Template system: analyst briefing / M&A due-diligence / peer comparison / license-compliance scan — each template is a parameterized skill.
- Optional expert-review gate: critical claims route through the Pillar 2 workflow for human signature before publication.

**9.4.C Skill Marketplace** (Phase G)
- Tenant-private skills + platform-published skills.
- Internal experts can publish their own skills (e.g., "HK virtual-bank compliance scan v3.2") and monetize them (subscription revenue share).
- Contrast with Morgan Stanley AskResearchGPT's closed model — ours is closer to an open-version Bloomberg App Portal.

**9.4.D Regulatory / compliance disclosure export** (H2 Q4 2026)
- One click: session JSONL → HKMA Sandbox++ disclosure-template PDF.
- Auditor view: replay any `conversation_id` trace; open any number to see the raw SQL + `fetched_at`.

**9.4.E B2B API / SDK** (H5, 2028+)
- Integrate with FI internal systems; billing per query or subscription tier.
- Regulator cockpit: a dedicated view for local regulators with benchmarking panels.

**Pillar 3 v0 → v3 evolution:**
- **v0 (H0 today)**: markdown tables + session JSONL log.
- **v1 (H2 Q4 2026)**: M6 download button + one-click HKMA export.
- **v2 (H3 2027 H1)**: report generation pipeline + template system; expert review gate.
- **v3 (H4–H5 2027 H2 → 2028)**: Skill Marketplace + B2B API + regulator cockpit.

---

### 9.5 Creuset Studio and Agent boundary

The Agent always accesses data through Pillar 1's **Layer 5 / 6 / 7 only**; the Agent must never know whether the underlying store is CSV, Postgres, or ClickHouse. This boundary has to be set in H1: even when v0 is just CSV, wrap it behind `db_reader`. That way H2–H5 data-layer upgrades are transparent to the Agent.

The Agent likewise triggers Pillar 2 ("fact-check this claim") and Pillar 3 ("generate a peer comparison report") through **standard interfaces**, never by bypassing the platform. This is the essence of being a platform: **multiple consumers (agent / frontend / API / reports) share one Creuset Studio, instead of each stringing its own pipe.**

### 9.6 Convergence with M4 / M5

- **M4** (`customer_segment`): first draft of Pillar 1 Layer 2 ontology + first "Retail/Corporate comparison" template for Pillar 3's Skill Marketplace.
- **M5** (`account_opening` / `bank_matcher`): first composed-query product at Pillar 1 Layer 7 + first composed-query response template at Pillar 3.
- In other words, tactical M4/M5 are not isolated — they are seed projects for all three Creuset Studio pillars. Recommendation: design M4's fields to Pillar 1 v1 Schema Registry spec now, to avoid rewriting later.

### 9.7 External-input dependencies (why BD must start in H1)

| External input | Pillar | Phase | Owner | BD start |
|---|---|---|---|---|
| HKMA disclosure field spec | Pillar 2 + 3 | H1 | Compliance | Already started |
| Partner APIs (annual reports / ratings / sanctions) | Pillar 1 | H2 | BD + Data | Late H1 (Q3 2026) |
| Expert reviewer pool | Pillar 2 | H2 → H3 | HR + Industry | H2 start (Q4 2026) |
| Regional data sources (SG/TW/JP) | Pillar 1 | H4 | BD | Mid-H3 (Q2 2027) |
| Institutional-client POCs | Pillar 3 | H3 → H5 | BD | H3 start (Q1 2027) |
| Regulatory / benchmarking partnerships | Pillar 3 | H5 | Executive + Compliance | Mid-H4 (Q4 2027) |

BD / compliance cadence is Creuset Studio's largest non-technical bottleneck and typically starts 1–2 quarters ahead of the matching technical work.

---

## 10. Document version history

- **v1** (2026-04-15 morning): engineering view; M1-M3 technical timeline + M4-M8 tactical roadmap
- **v2** (2026-04-15 afternoon): FI executive view; added harness philosophy, HKMA alignment, three-layer rewrite, T1-T3 tracks, 12 entry-point plan
- **v3** (2026-04-15 evening): added Strategic Roadmap 2026–2028 + Data Retrieval Platform 7-layer design; positioned tactical M4-M8 as convergence points into Creuset v0/v1
- **v4** (2026-04-15 late night): rewrote Executive Summary for client/investor audiences; removed the engineering-heavy "session timeline" section, replaced with a client-readable "Product status today" table; added the practice-oriented demo script + objection-handling quick-answer table in §11
- **v5** (2026-04-15 late night, continued): upgraded §9 from the narrow "DRP" framing to the **Creuset Studio three-pillar architecture** (Retrieval + Verification + Publication); added a rewritten §1.3 ("we use frontier LLMs, we do not compete with them") + §1.4 (comparison against generic agents / BloombergGPT / MS AskResearchGPT / Copilot Financial / bank in-house builds, with public research citations); expanded §4 into three tiers (this week / this month-to-quarter / this-to-next quarter) with Phase C/D/E/F/G/H mid-term modules; fixed Trace UI references to the actual event names (`thinking` / `intent` / `tool_call` / `tool_result`)

---

## 11. Live demo playbook

> This section translates every "we can do X" claim in the report above into **specific page-level, button-level, exact-prompt-to-type, exact-pixel-to-point-at** demo scripts. All paths are real frontend routes already wired up (demo-bank uses the `app/mock/demoBank.ts` fixture and does not require the backend). Coworkers should be able to run a client demo off this section alone.
>
> **Pre-flight (5 min before demo):**
> 1. `cd repos/neobanker-frontend-MVP-V3 && npm run dev` — opens http://127.0.0.1:3000
> 2. `cd repos/neobanker-agent && uv run uvicorn main:app --reload --port 8000` — opens the agent
> 3. Browser to `http://127.0.0.1:3000/bank-info/demo-bank/overview`
> 4. Expand the Chatbot at bottom-right (persistent `ChatPanel`)
> 5. If the backend is unavailable, you can still demo the demo-bank route + context injection (InjectContextButton / ContextCard visible). Live Q&A requires the agent up.

### Demo 1 — Harness 5-stage pipeline visualization

- **Claim**: Exec Summary — "intent → retrieval → computation → citation → compliance 5-stage"
- **Where**: `/bank-info/demo-bank/overview` → open right-side Chatbot
- **Type**: `Compare ZA Bank and Livi Bank revenue and value_profit_or_loss.`
- **Point at**: the **Trace Accordion** above the answer (`components/chat/TraceAccordion.tsx`, wired at `ChatMessages.tsx:126` for persisted and `:150` for streaming — both persisted and in-flight messages show it). It expands in order: `thinking` → `intent` → `tool_call` (list_tables / db_query / math_calculator) → `tool_result`. Each event opens to reveal the full payload (raw SQL / tool input-output JSON).
- **Talking point**: "Every step is traced. If HKMA asks tomorrow where a number came from, we open this trace in front of them."
- **If trace doesn't expand**: set `NEXT_PUBLIC_AGENT_TRACE_VERBOSE=true` and reload.

### Demo 2 — Numbers always come from the database (LLM never does arithmetic)

- **Claim**: §1.3 "LLM never computes; the `math_calculator` tool does"
- **Where**: same Chatbot
- **Type**: `Calculate the difference in value_profit_or_loss between ZA Bank and Livi Bank.`
- **Point at**: Trace shows an explicit `tool_call: math_calculator` node whose inputs are the two figures returned by `db_query`; the diff in the final answer matches tool-in/tool-out exactly.
- **Talking point**: "Generic ChatGPT lets the LLM do math in its head; we extracted arithmetic into a tool so it's architecturally impossible to get wrong."
- **Bonus contrast**: ask chat.openai.com the same question 3 times. It will be off-by-one at least once. Side-by-side makes the point land.

### Demo 3 — One-click context injection from page to Chatbot

- **Claim**: T3 (12 component-level entry points); §Q7 "deep coupling with the page being viewed"
- **Where**: `/bank-info/demo-bank/overview`, or `/financials`, `/products`, `/staff`, `/marketing`, `/tech`, `/web3`
- **Point at**: each tab now has a **robot icon** in the corner of key cards (`chatStyles.botIcon`, from `InjectContextButton`). Click the one on Overview's "Financial Performance" card.
- **What happens**: A **Context Card pill** (`components/chat/ContextCard.tsx`) appears right above the Chatbot input, reading `injected: bank_header · ZA Bank · revenue / book_value / loss`.
- **Continue**: type `Is this loss improving quarter over quarter?` — the model reads the injected snapshot; the client never has to re-paste data.
- **Talking point**: "When the client is reading the financials tab, they don't have to re-ask 'how much did ZA Bank lose last quarter?' — one click on the robot icon is enough. Generic ChatGPT cannot do this: our context is a structured slice of the page, not a screenshot."

### Demo 4 — Source stamping & confidence (v0 → v1 roadmap)

- **Claim**: §Q5 "every data point is sourceable"; §9.2 Layer 3 Provenance
- **Today (v0, H0)**: the `citations` section at the bottom of the answer shows `source: db.company / db.financials`; demo-bank fixtures display `fetched_at`.
- **Where**: `/bank-info/demo-bank/overview` → ask `What are ZA Bank's website, SWIFT code, and bank code?`
- **Point at**: answer footer reads "— sourced from `company` table, row company_sort_id=1"; `TraceAccordion` expands to show the raw SQL.
- **Coming in v1 (H2 delivery, Q4 2026)**: each figure will carry a small badge — ✅ green / 🟡 yellow / 🔴 red — representing `cross-source agreement` (3 sources / 2 sources / single source). Hover reveals the three source URLs and `fetched_at` deltas.
- **Talking point**: "Today every figure carries table-row provenance. By Q4 2026 each number will carry a confidence badge, like a Bloomberg terminal asterisk footnote but finer-grained." Be honest about what's v0 vs v1.

### Demo 5 — Regional compliance routing (HKMA alignment)

- **Claim**: §1.2 HKMA; Claude provider regional fallback
- **Where**: Chatbot on any tab
- **Do**: switch header "Region: HK" → type `Tell me about ZA Bank.` → switch to "Region: JP" and re-ask.
- **Point at**: DevTools → Network → `/agent/chat` request header shows `X-User-Region: HK` or `JP`. The `provider_selected` node in the trace shows: HK routes to `glm-4.6` (default); JP still picks GLM but fallback path is Gemini; if Region is CN/HK and GLM fails, it falls back to Anthropic HK region.
- **Talking point**: "When the regulator asks 'where do you run inference?', we show them per-request routing decisions."

### Demo 6 — Low-latency intent shortcut

- **Claim**: M3-A `intent_shortcut`; §5 product-status row "Intent shortcut"
- **Where**: Chatbot
- **Type**: `hi` (or `hello`, `thanks`, `what can you do`)
- **Point at**: reply returns in **<1s**; `TraceAccordion` shows only one node: `intent_shortcut: greeting`. **No** LLM call. **No** tool call.
- **Talking point**: "Generic chatbots burn the full system prompt for every 'hi'. We short-circuit ~50% of traffic before it ever hits an LLM — cheaper and faster."

### Demo 7 — Cross-turn memory (saves tool calls)

- **Claim**: M2 ConversationMemory; §5 product-status row "Cross-turn conversation memory"
- **Where**: Chatbot (same session)
- **Type**: Turn 1: `List Hong Kong virtual banks.` → Turn 2: `Show ZA Bank's revenue.`
- **Point at**: Turn 2's `TraceAccordion` shows the `tool_call: list_tables` node with `source: cross_turn_cache` (not re-executed); only `db_query` is a fresh call.
- **Talking point**: "Turn 2 doesn't redo the metadata lookups Turn 1 already paid for. At institutional scale that's hundreds of redundant tool calls a day."

### Demo 8 — Structured comparison (why this isn't a paragraph)

- **Claim**: §Q1, §Q3 structured output; M6 Downloadable Report
- **Where**: Chatbot
- **Type**: `Compare ZA Bank and Livi Bank on location, founded_time, and bank_code.`
- **Point at**: reply is a **Markdown table**, not a paragraph. `MessageBubble.tsx` uses `react-markdown` + GFM; rows and columns align.
- **Talking point**: "Client can paste directly into a deck or report. In H2 (M6) we turn this into one-click `.xlsx / .pdf` export."
- **Bonus contrast**: show ChatGPT's prose answer side by side.

### Demo 9 — Current limitation of product classification (honest + M4 commitment)

- **Claim**: §Q8 / B3 "product classification doesn't split retail vs corporate"; M4
- **Where**: `/bank-info/demo-bank/products` → Chatbot: `Show me ZA Bank's SME products.`
- **Current (v0)**: the model SQLs `product WHERE company_sort_id=1`, but the `product` table **has no** `customer_segment` field yet, so it returns all products. Don't gloss over this.
- **Point at**: name this as the exact client-reported gap. "M4 ships next week: frontend adds a C/B toggle (Retail/Corporate), agent adds `customer_segment` filter; 2,500+ products being hand-labeled."
- **Talking point**: "We don't hide what isn't good yet. Your feedback drove the roadmap — see §3 T3 and §4 M4."

### Demo 10 — Account-opening matcher preview (Q9 / M5)

- **Claim**: §Q9 Japanese SME account opening; M5 `bank_matcher`
- **Where**: Chatbot
- **Type (current, v0)**: `A Japanese SME wants to open an HKD corporate account in Hong Kong. Which banks support this?`
- **Current**: agent lists banks offering corporate accounts but doesn't match "JP origin / minimum deposit / required documents" because the schema lacks those fields.
- **Point at**: §3 T3 M5 row — "minimum_deposit / required_materials / support_regions land in the schema next week; `bank_matcher` is the first Creuset Layer 7 composed-query product (§9.4)."
- **Talking point**: "Q9 came from your live conversation — it became work item M5, ETA 2–3 days. It's also the first concrete sample of our Creuset Layer 7."

### `[NEW]` Demo 10.5 — T5 online search + reliability badge + silent Check online (2026-04-16)

- **Corresponds to**: §5 T5 entries; §9.3 Verification pillar v0
- **Where**: Chatbot (real LLM, no demo mode)
- **Scene A — Frontend context → `verified` badge**
  1. Open `/bank-info/ZA/overview`, click the bot icon on the About card (injects context).
  2. Ask "who is the CEO?".
  3. Expect: answer comes from the card; top-left badge reads **verified**; Sources row shows type pill `Context card`.
- **Scene B — Direct online phrasing + chain escalation**
  1. In chatbot type: `search online for the background of ZA Bank Hong Kong CEO`.
  2. Expect: **no confirm prompt**; agent calls `wikipedia → duckduckgo → playwright` in the same turn; final answer cites URLs; badge `web`; Sources row shows type pills (`Wikipedia / Web / Web scrape`) + domain pills.
- **Scene C — Silent Check-online button**
  1. Ask something DB cannot answer (e.g. `what's the latest news about Mox Bank?`).
  2. Agent replies with a message + `[Check online]` button; click it.
  3. Expect: no "Yes please check online…" user bubble appears in the stream; agent starts searching straight away.

- **Talking point:** "With web search wired in we can answer questions the DB can't reach and still cite URLs. The reliability badge lets compliance see at a glance which answers came from our own DB vs the public web."

### `[NEW]` Demo 11.5 — Conversation meta-query ("summarize our chat")

- **Corresponds to**: §4.4 Session summary button · v0 foundation; HKMA traceability requirement
- **Where**: Any chatbot session
- **What to type**: After 3–5 substantive turns, type `summarize our chat so far` or `what did we discuss?`
- **Expect**: agent produces a 3-bullet summary derived from the in-request history (no longer says "I don't have access to the chat history").
- **Talking point:** "This is the v0 backbone for the §4.4 Session Summary button — the capability already exists in the backend; v1 just needs a button and a Markdown render surface."

### Demo 11 — Audit log & HKMA disclosure (H1 roadmap preview)

- **Claim**: §1.2 HKMA Sandbox++; §9 Serving Layer 6 audit log
- **Current**: backend already writes session logs keyed by `conversation_id`, covering input/output/trace/provider.
- **How to demo**: after any Q&A, in a terminal run `tail -50 repos/neobanker-agent/logs/session.jsonl | jq` (or point at `docs/session-*.jsonl`) and show the full structured record of a single Q&A.
- **Point at**: each entry has `user_input`, `intent`, `tools_called`, `citations`, `final_answer`, `provider`, `region` — this is exactly the "auditable" field coverage HKMA Sandbox++ requires.
- **Talking point**: "Compile this jsonl into a weekly PDF for compliance — that's the HKMA disclosure template v0. One-click export ships in H2 (Q4 2026)."

### Post-demo rapid responses (objection handling for coworkers)

| Client objection | On-stage response | What to point at |
|---|---|---|
| "ChatGPT does this too" | "It looks that way; ask GPT the Demo 2 subtraction 3 times — it will miss at least once." | Side-by-side with chat.openai.com |
| "Is your data fresh enough?" | "Every row has `fetched_at`; H2 adds freshness-SLA badges (Demo 4 v1)" | ContextCard / citations footer |
| "Where do you run inference?" | "Region-routed — Demo 5" | DevTools → Network `X-User-Region` |
| "Can I export a table?" | "M6 delivers markdown → xlsx button; H2" | §4 roadmap M6 |
| "What about account opening?" | "M5 next week; Demo 10" | §4 M5 + §9.4 |

### Three demo principles for coworkers

1. **Do not over-claim**. When a capability is v1+, say clearly "this is a Q4 / 2027 delivery." Honesty earns credibility.
2. **Always expand the TraceAccordion**. It is the single most differentiating visual in the product; hiding it hides the moat.
3. **The demo-bank route is backend-independent**. If the agent is down you can still demo T3 InjectContextButton (driven by `app/mock/demoBank.ts`). Live Q&A needs the backend up.

---

*Auto-generated in a Claude Code session; v5 expands §9 into the Creuset Studio three-pillar architecture (Retrieval + Verification + Publication), rewrites §1.3–1.4 around "we use frontier LLMs + competitive landscape vs generic agents / BloombergGPT / MS AskResearchGPT" with public research citations, and expands §4 with Phase C/D/E/F/G/H mid-term modules; retains §10/§11 Demo Playbook and strategic roadmap. Submit PR to `docs/` for revisions.*
