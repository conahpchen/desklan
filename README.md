# 拾证 · DeskLab 0.2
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
1. 打开 [工作台](http://127.0.0.1:18741/)，将 keys 输出中 user 对应的值粘贴到顶部，点载入会话。填“测试应用无法提交”，软件 DeskLab，版本 1。其余留空。点提交和同意采集。
2. 在相同目录另开终端，运行 python agent.py 1，数字替换为页面会话号。助手只探测该实验服务。提示期间可再开终端运行 python lab.py test，看到 ROUTE409 后确认。Windows 用弹窗，Linux 输入 y。采样最长约 30 秒，60 秒后确认无效，界面不会自动关闭。任务需在 5 分钟内上传。页面点载入会话查看证据。
3. 切换 backend 密钥并重新载入，查看配置差异，点批准。换 execute 密钥载入，点执行变更。申请 10 分钟有效，批准后最多 3 分钟内执行。过期由 tech 接管后重新调查。
4. python lab.py test 应看到 OK 和 negative 403。换 user 载入并确认恢复。换 review 载入并审核通过。审计按钮需 review 或 tech 权限。若要验证回滚，在确认恢复前换 tech 申请，仍需对应管理员批准和 execute 执行。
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
