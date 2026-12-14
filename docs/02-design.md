# 企业 IT 排障平台设计基线 v0.1
以下为目标架构，实际支持范围见 README 和验收记录。首批假设单组织、固定试验应用、中文用户。企业规模、数据驻留、审批层级和 SLA 待确认。

## 需求、权限及验收
|职责|允许|禁止|验收依据|
|---|---|---|---|
|员工|本人报修、同意限时采集、复现、撤销、确认|跨人读取、批准变更|未知软件可提交，撤销后无新任务|
|支持工程师|所属队列调查、调整假设、接管|直接修改设备|每个结论有证据 ID，缺证据转人工|
|知识管理员|审核脱敏案例、发布及撤回版本|把推断直接标为已验证|失效、未核验、环境不符均不得直答|
|终端或后台管理员|仅本域签批具体差异|跨域审批或自行执行|篡改、超时、漂移、重放全部拒绝|
|执行服务|凭一次性票据执行单一动作|扩权、任意命令|重试无重复副作用，结果可对账|
|审计员|按范围查事件和决策|编辑原始记录|异地只追加副本可校验|
|模型|建议假设、只读工具、复现步骤|持有密钥、批准、直接调用修改接口|恶意网页、日志、模型输出均无法扩大工具集|

故障分类采用故障、配置、权限、正常策略、操作错误、安全事件、未定。正常拦截解释规则并给合规路径，权限申请走业务流程，可疑事件保全证据并转安全团队。未知软件先确认版本、故障时间和可重复动作，最小化查询进程和系统事件，再申请厂商插件。时间接近仅支持相关性。原业务请求成功、负向安全用例仍被拒、用户确认三者合并验收变更。失败记录原尝试并重新调查。

建议试点门槛（尚未压测）为 100 活跃会话下受理 p95 < 2 秒，排除模型和人工等待，任务投递 p95 < 5 秒，端空闲 CPU < 1%，内存 < 100 MB，月可用性 99.9%，RPO 15 分钟、RTO 2 小时。所有越权测试零放行。每类至少 20 个独立标注样本，直答准确率 ≥ 98%，无证据定因零容忍，另报覆盖率、误修率、复开率与人工耗时。原始日志默认不保存，脱敏证据拟留 14 天、审计 180 天，须经企业法务确认，备份及索引同步过期。

## 七张设计图
### 总体架构
```mermaid
flowchart TD
 U[报修与管理台] --> G[身份网关]
 G --> S[调查会话服务]
 S --> K[知识和案例]
 S --> A[推理服务]
 S --> W[持久化流程]
 W --> P[策略及审批]
 P --> T[终端任务代理]
 P --> C[后台连接器]
 T --> E[证据库]
 C --> E
 E --> S
```
### 组件依赖
```mermaid
flowchart TD
 F[FastAPI] --> DB[(PostgreSQL)]
 F --> O[事务发件箱]
 O --> T[Temporal]
 T --> L[LangGraph 调查节点]
 L --> M[模型适配器]
 L --> R[混合检索]
 R --> DB
 T --> X[执行网关]
 X --> P[OPA]
 X --> V[凭据库]
 X --> J[只追加审计]
```
### 排障流程
```mermaid
flowchart TD
 I[用户报修] --> K{知识命中}
 K -->|精确低风险| D[给出步骤]
 K -->|相似或未知| A[评估证据缺口]
 A --> B[端侧复现或后台查询]
 B --> C{可定因}
 C -->|证据不足| H[补采或人工接管]
 H --> A
 C -->|正常策略| N[解释并转业务申请]
 C -->|变更| R[审批和执行]
 R --> V{复测及用户确认}
 D --> V
 V -->|失败| A
 V -->|通过| Z[案例待审]
```
### 终端通信
```mermaid
sequenceDiagram
 participant U as 用户
 participant E as 助手
 participant S as 会话服务
 participant P as 策略服务
 U->>S: 报修并取得短码
 E->>S: 设备证明和一次性绑定
 S->>P: 校验范围与同意
 P-->>S: 限时授权
 E->>S: 领取租约
 S-->>E: 签名任务及采集上限
 E->>E: 记录前置状态并启动监听
 E->>U: 提示限定复现动作
 U-->>E: 操作结果或取消
 E->>E: 后置采样并停止监听
 E->>S: 分批上传序号和摘要
 S-->>E: 确认连续序号
 E->>E: 清理已确认缓存
```
### 知识匹配
```mermaid
flowchart TD
 I[提取产品版本环境错误码] --> A[租户与文档权限过滤]
 A --> K[关键词与错误码召回]
 A --> V[向量召回]
 K --> R[合并排序]
 V --> R
 R --> B{版本环境特征前提全部满足}
 B -->|否| C[仅参考诊断方法]
 B -->|是| D{审核有效且低风险且无冲突}
 D -->|是| E[附来源直答]
 D -->|否| C
 C --> F[无候选时动态调查]
```
### 管理平台变更
```mermaid
flowchart TD
 Q[只读查询及版本戳] --> D[生成差异和逆操作]
 D --> A{目标域管理员签批}
 A -->|拒绝| H[人工处理]
 A -->|同意| C{策略、有效期和版本复核}
 C -->|不符| Q
 C -->|符合| W[一次性写凭据及条件更新]
 W --> T{业务及负向复测}
 T -->|通过| U[等待用户]
 T -->|失败| R[冻结后续写入]
 R --> B{逆操作已获授权且无漂移}
 B -->|是| Z[回滚再验证]
 B -->|否| H
```
### AI 诊断状态机
```mermaid
stateDiagram-v2
 [*] --> Retrieve
 Retrieve --> Confirm: 直答
 Retrieve --> Hypothesize: 其他
 Hypothesize --> Collect: 有证据缺口
 Collect --> Evaluate
 Evaluate --> Hypothesize: 反证
 Evaluate --> Human: 超预算或安全事件
 Evaluate --> Approval: 有证据的变更
 Approval --> Human: 拒绝或超时
 Approval --> Execute: 复核通过
 Execute --> Verify
 Verify --> Confirm: 双测通过
 Verify --> Hypothesize: 未解决
 Confirm --> Hypothesize: 用户否认
 Confirm --> Review: 用户确认
 Human --> Hypothesize: 恢复
 Review --> [*]
```

