# 工程师调查与测试说明

## 在工作台操作
先按 README 启动。用 tech 密钥载入会话，描述输入「只有 OA 返回 HTTP 403，其他同事正常」，用户代号填 A，请求编号填 r1，已排查填「清缓存无效」，初判填「怀疑终端策略」。点击提交。页面允许补充调查信息，保存后开始新一轮，旧记录仍在时间线中，当前判断只引用新一轮的证据。

把下面的合成查询结果粘贴进工程师记录框，点击校验证据并分流。
```json
{
  "gateway": {"status":"OK","events":[
    {"rid":"old","user":"A","reason":"RULE_BLOCK"},
    {"rid":"r1","user":"A","reason":"FORWARD"}
  ]},
  "oa": {"status":"OK","events":[
    {"rid":"r1","user":"A","reason":"ROLE_REQUIRED"}
  ]}
}
```
预期指向 OA 角色核查，忽略旧请求。此时不应启动通用采集或生成写入计划。仅指明拒绝位置，不判断授权是否合理。可用下列输入另建会话测试补采。
```json
{"gateway":{"status":"OK","events":[]},"oa":{"status":"OK","events":[]}}
```
只有两边都查过却没有匹配记录才进入申请终端摘要。tech 点击申请，换 user 密钥载入并同意，换回 tech 载入后导入如下实验摘要。
```json
{"endpoint":{"status":"OK","events":[{"rid":"r1","user":"A","reason":"LOCAL_POLICY_DENY"}]}}
```
未获读取权限时应将对应来源填为 {"status":"ACCESS_DENIED"}。TIMEOUT、DATA_LOST、PARTIAL、NOT_ENABLED 同样进入人工核查。不能把未执行查询填成空列表。隐私及范围控制仅为单机实验设计，暂不支持真实连接器或远程采集。终端摘要同意仅覆盖人工导入一批记录。

## 接口与规则
- POST /sessions 支持 user 和 tech。confirmed 数组及 engineer_hint 仅 tech 可填写，checks_done 记录检查和结果。初判仅调整假设顺序。用户和请求均使用实验代号。
- POST /sessions/{id}/context 由 tech 提交 rev 及完整替换上下文，适用于已分流会话。修改会清除本轮摘要同意。POST /sessions/{id}/observations 带 rev 和上述来源对象。旧版本提交被拒。历史上下文保存在 history。
- 提交用户代号与请求编号前不会关联事件。按来源限制事件类型，排除非本次记录，仅保留排除数量。默认同一实验环境内编号可唯一确定请求，无跨租户或弱关联匹配。冲突、日志不可用和证据不足分别处理。
- 本版主要覆盖 OA 403。超时提供调查方向，其他未识别的工程师报修进入人工调查。中文识别采用有限规则，未覆盖任意自然语言。仅固定标签和本轮证据摘要可供可选本地模型使用，原始备注留在本地，模型输出不参与授权决策。没有接入真实模型验证。

## 验证
在项目根目录停服执行 python -m unittest -v、python verify_context.py、python smoke_http.py。Linux 可另运行 python verify.py 和 node test_ui_logic.cjs。请勿启用 Python 优化模式，实验使用断言校验。
原始基线 6f97885 的 5 组结果保存在 fixtures/oa/baseline.json。fixtures/oa 下其他文件是上轮合成 OA 实验的输入、记录和预期分类。verify_context.py 只在 HTTP 响应全部返回后读取评分答案，自动模拟工程师及用户确认。实际运行的是独立的本机 FastAPI 进程，未重跑真实浏览器、企业后台或 Windows。
[本次输出](../results/context.json)包含五组模型输入摘要和两轮各八组判断。对调初判用于稳定性检查，不是新增独立样本。固定数据与硬编码规则的回归通过不能代表未知根因诊断准确率。历史测试说明见 03-acceptance.md。
