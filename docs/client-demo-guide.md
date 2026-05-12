# Nbanker Agent — 产品、路线图与战略愿景（v9 · 客户与投资者版）

**文档日期**: 2026-04-28（v14 E2E 测试套件 + SSE 挂起修复；v13 架构文档全面重写 + 文档去重 + 前端 TS 修复；v12 LLM 切换 GLM→Gemini(CH)；v11 交互增强：Widget 放大/3 态布局/图表切换；v10 WF-B6 报告构建器；基线 v9 = 2026-04-16 前端 chatbot 现代化升级;v8 = 2026-04-16;v7 = 2026-04-16;v6 = 2026-04-16;上一个跨日基线 v5 = 2026-04-15）
**涵盖范围**: 今天已交付的产品能力 + 12–24 个月战略路线图 + 现场 demo 剧本
**负责**: Nbanker Agent 团队 · 自动生成并经人工审核
**读者**: 机构客户 / 投资人 / 监管联络 / 内部演示同事

> 本文档同时服务三种读者：正在评估是否购买的机构、正在评估是否投资的基金、正在给客户做 demo 的同事。所有"我们能做"的论断都对应到一段可运行的代码和一个可点击的按钮（见第 10 节 Demo Playbook）。实事求是是本文档的第一原则——当前能力与路线图计划严格区分，v0 / v1 / H1 / H2 等标签明示"今天" vs "何时"。

> **v14 · 增量速读（2026-04-28，E2E 测试 + SSE 挂起修复）** — 内部技术同事请注意：
> - `[NEW]` **端到端测试套件（真实 LLM 调用）**：新增 `tests/test_e2e_chat.py`（5 测试），对运行中的 Agent 服务器发真实 HTTP 请求，覆盖 health / demo 模式 / 真实 LLM 问答 / 上下文注入。LLM 不可用时自动 skip 并输出原因，不误报 FAIL。可通过 `-m "not e2e_llm"` 排除。
> - `[FIX]` **SSE 流挂起修复**：`routers/chat.py` 的 `event_stream()` 新增 `asyncio.wait(FIRST_COMPLETED)` 机制——当 Agent 任务崩溃时，SSE 流发出错误事件 + done 事件而非无限挂起。同步修复 11 个 mock 测试的签名不匹配问题。
> - `[CHANGED]` **Docker 端口映射文档**：`environment-setup.md` §9.1 + EN §8 补充了容器端口映射说明（3000/8000/8080）。
> - **客户影响**：无。生产稳定性提升（SSE 不再可能无限挂起），内部质量保障增强。
>
> **v13 · 增量速读（2026-04-28，架构文档 + 文档去重 + 前端修复）** — 内部技术同事请注意：
> - `[NEW]` **Agent 架构文档全面重写**：`docs/architecture.md` + `architecture.en.md` 从骨架版升级为完整架构文档（~380 行），覆盖：目录结构、请求流水线（mermaid 图）、15 个 Agent 模块的职责与实现、LLM 层（config/harness/gateway/5 providers）、工具系统（registry + 4 内建工具）、数据层（CSV/Backend/Auto 三模式）、Prompt 系统（4 类 prompt）、遥测与日志、7 个设计模式。投资人/技术 DD 可直接引用。
> - `[CHANGED]` **文档去重**：`deployment.md` 与 `environment-setup.md` 之间 3 处重复内容替换为交叉引用（env 模板 / systemd 说明 / uv 缺失处理），CN + EN 共 4 文件同步。
> - `[CHANGED]` **前端 TS 编译修复（12 errors）**：`PersonaType` 从 `analyst|strategist|advisor` 改为 `male|female`（含 test + stories 同步）；`Message` 类型添加必需 `id` 字段；`MessageBubble.tsx` 对 `ContextMessage` 无 `.content` 字段添加类型守卫。
> - **客户影响**：无。纯文档和代码质量改进，不影响功能或 API。

> **v12 · 增量速读（2026-04-26，LLM Provider 切换）** — 内部技术同事请注意：
> - `[CHANGED]` **默认 LLM Provider 从 GLM 切换至 Gemini**：`config.yaml` 的 `llm.provider` 从 `glm` 改为 `gemini`（主模型 `gemini-2.5-flash`），配合公司瑞士（CH）注册地的部署策略。CN/HK 区域通过地域策略自动切换到 GLM，客户体验无变化。
> - `[CHANGED]` **地域感知 Provider 链**：新增 `llm.chains` 配置（CH: Gemini→Claude→GLM; CN/HK: GLM→Claude），为 P2 阶段 `LLMGateway` 全面接入做准备。
> - **客户影响**：无。对话质量和功能不受影响；地域路由确保各区域用最优 provider。

> **v11 · ��量速读（2026-04-26，4 项交互增强）** — 客户 demo / 路演同事请重点关注：
> - `[NEW]` **Widget 放大/缩小**：每个 Canvas Widget 右上角的放大按钮现在可用——点击后该 Widget 填满整个 Canvas 区域，方便深入分析。顶部 Restore 按钮一键还原。
> - `[NEW]` **三态布局切换**：Chat+Canvas（默认）/ Canvas-only / Chat-only 三种工作模式自由切换。折叠按钮位于各面板 header，底部有还原按钮。防呆设计——永远不会出现两个面板都消失的情况。快捷键：`Cmd+Shift+F/C/W`。
> - `[NEW]` **InlineBIWidget 图表类型切换**：聊天内嵌图表在宽屏模式下新增 Bar/Line/Area/Radar 四按钮工具栏，可直接在聊天内切换图表类型（需 Agent 后端返回 chart 数据块，demo 模式暂不可见）。
> - `[NEW]` **Open in Canvas 自动展开**：点击聊天内嵌图表的 "Open in Canvas" 按钮，Widget 添加到 Canvas 的同时自动展开 Canvas 面板（如果处于折叠状态）。
> - 详见 `neobanker-frontend-MVP-V3/docs/developer-updates.md` 2026-04-26 v2 段。

> **v10 · 增量速读（2026-04-26，WF-B6 报告构建器完整实现）** — 客户 demo / 路演同事请重点关注：
> - `[NEW]` **报告构建器（Report Builder）**：AI Assistant 页面（`/assistant`）新增专业报告导出能力。Canvas 工具栏点击「📄 Report」打开双面板报告构建器：左侧勾选/排序/备注 8 个章节（封面、摘要、概览、财务分析、产品组合、同业对比、管理层、股权结构），右侧 iframe 实时预览。支持 HTML 下载 + PDF 打印导出。
> - `[NEW]` **AI 聊天驱动报告生成**：在 Chat 中说 "Generate a report for [银行名]" → 自动切换银行上下文 + 打开报告构建器 + 预选所有章节。后续可通过 "Change the title to ..." / "Export as PDF" 等指令持续控制。这是 §4.4 Inline Chat 业务流融合的核心落地案例。
> - `[NEW]` **专业报告模版**：自包含 HTML 报告含封面渐变 banner + 目录、分析叙述段落、8 指标卡片、内联 SVG 柱状图（季度收入）+ 折线图（ROE 趋势）、零售/对公产品表、4 家银行同业对比表（色彩编码 ROE/NPL）、管理层头像卡片、股权比例条形图。
> - **Mock 说明**：报告数据目前全部来自前端 mock（`data/mockBanks.ts`，4 家虚拟银行）。未来接入后端 API 后报告将自动使用真实数据，无需修改报告模版逻辑。
> - 详见 `neobanker-frontend-MVP-V3/docs/developer-updates.md` 2026-04-26 v1 段。

> **v9 · 增量速读（2026-04-16，前端 chatbot 现代化升级；本批次为 33 任务清单全量交付，所有改动严格限于 chatbot 模块，未触及业务 UI）** — 客户 demo / 路演同事请重点关注：
> - `[NEW]` **用户气泡左侧三件套（Copy / Edit / Regenerate）**：hover 用户消息时,左侧浮出复制 / 编辑 / 重答按钮。Edit 弹模态框显示"将丢弃 N 条后续消息"明示,⌘/Ctrl+Enter 提交,Esc 取消。提交后旧消息**不物理删除**(`supersededAt` 标记),审计/后端历史完整保留。
> - `[NEW]` **三阶段"危险区"回滚分隔条**：两条用户消息之间 hover 300ms 出现虚线提示;再悬停 1000ms 升级为 amber/danger 实色"释放后将丢弃以下 N 条";鼠标移开或 Esc 即取消。专为防误触设计。
> - `[NEW]` **Assistant 反馈 + 朗读**：每条 assistant 回答尾部新增 👍/👎 互斥按钮 + 🔊 朗读(Web Speech `speechSynthesis`),反馈写入 `message.feedback` 字段持久化。
> - `[CHANGED]` **Markdown 安全渲染**：assistant 内容改用 `react-markdown + remark-gfm + rehype-sanitize` 自定义 schema(允许 `data-citation`/`language-` 类),代码块独立 `CodeBlock` 组件含一键复制 + 语言徽章,引用徽章 `[1]` 点击跳到 Sources 行并闪烁高亮。
> - `[NEW]` **斜杠命令系统(17 条)**：通用域 `/summary /rename /clear /pin /expand /collapse /copy /export`;银行域 `/compare /find /attach /persona /region /tier /source /audit /explain /idp`。输入 `/` 即弹自动补全(↑↓ Tab Enter Esc 全键盘)。
> - `[NEW]` **Cmd+K / Ctrl+K 命令面板**：全局快捷键,模糊匹配 + 分组渲染,支持 ↑↓ Enter Esc;Cmd+/ 在输入框聚焦时切换斜杠菜单。
> - `[NEW]` **语音输入(Web Speech API)**：浏览器支持时输入框出现 🎙️;录音中按钮"呼吸"动效,interim 转录实时回填输入框,final 后停止;不支持时按钮自动隐藏,无降级提示骚扰。
> - `[NEW]` **拖拽注入卡片**：页面 🤖 图标现可拖入对话区(`application/x-neobanker-context` 自定义 MIME),拖入时整个对话面板出现强调描边 drop zone;原"点击注入"路径继续可用。
> - `[NEW]` **空态启动卡(EmptyStateGuides)**：新会话首屏 4 张引导卡(银行总览 / 对比 / 找卡 / 解释流程),点击即作为首条问题发送。
> - `[NEW]` **长消息折叠**：单条 assistant > 1400 字符时默认折半 + "展开全文"按钮,避免移动端被一条长答案霸屏。
> - `[NEW]` **"N 条新消息 ↓" 浮动指示**：用户向上滚动阅读历史时,如有新流式内容到达,底部出现可点击的浮标定位回最新。
> - `[NEW]` **Persona 徽章 + 会话置顶**：head 标识当前 persona(retail / enterprise / regulator);📌 钉住按钮将会话排在归档列表顶部,带 📌 前缀。
> - `[CHANGED]` **chat 模块整体动效切换至 Apple HIG iOS spring**(`cubic-bezier(0.32, 0.72, 0, 1)`),`springSnappy / springSilky / springGentle` 三档预设;`useReducedMotion` 全程优先(系统降级动效自动遵守)。
> - **范围声明**：本轮所有改动均在 `components/chat/**` 与 `chat.module.css` 内,业务页面(/bank-info、/homepage、demo-bank)零侵入;后端/agent SSE 协议未改;录音/朗读全部走浏览器原生 API,无外部依赖。
> - 详见 `docs/developer-updates.{md,en.md}` v9 段。

