# 每日午间 AI 小课堂 · 进阶学习主线与进度

> 节奏：每日午间 1 期，每期 1 个深水区核心知识点（400–650 字，2–3 分钟读完）。
> 难度定位：跳过 101 入门概念，直接面向资深研发/团队负责人视角，聚焦架构设计、协议细节、底层机制、踩坑与工程取舍。
> 聚焦方向：Agent 前端与桌面端架构、Agent 内部引擎、二方/三方 Agent 集成与 ADE、Browser Use、Computer Use、Personal Agent。

## 知识主线规划

### 模块一：Agent 协议层与前后端/桌面端架构
- [x] L02：增量事件流协议与前端状态收敛——Text / Thinking / 部分 JSON Tool Call / 审批挂起的统一确定性状态机（AG-UI / Responses / ACP 取舍）
- [x] L03：Prefix Cache 命中率工程——多轮 Tool Loop 中动态工具注册、历史压缩与缓存锚点设计，如何避免隐性击穿 KV Cache
- [x] L04：长任务断点续跑与幂等性——Tool 执行中途崩溃或网络重连时的 WAL / Checkpoint 状态机与副作用防护
- [x] L05：桌面端 Agent 进程拓扑——Local Daemon + Webview vs 云端沙箱，IPC 吞吐、本地终端/文件桥接与断网降级

### 模块二：二方/三方 Agent 集成、MCP 与 ADE 工具链
- [x] L06：MCP 生产级踩坑——Tool Bloat（工具爆炸）下的动态发现/延迟加载，以及 Schema 设计对 Tool Call 准确率的真实影响
- [x] L07：二方/三方异构 Agent 接入（A2A / 委派编排）——上下文裁剪边界、流式事件透传、鉴权隔离与分布式 Trace 归因
- [x] L08：ADE（Agent Development Environment）核心设计——Trajectory 回放、确定性 Tool Mock 层与 Prompt/策略 Diff 调试
- [x] L09：Human-in-the-Loop 审批流与策略引擎——同步阻塞 vs 异步挂起、批量审批聚合、以及基于分类器的动态风险分级

### 模块三：Agent 内部上下文与执行引擎
- [x] L10：Rolling Compaction 与工作记忆分层——压缩时机、不可丢弃锚点（路径/ID/报错）与防止多轮摘要后的“信息漂移”
- [x] L11：Structured Output 与 Grammar-Constrained Decoding——强约束 Schema 对推理质量的隐性伤害及工程规避方式
- [x] L12：子 Agent 编排与 Cancellation 传播——上下文隔离 vs 共享的决策边界、并发子任务收敛与用户中断时的全链路级联取消

### 模块四：Browser Use 深度工程
- [ ] L13：AXTree / DOM 剪枝与 Set-of-Mark（SoM）混合定位——把复杂网页压进几千 Token 且保留 Shadow DOM / iframe 交互语义
- [ ] L14：现代 SPA 动态页面稳定性工程——为什么 Network Idle 不可靠、DOM Mutation 静默检测、动作后状态 Diff 与自愈重试
- [ ] L15：浏览器会话持久化与人机接管（Takeover）——CDP 特征泄露与风控、Profile 隔离、凭证安全填充与无感交接

### 模块五：Computer Use 深度工程
- [ ] L16：GUI Grounding 与 Action Loop 延迟拆解——单步 2–4 秒瓶颈在哪、截图压缩/区域裁剪与多步动作合并优化
- [ ] L17：跨平台坐标与 DPI/多屏漂移——macOS Retina Logical Pixel vs Windows Per-Monitor DPI 与坐标映射校准
- [ ] L18：OS 无障碍树（macOS AX / Windows UIA）与视觉融合——Hybrid Grounding 的路由策略、性能开销与降级链
- [ ] L19：桌面级执行安全与物理急停（Kill Switch）——应用边界、焦点劫持防护、人工键鼠抢占检测与可审计回放

### 模块六：Personal Agent 长期演进、安全与评测
- [ ] L20：长期记忆架构（Episodic / Semantic / Procedural）——写入阈值、时间版本冲突消解与防“记忆中毒”
- [ ] L21：事件驱动与主动性（Proactivity）——常驻 Actor 的并发重入控制（后台 Routine 与用户实时输入冲突时的排队/合并）
- [ ] L22：Indirect Prompt Injection 防御体系——数据与指令边界、Capability 最小权限与外发/破坏性动作二次校验
- [ ] L23：Agent 评测与线上可观测——非确定性任务的 Pass@k / Trajectory 评估、工具调用归因与防改版退化

## 已讲记录