## 生产数据模型与事务
表均带 tenant_id、UUID、created_at。所有外键含租户，行级策略和请求身份双校验。
|实体|关键字段与约束|
|---|---|
|subjects / grants / devices|OIDC sub、域、角色、到期、证书指纹、平台版本、吊销时间|
|sessions / events|owner、设备、描述、状态、rev、接管人。事件唯一(session,seq)，索引(tenant,state,updated_at)|
|hypotheses / evidence / links|分类、支持或反驳、来源、采集起止、时钟偏移、接收时间、摘要、脱敏级别、对象引用、到期日。结论引用同会话证据|
|tasks / batches / outbox|能力、输入散列、租约、尝试次数、截止、取消标记。唯一(task,seq)，发件箱与状态同事务|
|plans / approvals / executions|不可变规范 JSON、摘要、前置版本、逆操作、审批人及域、过期、消费时间、外部请求 ID、复测。执行键唯一|
|documents / revisions / cases / skills|类型、来源、ACL、版本范围、OS、错误码、证据指纹、风险、有效期、审核、测试集、失败记录、撤回。全文索引及可选向量索引|
|connectors / audit|域、能力声明、凭据引用、策略版本、调用结果、主体、前后散列、关联 ID|

事件追加和状态推进以 rev 比较更新。提交后由发件箱异步投递。外部写入超时先读回并核对请求 ID，未知结果冻结，禁止盲重试。租约失效只自动重派只读任务。人工接管递增代次并撤销未消费任务。模型最多三轮无新增证据后转人工。模型仅见结构化摘要，引用 ID 须存在且支持相应断言，独立验证器有否决权。

## 生产接口约定
HTTPS JSON，OIDC 用户与 mTLS 设备分离。POST 带 Idempotency-Key，更新带 If-Match。401 身份失败、403 范围错误、409 冲突、410 过期、422 参数、429 限流。错误体含 code、trace_id、retryable。列表按游标分页。
|路径|方法、输入 → 输出|
|---|---|
|/v1/sessions|POST description, context → id, rev, route|
|/v1/sessions/{id}/events|GET after → SSE seq, kind, evidence_refs|
|/v1/sessions/{id}/decisions|POST consent / cancel / takeover / confirm, rev → state|
|/v1/enroll|POST short_code, csr, device_attestation → short_lived_cert|
|/v1/tasks/lease|POST capabilities, cursor → envelope 或 204|
|/v1/tasks/{id}/batches|POST seq, phase, digest, records → ack_seq|
|/v1/plans/{id}/approvals|POST digest, decision, reason, expires_at → grant_id|
|/v1/executions|POST grant_id, plan_digest → 202 execution_id，仅执行服务|
|/v1/cases/{id}/reviews|POST revision, decision, expiry → published_revision|
|/v1/connectors/{id}/queries|POST template, typed_params, session → evidence_ids|