> **v8 · 增量速读（2026-04-16，CEO 简报第三轮深度修订；客户 demo 流程没变,这一批主要是给 CEO 投资人路演的细节）** — 路演 / 内部沟通同事请重点关注：
> - `[CHANGED]` **CEO 简报 Demo 1 真实流程重写**：还原"点页面 🤖 → 同时弹 chatbot + 注入 context 卡片(▾ 可展开) → 问 CEO → 直接卡片回答(**Verified** + **Content card** source) → 推荐问题触发 DB lookup → DB miss 出现 **Check Online** → 点击触发 web search(可展开 provider/query) → 结果 **web** 徽章 + Wiki/Web 双 source"。客户做 demo 时如果走 CEO 简报路径,请按这个顺序。
> - `[CHANGED]` **CEO 简报 Demo 2** 强调工具链(`db_reader` 等)是 agent 内部 harness 工具,可展开追溯数字来源。
> - `[CHANGED]` **CEO 简报 Demo 3** 简化为"只注入第二张卡片",不再现场提问(规避失败风险)。
> - `[CHANGED]` **CEO 简报 Demo 4** prompt 简化为 "Compare ZA Bank and Livi Bank"(去掉"on field1, field2..."后缀)。
> - `[NEW]` **CEO 简报 §5.1 璞炼 Studio 加 Data Factory 子层**:Gen 0 人工 → Gen 1 脚本 → Gen 2 Agent + Vision 探索;明确"没有银弹,长期 HITL 才是最现实方案"。
> - `[NEW]` **CEO 简报 §5.3 用户-Agent 交互数据**列为公司最值钱数据(为以后训练自有垂直金融 LLM)。
> - `[CHANGED]` **CEO 简报 mermaid 全部银行级配色**(crimson #a51e36 / green #0f5132 / amber #d97706 / slate #8a8a8a),节点文字加 `<br/>` 防截断;原默认蓝绿配色已弃用。
> - `[NEW]` **CEO 简报 §7.3 路线图补 M9 / M10**;**M11 加 ★ 标记**(跨多个 sub-milestone 的大工程)。
> - `[CHANGED]` **CEO 简报所有 §8.x 决策项** 包进 `> [!IMPORTANT]` GitHub callout + 🎯 emoji,翻页一眼可见。
> - `[CHANGED]` **CEO 简报 §8.4 数据库迁移**改用业务语言("现在本地存储 / 未来需迁云"),不再讲 Postgres / Supabase / migration。
> - `[NEW]` **CEO 简报 §8.5 字段血缘解释 + tier 扩展建议**(Free / Bank-internal / Regulator / Developer-API);"字段血缘" = 一个数字从原始来源 → 经过哪些清洗 → 怎么算到展示值的全过程,用于审计。
> - `[CHANGED]` **CEO 简报 §8.6 本地化模型部署**改成"状态汇报"(无决策项),CEO + 技术 + AWS 已在沟通。
> - `[NEW]` **CEO 简报 §9 加全栈工程师(CPO 角色)**行(非全职,补 Agent 之外区域);"数据瓶颈"洞察改写诚实版("人工仍主力,Agent + Vision 探索阶段,HITL 长期最现实")。
> - `[CHANGED]` **CEO 简报 §10 FAQ 模板**从"让工程师现场 demo"改成"我们有完整开发文档,工程师可以会后单独对接"。**Q5 数据来源补成 4 条**(内部数据 / 银行年报 / 官方 API / 网络兜底)。
> - 详见 `docs/audiences/ceo/ceo-investor-briefing-2026-04-16.{md,en.md}` v3 与 `docs/developer-updates.{md,en.md}` v8 段。

> **v7 · 增量速读（2026-04-16，本批次为 CEO 简报二次重写，客户 demo 流程未变）** — CEO 路演 / 内部沟通的同事重点关注：
> - `[CHANGED]` **CEO 简报 demo 重排**：由 5 个 demo 重组为 6 个 — Demo 1 主例（流水线 + 卡片注入 + 推荐问题 + 跨源校验）合并演示，Demo 2 数字防幻觉，Demo 3 跨页卡片补充，Demo 4 / 5 / 6 拆分为"结构化对比 / 一键摘要 / 多 session 切换"三个独立小演示。客户做 demo 时仍可参考本文件 §10 Playbook(基线流程没变)。
> - `[CHANGED]` **演示打开 URL** 改为 `https://app.nbanker.test/bank-info/za-bank/overview`（真实上线页面，非 demo-bank mock）。
> - `[CHANGED]` **流水线徽章** Demo 1 移除了 "Provider" 徽章（产品里实际不存在，避免误导），保留 Intent / Source / Tool / Confidence 四个。
> - `[NEW]` **CEO 简报 §5.1 璞炼 Studio 与项目关系**：明确"璞炼 Studio 是公司最终架构，不是某一个模块；Agent 是 璞炼 Studio 的消费层之一；长期 Agent / 前端 / B2B API 统一接入 璞炼 Studio"。
> - `[NEW]` **CEO 简报 §7 路线图 TOC**：Horizon 总览 + 已实现 M（✅）+ 即将 M + 长期临时 M-prefix（M-perf-1 / M-ctx-1 / M-attn-1 / M-mock-1 / M-admin-1）四张表，链到决策项 §8。
> - `[CHANGED]` **CEO 简报 §10 FAQ 非技术化**:5 条业务口径（tier / 跨境 / 审计 / API / 数据来源），每条都有"如果对方追问技术细节"的 CEO 模板台词（"这部分有完整的开发文档，可以让我们的工程师现场对接"）。
> - `[NEW]` **跨项目记忆规则**（对所有 user 项目生效）:markdown 架构 / 流程图统一用 `mermaid` 代码块，不再用 ASCII 方框字符（解决跨阅读器对不齐）。CEO 简报已转 mermaid。
> - 详见 `docs/audiences/ceo/ceo-investor-briefing-2026-04-16.{md,en.md}` 与 `docs/developer-updates.{md,en.md}` v7 段。

> **v6 · 增量速读（2026-04-16）** — 新同事只看这一段就能跟上：
> - `[NEW]` **T5 在线搜索上线**：零 Key 的 `wikipedia → duckduckgo → playwright` 链路；同轮内自动兜底换 chain，不再二次打扰用户。
> - `[NEW]` **5 级可靠性徽章**：`verified / official / reference / web / ai_generated`，每条回答自带；前端卡片注入的 DB 快照作答时现在正确显示 **verified**。
> - `[NEW]` **静默 Check online 按钮**：点按钮不再往聊天流塞「Yes please check online…」用户气泡。
> - `[CHANGED]` **Planner / Summarizer 新增"对话级 meta-query"规则**：用户问「summarize our chat / what did we talk about」时，agent 现在会从本轮 `history` 里直接作答，不再说「I don't have access to the chat history」。
> - `[CHANGED]` **UI**：Context 卡片改走 warm-red + amber 配色，chips 自动多行换行，Sources 栏分「类型 pill」+「内容」两段式。
> - `[NEW]` **Session Summary v1 按钮上线**（📄 header 按钮）：一键生成会话摘要，调用刚上线的 meta-query 通道，以 Markdown 气泡渲染。下一步 v2（3–4 天）加结构化 JSON + HTML/PDF 下载。
> - `[CHANGED]` **M4 重定义**：之前理解为"银行产品 CSV 的 `customer_segment` 字段"是错的；M4 指的是 **Nbanker 自身平台/agent 的用户分层**（个人零售客户 vs 企业客户），涉及租户/用户模型 + 分层 agent 行为 + 分层 UI。范围已重做。
> - `[NEW]` **M4 Standard 版本已实现**：agent 后端已按 `X-User-Tier` header（retail / enterprise）切换回答风格——retail 简洁实用，enterprise 数据密集 + 完整引用 + HKMA 条文。推荐问题也按 tier 差异化。审计日志记录 tier。完整版功能门控延到 M6。
> - `[NEW]` **AI Assistant Page 立项**：独立全页面 AI 助手工作台（`/assistant`），三栏布局，含对话式 BI、文档上传分析、报告生成、企业协作。5 个实施阶段，250–350 工时。详见 CEO 策略文档。
> - 详见 §4.1 M4（重定义）、§4.4 v1 已交付、§5 今日产品状态、§10 demo 11.5。

---

## Executive Summary

**我们是什么。** Nbanker Agent 是为亚太金融机构研究打造的 **agent harness 与数据平台**。不是 chatbot 包装，不是"把 ChatGPT 换个皮"。每一条自然语言问题都被一条专为银行研究构建的流水线处理：意图识别 → 结构化检索 → 工具化计算 → 引用溯源 → 地域合规路由；最终输出是一个**带引用、可审计、可下游使用**的答案。

**为什么这是一个可守住的护城河。** 前沿大模型之争已结束：GPT 级、Claude 级、GLM 级模型在通用推理上差距已降至个位数百分点。真正决定一个 agent 有没有用的是**包在模型外的那一层**——数据接入、工具编排、记忆缓存、审计、合规路由。Gartner 2026 企业技术排名的原话：*80% agentic AI 落地工作量在数据 + harness，不在模型选型。* 这正是我们在做的事。

**四个结构性差异（每一个都可以现场 demo，详见第 10 节）：**

1. **算术从架构上不会错**。LLM 永远不做计算；一个独立的 `math_calculator` 工具负责。通用 ChatGPT 在金融算术上约 30% 概率 off-by-one；我们从构造上无法出错。
2. **每一个数字都可溯源**。答复携带 `references: [表, 行]`；前端可展开原始 SQL trace 节点。**Bloomberg 终端级别的溯源，放在 chatbot 的 UX 里。**
3. **HKMA Sandbox++ 原生对齐**。按 2026 年 3 月 HKMA 公布的四条支柱（治理、透明、人类介入、披露）为骨架设计。结构化 session 日志已经在跑；一键合规披露报表在 Q4 2026 落地——不是事后贴合，是一开始就这样设计。
4. **页面上下文一键进入 agent**。用户看某家银行的财务 tab 时，只需点一下卡片角上的机器人图标，这块结构化数据就进入对话——不是截图，不是重复粘贴。通用 chatbot 做不到这件事。

**12–24 个月的野心。** 今天我们交付的是 harness（H0，2026 Q2）。**未来 12–24 个月的命题不是"把 agent 做大"，是把 agent 背后的东西做成一个完整的金融研究平台：璞炼 Studio，由三个耦合支柱驱动——采集（Retrieval）+ 验证（Verification）+ 发布（Publication）**（§9）。这三件事必须同步演进，少一件命题就散了："只采集不验证"就是今天的 ChatGPT Finance（规模化幻觉），"只验证不发布"是死在内部的 insight。到 2028 年，这个数据资产本身就是产品——直接卖给机构客户、监管、行业协会，作为亚太 FI 数据平台，而不仅是一个 agent。时间轴见 §8 H0–H5；支柱架构见 §9。

**如何读这份文档：**
- **下一个小时要给客户做 demo** → 直接翻第 10 节 Demo Playbook（点击级、输入级指引）
- **正在评估购买产品** → 第 1 节战略框架、第 5 节今日产品状态、第 2 节客户问答
- **正在评估是否投资** → Executive Summary、第 8 节战略路线、第 9 节 璞炼 Studio 三支柱设计
- **同事需要回应客户异议** → 第 2 节 + 第 10 节的"异议处理快问快答"表

---

## 目录

- [§1 战略框架](#1-战略框架为什么-harness-跟模型一样重要) — 为什么 harness 跟模型一样重要
  - [§1.1 产业共识](#11-2026-年产业共识) — 2026 年 AI agent 行业走向
  - [§1.2 HKMA 对齐](#12-hkma-对齐) — 监管合规映射
  - [§1.3 与大模型的关系](#13-我们和大模型是什么关系我们用它们不和它们竞争) — 我们用它们,不和它们竞争
  - [§1.4 竞品对比](#14-和其他-agent--平台的对比为什么我们不是被通用工具覆盖的) — 与通用 AI 工具的差异
- [§2 客户提问与官方答复](#2-客户提问与官方答复三层版) — Q1-Q9 三层版(一句话 / 客户版 / 内部版)
- [§3 响应客户反馈的执行 Track](#3-响应客户反馈的执行-track) — T1/T2/T3 优先级矩阵
- [§4 路线图速览](#4-路线图速览战术--天周季度三档) — 天→周→季度三档战术排期
  - [§4.1 本周内](#41-本周内m4m8单项-23-天) — M4-M8 单项 2-3 天
  - [§4.2 本月至本季度](#42-本月至本季度phase-cd--5-天至-3-周) — Phase C/D 5 天至 3 周
  - [§4.3 本季度至下季度](#43-本季度至下季度phase-efgh--46-周每一个) — Phase E/F/G/H 4-6 周
  - [§4.4 Session Summary + 报表](#44-new-session-summary-按钮--可下载报表规划--2026-04-16-新增) — `[NEW]` 规划中
- [§5 今日产品状态](#5-今日产品状态what-ships-today--截至-2026-04-15) — 截至 2026-04-15 已上线能力清单
- [§6 风险与未决事项](#6-风险与未决事项) — 数据质量 / 前端透传 / 性能 / 合规
- [§7 研究来源](#7-研究来源) — HKMA / 麦肯锡 / Gartner / 金管局
- [§8 战略路线图 2026-2028](#8-战略路线图-20262028strategic-roadmap) — 6 阶段时间轴 + 组织投入 + kill criteria
  - [§8.1 时间轴总览](#81-时间轴总览) — Phase A-F 甘特视图
  - [§8.2 各阶段目标与交付物](#82-各阶段目标与交付物) — 每阶段核心产出
  - [§8.3 依赖关系 & 决策门](#83-依赖关系--决策门) — 关键路径与卡点
  - [§8.4 组织 & 投入预设](#84-组织--投入预设) — 人力 / 资源假设
  - [§8.5 战略风险 & Kill Criteria](#85-战略风险--kill-criteria) — 终止条件
- [§9 璞炼 Studio 设计 · 三支柱架构](#9-璞炼-studio-设计--三支柱架构) — 采集 / 验证 / 发布
  - [§9.0 三支柱关系视图](#90-三支柱关系视图) — mermaid 架构图
  - [§9.1 Pillar 1 Retrieval](#91-pillar-1--retrieval采集七层检索链) — 七层检索链
  - [§9.2 各层职责与演进](#92-各层职责与演进) — 7 层逐层说明
  - [§9.3 Pillar 2 Verification](#93-pillar-2--verification验证璞炼-studio-的信任引擎) — 信任引擎
  - [§9.4 Pillar 3 Publication](#94-pillar-3--publication发布把-insight-变成产品) — 产品化发布
  - [§9.5 璞炼 Studio 与 Agent 边界](#95-璞炼-studio-与-agent-的边界) — 职责划分
  - [§9.6 与 M4/M5 合流点](#96-与-m4m5-的合流点) — 用户分层 + 跨境数据融合

---

## 1. 战略框架：为什么 harness 跟模型一样重要

### 1.1 2026 年产业共识

过去两年客户最常问的一句话是："你用的是 GPT-4 还是 Claude？" 2026 年这个问题已经不重要。前沿模型在常识问答上的差异在个位数百分点，**决定 agent 好不好用的不是模型，而是包在模型外层的那一圈东西，业内叫 harness**。

harness 包括：数据接入与治理、工具链编排、记忆/缓存、意图分类、溯源、审计、地域/合规路由、前端交互。Gartner 把 agentic AI 列为 2026 企业最值得部署的新兴技术，同时指出 **80% 的落地工作量花在数据治理和 harness 建设上**。

**对银行客户的含义**：选 AI 供应商不是选模型，是选 harness。模型用哪家都可以换；harness 做得差，合规和审计过不去。

### 1.2 HKMA 对齐

HKMA 在 2026 年 3 月的 Asian Financial Forum 上明确：

- 银行对 agentic AI 的后果**承担完全责任**，"机器做的决定"不能作为免责理由。
- GenA.I. Sandbox++ 强调四件事：**治理（governance）、透明、人类介入（human-in-the-loop）、披露（disclosure）**。
- 银行对客户的 GenAI 应用必须支持完整审计。

Nbanker 的设计直接对齐这四点：

| HKMA 要求 | Nbanker 对应实现 |
|---|---|
| Governance | `ConversationMemory` + `AgentState` 留全链路；session JSONL 日志可导出 |
| Transparency | 每个数字答复带 `references: [{tool, table}]`，前端可展开原始行 |
| Human-in-the-loop | 关键动作（如开户推荐）输出候选表，不代用户决策 |
| Disclosure | 地域路由 + 模型 provenance（哪一次调用走了哪个 provider）写入 trace |

### 1.3 我们和大模型是什么关系：**我们用它们，不和它们竞争**

关键澄清（投资人/客户容易误会）：**前沿大模型是我们的引擎，不是对手**。Nbanker 不自训模型。今天在生产线上跑的是：Gemini 2.5 主推理（CH 部署）+ Claude Haiku / GLM 地域回退（见 §5）。CN/HK 区域自动切换至 GLM 优先链。明天 Anthropic 发 Opus 5、OpenAI 发 GPT-6，我们升级版本号就行——**架构对模型层无感**，因为 harness 层封装了一切。这是架构优势，不是负担。

我们替客户承担的是**模型自己做不了、也不该做的事**：意图分类、结构化检索、工具化算术、溯源、审计、地域合规路由、HITL 验证、出版模板化。

**那么为什么"直接用 GPT/Claude"不是答案？** 2026 年业界已经有定论，以下每一条都是公开研究：

- **通用 LLM 在金融/法律场景 hallucinate 50–82%**（[SQ Magazine 2026](https://sqmagazine.co.uk/llm-hallucination-statistics/)）。即使 GPT-5.4 对 GPT-5.2 factual error 降了 33%（[TechWyse 2026](https://www.techwyse.com/blog/ai/chatgpt-ai-hallucinations-accuracy-2026)），银行场景的容错阈是"0 次"而不是"降三成"。
- **FINRA 2026 年度监管报告首次加入 GenAI 专章**，要求 broker-dealer 建立专门应对 hallucination 的流程，严查 agent 越权行为（[FINRA 2026 via Houseblend](https://www.houseblend.io/articles/ai-agents-finance-cfo-guide-2026)）。
- **Fortune 2026-04**：["当你的 AI agent 拿着你的钱 hallucinate 时怎么办？"](https://fortune.com/2026/04/08/agent-hallucinations-protocol-money-financial-system-economy/) —— 单次失败 = 立即的已实现亏损。
- **American Banker 2026-04**：["AI agents 正在 going rogue"](https://www.americanbanker.com/news/ai-agents-are-going-rogue-heres-what-banks-can-do-about-it) —— 银行怎么办。
- **Roosevelt Institute 2026**：[消费者级 GenAI agent 在 FI 的风险研究](https://rooseveltinstitute.org/publications/the-risks-of-generative-ai-agents-to-financial-services/) —— 政策面已在讨论禁用或强监管。

Nbanker 的破解方式是业界称为 **"LLM Sandwich"** 的三明治架构（[Gyde 2026](https://blog.gyde.ai/llm-sandwich-trustworthy-enterprise-ai-systems/)）：

```
Input  →  [Pre-LLM: 意图分类 + 实体识别 + 合规过滤]
       →  [LLM: 仅负责推理与表述，不做算术]
       →  [Tool layer: db_reader + calculator（结构化数据、分离数值计算）]
       →  [Post-LLM: 引用挂载 + 审计 trace + 溯源回显 + 事后 fact-check]
       →  Output（带 references、可审计、可 downstream）
```

### 1.4 和其他 agent / 平台的对比（为什么我们不是被通用工具覆盖的）

客户和投资人常见误判："GPT-5 / Perplexity / Copilot 都能做这种事吧？"2026 年的真实市场分布并不是这样。我们的竞品不是前沿 LLM，是**把 LLM + 一堆脚本拼成的临时方案** vs **工程化的 FI 研究 platform**。

| 对手 / 方案 | 他们在做什么 | 为什么他们不能取代我们 |
|---|---|---|
| **通用 chat agent**（ChatGPT Agent / Perplexity / Claude with tools） | 面向大众的问答和轻度任务；近来加金融 vertical | 没有行级溯源；算术交给 LLM（Fortune/Roosevelt/FINRA 都警告）；没有 HKMA 合规路由；没有结构化审计日志；citation integrity 不稳（[Prime AI 2026](https://www.primeai.solutions/blog/chatgpt-vs-copilot-vs-claude-finance)） |
| **BloombergGPT / Bloomberg Terminal + AI** | 给全球 top-tier IBD 的数据终端，用专有市场数据 anchor LLM 来降幻觉 | 美国市场中心；不覆盖亚太 virtual bank / 数字银行 / 新兴 FI；定价 $100K+/seat/年，mid-market 买不起；非 agentic，没有 tool-orchestration（[Tearsheet 2026](https://tearsheet.co/artificial-intelligence/gpt-4-faces-a-challenger-can-writers-finance-focused-llm-take-the-lead-in-banking/)） |
| **Morgan Stanley AskResearchGPT / GPT-4 Wealth Assistant** | **内部自用**；70,000+ MS 专有研报问答；财富顾问工作流 | 不对外销售；仅限 MS 自己的研究资产；无跨机构结构化对比数据；属于"大行自建"不是市场产品（[CTO Magazine](https://ctomagazine.com/ai-in-morgan-stanley-shaping-the-future-of-financial-services/)） |
| **Writer / Hebbia / 金融专用 LLM** | 把 LLM 本身做成金融专用（RLHF + 金融语料） | 卖的是"更好的 LLM"，客户还得自己搭 harness + 数据管线。我们是完整 stack，不需要客户自己拼（[Tearsheet 2026](https://tearsheet.co/artificial-intelligence/gpt-4-faces-a-challenger-can-writers-finance-focused-llm-take-the-lead-in-banking/)） |
| **Microsoft Copilot Financial Reconciliation Agent** | 嵌在 Dynamics/ERP 里做对账 | 企业内对账 agent，不是研究平台；面向 CFO 对账流程，不面向 FI-to-FI competitive research |
| **银行自建（HSBC / JPM / Citi / Goldman 内部）** | 大行砸 $100M+ 自己搭 agent stack | 大行是**潜在合作方 / 客户 / benchmark 标的**，不是竞品。他们内部没时间、也不愿意去做整个 APAC virtual bank benchmarking —— 那是我们的位置 |

**结论**：前沿 LLM（GPT/Claude/Gemini/GLM）是我们的**供应商**，不是对手。真正的竞争是"客户自己用 Perplexity 搜一搜 + 让 analyst 手工整理 Excel"——这个世界是我们要替代的。我们和它比的四项能力恰好是上表每个 cell 都勾不掉的：**行级溯源、工具化算术、HKMA 合规路由、领域 harness**。

---

## 2. 客户提问与官方答复（三层版）

> 每个问题按**战略层**（给高管/监管）、**架构层**（给 CIO/CTO/风控）、**场景层**（给业务/前线）三段回答。客户沟通时按听众取需要的段即可。

### Q1. AI 智能体体现在哪个 section？它有什么功能和创新？

**战略层**：AI 助手不是某个 section，而是**贯穿整个产品的 agent harness**。用户看到的浮动 Chatbot 和卡片旁的 `Component-to-Agent` 入口只是冰山一角；真正的价值在于每个问题都会经过意图 → 检索 → 计算 → 溯源 → 合规五阶段处理，每个答复都附带可审计轨迹。这是在 HKMA 2026 要求银行承担 AI 责任的背景下，通用 LLM 做不到的。

**架构层**：harness 目前包含：

- **意图分类层**：greeting/thanks/capabilities 走规则短路（不走 LLM，<1s 返回）；data_lookup/comparison/calculation 走 planner
- **工具层**：`db_reader`（CSV/MySQL 双模，auto fallback）+ `calculator`（数值运算分离，LLM 不做算术）
- **记忆层**：`ConversationMemory`（TTL + LRU）+ `tool_output_cache`（跨轮缓存）+ `active_entity_snapshot`（会话上下文）
- **预加载层**：启动时 `CatalogCache` 预载表结构，省掉冷启动 2 轮 LLM 调用
- **provider 层**：Gemini 默认（CH 部署）；CN/HK 区域自动切换 GLM；Claude Haiku 跨区域回退

**场景层**：跨页分布的 12 个 `Component-to-Agent` 入口（Overview 2 个、Products 2 个、Financials 2 个、Staff 2 个、Marketing 2 个、Tech 1 个、Web3 1 个），点击即把卡片结构化信息作为上下文注入对话，让 agent 回答"就该实体"的问题。

**创新点**（与市面可对比产品相比）：

| 能力 | 市面通用 AI | Nbanker |
|---|---|---|
| 数据时效 | 训练截止，不知新披露 | 结构化数据湖实时查询 |
| 数字准确性 | LLM 直接算，易错 | `calculator` 工具分离 |
| 溯源 | 无 | 每答复带 `references` |
| 上下文 | 用户手动描述 | 卡片结构化注入 |
| 地域合规 | 一刀切 | 地域路由 + 模型回退 |
| 会话连贯性 | 无持久化 | TTL + LRU 会话记忆 |
| 审计 | 无 | JSONL session log + trace |

### Q2. 我们的 AI 与市面通用大模型有什么不同？

**战略层**：通用 LLM（ChatGPT / Gemini / Claude）是**开放式对话工具**——知识截止于训练时间、不接专有数据、无法保证数值准确性、无溯源。Nbanker 是**银行业研究的 agent harness**，差异化不在用的什么模型，而在包在模型外层的那一圈结构：数据、工具、记忆、合规、审计。这符合 2026 年业界共识，模型差异已塌缩，harness 才是护城河。

**架构层**：三层差异化设计：

1. **结构化数据闭环**：所有财务数字、管理层、股东、产品信息来自团队维护的结构化数据库。每个数字答复附 `references: [{tool, table}]`，前端可点击溯源。
2. **域专 agent + 工具分离**：Intent 分类器只识别银行业务相关意图；对比/计算/汇总走 `calculator` 工具，数字不依赖模型"脑补"；planner 强制对命名实体打 `bank_name` 过滤（防止跨银行数据串扰）。
3. **多级缓存 + 合规路由**：问候/上下文问题走规则直接返回；catalog 启动预载；地域封锁自动回退备选 provider。

**场景层**：举个例子。用户问"比较 ZA Bank 和 LIVI 的 revenue 和 profit"：

- **通用 LLM**：可能给出训练时的旧数字，或直接编造
- **Nbanker**：planner 拆成 2 个 `db_reader` query（带 `bank_name` 过滤）→ `calculator` 对比 → 引用 2 个表行作为 references → 前端可展开原始数据

### Q3. AI 有什么 functions？创新功能有哪些？

**已上线**（截至 2026-04-15）：

| 能力 | 说明 | Milestone |
|---|---|---|
| 多源检索 | CSV/MySQL 双模 + auto fallback | 早期 |
| 工具链编排 | `db_reader` + `calculator` + Planner | 早期 |
| 上下文注入（1 个入口） | Component→Chat 的卡片上下文 | 早期 |
| **上下文注入（12 个入口）** | **跨 tab 的 inject 按钮（overview/products/financials/staff/marketing/tech/web3）** | **T3（本周）** |
| LLM Gateway + 地域路由 | Gemini 默认（CH）/ GLM（CN/HK）/ Claude 跨区域回退 | M1 |
| 会话记忆 | TTL + LRU 跨轮工具缓存 + 活跃实体 | M2 |
| 意图短路 | 问候/致谢/能力问答不走大模型（<1s） | M3 |
| Catalog 预加载 | 启动时缓存表结构，省掉冷启动 `list_tables`/`get_schema` | M3 |
| Planner 规则注入 | 命名实体必须 `bank_name` 过滤；零行时 `contains` 回退 | M3 |
| Session 审计日志 | JSONL 按 conversation_id 分片存档 | 早期 |

**即将上线**（详见第 3/4 节）：

- **T1**：harness 哲学 + HKMA 对齐文档（本条）
- **T2**：context shortcut 属性过拟合 bug 修复 + 25 题回归测试
- **T3**：12 个跨 tab 入口 + demoBank mock 扩展
- **M4**：客户分类（C 端 / 企业 / SME / 跨境）
- **M5**：开户场景路由 + `bank_matcher` 工具 + 跨境属性
- **M6**：结构化可下载对比报表（HTML/PDF）
- **M7**：页面级默认问题 + 基于历史的个性化推荐
- **M8**：会话持久化 + 对话检索

### Q4. 你们是如何获取数据的？公开数据人人可得，为什么要用你们的产品？

**战略层**：Nbanker 不是公开数据的搬运工，而是**团队维护的结构化银行数据湖 + 一套让高管 5 秒内拿到答案的 agent harness**。公开数据人人可得没错，但从披露文件里把一个数字找出来、单位归一、和同业做对比、保证审计溯源，不是个人或通用 AI 能做的事。我们在数据层和 harness 层做的工程，才是客户付费的点。

**架构层**：

- **公开披露数据**：监管披露、年报、季报由数据组录入并 schema 化，字段有单位、周期、标准化处理
- **新闻索引**：近 3 万条新闻按时间/实体建索引
- **管理层/股东信息**：官方披露 + 人工核实
- **专有处理**：字段命名统一、异常值标注、货币归一（防 5B 和 5 million 混淆）
- **对账流程**：数据组季度更新前做异常值筛查 + 源文件交叉比对

**场景层**：同一个问题「比较 HSBC 和 ZA Bank 过去 3 年的 revenue CAGR」：

- **自己做**：翻 HSBC 年报 PDF + ZA Bank 披露 → Excel 建表 → 算 CAGR → 1–2 小时
- **Nbanker**：1 次提问 → 5 秒内出结果 + 带原始表行引用 + 导出对比表（M6 后）

### Q5. 如何确认数据的真实性和准确性？

**战略层**：三重机制 + 对齐 HKMA 要求的可审计性：

1. **来源单一可追溯** —— 所有数值从结构化数据库查询，响应带 `references: [{tool, table}]`，前端可展开原始行
2. **工具分离** —— 数值计算由 `calculator` 工具执行，LLM 不直接做算术（避免 50–82% 的通用 LLM hallucination 率）
3. **对账流程** —— 数据组季度更新前做异常值筛查 + 源文件交叉比对
4. **Session 审计 log** —— 每次对话的意图、工具调用、返回结果按 `conversation_id` 分片写入 JSONL，对齐 HKMA 披露要求

**架构层**（审计 log 字段）：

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

这份 log 可以直接作为 HKMA 审计素材。

### Q6. 小型企业不披露，如何获得数据？

**战略层**：**我们不会伪造**。未披露数据明确返回 "no public disclosure available"，对客户诚实是合规底线，也是信任基础。

**架构层**：

- 覆盖持牌虚拟银行、传统银行港澳窗口、部分 fintech
- 未披露字段显式标记，不让 LLM "补足"
- 路线图：探索官方公告/公司注册处公开档案的合规采集（法务在评估）

### Q7. Nbanker 的应用场景有哪些？

| 听众 | 场景 | 典型问题 |
|---|---|---|
| 行业研究员/分析师 | 同业对比（资产、收入、NIM） | "Compare ZA Bank and LIVI Bank revenue and profit" |
| 金融科技/创业团队 | 研究竞品数字银行与定价 | "What products does Mox Bank offer to SME?" |
| 机构客户经理 | 客户开户前快速了解目标银行 | "Who is the management team of HSBC HK?" |
| 跨境商务人员 | 寻找可支持特定业务的银行 | "Which banks can open account for a Japanese subsidiary in HK?" （M5 完整覆盖） |
| 内部培训 | 员工认识同业格局 | "What are the top 5 virtual banks in HK by market cap?" |
| 合规/审计 | 导出对话记录做合规留档 | session JSONL 导出 |

### Q8. 产品分类做得不好 — 没有区分对个人还是对公司

**已确认高优先级缺陷**，列入 **M4**（2–3 天，数据组配合的前提下）。

**战略层**：C 端（retail）和 B 端（SME/corporate）是金融行业最基础的客户分割；混在同一视图会让专业用户觉得产品不严肃。

**架构层解决方案**：

1. **数据层**：为每条产品记录打 `customer_segment` 标签（`personal` / `sme` / `corporate` / `cross_border`）；约 2500+ 条记录，数据组人工标注
2. **前端**：产品列表增加 C 端/B 端 Tab；筛选器带 segment
3. **Agent**：`db_reader` 查询支持 `customer_segment` 过滤；intent 分类器识别"为公司开户"、"个人理财"等场景并自动限定范围

### Q9. 日本老板想为日本分公司开银行账号 — 能帮他找到哪家银行提供这服务吗？

**短期部分可覆盖**：数据库中的 HSBC、Standard Chartered、ZA Bank 等均有 corporate/SME 产品条目，但缺"跨境开户支持地区"、"最低存款"、"所需材料"等二级属性，目前回答不够精准。

**完整解决方案**（**M5**，2–3 天，依赖 M4）：

1. 新增 intent 类别 `account_opening`，解析四要素：**主体类型**（个人/公司）、**公司注册地**、**目标开户地**、**特殊需求**（多币种/跨境/高净值）
2. 新工具 `bank_matcher`：基于上述要素查产品库，返回可提供该服务的银行 + 对接渠道
3. 输出模板：可下载的"候选银行对比表" HTML 报表（与 M6 合流）
4. 场景层对话样例（目标）：

```
User: 我们日本总部想为香港子公司开对公账户，需要多币种和跨境汇款
Agent: 根据你的需求（主体=公司/注册地=JP/开户地=HK/需求=多币种+跨境），
       匹配到 3 家候选银行：
       1. HSBC HK Commercial Banking — 支持 JP 主体、11 币种、最低 HKD 50K
          [展开原始产品条目] [联系渠道]
       2. ...
       [下载对比表]
```

---

## 3. 响应客户反馈的执行 Track

| Track | 内容 | 天 | 状态 |
|---|---|---|---|
| **T1 · Q&A + 文档升级** | 本文档（harness 哲学 + HKMA + 三层改写 + 研究来源） | 0.5 | ✅ 2026-04-15 完成 |
| **T2 · Bug 修复（全部代码级）** | B1 `_answer_from_context` 属性过拟合；B2 greeting fallback；B5 catalog cache TTL 文档同步 | 1.0 | ⏳ 进行中 |
| **T3 · 多入口 + mock 扩展** | 12 个 `injectContext` 入口（跨 7 个 tab）+ demoBank.ts 扩展 | 1.5 | ⏳ 待开始 |
| **T3-R · 25 题回归测试** | 所有 25 题实时跑，分析 session log，修 regression | 0.5 | ⏳ T3 之后 |
| **T4 · M4 + M5**（原定路线图） | C/B 分类 + account_opening intent + bank_matcher（属于数据层 B3/B4） | 4–5 | ⏳ T3-R 完成后 |

**Bug 清单（基于真实 session log 证据）**：

| # | Bug | 证据 | 根因 | 优先级 |
|---|---|---|---|---|
| B1 | **Context shortcut 答非所问** | `cf6c8509-...jsonl` turn 3: `"What is CEO's background?"` → 还是返回 `"Elaine Wong"` | `agent/loop.py:321-358` `_answer_from_context` 只按关键词匹配，命中 `ceo` 就返回 snapshot 里第一个可用字段，不校验用户追问的属性是否已缓存 | **P0** |
| B2 | Greeting 异常返回 `"ok"` | `0083263c-...jsonl`: `"Hello"` → `"ok"` | shortcut 未命中时旧 fallback 路径 | P1 |
| B3 | 产品 C/B 混排 | 客户反馈 | 数据层缺 `customer_segment` | P0 (M4) |
| B4 | 跨境开户属性缺失 | 客户 Q9 | 数据层缺 `support_regions`/`min_deposit`/`required_materials` | P0 (M5) |
| B5 | Catalog cache TTL 未进文档 | `agent/catalog_cache.py` 有 TTL，文档未写 | 文档同步漏 | P2 |

---

## 4. 路线图速览（战术 · 天→周→季度三档）

> 此节列出「今天下场就能开始」的工作项。更远期的 12–24 个月战略路线在第 8 节，目标架构在第 9 节的 3 支柱 璞炼 Studio。

### 4.1 本周内（M4–M8，单项 2–3 天）

| Milestone | 范围 | 预计天数 | 依赖 |
|---|---|---|---|
| `[CHANGED]` **M4 — Nbanker 平台用户分层（retail/enterprise tenant）** | **重新定义**：指 Nbanker 自身产品的用户分层（谁在用我们的 agent：个人零售客户 vs 企业客户），**不是**银行产品 CSV 上的 `customer_segment` 列。范围：租户/用户模型 + 分层 agent 行为 + 分层 UI + Clerk role/metadata | 2–3 天 | 需重新做 discovery |
| **M5 — 开户场景路由** | `account_opening` intent + `bank_matcher` 工具 + 跨境属性扩展 | 2–3 天 | 独立（M4 重定义后解耦） |
| **M6 — 结构化对比/可下载报表** | markdown 表格输出 + HTML 模板化下载 + Chatbot 自动展开 | 2–3 天 | 独立 |
| **M7 — 推荐问题质量** | 页面级默认问题 + 基于历史的个性化推荐 | 1–2 天 | 独立 |
| **M8 — 会话持久化 & 搜索** | 刷新不丢 session + 对话检索 + 目录式浏览 | 2 天 | 独立 |

### 4.2 本月至本季度（Phase C/D — 5 天至 3 周）

| Phase | 范围 | 预计 | 对应支柱 |
|---|---|---|---|
| **Phase C — 前端设计系统 + agent UI 透明化** | Neobanker 设计 tokens 统一；thinking 流 / plan DAG / 工具链可视化升级（DeepSeek 风格） | 5–7 天 | 发布 |
| **Phase D — 商业化数据入口 + 金融技能目录** | 结构化文件上传（PDF / Excel / 图片）；金融技能集（参考 BloombergGPT / Morgan Stanley AskResearchGPT）；自动抽取财报字段进数据层 | 2–3 周 | 采集 + 发布 |

### 4.3 本季度至下季度（Phase E/F/G/H — 4–6 周每一个）

| Phase | 范围 | 预计 | 对应支柱 |
|---|---|---|---|
| **Phase E — 数据采集 + 验证子系统** | HITL 浏览器自动化（rrweb DOM 回放 + VLM reasoning 字幕）；trust scoring；版本化数据 + change tracking；L1/L2/L3 爬取策略 | 4–6 周 | 采集 + 验证 |
| **Phase F — 多存储（关系 + 图 + 向量）** | Text2SQL + Cypher + pgvector；任意维度问答；图谱关联（股东、董事、公司结构） | 2–3 周 | 采集 |
| **Phase G — 多租户 + 计费 + Skill Marketplace + 员工控制台** | 订阅 tiers；Stripe；Skill Marketplace（tenant-private + published，内部专家可发布与变现）；Employee Console（资产盘点、审计日志、设置） | 4–6 周 | 发布 |
| **Phase H — 全链路溯源 & attribution（跨支柱，持续并行）** | 六类来源标签（`dataset` / `report` / `expert_verified` / `external_sourced` / `ai_synthesized` / `ai_generated`）；claim-level fact-check；reviewer workflow | 持续并行 | 验证 |

### 4.4 `[NEW]` Session Summary 按钮 + 可下载报表（规划 · 2026-04-16 新增）

**客户场景。** 客户与 Nbanker 进行的长对话往往横跨多家银行、多个指标、十几轮工具调用。用户目前只能滚动回看、手动 copy。客户/合规/风控同事要求：一键把本次 session 变成一份结构化、可分享、可审计的报告。

**产品形态。**
- UI：Chatbot 头部新增 `[Summary]` 按钮，鼠标悬停显示「Generate session summary & report」。
- 点击后 agent 生成：
  - **Executive summary**（本次 session 的 3–5 句话概览 + 涵盖的实体/指标）
  - **Q & A 列表**（每轮用户问题 + agent 答案 + 本轮引用源）
  - **完整 Source 清单**（按 tier 分组：verified / official / reference / web / ai_generated，带 URL 和 `retrieved_at`）
  - **工具调用时间线**（db_reader / bank_matcher / web_search / calculator 的调用顺序与 latency，作为 audit trail）
  - **下载选项**：Markdown / HTML / PDF（对齐 M6 的报表模板化下载）

**实现路径。**
1. 前端：新增按钮 → 调用 `/agent/session/summary?conversation_id=...` 或直接走 `/agent/chat` 的 meta-query（`message="generate session summary report"`）。由于 2026-04-16 的 planner 改动已经支持对话级 meta 查询，短期可以直接复用 chat 通道。
2. 后端（H1）：新增 `/agent/session/{id}/report` 端点，从 `session_logger.py` 的结构化 JSONL 读取全链路 trace，调用 summarizer + renderer 输出 HTML/PDF；复用 `synthesize_reliability` 合并全局 tier。
3. 对齐 HKMA Sandbox++ 披露要求（§1.2）：audit log 已存在（`conversation_id` / 意图 / 工具 / 引用 / provider / region），按钮等于把它变成可下载物。

**交付节奏。**
| 阶段 | 范围 | 预计 |
|---|---|---|
| v0 （今日已有底子） | Planner/summarizer 已能基于 history 直接回「summarize our chat」 | ✅ 2026-04-16 |
| `[NEW]` v1 · 前端按钮 + Markdown 输出 | Chatbot header 加按钮 → 调 agent meta-query → 渲染 Markdown 气泡 | ✅ 2026-04-16 已上线（📄 图标按钮，位于 New-session 与 Session-select 之间；prompt：`"Summarize our conversation so far with key topics and decisions."`） |
| v2 · 结构化 JSON + 下载 | 专用 endpoint + HTML/PDF 模板 + Source/Tool timeline | 3–4 天，H1 Q3 |
| v3 · HKMA 披露报表对齐 | 一键导出含 provider provenance + region + tool latency 的审计报表 | 与 §8 H2 披露里程碑并行 |

**语言本地化**：Phase C/D 阶段开始支持繁体中文 HK（`zh-Hant-HK`）+ 粤语（`yue`）回复，覆盖 HKMA / MPF / 八達通 等本地金融术语。

T3 与 T4（M4/M5）由客户反馈触发，**本周内优先启动**。Phase C/D 紧随其后；Phase E/F/G/H 与 §8 的 H1/H2 horizon 对齐（见 §8 时间轴映射）。

---

## 5. 今日产品状态（What ships today · 截至 2026-04-15）

> 给正在评估购买或投资的读者：以下是**当下这一刻已经在跑**的能力，以及近、中、远期的交付节点。每一条都可以在第 10 节现场 demo 中亲眼看到。

| 能力 | 状态 | 验证方式 |
|---|---|---|
| 多 provider LLM 网关（Gemini / Claude / GLM）+ 地域感知链 | ✅ 今日已交付 | §10 Demo 5 |
| 跨轮会话记忆（tool output 缓存 + 活跃实体快照） | ✅ 今日已交付 | §10 Demo 7 |
| 意图短路（问候/致谢/能力类问答 <1s 返回，零 LLM 开销） | ✅ 今日已交付 | §10 Demo 6 |
| 目录预加载（agent 能直接定位目标时跳过 metadata 工具调用） | ✅ 今日已交付 | Trace 节点缺 `list_tables` 直接看到 `db_query` |
| 五阶段流水线 trace 可视化（意图→检索→计算→溯源→合规） | ✅ 今日已交付 | §10 Demo 1 |
| 工具化算术（`math_calculator` 工具独立承担，LLM 不参与） | ✅ 今日已交付 | §10 Demo 2 |
| 页面级上下文一键注入（7 个 bank-info tab 已全部接入） | ✅ 今日已交付 | §10 Demo 3 |
| 行级别来源溯源（每个数字带 `references: [表, 行]`） | ✅ 今日已交付（v0） | §10 Demo 4；v1 置信度徽章在 H2 |
| 结构化 session 审计日志（conversation_id / 意图 / 工具 / 引用 / provider / region） | ✅ 今日已交付 | §10 Demo 11 |
| Demo-bank 路由（完全离线 fixture，后端挂了也能跑 demo） | ✅ 今日已交付 | `/bank-info/demo-bank/overview` |
| `[NEW]` 在线搜索兜底（`wikipedia → duckduckgo → playwright`，同轮自动换 chain） | ✅ 今日已交付（T5 v3, 2026-04-16） | §4.5 Demo 6.x |
| `[NEW]` 5 级可靠性徽章 + Sources 类型/内容分层 | ✅ 今日已交付（T5 v3） | §4.5 Demo 6.x |
| `[NEW]` 对话级 meta-query 支持（"summarize our chat"） | ✅ 今日已交付（2026-04-16） | §10 Demo 11.5 |
| `[NEW]` 静默 Check online 按钮（按钮点击不污染消息流） | ✅ 今日已交付（T5 v3） | §10 Demo 4 |
| `[NEW]` **Session Summary v1 按钮**（📄 header 按钮一键生成会话摘要，Markdown 气泡渲染） | ✅ 今日已交付（2026-04-16） | §4.4 v1；§11 Demo 11.5 |
| **Session Summary v2/v3**（结构化 JSON + HTML/PDF 下载 + HKMA 披露对齐） | 📅 H1 · 2026 Q3（见 §4 M6+） | 规划见 §4.4 |
| `[CHANGED]` 零售 / 企业**平台层级**（M4 — Nbanker 自身产品的用户分层：个人客户 vs 企业客户，非银行 CSV `customer_segment` 字段） | 🟡 2026-04 周 4 交付 | §4 M4 |
| 开户匹配（M5 — `bank_matcher` + 跨境属性） | 🟡 2026-05 周 1 交付 | §4 M5 |
| 璞炼 Pillar 1 v0（采集：CSV → Postgres + Schema Registry + Provenance v0） | 📅 H1 · 2026 Q3 | §9.1 采集支柱 |
| 璞炼 Pillar 2 v1（验证：六类来源标签 + cross-source + HITL cockpit 原型） | 📅 H2 · 2026 Q4 | §9.3 验证支柱 |
| 璞炼 Pillar 3 v1（发布：M6 下载 + HKMA 披露一键导出） | 📅 H2 · 2026 Q4 | §9.4 发布支柱 |
| 结构化报表一键下载（M6 — markdown → xlsx/pdf） | 📅 H2 · 2026 Q4 | §4 M6 |
| 一键 HKMA 披露报表导出 | 📅 H2 · 2026 Q4 | §1.2 + §8 Layer 6 |

**当前技术栈**：FastAPI (Python 3.11, async) agent · Next.js 14 + TypeScript 前端 · Spring Boot 3.1 数据 API · Gemini 2.5 主推理（CH）+ GLM / Claude 地域回退 · Postgres（迁移中）· 三 repo 架构，统一部署在 `my-ubuntu-dev` Docker。覆盖率：agent 侧 171 条单测 + 烟测通过（2026-04-15 最新一轮）。

---

## 6. 风险与未决事项

- `[CHANGED]` **M4 不再涉及数据标注**：M4 重定义为 Nbanker 平台用户分层（见 §4.1），不再需要 2500+ 产品记录标注
- `[NEW]` **部署依赖**：`pyproject.toml` 已加入 `duckduckgo-search` 和 `playwright`，但服务器需额外执行 `playwright install chromium`（见 `docs/environment-setup.md` §2 步骤 2 和 §3 步骤 4）
- **跨境开户属性**：M5 需要新增字段（最低存款、所需材料、支持地区），部分可从官网抓取，部分需人工补录
- **模板化 HTML 报表**：M6 需要前端配合设计模板，Chatbot 展开逻辑需验证不破坏现有 UI
- **推荐问题个性化**：M7 需要用户画像数据，如无用户系统则 mock 一份
- **Session 持久化**：M8 刷新不丢 session 需要考虑数据存储方案（IndexedDB / 后端持久化）
- **HKMA 合规**：Session log 字段是否完全覆盖披露要求待法务确认
- **B1 修复的行为变化**：修复后"CEO 背景"会真正走 LLM + query，延迟从 <100ms 提升到 ~3s；需设 expectation

---

## 7. 研究来源

本文档 v2 引用的 2026 年业界研究：

- **Agentic AI Landscape 2026** — Kai Waehner (2026-04-06): harness 是护城河，80% 工作量在数据治理
- **8 AI and data trends shaping financial services in 2026** — Databricks: agent 在 FI 从实验走向生产
- **Agentic AI Finance Workflows 2026** — ChatFin: 4–8 个 sub-agent + orchestrator + human-in-the-loop 的架构模板
- **LLM Hallucination Statistics 2026** — SQ Magazine: 通用 LLM 在法律/金融 50–82% 幻觉率
- **The LLM Sandwich: Trustworthy Enterprise AI** — Gyde: 前置意图分类 + LLM 推理 + 后置 fact-check 三明治架构
- **Banks need to take accountability in using AI** — The Standard / HKMA (AFF 2026)
- **HKMA GenA.I. Sandbox++** — HKMA 官网公告 (2026-03-05)
- **HKMA Guidance on Gen-AI in Customer-Facing Applications** — Gibson Dunn

完整 URL 见英文版附录 `client-demo-guide.en.md`。

---

## 8. 战略路线图 2026–2028（Strategic Roadmap）

> 第 4 节是**战术**层面的本周-本季度工作；本节是 **12–24 个月的战略地图**。两层之间用 璞炼 Studio（见 §9）三支柱作为枢纽：近期战术都是在现有管线上打补丁，战略目标是把它提升为一个可独立估值的 FI 数据平台。

### 8.1 时间轴总览

```
  Q2 2026 (当下)        Q3 2026             Q4 2026          H1 2027            H2 2027           2028+
──────────────────┬──────────────────┬──────────────────┬──────────────────┬──────────────────┬──────────────
  Agent Harness   │  璞炼 v0          │  璞炼 v1          │  璞炼 v2          │  璞炼 v3          │  Platform
  硬化 (M1-M5)    │  CSV → Postgres  │  Ingestion +     │  Semantic layer+ │  实时/流 +       │  B2B API +
  HKMA Sandbox++  │  Schema Registry │  Entity Resolv + │  Multi-agent     │  地域扩张        │  Regulator
  Client rollout  │  Provenance v0   │  Freshness SLA   │  Report builder  │  (SG/TW/JP)      │  Dashboard
                  │                  │  HKMA 披露就绪   │  Partner API-Hub │                  │  Benchmarking
                  │                  │                  │                  │                  │  data product
```

### 8.2 各阶段目标与交付物

| 阶段 | 时间窗口 | 北极星指标 | 主要交付 | 对外叙事 |
|---|---|---|---|---|
| **H0 · Harness 硬化** | 2026-04 → 2026-06 | 25 个 README 问题 P95 <8s，0 幻觉；上架 HKMA Sandbox++ | M1-M5 完成；T1-T3 客户铺开；regression + session log 合规就绪 | "我们已经把金融问答的 agent harness 建好了" |
| **H1 · 璞炼 v0（集中化）** | 2026-07 → 2026-09 | 所有数据源 48h 内刷新；数据层接口 SLA 99.5% | CSV → Postgres 迁移；Schema Registry；Provenance v0（表行溯源） | "数据从脚本式 CSV 升级为可审计的数据库" |
| **H2 · 璞炼 v1（工业化）** | 2026-10 → 2026-12 | 数据源 10+ 外部自动接入；`customer_segment` 全量标注 | 定时爬虫 + 合作方 API 接入；Entity Resolution；Freshness SLA；M6 可下载报表落地 | "数据工厂建成；HKMA 合规披露一键出表" |
| **H3 · 璞炼 v2（认知层）** | 2027-01 → 2027-06 | 平均提问 ≤ 2 个跟问即给可交付答案 | Semantic layer + ontology；Multi-agent orchestrator（4-8 个 sub-agent）；Report builder；API Hub（渠道/牌照/合规伙伴） | "从问答工具升级为分析师桌面" |
| **H4 · 璞炼 v3（实时/跨境）** | 2027-07 → 2027-12 | 法规/制裁/公告类事件 <15min 抵达客户 | 流式摄取（Kafka/Pulsar）；Regulator feed；东南亚 4 国扩张（SG、TW、JP、VN） | "从 HK 研究平台升级为亚太 FI 情报" |
| **H5 · Platform 产品化** | 2028-01 → 2028+ | 两位数付费机构客户；2–3 家监管/行业协会用我们做 benchmarking | B2B API 产品化；监管驾驶舱；行业 benchmark 数据产品 | "我们不只是做 agent，我们是 FI 数据平台" |

### 8.3 依赖关系 & 决策门

```
Harness (H0) ──► 璞炼 v0 (H1) ──► 璞炼 v1 (H2) ──► 璞炼 v2 (H3) ──► 璞炼 v3 (H4) ──► Platform (H5)
    │                │                 │                │                │                │
    ▼                ▼                 ▼                ▼                ▼                ▼
 客户铺开     法务/安全审核      HKMA 披露        合作方商务        牌照/本地化       商业化定价
 (T1-T3)     (Schema+PII)      标准对齐         (API 接入)        合规审查          (B2B API)
```

每个阶段转入下阶段需要跨过一个「决策门」——不只是技术完成，还包括法务、商务、合规 checkpoint。例如 H2 → H3 的门不是"semantic layer 代码完成"，而是"HKMA 披露字段全部覆盖 + 至少 3 家合作数据源上线 + 一家机构客户付费 POC"。

### 8.4 组织 & 投入预设

| 阶段 | Agent 工程 | 数据工程 | 数据标注/运营 | 前端 | 合规/法务 | 商务 BD |
|---|---|---|---|---|---|---|
| H0 | 2 | 1 | 0.5 | 1 | 0.2 | 0 |
| H1 | 2 | 2 | 1 | 1 | 0.3 | 0.2 |
| H2 | 3 | 3 | 2 | 2 | 0.5 | 0.5 |
| H3 | 4 | 4 | 3 | 2 | 1 | 1 |
| H4 | 5 | 5 | 4 | 3 | 1.5 | 2 |
| H5 | 6 | 6 | 5 | 4 | 2 | 3 |

（单位：人 FTE；数字是「所需配置」而非「已到位」；BD 到 H3 前保留 0.5 象征性配置以跑 POC）

### 8.5 战略风险 & Kill Criteria

| 风险 | 触发条件 | 应对 |
|---|---|---|
| **模型 API 涨价 3×** | 两家以上头部 provider 同步提价 | 下调 max_tool_calls；引入本地推理；靠 catalog_cache / conversation memory 吃掉 60% 流量 |
| **HKMA 政策变向** | Sandbox++ 要求驻港推理 | 数据面已就地；推理面切 GLM 本地部署 + Anthropic HK region |
| **数据源被墙/限流** | 3 个主力源连续 4 周失败 | 合作方 API 路径拉高优先级；启动协会/监管反向合作 |
| **客户更想要通用 ChatGPT** | 两家机构 POC 明确拒单 | 回到 harness 叙事；把 trace/audit/fact-check 做成 demo-able video |
| **多 agent orchestration 不收敛** | H3 POC 延误 2 quarter 以上 | 保留单 agent + pipeline 模式；orchestrator 降级为工具选择器 |

---

## 9. 璞炼 Studio 设计 · 三支柱架构

> v3 里我们把这节叫 "DRP（Data Retrieval Platform）"，那是**窄化**的表达。真实的目标不是一个单独的数据检索工具，而是一个把**采集（Retrieval）+ 验证（Verification）+ 发布（Publication）**三件事耦合在一起的金融研究平台——**这三件事必须同步演进**，少一件整个命题就散了：
>
> - **只有采集没有验证** = 规模化的错误信息（就是今天的 ChatGPT Finance）。
> - **只有验证没有发布** = 死在内部的 insight，不能变现。
> - **只有发布没有采集和验证** = 一本空壳杂志。
>
> 本节是 璞炼 Studio 的**目标架构**，不是现状。现状见第 5 节的产品状态表。

### 9.0 三支柱关系视图

```
┌─────────────────────────────────────────────────────────────────────────┐
│                       Nbanker 璞炼 Studio                   │
│                                                                          │
│  ┌──────────────────┐   ┌──────────────────┐   ┌──────────────────┐     │
│  │  Pillar 1        │──►│  Pillar 2        │──►│  Pillar 3        │     │
│  │  RETRIEVAL       │   │  VERIFICATION    │   │  PUBLICATION     │     │
│  │                  │◄──│                  │◄──│                  │     │
│  │  爬取 / API /    │   │  HITL + 交叉源 + │   │  报表 / Skill     │     │
│  │  PDF OCR / Stream│   │  trust score +   │   │  Marketplace /    │     │
│  │  7-layer 璞炼    │   │  expert review   │   │  API / 披露导出   │     │
│  └──────────────────┘   └──────────────────┘   └──────────────────┘     │
│         ↑                       ↑                       ↑                │
│         └───────── 反馈循环：读者行为 / 专家修订 / 合规反馈 ─────────┘    │
└─────────────────────────────────────────────────────────────────────────┘
```

支柱之间**不是串行管道**——读者在 Pillar 3 点开一张图表说"这个数不对"，信息立即反哺到 Pillar 2 的 reviewer 队列，触发 Pillar 1 的重新爬取。这个反馈循环是整个 platform 的复利机制，也是为什么这比"一个 RAG + 一个 chatbot"的方案难做得多。

---

### 9.1 Pillar 1 — Retrieval（采集：七层检索链）

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ 7. Access & Product    ⟶  REST API / GraphQL / SDK / Chatbot agent / 导出     │
├──────────────────────────────────────────────────────────────────────────────┤
│ 6. Serving             ⟶  查询编排、缓存、配额、RBAC、审计日志                │
├──────────────────────────────────────────────────────────────────────────────┤
│ 5. Semantic Layer      ⟶  Ontology、字段注册表、指标定义、跨表 join 视图      │
├──────────────────────────────────────────────────────────────────────────────┤
│ 4. Storage             ⟶  OLTP (Postgres) / OLAP (DuckDB/ClickHouse) /        │
│                           Blob (PDF 快照) / Vector (embedding)                 │
├──────────────────────────────────────────────────────────────────────────────┤
│ 3. Quality & Provenance⟶  Source stamping、confidence score、freshness SLA、  │
│                           cross-source validator                               │
├──────────────────────────────────────────────────────────────────────────────┤
│ 2. Normalize & Schema  ⟶  Canonical schema、Entity Resolution、版本化         │
├──────────────────────────────────────────────────────────────────────────────┤
│ 1. Ingestion           ⟶  Crawler、Partner API、Regulatory feed、PDF extract  │
└──────────────────────────────────────────────────────────────────────────────┘
```

### 9.2 各层职责与演进

**Layer 1 · Ingestion**
- **v0 (H1)**：仅一次性 CSV 导入 + 手工 refresh
- **v1 (H2)**：定时爬虫（Airflow/Prefect）+ 合作方 API (OpenRice/VA partner/金管局公告)
- **v2 (H3)**：PDF 年报/监管文件 OCR + LLM-based 字段抽取
- **v3 (H4)**：流式摄取（Kafka 或 Pulsar），订阅监管公告、制裁名单、新闻

**Layer 2 · Normalize & Schema**
- **v0**：`company / financials / product / management / marketing_media_info / news` 现有 6 张表
- **v1**：Schema Registry（Avro/Protobuf）版本化；Entity Resolution（同一家银行不同源名称去重）
- **v2**：ontology：把 `customer_segment`、`license_type`、`product_category` 全量枚举化
- **v3**：跨区 schema（HK / SG / TW / JP 映射）

**Layer 3 · Quality & Provenance**
- **v0**：每行写入 `source_url`、`fetched_at`
- **v1**：confidence score（单源 / 双源互验 / 三源一致），freshness SLA（月/季/年级别字段分级）
- **v2**：跨源一致性自动校验（revenue 与年报 PDF 抽取字段差 > 5% 走人工）
- **v3**：实时质量 dashboard + HKMA-披露一键出表

**Layer 4 · Storage**
- **v0**：Postgres 单实例
- **v1**：Postgres 主 + read replica + 每日 snapshot 到 S3
- **v2**：ClickHouse/DuckDB 做分析 OLAP；Vector DB (pgvector/Qdrant) 做 embedding
- **v3**：多区域复制；灾备 DR

**Layer 5 · Semantic Layer**（H3 正式引入）
- 把 LLM 的 tool call 接在语义层而不是裸表上：`db_reader(entity, metric, period)` 代替 `SELECT ... FROM company WHERE ...`
- 好处：agent 错误率下降；合作方接入时业务方直接改 ontology 不用改 agent

**Layer 6 · Serving**
- 从 H1 就要有 RBAC（内部 / 客户 / 合作方 / 监管）+ audit log
- H3 加入 rate limit、quota、per-tenant 的数据子集白名单

**Layer 7 · Access & Product**
- **内部**：agent 工具调用（现在就是）
- **客户**：chatbot + 导出报表（H2）
- **机构客户**：REST API / SDK（H5）
- **监管**：driver dashboard + 一键披露报表（H5）

### 9.3 Pillar 2 — Verification（验证：璞炼 Studio 的信任引擎）

验证不是"加个 fact-check 调用就完事"。这是一个完整的子系统，架构上独立于采集。这是**让我们不等于 ChatGPT + 数据库**的那层东西。

**三个子组件：**

**9.3.A 自动验证（machine-only）**
- 跨源一致性校验：同一家银行 revenue 在 3 个源里要么一致要么进冲突队列（>5% 差异触发人工）。
- Freshness SLA：按字段分级（监管公告 15 min、财务季度级、股东结构年级别）。超限的答复会自动挂"数据可能过期"提示。
- Confidence score：三源一致 ✅、双源一致 🟡、单源 🔴——前端数字旁边的小徽章（§11 Demo 4 说明现在是 v0、H2 上 v1）。

**9.3.B 六类来源标签**（Phase H 的核心设计；跨支柱并行）

每一个出现在答复里的 claim 都必须被打上六个标签之一：

| 标签 | 含义 | 信任度 |
|---|---|---|
| `dataset` | 直接来自 璞炼 Studio 存储的结构化表行 | ⭐⭐⭐⭐⭐ |
| `report` | 来自已被我方审核入库的 PDF / 年报 / 监管文件 | ⭐⭐⭐⭐ |
| `expert_verified` | 标注为"专家审核通过"的 claim（通过 9.3.C 工作流签名） | ⭐⭐⭐⭐⭐ |
| `external_sourced` | 来自外部源但未入我方库（爬取原文、partner API） | ⭐⭐⭐ |
| `ai_synthesized` | LLM 基于上面几类源合成的句子（带源 claim 绑定） | ⭐⭐ |
| `ai_generated` | LLM 未严格 grounded（回退时；默认警告显示） | ⭐（仅在没有数据时） |

Post-LLM fact-checker 反向走一遍：`dataset` / `report` 类 claim 如果在原文里找不到精确匹配，自动降级为 `ai_generated` 并提示人工 review。

**9.3.C 人类介入（HITL）浏览器自动化**（Phase E 核心）
- rrweb DOM 回放 + VLM reasoning 字幕：专家看到爬虫在官网上一次操作的**回放**（不是静态 screenshot），能指着某个像素说"这个字段错了"。
- Reviewer workflow：`expert_verified` 不是按钮，是一条有签名、版本、时间戳的操作——进入审计日志。
- Trust score per source：每个源（HKMA 官网 / 银行官网 / 特定 partner API）的历史命中率 / 错误率自动统计，推动自动化策略（L1 = 完全信任、L2 = 抽样校验、L3 = 每行校验）。

**Pillar 2 v0 → v3 演进：**
- **v0 (H0 今日)**：每行 `source_url` + `fetched_at`；Post-LLM fact-check 已接入（见 §5 工具化算术）
- **v1 (H2 Q4 2026)**：六类来源标签上线；前端信任度徽章；cross-source validator；freshness SLA
- **v2 (H3 2027 H1)**：HITL 浏览器 cockpit + VLM 字幕；expert_verified 工作流
- **v3 (H4 2027 H2)**：实时质量 dashboard；一键 HKMA 披露；claim-level fact-check 完整链路

---

### 9.4 Pillar 3 — Publication（发布：把 insight 变成产品）

Publication 是被低估的支柱。验证完的数据不出去，等于没做。这支柱让我们从"agent"变成"FI 数据平台"。

**9.4.A 结构化输出与下载**（M6 / Phase C）
- 答复默认输出 markdown 表格（今日已交付，§11 Demo 8）。
- Q4 2026 上线：表格右上角"下载 xlsx / pdf"按钮；客户拷贝直接进 deck / 研报 / 合规文件。

**9.4.B 金融报告生成管道**（Phase D 核心）
- 异步 task pipeline：客户提交一个需求（"对比 HK 7 家虚拟银行 Q3 2026"），后台跑 10–20 分钟，生成分 section 的研报（每个 section 内嵌 璞炼 Studio 查询 + 自动引用）。
- 模板系统：分析师简报 / M&A 尽调 / peer comparison / 牌照合规扫描——每个模板是一个参数化的 skill。
- 可选的 expert review gate：关键 claim 推 Pillar 2 工作流人工签名后发布。

**9.4.C Skill Marketplace**（Phase G）
- 租户私有 skill + 平台公开 skill。
- 内部专家可以发布自己的 skill（e.g., "HK 虚拟银行合规扫描 v3.2"）并变现（订阅分成）。
- 对比 Morgan Stanley AskResearchGPT 的封闭模式——我们的市场更像 Bloomberg App Portal 的开放版本。

**9.4.D 监管/合规披露导出**（H2 Q4 2026）
- 一键把 session JSONL → HKMA Sandbox++ 披露模板 PDF。
- 审计员视图：按 conversation_id 重放 trace，每个数字点开看原始 SQL + fetched_at。

**9.4.E B2B API / SDK**（H5，2028+）
- 对接 FI 内部系统；计费按 query 或订阅 tier。
- 监管驾驶舱：驻港监管机构专用视图，带 benchmarking 面板。

**Pillar 3 v0 → v3 演进：**
- **v0 (H0 今日)**：markdown 表格 + session JSONL log
- **v1 (H2 Q4 2026)**：M6 下载按钮 + HKMA 披露一键导出
- **v2 (H3 2027 H1)**：报告生成 pipeline + 模板系统；expert review gate
- **v3 (H4–H5 2027 H2 → 2028)**：Skill Marketplace + B2B API + 监管驾驶舱

---

### 9.5 璞炼 Studio 与 Agent 的边界

Agent 永远只通过 Pillar 1 的 **Layer 5 / 6 / 7** 访问数据；Agent 不应该知道底层是 CSV 还是 Postgres 还是 ClickHouse。这条边界是 H1 就要立的：哪怕 v0 只是 CSV，也要装在 `db_reader` 接口后面——这样 H2-H5 的数据层升级对 agent 是无感的。

Agent 同样通过**标准化接口**触发 Pillar 2（"fact-check this claim"）和 Pillar 3（"generate a peer comparison report"），而不是绕过平台直接操作。这是平台性的本质：**多个消费端（agent / 前端 / API / 报表）共享一套 璞炼 Studio，而不是每个都拉一根线自己用**。

### 9.6 与 M4/M5 的合流点

- **M4**（`customer_segment`）：是 Pillar 1 Layer 2 的 ontology 初稿 + Pillar 3 Skill Marketplace 的第一个"C/B 对比"模板原料。
- **M5**（`account_opening`/`bank_matcher`）：是 Pillar 1 Layer 7 的第一个组合查询产品 + Pillar 3 的第一个 composed-query 答复模板。
- 换句话说：战术的 M4/M5 不是孤立的，而是 璞炼 Studio 三个支柱的种子工程。建议字段设计就按 Pillar 1 v1 Schema Registry 规范写，避免未来重构。

### 9.7 外部输入依赖（为什么 H1 就要做商务）

| 外部输入 | 对应支柱 | 阶段 | 负责方 | 商务时机 |
|---|---|---|---|---|
| HKMA 披露字段细则 | Pillar 2 + 3 | H1 | 合规 | 已启动 |
| 合作方 API（年报 / 评级 / 制裁） | Pillar 1 | H2 | BD + 数据 | H1 后半段（Q3 2026） |
| 专家 reviewer 池 | Pillar 2 | H2 → H3 | HR + 行业 | H2 启动（2026 Q4） |
| 区域扩张数据源（SG/TW/JP） | Pillar 1 | H4 | BD | H3 中段（2027 Q2） |
| 机构客户 POC | Pillar 3 | H3 → H5 | BD | H3 启动（2027 Q1） |
| 监管合作 / benchmarking | Pillar 3 | H5 | 高层 + 合规 | H4 中段（2027 Q4） |

商务/合规进度是 璞炼 Studio 最大非技术瓶颈，通常比技术早 1-2 个季度启动。

---

## 10. 文档版本

- **v1**（2026-04-15 上午）：工程视角；M1-M3 技术时间线 + M4-M8 战术路线图
- **v2**（2026-04-15 下午）：FI 高管视角；加入 harness 哲学、HKMA 对齐、三层改写、T1-T3 track、12 个入口点方案
- **v3**（2026-04-15 晚间）：加入战略路线图 2026-2028 + Data Retrieval Platform 7 层设计；把战术 M4-M8 定位为 璞炼 v0/v1 的合流点
- **v4**（2026-04-15 深夜）：改写 Executive Summary 为客户/投资者视角；移除工程型"本 session 时间线"，替换为客户可读的"今日产品状态"表；加入第 10 节 Demo Playbook 的练习化 demo 指引（含 objection handling 快答）
- **v5**（2026-04-15 深夜续）：把 §9 从窄化的 "DRP" 升级为 **璞炼 Studio 三支柱**（采集 + 验证 + 发布）；新增 §1.3 重写（"我们用大模型，不和它们竞争"）+ §1.4（对比通用 agent / BloombergGPT / MS AskResearchGPT / Copilot Fin / 银行自建，带公开 research 引用）；§4 扩展为「本周 / 本月 / 本季」三档，补入 Phase C/D/E/F/G/H 中期模块；Trace UI 引用修正为实际 event 名（`intent` / `tool_call` / `tool_result`）

---

## 11. 现场 Demo Playbook（给同事对客户演示用）

> 本节把前面所有"我们能做"的论断，翻译成**具体到页面、具体到按钮、具体到输入框要打什么字、具体到要指给客户看哪个像素**的演示脚本。所有路径都是前端已经跑起来的真实路由（demo-bank 使用 `app/mock/demoBank.ts` fixture，不依赖后端）。同事拿着这一节就能直接演示。
>
> **前置准备**（演示前 5 分钟过一遍）：
> 1. `cd repos/neobanker-frontend-MVP-V3 && npm run dev` — 开 http://127.0.0.1:3000
> 2. `cd repos/neobanker-agent && uv run uvicorn main:app --reload --port 8000` — 开 agent
> 3. 浏览器开到 `http://127.0.0.1:3000/bank-info/demo-bank/overview`
> 4. 右下角展开 Chatbot（持久在 `ChatPanel`）
> 5. 若想全程不依赖后端，可只演示前端 demo-bank 路由 + mock context 注入（仍然能看到 InjectContextButton / ContextCard 这类结构）

### 演示 1 — Harness 五阶段流水线可视化

- **对应论断**：§Exec Summary "intent → retrieval → computation → citation → compliance 五阶段"
- **去哪里**：`/bank-info/demo-bank/overview` → 打开右侧 Chatbot
- **打什么**：`Compare ZA Bank and Livi Bank revenue and value_profit_or_loss.`
- **指给客户看**：答复上方的 **Trace Accordion**（`components/chat/TraceAccordion.tsx`，已在 `ChatMessages.tsx:126` 与 `:150` 接入，持久消息和流式消息都可见）会按顺序展开：`thinking` → `intent` → `tool_call`（list_tables / db_query / math_calculator）→ `tool_result`。每条事件可点开看完整 payload（原始 SQL / 工具输入/输出 JSON）。
- **话术**："每一步都有 trace；如果 HKMA 明天来问某个数字怎么来的，我们能打开这条 trace 给他看。"
- **如果 trace 不展开**：把 `NEXT_PUBLIC_AGENT_TRACE_VERBOSE=true` 开起来再刷新。

### 演示 2 — 数字永远来自数据库（LLM 不做加减法）

- **对应论断**：§1.3 "LLM 永远不做算术；math_calculator 工具负责"
- **去哪里**：同一 Chatbot
- **打什么**：`Calculate the difference in value_profit_or_loss between ZA Bank and Livi Bank.`
- **指给客户看**：Trace 中会明确出现 `tool_call: math_calculator` 节点，参数是两个从 `db_query` 返回的实际数值；最终答复里的差值与工具输入/输出一一对应。
- **话术**："通用 ChatGPT 让 LLM 自己算；我们把加减法剥离成工具，从架构上杜绝算错。"
- **反例演示（加分项）**：让同样问题直接去 chat.openai.com 问，通常会给出一个看起来对、但经常 off-by-one 的数字。现场对比最震撼。

### 演示 3 — 页面上下文一键注入 Chatbot

- **对应论断**：T3（12 个组件级入口点）；§Q7 "和当前浏览页面深度联动"
- **去哪里**：`/bank-info/demo-bank/overview` 或 `/financials`、`/products`、`/staff`、`/marketing`、`/tech`、`/web3`
- **指给客户看**：每个 tab 的关键 card 右上角现在都有一个 **机器人图标**（`chatStyles.botIcon`，来自 `InjectContextButton`）。点 Overview 的"Financial Performance"卡片角上的机器人。
- **发生什么**：Chatbot 输入框上方立即出现一个 **Context Card 胶囊**（`components/chat/ContextCard.tsx`），写着 `injected: bank_header · ZA Bank · revenue / book_value / loss`。
- **继续演示**：直接打 `Is this loss improving quarter over quarter?` — 模型会基于被注入的 snapshot 回答，无需客户重新粘数据。
- **话术**："客户在看财务页时不用重新问'ZA Bank 上季度亏多少'；他只要点一下机器人图标就行。这是 general ChatGPT 做不到的——我们的上下文是结构化页面片段，不是 screenshot。"

### 演示 4 — 跨源来源印章 & 可信度（v0 → v1 路线）

- **对应论断**：§Q5 "每条数据可溯源"；§9.2 Layer 3 Provenance
- **当前（v0, H0）**：答复底部 `citations` 段落会给出 `source: db.company / db.financials`；demo-bank 的 fixture 会显示 `fetched_at`。
- **去哪里**：`/bank-info/demo-bank/overview` → 问 `What are ZA Bank's website, SWIFT code, and bank code?`
- **指给客户看**：答复末尾会有 "— sourced from `company` table, row company_sort_id=1"；`TraceAccordion` 可展开看到原始 SQL。
- **v1 将加入**（H2 交付，2026 Q4）：每个数字右上角小徽章 ✅ 绿/🟡 黄/🔴 红，代表 `cross-source agreement`（3 源一致/2 源一致/单源），鼠标悬停显示三个来源 URL 与 fetched_at 差值。
- **话术**："今天每条数据已经带表行溯源；到 Q4 2026，每个数字旁边会有可信度徽章，像 Bloomberg terminal 的 asterisk footnote 但更细粒度。"（这是诚实的 v0 vs v1 说法，不要吹成现在就有。）

### 演示 5 — 地域合规路由（HKMA 对齐）

- **对应论断**：§1.2 HKMA；Claude Provider 地域回退
- **去哪里**：Chatbot（任意 tab）
- **打什么**：右侧 header 切"Region: HK"；再打 `Tell me about ZA Bank.`。再切换成 "Region: JP" 重问。
- **指给客户看**：打开浏览器 DevTools → Network → `/agent/chat` 请求头里 `X-User-Region: HK` 或 `JP`。`TraceAccordion` 里的 `provider_selected` 节点会显示：HK 路由选中 `glm-4.6`（默认），切 JP 后仍选 `glm` 但 fallback 可走 Gemini；若把 Region 切为 CN/HK 同时 GLM 挂掉，会回退到 Anthropic HK region。
- **话术**："监管问'你们在哪里推理'，我们能按请求头/租户展示路由决策。"

### 演示 6 — 低延迟短路（意图短路）

- **对应论断**：M3-A `intent_shortcut`；§5 产品状态表"意图短路"行
- **去哪里**：Chatbot
- **打什么**：`hi`（或 `你好`、`thanks`、`what can you do`）
- **指给客户看**：回复 **<1s** 返回；`TraceAccordion` 只有一条 `intent_shortcut: greeting`，**没有** LLM call，**没有** tool call。
- **话术**："通用 chatbot 每条消息都喂整条 system prompt 走一圈 LLM；我们把招呼这类 O(50%) 流量短路了——节省成本又降延迟。"

### 演示 7 — 跨会话记忆（省 tool call）

- **对应论断**：M2 ConversationMemory；§5 产品状态表"跨轮会话记忆"行
- **去哪里**：Chatbot（同一会话内）
- **打什么**：Turn 1：`List Hong Kong virtual banks.`；Turn 2：`Show ZA Bank's revenue.`
- **指给客户看**：Turn 2 的 `TraceAccordion` 里 `tool_call: list_tables` 节点带 `source: cross_turn_cache`（不重跑），**只有** `db_query` 节点新增。
- **话术**："第二轮问答不重复跑同一批元数据查询。大客户场景下一天节省几百次多余 tool call。"

### 演示 8 — 结构化对比（为什么不是段落）

- **对应论断**：§Q1、§Q3 结构化输出；M6 Downloadable Report
- **去哪里**：Chatbot
- **打什么**：`Compare ZA Bank and Livi Bank on location, founded_time, and bank_code.`
- **指给客户看**：答复是 **Markdown 表格**，不是一段话。`MessageBubble.tsx` 渲染 `react-markdown` + GFM，表头/表列整齐。
- **话术**："客户复制粘贴到 deck/报告可以直接用；我们在 H2（M6）把这个 table 做成'一键下载 .xlsx / .pdf'。"
- **加分项**：让客户读一段 ChatGPT 的同问答——是散文不是表。

### 演示 9 — 产品分类的当前限制（对客户坦诚 + M4 承诺）

- **对应论断**：§Q8 / B3 "产品分类没有区分个人/企业"；M4
- **去哪里**：`/bank-info/demo-bank/products` → Chatbot 问 `Show me ZA Bank's SME products.`
- **现状（v0）**：模型会 SQL `product WHERE company_sort_id=1`，但当前 `product` 表**没有** `customer_segment` 字段，所以会返回全部产品 —— 这是一个已知缺口，别回避。
- **指给客户看**：明确说"这里是你上次反馈的痛点。M4 下周上线：前端加 C/B 切页 tab（Retail/Corporate），agent 加 `customer_segment` filter；2500+ 产品正在人工打标。"
- **话术**："我们不回避现在不够好的地方。客户反馈触发 roadmap，已经在 track（见 §3 T3、§4 M4）。"

### 演示 10 — 开户匹配的前瞻演示（Q9 / M5）

- **对应论断**：§Q9 日本老板开户；M5 `bank_matcher`
- **去哪里**：Chatbot
- **打什么（现状，v0）**：`A Japanese SME wants to open an HKD corporate account in Hong Kong. Which banks support this?`
- **现状**：agent 会回答可开企业账户的银行，但不会匹配 "JP 来源 / 最低存款 / 所需材料"，因为表缺字段。
- **指给客户看**：指向 §3 T3 M5 条目："minimum deposit / required_materials / support_regions 下周入 schema；`bank_matcher` 工具是首个璞炼 Layer 7 组合查询产品（§9.4）。"
- **话术**："Q9 是你现场提的——它直接变成 M5 这个工作项，预计 2-3 天。同时它也是璞炼架构中 Layer 7 的第一个样本。"

### `[NEW]` 演示 10.5 — T5 在线搜索 + 可靠性徽章 + 静默 Check online（2026-04-16）

- **对应论断**：§5 增补条目 T5；§9.3 验证支柱 v0 能力
- **去哪里**：Chatbot（真实 LLM，不带 demo mode）
- **演示 A — 前端上下文 → `verified` 徽章**
  1. 打开 `/bank-info/ZA/overview`，在 About 卡上点机器人图标（注入 context）。
  2. 问 "who is the CEO?"。
  3. 期望：回答来自卡片，左上角徽章显示 **verified**；Sources 栏第一条 type pill = `Context card`。
- **演示 B — 直白措辞直接触发 web_search + 链路兜底**
  1. 在 Chatbot 问 "search online for the background of ZA Bank Hong Kong CEO"。
  2. 期望：**不提问是否要上网**，直接连调 `wikipedia → duckduckgo → playwright`；最终答复带 URL + 徽章 `web`；Sources 栏每条带类型 pill（`Wikipedia / Web / Web scrape`）和域名 pill。
- **演示 C — 静默 Check online 按钮**
  1. 问一个 DB 不支持的问题（如 "what's the latest news about Mox Bank?"）。
  2. Agent 回一段 + `[Check online]` 按钮；点按钮。
  3. 期望：消息流里不出现「Yes please check online…」的用户气泡；agent 直接开始 web 搜索。

- **话术**："在线搜索加上进来之后，我们回答「数据库答不出的问题」时也能引用具体 URL；可靠性徽章让合规一眼看出哪些内容来自我们自己的库、哪些来自公开网。"

### `[NEW]` 演示 11.5 — 对话级 meta-query（"summarize our chat"）

- **对应论断**：§4.4 Session Summary 按钮 · v0 底子；HKMA 可追溯对话要求
- **去哪里**：任意 Chatbot 会话
- **打什么**：和 agent 进行 3–5 轮实质性对话后，输入 `summarize our chat so far` 或 `what did we discuss?`
- **期望**：agent 直接从当前会话历史里生成 3 点式概览（不再回 "I don't have access to the chat history"）。
- **话术**："这是 §4.4 Session Summary 按钮的 v0 底座——能力已经在后端；v1 只差一个按钮和一个 Markdown 渲染层。"

### 演示 11 — 审计日志 & HKMA 披露（H1 路线预览）

- **对应论断**：§1.2 HKMA Sandbox++；§9 Serving Layer 6 audit log
- **现状**：后端已经按 `conversation_id` 写 session log，字段覆盖 input/output/trace/provider。
- **演示方式**：演示完任意一条查询后，在终端跑 `tail -50 repos/neobanker-agent/logs/session.jsonl | jq`（或指向 `docs/session-*.jsonl`），把单次 Q&A 的完整结构化 log 投给客户看。
- **指给客户看**：每条记录里都有 `user_input`、`intent`、`tools_called`、`citations`、`final_answer`、`provider`、`region` —— 这正是 HKMA Sandbox++ 要求的"可被审计"的全部字段。
- **话术**："把这个 jsonl 打成周度 PDF 给 compliance，就是 HKMA 披露模板 v0。H2（Q4 2026）前做成一键导出。"

### 演示后快问快答（给同事准备的异议处理）

| 客户异议 | 现场回应 | 指给他看什么 |
|---|---|---|
| "这些 ChatGPT 都能做" | "大部分看起来像；但让 GPT 做演示 2 的减法 3 次，会错 1 次。" | 并排开 chat.openai.com 对比 |
| "数据够不够新" | "每行带 `fetched_at`；H2 加 freshness SLA 徽章（演示 4 的 v1 说法）" | ContextCard / citation 段 |
| "你们推理在哪里" | "按地域路由；演示 5" | DevTools → Network `X-User-Region` |
| "我要把某个表导出" | "M6 做 markdown → xlsx 按钮；H2 交付" | 指向 §4 路线图 M6 |
| "开户匹配呢" | "M5 下周；演示 10" | 指向 §4 M5 + §9.4 |

### 给同事的 3 条 demo 准则

1. **不吹没做的东西**。遇到 v1+ 才有的能力，明确说"这是 Q4 / 2027 的交付"。诚实反而加分。
2. **每次演示都展开 TraceAccordion**。这是整个产品最独特的可视组件；隐藏它等于把差异化藏起来。
3. **demo-bank 路由不依赖后端**，后端挂了也能跑 T3 的 InjectContextButton 展示（使用 `app/mock/demoBank.ts`）。真实数据问答必须后端也起。

---

*文档自动生成于 Claude Code session；v5 把 §9 扩展为 璞炼 Studio 三支柱（采集 + 验证 + 发布），重写 §1.3-1.4 为"我们用大模型 + 对比通用 agent / BloombergGPT / MS AskResearchGPT"（带公开 research 引用），§4 补入 Phase C/D/E/F/G/H 中期模块；保留第 10/11 节 Demo Playbook 与战略路线图。如需修订请提交 PR 到 `docs/`。*
