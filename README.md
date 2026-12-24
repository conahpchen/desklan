# 拾证 · DeskLab 0.6
这是单机隔离验证版。仅供一名测试人员在一次性虚拟机上扮演多个角色，不能用于生产、真实员工数据、远程接入或局域网共享。默认不访问外网。测试应用只有一种受控配置 channel。它从真实文件读取配置，通过回环 HTTP 处理请求，故障与修复都会改变返回值。没有内置成功日志。

## 工程师调查与 OA 实验

用 tech 角色建单，可填写已排查项目、已确认事实和初判。OA 调查只读，需按用户代号和请求编号匹配证据。只使用实验数据。详情及导入示例见[工程师调查与测试说明](docs/04-context.md)。停服后运行 python verify_context.py 复测五种描述和八组场景。

## 仓库内容
本仓库合并 Windows 启动包和 Linux 多软件验证版。Windows 已安装 Python 3.12 和 py 启动器时可双击 Start.cmd，首次运行需要联网安装依赖。Windows 启动流程仍待实机验证。下列命令也可手动启动。

- [项目调研](docs/01-research.md) · [架构设计](docs/02-design.md) · [初版验收边界](docs/03-acceptance.md)
- [多软件回归说明](DeskLab-Test.md) · [接口定义](docs/openapi.json)
- Linux 额外验证需 git、gzip、pdfinfo、curl 和 Node.js。停服后依次执行 python verify.py 和 node test_ui_logic.cjs。前者在临时目录运行独立测试服务并生成 results/software.json，后者使用模拟 DOM 验证前端逻辑。
- probes.py 的四个实验探针由 verify.py 在子进程中开启，正常启动时禁用。它们使用预设故障和已知正确副本，不支持自主维修任意用户文件。
- results 目录只收录合成样本的测试输出。请勿提交实际报修信息、角色密钥、模型凭据或真实设备日志。