| 日期 | 期数 | 编号 | 主题 | 要点摘要 |
| --- | --- | --- | --- | --- |
| 2026-12-23 | 第 1 期 | L01 | LLM 的本质：无状态的“下一个 Token 预测器” | （用户反馈偏浅，已自 L02 起全面拉深至架构、协议与工程深水区） |
| 2026-12-23 | 第 2 期 | L02 | Agent 增量事件流协议与前端确定性状态机 | 用带 seq 的 Block 生命周期事件归一多模型/异构 Agent 协议；rawArgs 与派生渲染解耦；last_seq + Snapshot 保证断线/审批挂起后确定性收敛；高频流按帧合批渲染、按块节流落盘。 |
| 2026-12-24 | 第 3 期 | L03 | Prefix Cache 命中率工程与 KV Cache 防击穿 | 拆解 Tools→System→Messages 严格前缀匹配机制；定位动态改 tools、System 夹带易变状态、逐轮滑窗裁剪三大隐性击穿源；给出按稳定度分层+尾部注入、元工具延迟加载、低频批量 Compaction 三条工程取舍。 |
| 2026-12-25 | 第 4 期 | L04 | 长任务断点续跑与幂等性（WAL / Checkpoint 与副作用防护） | 拆解崩溃空窗期导致重复副作用与孤儿 tool_use 问题；提出 PENDING→DISPATCHED→EXECUTED→COMMITTED 两阶段 WAL 状态机；给出按副作用三级分类（pure_read/idempotent_write/non_idempotent）与对账、Step 级快照闭合、长耗时 Tool 异步 job_id 解耦三条工程取舍。 |
| 2026-12-26 | 第 5 期 | L05 | 桌面端 Agent 进程拓扑：Local Daemon + Webview 与云端沙箱的边界 | 拆解把 Loop、PTY 和 Webview 放进同一进程导致的界面卡顿与误杀；对比本地守护进程与云端沙箱的执行边界；给出执行面与视图分离、IPC 合批与背压、本地能力桥接与断网降级三条取舍。 |
| 2026-12-27 | 第 6 期 | L06 | MCP 生产级踩坑：工具爆炸下的动态发现与 Schema 工程 | 拆解 MCP 工具爆炸导致的选型准确率塌陷与 Prefix Cache 击穿，分析嵌套/oneOf Schema 对解码的影响；给出元工具延迟加载、宿主/网关层意图收敛、Schema 扁平化与返回体裁剪三条工程取舍。 |
| 2026-12-28 | 第 7 期 | L07 | 二方/三方异构 Agent 接入：A2A 委派边界、事件透传与 Trace 归因 | 拆解将异构 Agent 封装为同步 Tool 或全量透传历史的痛点，基于 A2A 异步 Task 状态机分析控制面、数据流面与信任面；给出最小任务简报+Artifact 回写、Adapter 事件归一与 input-required 挂起契约、OBO 窄权限下推与 Trace/预算穿透三条工程取舍。 |
| 2026-12-29 | 第 8 期 | L08 | ADE 核心设计：Trajectory 回放、确定性 Tool Mock 与策略 Diff 调试 | 拆解传统断点/日志在多轮非确定性 Agent 调试中失灵的根因，提出不可变 Trajectory 账本、Record-Replay 拦截层与 Fork & Diff 工作台三层架构；给出按副作用分级 Mock、Step 级 Time-Travel Fork 聚焦首个分叉点、线上 Trace 一键沉淀为回归集三条工程取舍。 |
| 2026-12-30 | 第 9 期 | L09 | Human-in-the-Loop 审批流与策略引擎：异步挂起、动态分级与防疲劳设计 | 拆解同步阻塞与静态黑名单引发的 Worker 占死、连环弹窗与审批疲劳，提出策略决策点（PDP）+ 异步挂起状态机；给出异步挂起与参数哈希防 TOCTOU、L1 规则/AST→L2 轻量分类器→L3 人工审批三层动态分级、按 Turn 批量聚合与窄作用域临时租约三条工程取舍。 |
| 2026-12-31 | 第 10 期 | L10 | Rolling Compaction 与工作记忆分层：压缩时机、硬锚点与防信息漂移 | 拆解滑窗截断击穿 Prefix Cache 与多轮自由摘要导致信息漂移的根因，提出不可变账本上的四层工作记忆投影模型；给出双水位线批量压缩与 Turn 边界对齐、硬锚点结构化抽取防递归失真、大载荷外部化句柄回查三条工程取舍。 |
| 2027-01-01 | 第 11 期 | L11 | Structured Output 与 Grammar-Constrained Decoding：强约束如何隐性伤推理及工程规避 | 拆解 GCD 词表掩码机制引发过早承诺、BPE 分词错位与动态 Schema 缓存击穿的根因；给出推理与格式化解耦/字段顺序设计、解码器只保语法骨架+应用层后置校验、动态候选集退出 enum 保 Grammar Cache 三条工程取舍。 |
| 2027-01-02 | 第 12 期 | L12 | 子 Agent 编排与 Cancellation 传播：上下文隔离边界、并发收敛与防“幽灵执行” | 拆解多子 Agent 上下文共享失控与取消信号断链导致的“幽灵执行”根因，提出结构化并发取消树与 Drain 收敛机制；给出最小简报+只读句柄与只读前缀复用、取消语义与宽限期保护非幂等副作用、扇出分级收敛与全局预算穿透三条工程取舍。 |
