# 企业终端排障选型核查 · 2026-12-14
首选复用采集、策略和流程基础设施。用户复现、证据归因、审批与原故障复测由同一个会话协调。调查中未验证有单一产品能覆盖所有环节。

下表每行链接分别指向仓库、GitHub 按 committer-date 倒序搜索返回的首条提交（UTC，可能是自动更新）、Releases 首屏样本。Star 为页面缓存约数，页面时间不完全一致。版本用于追溯，非安装锁版。安全列仅指仓库 Security policy 链接。最后一列是拟接入方式与约束，非上游默认保证。直接集成指用公开接口，不表示已部署。许可证为仓库标识初筛，打包前按锁定提交复核依赖、商业功能和分发义务。

|项目|Star|近期提交|发布样本|许可|安全|决策|架构、扩展与风险|
|---|---:|---|---|---|---|---|---|
|[langchain-ai/langgraph](https://github.com/langchain-ai/langgraph)|46.3k|[2026-12-13 · 5bb7f06](https://github.com/langchain-ai/langgraph/commit/5bb7f06ed48dbf032e1d072de27cbcf4f2c6d5a1)|[langgraph==1.3.3](https://github.com/langchain-ai/langgraph/releases)|MIT|见入口|二次开发|图节点管理假设和中断，按会话保存检查点。恢复会重进节点，写操作移至独立幂等执行器|
|[HolmesGPT/holmesgpt](https://github.com/HolmesGPT/holmesgpt)|4.1k|[2026-12-09 · e698d4d](https://github.com/HolmesGPT/holmesgpt/commit/e698d4df1680101ac3c917d21a92db05330745d0)|[0.49.0](https://github.com/HolmesGPT/holmesgpt/releases)|Apache-2.0|见入口|源码借鉴|工具集和调查循环适合服务侧告警。桌面复现缺失，限制每轮证据与查询成本|
|[OpenInterpreter/open-interpreter](https://github.com/OpenInterpreter/open-interpreter)|69.1k|[2026-12-14 · 5c66f2a](https://github.com/openinterpreter/openinterpreter/commit/5c66f2a5c7594fe37242ea9ff2f9d55a63d14719)|[Open Interpreter 0.0.71](https://github.com/OpenInterpreter/open-interpreter/releases)|Apache-2.0|见入口|不建议采用|交互代码执行边界过宽，不能把终端解释器交给模型。仓库已重定向|
|[openai/codex](https://github.com/openai/codex)|138k|[2026-12-14 · 8b7448b](https://github.com/openai/codex/commit/8b7448bd1489ccff187abb4d59a35809f9fd020d)|[0.177.4](https://github.com/openai/codex/releases)|Apache-2.0|见入口|源码借鉴|参考工具审批和沙箱交互，限研发辅助，无需在员工机分发开发代理|
|[Velocidex/velociraptor](https://github.com/Velocidex/velociraptor)|4.6k|[2026-12-14 · f00e754](https://github.com/Velocidex/velociraptor/commit/f00e754ba6ffce16fe5ac25a486e69c043e7a9ee)|[Release 0.77.4](https://github.com/Velocidex/velociraptor/releases)|AGPLv3 待逐文件复核|见入口|二次开发|已有部署才接服务端 Artifact 接口，VQL 模板由管理员维护，禁用自由查询和响应类权限|
|[osquery/osquery](https://github.com/osquery/osquery)|23.9k|[2026-12-14 · 37ceb55](https://github.com/osquery/osquery/commit/37ceb5501a0e103a6eb87dcf3f944342a36654c0)|[5.25.0](https://github.com/osquery/osquery/releases)|Apache/GPL 等多许可|见入口|直接集成|本地 SQL 表提供跨平台清单，固定列与行数，禁扩展加载。事件捕获另做 Windows 验证|
|[Ylianst/MeshCentral](https://github.com/Ylianst/MeshCentral)|7.9k|[2026-12-13 · 5d02371](https://github.com/Ylianst/MeshCentral/commit/5d02371852252a9c07f692beb549c729cb927199)|[1.3.2](https://github.com/Ylianst/MeshCentral/releases)|Apache-2.0|见入口|不建议采用|远控会话权限超出定向复现，若已有独立服务仅人工转接，单独征得同意|
|[fluent/fluent-bit](https://github.com/fluent/fluent-bit)|8.2k|[2026-12-13 · 11b1abf](https://github.com/fluent/fluent-bit/commit/11b1abf9ce8eb925d648fd9f78ab688f18750592)|[首屏实验 SDK，核心版待核](https://github.com/fluent/fluent-bit/releases)|Apache-2.0|见入口|直接集成|输入过滤输出管道适合常驻端。先过滤再缓存，离线队列限额，临时端不用|
|[opensearch-project/OpenSearch](https://github.com/opensearch-project/OpenSearch)|14.1k|[2026-12-13 · 243f73a](https://github.com/opensearch-project/OpenSearch/commit/243f73af189c5d94635f9e6327519898da4bf397)|[3.10.1](https://github.com/opensearch-project/OpenSearch/releases)|Apache-2.0|见入口|直接集成|按租户索引脱敏事件，细粒度访问加保留策略。索引可重建，不承担审批事务|
|[microsoft/playwright](https://github.com/microsoft/playwright)|102k|[2026-12-12 · dcbcc87](https://github.com/microsoft/playwright/commit/dcbcc870499b8c4f05da35d9a52cc9c930cc5b7a)|[v1.66.0](https://github.com/microsoft/playwright/releases)|Apache-2.0|见入口|直接集成|无 API 时运行隔离浏览器和固定定位器，只读账号，页面漂移停机，禁止模型点击|
|[temporalio/temporal](https://github.com/temporalio/temporal)|25.1k|[2026-12-14 · 44b33f5](https://github.com/temporalio/temporal/commit/44b33f5d6b6c659b613fb0ad38b8c49b3ea83748)|[v1.30.10](https://github.com/temporalio/temporal/releases)|MIT|未见入口|直接集成|工作流等待信号，Activity 承载外部调用。长任务恢复仍需幂等键，单机版暂缓|
|[open-policy-agent/opa](https://github.com/open-policy-agent/opa)|12.6k|[2026-12-11 · 2a9196d](https://github.com/open-policy-agent/opa/commit/2a9196d117a0e4aca67eb4866dbda2cd445e19ee)|[v1.23.2](https://github.com/open-policy-agent/opa/releases)|Apache-2.0|见入口|直接集成|Rego 对主体目标和动作决策。策略包验签、拒绝默认、服务不可达停写|
|[glpi-project/glpi](https://github.com/glpi-project/glpi)|6.7k|[2026-12-11 · 324505b](https://github.com/glpi-project/glpi/commit/324505b8d443912350150be796ff6df7cd05c986)|[12.0.3](https://github.com/glpi-project/glpi/releases)|GPL-3.0|见入口|直接集成|已有工单资产通过 API 映射外部 ID，专用权限，冲突时保留双方时间线，不复制插件代码|
|[langgenius/dify](https://github.com/langgenius/dify)|163k|[2026-12-14 · c55bbbb](https://github.com/langgenius/dify/commit/c55bbbb69b7670215de798a698dac04393b32e85)|[v1.21.0](https://github.com/langgenius/dify/releases)|Dify 附加条款|见入口|不建议采用|与自建流程及检索重复，附加许可条款需评审，插件增加凭据管理面|
|[1Panel-dev/MaxKB](https://github.com/1Panel-dev/MaxKB)|23.3k|[2026-12-14 · c76c989](https://github.com/1Panel-dev/MaxKB/commit/c76c989bae010d35aa79e10cd3a65453ba4d75e1)|[V3.0.0](https://github.com/1Panel-dev/MaxKB/releases)|GPL-3.0|见入口|不建议采用|问答应用和文档库可独立试用，无法单独承担审批事务，需另验分库权限|
|[infiniflow/ragflow](https://github.com/infiniflow/ragflow)|95.5k|[2026-12-14 · 6a48fce](https://github.com/infiniflow/ragflow/commit/6a48fce7b586772289819af7f517f45738ca4644)|[nightly 另列 v1.1.0](https://github.com/infiniflow/ragflow/releases)|Apache-2.0|未见入口|二次开发|复杂 PDF 解析和分块可独立服务化，解析器隔离，检索先做 ACL，再用数据库校验版本|
|[microsoft/AIOpsLab](https://github.com/microsoft/AIOpsLab)|1.1k|[2026-10-20 · 576c3f0](https://github.com/microsoft/AIOpsLab/commit/576c3f080c7ae2459a972afd4a2f8d5f01828430)|[无 Release](https://github.com/microsoft/AIOpsLab/releases)|MIT|见入口|源码借鉴|复用故障注入与观测分离思路，微服务实验不代表 Windows 实机，禁止生产注入|
|[itbench-hub/ITBench](https://github.com/itbench-hub/ITBench)|529|[2026-12-14 · 8fff2fd](https://github.com/itbench-hub/ITBench/commit/8fff2fde8065fd9d2e645702e907dd9842d378b3)|[未取得](https://github.com/itbench-hub/ITBench/releases)|Apache-2.0|未见入口|源码借鉴|参考任务评分与环境复位，另加安全负例、错误归因率和用户耗时|
|[fleetdm/fleet](https://github.com/fleetdm/fleet)|7.4k|[2026-12-14 · f4889da](https://github.com/fleetdm/fleet/commit/f4889da08f69cb015ad92d0bc3a5d3d8793415f2)|[fleet-v5.0.0](https://github.com/fleetdm/fleet/releases)|MIT 免费部分＋商业|见入口|直接集成|企业已有 Fleet 时替代自建 osquery 分发，API 只读，核对免费版范围，避免重复注册|
|[amidaware/tacticalrmm](https://github.com/amidaware/tacticalrmm)|4.6k|[2026-11-05 · 271759a](https://github.com/amidaware/tacticalrmm/commit/271759af3e0656f45c5bcb61ddc99841b7594803)|[Release v1.6.1](https://github.com/amidaware/tacticalrmm/releases)|自定义待审|见入口|不建议采用|远程管理含高权限执行，许可需单独核查，禁止将其脚本入口开放给 Agent|
|[StackStorm/st2](https://github.com/StackStorm/st2)|6.6k|[2026-12-08 · d7293fe](https://github.com/StackStorm/st2/commit/d7293fed0f214e5f9599c2a81646503449ddce96)|[3.9.0 - October 10, 2025](https://github.com/StackStorm/st2/releases)|Apache-2.0|见入口|源码借鉴|传感器、规则与动作包适合已有运维流程。重复编排和密钥边界使新部署成本偏高|
|[zammad/zammad](https://github.com/zammad/zammad)|6.2k|[2026-12-14 · d4a3b65](https://github.com/zammad/zammad/commit/d4a3b6598d325c4739bfd28fc9381c9ad25253b6)|[7.3.1](https://github.com/zammad/zammad/releases)|AGPL-3.0|见入口|直接集成|已用 Zammad 时用 REST 同步工单和备注，与 GLPI 二选一，按组控权，去重回写|

## 核查依据与生产证据
- [Meta 工程文章](https://engineering.fb.com/2014/10/29/security/introducing-osquery/)记录内部应用，年代较早，不证明当前 Windows 事件覆盖。[远程协议](https://osquery.readthedocs.io/en/stable/deployment/remote/)区分注册与后续身份。准入实验需验证证书撤销、同机重复注册和查询超时。
- [Temporal 的 Town 案例](https://temporal.io/resources/case-studies/town)属于厂商发表的生产案例。仅支持长期工作流选型，不能外推本系统吞吐。其余项目本轮未独立核实同类生产案例，不能据此认定生产就绪。
- [LangGraph 中断](https://docs.langchain.com/oss/python/langgraph/interrupts)适合暂停推理。[OPA 服务保护](https://www.openpolicyagent.org/docs/security)要求部署方配置服务认证授权。[浏览器身份状态](https://playwright.dev/docs/auth)按密钥处理，不进快照或日志。[Velociraptor 权限](https://docs.velociraptor.app/docs/artifacts/security/)用于核对采集权限。以上是文档核查，未做源码审计、漏洞清单或全栈安装。
- 补查 [GitLab 服务台](https://gitlab.com/explore/projects/topics/service-desk)、[Zammad 下游仓库](https://gitlab.com/digiresilience/link/zammad) 和 [Windows 基线脚本](https://github.com/sebastianspicker/baseline-ops-windows)。下游副本不重复计分，零散脚本缺少本项目需要的授权链证据，未进入主表。
- 维护判断先看提交，再看版本与维护者响应。AIOpsLab 发布证据不足，StackStorm 发布样本偏旧，RAGFlow 需排除 nightly。采购前逐项验证升级迁移、公开安全公告、企业支持与退出路径。尚未核实的项目仅可进隔离试验。

## 补充核查和决策顺序
[Fluent Bit 官方 v5.2.1 公告](https://fluentbit.io/announcements/v5.2.1/)提供主程序版本样本，不能从 SDK 的更新频率推断核心版本。[LangChain 客户案例](https://www.langchain.com/customers)中的 Lyft 支持平台可参考自助问答与人工分流。[OpenSearch 收录的 Atlassian 案例](https://opensearch.org/case-studies/achieving-99-99-availability-atlassians-success-with-opensearch-for-mission-critical-workloads/)可参考高可用搜索架构。这两项是上游发布的案例，未独立复现。[OPA 调研](https://www.openpolicyagent.org/survey)属于自报采用情况，与受控维修的具体成效分开评估。

|企业现状|首选实验|通过条件|失败后的路径|
|---|---|---|---|
|无终端管理套件|签名助手＋本地 osquery 固定表|普通权限返回必要列，无多余标识；查询限时可终止|系统原生 API，缺列告知人工|
|已有 Fleet 或 Velociraptor|只读复用一种|撤销账号后下一次查询拒绝，证据含设备 ID 和时间|只保留人工导入的脱敏摘要|
|已有 ITSM|只映射工单与资产|重复 webhook 不产生重复工单，权限撤销后不可再读|仅记录外部工单号|
|后台只有网页|测试租户使用 Playwright|只读角色服务端拒写，选择器变化即停，凭据退出销毁|人工确认，不让视觉模型尝试其他按钮|
|长期审批多、需恢复|Temporal 活动加本地执行账本|在写前、写后、回执前分别断电，无重复写|冻结并人工对账|
|复杂文档解析召回差|RAGFlow 独立解析服务|同一盲测集上召回提高且跨租户泄漏为零|继续结构化案例与关键词基线|

现有证据足以决定实验顺序，尚不足以确定采购、源码合并或分发许可。应要求候选维护方提供最近安全修复时间、版本支持窗口及相同架构客户证明。先比较误修和用户负担，再看自动解决率。