## 快速启动
使用 Python 3.12，进入仓库根目录。Windows PowerShell 可不激活虚拟环境：
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe lab.py keys
.\.venv\Scripts\python.exe lab.py service
.\.venv\Scripts\python.exe run.py
```
下文的 python 指同一虚拟环境解释器。Linux 使用 python3.12 -m venv .venv 后运行 source .venv/bin/activate，再运行 python -m pip install -r requirements.txt 和上述其余命令。安装需依赖源，包内不含离线轮子。测试前关闭服务，预留本机 18741 与 18742。不要以管理员权限运行，不要将密钥或数据目录提交到仓库。

## 第一次跑通
1. 打开 [工作台](http://127.0.0.1:18741/)，将 keys 输出中 user 对应的值填入登录框，点载入会话，再点新建工单。填“测试应用无法提交”，软件 DeskLab，版本 1。其余留空。点提交和同意采集。
2. 在相同目录另开终端，运行 python agent.py 1，数字替换为页面会话号。助手只探测该实验服务。提示期间可再开终端运行 python lab.py test，看到 ROUTE409 后确认。Windows 用弹窗，Linux 输入 y。采样最长约 30 秒，60 秒后确认无效，界面不会自动关闭。任务需在 5 分钟内上传。页面点刷新，再打开证据记录。
3. 点击右上角角色退出，使用 backend 密钥登录，打开对应工单，查看配置差异，点批准。换 execute 密钥载入，点执行变更。申请 10 分钟有效，批准后最多 3 分钟内执行。过期由 tech 接管后重新调查。
4. python lab.py test 应看到 OK 和 negative 403。换 user 载入并确认恢复。换 review 载入并审核通过。审计日志需 review 或 tech 权限。若要验证回滚，在确认恢复前换 tech 申请，仍需对应管理员批准和 execute 执行。
5. 停止服务用 Ctrl+C。再次运行保留本地状态。实验数据与所有密钥位于 .desk-lab，默认不自动过期清除。建议每轮用独立的新空目录作为 DESK_HOME，所有终端需设置一致。完成后销毁一次性环境。勿将 DESK_HOME 指向已有业务文件目录。

## 其他实验
- 运行 python lab.py client 后按相同步骤，改由 endpoint 批准。both 同时破坏两处，先修客户端仍失败，tech 重新调查、user 再同意采集，第二轮修后台。reset 仅复位实验配置。勿在活跃任务中运行故障注入命令。
- 已知题填“旧视图”、DeskLab、1、Linux 或 Windows（须与运行环境一致）、VIEW01、旧视图。直答不需助手。改为版本 2 则仅参考。
- 正常策略测试填写错误码 POLICY_DENY，采集受限路径拒绝响应，转人工。未知应用名留空或填 Other，不能生成配置写计划。实验端不调查任意真实应用。
- 助手加 --watch 可轮询指定会话至领取一次任务。没有常驻服务注册、离线队列或多设备调度。取消会拒收迟到批次，本地已开始的短采样不会立即停止。
- 可选设置 DESK_MODEL 为已部署本机模型名，对接 127.0.0.1:11434/v1/chat/completions。只发送有限的结构化现象、已完成检查标签、初判标签和证据摘要，输出作为未验证建议，不能选择变更目标。未连接真实模型验证。默认规则模式，不能据此评价大模型效果。

## 代码和验证
run.py 启动回环服务，server.py 管理会话和 SQLite，policy.py 校验计划摘要，lab.py 包含试验应用和 HTTP 适配，agent.py 独立采样，reasoning.py 模型适配，index.html 提供原生 Web UI。实际 API 在 [本地接口页](http://127.0.0.1:18741/docs)，另附 docs/openapi.json。生产目标接口见 02-design.md，两者有意分开。
- python -m unittest -v 使用临时目录、实际 HTTP 后台和进程内 API 客户端。
- python smoke_http.py 在 Linux 启动独立服务与助手，自动确认替代人工操作，验证完整 API 链。
- smoke_browser.py 是可选 Linux 浏览器脚本，需要额外安装 Playwright 和完整 Chromium。本轮未跑通浏览器。
- 实验环境只做进程、目录及回环地址隔离，无完整 VM 隔离证明。所有角色共享本机信任边界，角色密钥可由同机测试者查看。所有会话属于同一个实验用户。禁止对外暴露。

## 控制台配置

登录后从左侧选择工作概览、故障工单、维修审批、知识库、案例库、审计日志和平台配置。入口按角色显示。每 15 秒检查工单与配置变化，弹窗编辑期间暂停。切换角色请点右上角退出。此实验所有交互角色可读取工单列表，尚无跨用户、跨部门数据隔离。

- tech 在知识库新建条目，填写来源、适用环境、错误码或故障特征，review 核验后发布或停用。复制修改会产生新草稿，原条目需独立停用。系统内置 SOP 只读。有效期按发布时刻计算。新增低风险维修 SOP 只有在描述等于特征，应用、版本、系统、错误码、特征均非空且一致，同时只有一条命中时才直接答复。相似命中仅供参考。工单保存当时的命中快照。
- tech 在调查模板创建清单，点用模板建单，可预填应用和错误信息。追问仅作提示，须手工记录检查结果。停用模板不会改动已有工单。
- endpoint 配置实验复现、四种受控探针和终端摘要导入。backend 管理 OA 与网关证据导入。tech 和 review 可以查看工具状态。工具注册表由服务端固定，界面无法添加任意命令或打开环境禁用的探针。60 至 300 秒为新采集任务的领取及上传期限，独立于助手本地超时。停用阻止新授权采集、领取及回传或对应证据导入，不中断既有进程，不撤销已有维修授权。
- GET /catalog 读取配置和修订号，POST /catalog 使用 rev 防止旧版本覆盖。SQLite settings 保留各版本快照，页面显示最近十次配置变更。配置与工单共用实验目录和销毁流程。请仅填合成数据。

## 管理端连接器

只支持授权的隔离测试 API。默认关闭。运行 python -m unittest test_connectors -v 可使用临时回环 HTTP 服务验证完整查询，不需要企业凭据。

1. 部署端分别预设 DESK_GATEWAY_URL 和 DESK_OA_URL，限定两个基础地址，例如 https://gateway.example/api 和 https://oa.example/api 。要求 HTTPS，只有 127.0.0.1 可使用 HTTP。地址不能带尾部斜线。分别通过 DESK_GATEWAY_TOKEN 和 DESK_OA_TOKEN 注入测试用只读密钥，不写入前端或仓库。
2. backend 登录平台配置 → 管理端连接器。逐个填写与预设一致的地址，选择 Bearer 或 X-API-Key、1 至 5 秒 HTTP 操作超时，保存、测试、启用。修改地址或认证需重新测试。工具配置中心需启用 OA 与网关证据导入。配置修订存入 SQLite links 表。
3. tech 建单或补充单用户 OA 403 调查信息，填写用户代号 A 与请求编号 test01。进入后台调查时按顺序读取两侧记录。失败时保留人工导入入口。停用不会中止已发送的 HTTP 请求，配置版本改变后丢弃在途结果。仅用户建单不会触发查询。

两侧均需实现以下只读 JSON 协议。普通网页登录地址不能直接使用。厂商接口不兼容时需开发适配层。

- GET /health 返回 {"status":"ok","source":"gateway"} 或 {"status":"ok","source":"oa"}。此检查不保证有事件查询权限。
- GET /events?user=A&rid=test01 返回 {"status":"OK","events":[{"user":"A","rid":"test01","reason":"FORWARD"}]}。无记录时显式返回空数组。网关允许 FORWARD、RULE_BLOCK，OA 允许 ROLE_REQUIRED。读取失败时遵循 triage.Source 状态定义。禁止重定向，响应不压缩且最多 64 KiB。仅使用合成代号，注意查询参数可能出现在服务端日志中。
- 查询来源和配置修订号随证据保存。没有远程写操作、网页代登录或生产凭据托管。在线演练站仅支持 .example 域名格式检查，不发送请求。

## AI 配置中心与诊断 Agent（0.6）

仅在隔离环境使用合成工单。在线演练页面只保存浏览器示例配置。真实模型调用从本机 FastAPI 服务发起。没有模型时可继续使用规则。首次保存 AI 配置或策略后，旧版 DESK_MODEL 不再生效。

### Windows 配置

1. 已有本机 Chat Completions 服务时，默认主地址为 http://127.0.0.1:11434/v1 。模型服务须自行运行，平台不会下载安装模型。使用其他已获授权的测试接口时，在启动服务前用同一个 PowerShell 窗口设置地址和凭据。下方示例地址需替换，首次调用可能产生费用。不要向聊天、网页表单或仓库提交密钥。

```powershell
$env:DESK_AI_PRIMARY_URL = 'https://model.example/v1'
$credential = Read-Host '测试 API Key' -AsSecureString
$env:DESK_AI_PRIMARY_KEY = [System.Net.NetworkCredential]::new('', $credential).Password
try { python run.py } finally {
    Remove-Item Env:DESK_AI_PRIMARY_KEY -ErrorAction SilentlyContinue
    $credential.Dispose()
}
```

2. 如需备用，启动前同样配置 DESK_AI_BACKUP_URL 和 DESK_AI_BACKUP_KEY。密钥通过进程环境传递，不属于加密凭据库。仅回环地址可省略密钥或使用 HTTP。基础地址须精确匹配，不含尾斜线、查询参数、凭据或 /chat/completions。服务端不跟随跳转，不使用环境代理。
3. 使用 backend 密钥登录，打开平台配置 → AI 配置中心。填写与环境一致的地址、模型名、超时、重试、最大输出和温度。保存后点测试模型，通过后再启用。测试会发送合成请求并验证 JSON，重新测试会停用该配置。模型须接受 messages、temperature、max_tokens，返回 choices[0].message.content 中的纯 JSON。无法解析、缺失证据引用或返回禁止操作时，查看最近调用。模型特定参数差异可能需要适配。
4. 调整策略可分别选择初步调查和证据复核的模型，决定失败后是否改用另一模型。调查偏好会发至所选服务，勿输入敏感数据。网关查询默认沿用 v0.5 的工程师工单规则。选择额外要求模型建议后，仅当模型返回 gateway 且工单、工具和连接器均符合条件时才查询。此时无模型或无效输出会暂停自动查询。始终保留人工导入入口。
5. tech 创建合成工单后，在调查概况查看假设、追问、模型、证据编号与历次分析。严格匹配已验证低风险方案时跳过推理。模型可用已提取词补查已发布知识，补查结果仅作参考。获取 OA 和网关证据后重新分析，终端上传的复核由进程内后台任务执行，重启可能中断。重新分析按钮只复核现有信息，不重复查询后台。模型无法直接启动终端、审批或写配置。

默认只传固定标签、证据摘要和匹配数量。仅回环模型可选附加经过规则脱敏的描述，脱敏不保证识别全部敏感内容。工单保存最近 20 次分析，SQLite 保留最近 500 次调用元数据，控制台显示 30 次。Token 依供应商返回，空值为未知。证据 ID 校验不保证模型解释正确。静态演练与隔离接口测试均不能验证真实模型质量。

运行 python -m unittest test_ai -v 可复现实验。测试模型按协议返回预设结构，OA 与网关使用本机 HTTP 测试服务。接口包括 GET /catalog、POST /ai、POST /sessions/{i}/analyze，字段见 docs/openapi.json。