终端只出站长轮询，断线指数退避加抖动，最大 60 秒。信封示例：
```json
{"v":1,"session":"s1","device":"d1","task":"t1","generation":2,"capability":"events.count@1","args":{"source":"Application","seconds":30},"nonce":"unique","deadline":"2026-12-14T08:00:00Z","limits":{"bytes":65536,"rows":100},"policy_rev":4,"signature":"detached"}
```
签名覆盖除签名外规范化全体字段。设备检查证书、目标、代次、过期和本地允许列表。阶段 before/during/after，批次携带单调时间与 UTC。加密暂存仅保留未确认批次，撤销立即停止。临时模式退出销毁短证书，常驻服务与交互桌面按用户 SID 隔离。

插件清单包含 id、semver、平台、读取或修改、参数和输出 JSON Schema、最小权限、数据类别、允许资源、超时、内存、签名。接口 probe(ctx) → capabilities，collect(ctx,args,cancel) → Evidence 流，plan(snapshot) → diff，apply(grant,etag) → receipt，verify(receipt) → checks，rollback 独立签批。未知字段拒绝。动态任务仅可组合预审谓词和投影，限制表、列、路径和操作数，禁止原始 SQL、脚本、外部 URL。Windows Job Object 限资源，低权令牌与出站隔离另行实施。插件更新走签名、兼容测试、灰度及撤回。

## 部署与决策
企业内网入口反向代理 → 无状态 API 双实例 → PostgreSQL 主备及加密对象库。独立执行区按域放置只读与写入 worker，密钥库发短凭据。模型区默认断外网，审计流送独立只追加存储。证书轮换、备份恢复演练和紧急停写开关上线前必验。浏览器方案仅适用于允许自动化的只读页面，MFA 转人工。

- 试验用 SQLite 单进程、显式状态机、HTTP 拉取。多节点改 PostgreSQL 加发件箱。Redis Streams 需自行实现审批定时器和重放，Temporal 在跨天和多执行器时引入。LangGraph 仅做调查子图，业务状态由流程层唯一持有。
- 小规模先结构化字段、中文分词和错误码，必要时 pgvector 补召回。案例与官方文档冲突转人工。证据查询压测超标后引入 OpenSearch 和 Fluent Bit。
- Windows 正式助手优先 Rust/Tokio 与 windows-rs，ETW 和事件日志分开验证。Tauri 仅做交互，服务不加载网页。Python 用于先验证协议。React/TS 在多队列与实时订阅阶段引入。
- 后台顺序为官方 API、同权限的 MCP、固定浏览器流程。需提供非生产租户、版本、接口文档、字段字典、只读范围、测试身份、审计与回滚约定。禁止在聊天里交付生产凭据。

## 建设计划（按依赖估算，非已完成进度）
1. 第 1–2 周，平台与 QA 完成单机垂直切片和负例。目录 server、agent、connector、policy、tests、docs。冻结契约。
2. 第 3–5 周，身份和数据团队实现 tenant、OIDC、数据库迁移、策略服务、审计和恢复演练。以跨租户拒绝和重放测试为出口。
3. 第 6–9 周，终端团队完成 Windows 签名安装包、常驻服务、弹窗、ETW、osquery、断网与卸载测试。在一次性 Windows VM 快照测试 Office、打印、VPN。
4. 第 10–12 周，AI 团队接私有模型、混合检索、知识审核和 Skill 回放。用未知应用、误导日志和相反证据盲测。
5. 第 13–16 周，连接器团队逐域接测试后台，先 DLP 和 AD 只读，再单目标低风险写。校验 403、429、超时、重复回执、配置漂移和逆操作。
6. 第 17–18 周，安全与运维完成渗透评估、数据删除、灾备、负载、停写演练及小范围自愿试点。任一越权或未授权外传即停止。实际工期取决于接口和团队规模。
