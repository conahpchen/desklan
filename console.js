'use strict';
const $=id=>document.getElementById(id),online=!!window.deskDemo
const states={consent:'待用户同意',collect:'等待助手复现',human:'人工核查',approval:'待审批',approved:'已授权',reconcile:'待对账',confirm:'待确认恢复',review:'案例审核',paused:'暂停',closed:'已归档',investigate:'调查中'}
const roles={tech:'工程师',backend:'后台管理员',endpoint:'终端管理员',review:'知识审核员',execute:'执行员',user:'报修用户',agent:'终端助手',local:'本地工作区'}
const actions={ai_plan:'诊断建议',connector_query:'管理端自动查询',connector_failed:'管理端查询失败',report:'创建工单',consent:'同意采集',upload:'上传证据',probe:'软件探测',approve:'批准',deny:'拒绝',execute:'执行变更',consume:'使用授权',resolved:'确认恢复',retry:'重新调查',takeover:'人工接管',publish:'审核通过',reject:'退回',cancel:'暂停',rollback:'申请回滚',request_endpoint:'申请终端摘要',allow_summary:'同意导入摘要',revise_context:'修订调查信息',backend_records:'导入后台证据',endpoint_records:'导入终端证据',declined:'拒绝采集',note:'添加记录',finish:'本地归档',resume:'恢复调查'}
const groups={active:'进行中',manual:'人工核查',pending:'待审批',done:'已归档'}
const paths={
 ai:'M5 5h14v14H5z M9 9h6v6H9z M9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3',
 links:'M8 4v6H4V4z M20 14v6h-4v-6z M6 10v7h10M8 7h10v7',
 knowledge:'M4 3h16v18H4z M8 8h8m-8 4h8m-8 4h5',templates:'M4 4h16v16H4z M4 9h16M10 9v11',tools:'M3 6h18M3 17h18M8 3v6M16 14v6',
 home:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
 tickets:'M4 4h16v5a3 3 0 0 0 0 6v5H4v-5a3 3 0 0 0 0-6z M13 4v3m0 4v2m0 4v3',
 approvals:'M8 4H5v17h14V4h-3 M8 3h8v4H8z M8 14l3 3 5-6',
 book:'M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14',
 audit:'M3 12a9 9 0 1 0 2-5M3 3v6h6 M12 7v5l3 2',
 plus:'M12 4v16 M4 12h16',search:'M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0 M15 15l6 6',
 refresh:'M20 10a8 8 0 0 0-14-4L3 9m0-6v6h6 M4 14a8 8 0 0 0 14 4l3-3m0 6v-6h-6',
 logout:'M10 4H4v16h6 M9 12h12m-5-5 5 5-5 5',x:'M5 5l14 14M19 5 5 19',
 down:'M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5',right:'M9 5l7 7-7 7',
 check:'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M7 12l3 3 7-7',
 pulse:'M2 12h5l3-8 4 16 3-8h5',file:'M5 3h10l4 4v14H5z M9 11h6m-6 4h6',
 help:'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0 M9 9a3 3 0 1 1 5 2l-2 2v1m0 3v.2'}
const ic=(name,size=18)=>'<svg width="'+size+'" height="'+size+'" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8" fill="none" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+paths[name]+'"/></svg>'
const esc=v=>String(v??'').replace(/[&<>"']/g,k=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[k]))
const num=id=>'DL-'+String(id).padStart(4,'0')
const stamp=t=>t?new Date(t*1000).toLocaleString('zh-CN',{month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false}):'—'
const date=s=>s.updated_at||s.evidence?.at(-1)?.at
const group=s=>s.state==='closed'?'done':s.state==='approval'?'pending':['human','reconcile'].includes(s.state)?'manual':'active'
const tone={done:'green',pending:'amber',manual:'violet',active:'azure'}
const badge=s=>'<span class="badge '+tone[group(s)]+'">'+esc(states[s.state]||s.state)+'</span>'
const btn=(label,op,cls='',icon='')=>'<button type="button" class="'+cls+'" data-op="'+esc(op)+'">'+(icon?ic(icon):'')+esc(label)+'</button>'
const details=(label,data)=>'<details><summary>'+esc(label)+'</summary><pre>'+esc(JSON.stringify(data,null,2))+'</pre></details>'
const empty=v=>'<p class="empty">'+esc(v)+'</p>'
const head=(t,x='')=>'<div class="line"><h2>'+esc(t)+'</h2>'+x+'</div>'
const panel=(title,html,op='')=>'<section class="panel">'+head(title,op)+html+'</section>'
const def=(k,v)=>'<dt>'+esc(k)+'</dt><dd>'+esc(v||'—')+'</dd>'
const pages={home:'工作概览',tickets:'故障工单',approvals:'维修审批',knowledge:'知识库',book:'案例库',audit:'审计日志',tools:'工具配置中心',ai:'AI 配置中心',links:'管理端连接器',templates:'调查模板'}
let config=null
const configNames={article:'新建知识',template:'新建模板',publish:'审核发布',retire:'停用',toggle:'切换状态',limit:'修改时限'}
const canConfig=k=>k==='tools'?['local','tech','review','endpoint','backend'].includes(role):mayAudit()
const linkNames={gateway:'访问网关',oa:'OA 管理端'}
function localLinks(){
 return JSON.parse(localStorage.getItem('desk-links-v1')||'null')||Object.fromEntries(Object.keys(linkNames).map(k=>[k,{rev:0,url:'',auth:'Bearer',timeout:3,status:'未配置',enabled:false}]))
}
const aiSlots={primary:'主模型',backup:'备用模型'}
const phases={test:'连接测试',intake:'初步调查',evidence:'证据复核'}
const nextLabels={human:'人工复核',ask:'补充追问',gateway:'查询网关和 OA',knowledge:'核对已匹配知识',endpoint_review:'请工程师评估终端采集'}
function localAI(){
 return JSON.parse(localStorage.getItem('desk-ai-v1')||'null')||{rev:0,profiles:{},calls:[],policy:{intake:'primary',evidence:'primary',fallback:true,gateway:false,focus:''}}
}
function aiCenter(){
 const a=config.ai,p=a.policy,admin=online||role==='backend'
 const cards=Object.entries(aiSlots).map(([slot,title])=>{
  const x=a.profiles[slot]||{}
  const ops=admin?btn('配置'+title,'ai:save:'+slot,'primary')+(x.model?btn(online?'检查格式':'测试模型','ai:test:'+slot):'')+(x.enabled?btn('停用','ai:disable:'+slot):['测试通过','格式有效'].includes(x.status)?btn('启用','ai:enable:'+slot):''):'后台管理员可配置'
  return panel(title,'<div class="pad stack"><h2>'+esc(x.model||'尚未配置')+'</h2><div class="callout">'+(x.enabled?(online?'演练已启用':'已启用'):'未启用')+' · '+esc(x.status||'待配置')+'</div><dl>'+def('接口地址',x.url)+def('服务端密钥','DESK_AI_'+slot.toUpperCase()+'_KEY')+def('输入范围',x.local_text?'结构化摘要及本地脱敏描述':'结构化摘要')+(x.model?def('请求设置',x.timeout+' 秒 · '+x.tokens+' tokens · 重试 '+x.retry+' 次'):'')+'</dl><div class="actions">'+ops+'</div></div>')
 }).join('')
 const logs=a.calls.length?'<div class="scroll"><table><thead><tr><th>时间</th><th>工单</th><th>阶段</th><th>模型</th><th>结果</th><th>耗时</th><th>Tokens</th></tr></thead><tbody>'+a.calls.map(x=>'<tr>'+[stamp(x.at),x.sid?num(x.sid):'—',phases[x.phase],x.model,x.result,x.ms+' ms',x.tokens??'—'].map(y=>'<td>'+esc(y)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>':empty('暂无模型调用')
 $('main').innerHTML='<div class="heading"><div><h1>AI 配置中心</h1><p>兼容 Chat Completions 接口 · 配置版本 '+a.rev+'</p></div></div><div class="stack"><p class="callout">'+(online?'本地演练 · 仅检查示例格式，不发送请求。请勿输入真实地址、密钥或业务信息。':a.legacy?'正在使用 DESK_MODEL，首次保存配置后由控制台接管。':Object.values(a.profiles).some(x=>x.enabled)?'已启用模型。建议仅供核实，维修仍须独立审批。':'规则模式 · 配置后请先测试，再启用。')+'</p><div class="catalog">'+cards+'</div>'+panel('诊断 Agent 策略','<div class="pad stack"><p>初步调查 · '+aiSlots[p.intake]+'　证据复核 · '+aiSlots[p.evidence]+'　故障切换 · '+(p.fallback?'开启':'关闭')+'</p><p>后台查询 · '+(p.gateway?'需模型建议且满足授权条件':'沿用工单规则')+'</p><p class="muted">'+esc(p.focus||'默认调查偏好')+'</p></div>',admin?btn('调整策略','ai:policy:primary'):'')+panel('最近调用 · 最多 30 条',logs)+'</div>'
}
function aiDialog(op,slot){
 const a=config.ai,x=a.profiles[slot]||{},p=a.policy,prefix='DESK_AI_'+slot.toUpperCase()
 const title={save:'配置'+aiSlots[slot],test:online?'检查格式':'测试模型',enable:'启用模型',disable:'停用模型',policy:'调整诊断策略'}[op]
 const select=(k,t,choices,val)=>'<label>'+t+'<select name="'+k+'">'+Object.entries(choices).map(([v,n])=>'<option value="'+v+'" '+(String(val)===v?'selected':'')+'>'+n+'</option>').join('')+'</select></label>'
 const number=(k,t,min,max,v,step=1)=>'<label>'+t+'<input name="'+k+'" type="number" required min="'+min+'" max="'+max+'" step="'+step+'" value="'+esc(x[k]??v)+'"></label>'
 const yes={true:'开启',false:'关闭'}
 let body='<p>'+esc(x.model)+' · '+aiSlots[slot]+'</p>'
 if(op==='test')body+='<p>'+(online?'仅检查格式。':'发送合成测试请求，检查结构化回复。测试后需重新启用，可能产生 API 费用。')+'</p>'
 if(op==='policy')body='<div class="fields">'+select('intake','初步调查',aiSlots,p.intake)+select('evidence','证据复核',aiSlots,p.evidence)+select('fallback','故障切换',yes,p.fallback)+select('gateway','后台查询条件',{false:'沿用已有工单规则',true:'额外要求模型建议'},p.gateway)+field('focus','调查偏好（随请求发送，请勿填敏感信息）',p.focus,true,false,240)+'</div>'
 if(op==='save')body='<p class="muted">'+(online?'仅支持 https://model.example/v1 或回环地址。':'基础地址须与部署端 '+prefix+'_URL 一致，凭据通过 '+prefix+'_KEY 注入。')+' 不含 /chat/completions，保存后需测试并启用。</p><div class="fields">'+field('url','API 基础地址',x.url||(online?'https://model.example/v1':slot==='primary'?'http://127.0.0.1:11434/v1':''),false,true,250)+field('model','模型名称',x.model||(online?'demo-model':''),false,true,100)+number('timeout','超时秒数',1,60,8)+number('tokens','最大输出 Token',128,4096,600)+number('retry','失败重试次数',0,1,0)+number('temperature','Temperature',0,1,0.1,0.1)+select('local_text','附加脱敏描述（仅限回环）',yes,x.local_text||false)+'</div>'
 dialog(title,body,'确认',async d=>{
  const payload={slot,op,rev:a.rev}
  if(op==='save'){
   for(const k of ['timeout','tokens','retry','temperature'])d[k]=Number(d[k])
   d.local_text=d.local_text==='true';d.model=d.model.trim();d.url=d.url.trim()
   if(!/^[a-zA-Z0-9._:/-]+$/.test(d.model)||d.local_text&&!d.url.startsWith('http://127.0.0.1:'))throw Error('请检查模型名称和本地输入范围。')
   payload.profile=d
  }
  if(op==='policy')payload.policy={...d,gateway:d.gateway==='true',fallback:d.fallback==='true'}
  if(online){
   const b=localAI()
   if(b.rev!==a.rev)throw Error('请刷新后重试')
   if(op==='save'){
    if(!/^https:\/\/model\.example\/v1$|^http:\/\/127\.0\.0\.1:\d+\/v1$/.test(d.url))throw Error('请填写示例地址')
    b.profiles[slot]={...d,status:'待检查',enabled:false}
   }else if(op==='policy')b.policy=payload.policy
   else if(op==='test')Object.assign(b.profiles[slot],{status:'格式有效',enabled:false})
   else b.profiles[slot].enabled=op==='enable'
   b.rev++;localStorage.setItem('desk-ai-v1',JSON.stringify(b))
  }else await api('/ai',payload)
  await sync()
 })
}
function adviceBody(s){
 const a=s.advice||{}
 const text=[a.model,phases[a.phase],nextLabels[a.next],a.refs?.map(x=>'#'+x).join('、')].filter(Boolean).join(' · ')
 const can=role==='tech'&&['investigate','human','consent','approval'].includes(s.state)&&Object.values(config?.ai?.profiles||{}).some(x=>x.enabled)
 return '<p class="muted">'+esc(text)+'</p>'+[...(a.hypotheses||[]),a.question,a.suggestion].filter(Boolean).map(x=>'<p>'+esc(x)+'</p>').join('')+(s.analysis?.length?details('历次分析',s.analysis):'')+(can?btn('重新分析','replan'):'')
}

function linkCenter(){
 const admin=online||role==='backend'
 const links=config.links
 const ready=Object.values(links).every(t=>t.enabled)&&config.tools.gateway.enabled
 const cards=Object.entries(links).map(([k,t])=>{
 const prefix='DESK_'+k.toUpperCase()
 const ops=admin?btn('配置','link:'+k+':save','primary')+(t.url?btn(online?'检查格式':'测试连接','link:'+k+':test'):'')+(t.enabled?btn('停用','link:'+k+':disable'):['测试通过','格式有效'].includes(t.status)?btn('启用','link:'+k+':enable'):''):'仅后台管理员可配置'
 return panel(linkNames[k],'<div class="pad stack"><div class="callout">'+(t.enabled?(online?'演练已启用':'已启用'):'未启用')+' · '+esc(t.status)+'</div><dl>'+def('接口地址',t.url)+def('认证方式',t.auth)+def('凭据引用',prefix+'_TOKEN')+def('超时',t.timeout+' 秒')+def('上次检查',t.tested?stamp(t.tested):'未检查')+def('修订号','v'+t.rev)+'</dl><div class="actions">'+ops+'</div></div>')
 }).join('')
 $('main').innerHTML='<div class="heading"><div><h1>管理端连接器</h1><p>配置 OA 与网关的只读 API，按用户代号和请求编号关联证据。</p></div></div><div class="stack">'+(online?'<p class="callout">浏览器演练 · 仅保存示例域名并检查格式，不联网。请勿输入真实地址或密钥。</p>':'')+'<div class="catalog">'+cards+'</div>'+panel('自动查询条件','<div class="pad stack"><h3>'+(ready?(online?'演练配置齐全':'已就绪'):'待配置')+'</h3><p>两个连接器均已启用，且工具配置中心的 OA 与网关证据导入已开启。工程师新建或补充单用户 OA 403 工单时，需提供用户代号和请求编号。命中直接解答的工单跳过查询。</p><p class="muted">只读查询不会修改权限或安全策略。连接失败时可手工导入证据。</p></div>')+'</div>'
}
function linkDialog(k,op){
 const t=config.links[k],prefix='DESK_'+k.toUpperCase()
 const title={save:'配置',test:online?'检查格式':'测试连接',enable:'启用',disable:'停用'}[op]
 const body=op==='save'?'<div class="stack"><p class="muted">'+(online?'仅限 .example 演练域名。':'地址须与服务端 '+prefix+'_URL 完全一致。密钥从 '+prefix+'_TOKEN 读取。')+' 保存后需重新测试和启用。</p>'+field('url','API 基础地址',t.url||(online?'https://'+k+'.example/api':''),false,true,250)+'<label>认证方式<select name="auth"><option>Bearer</option><option '+(t.auth==='X-API-Key'?'selected':'')+'>X-API-Key</option></select></label><label>超时秒数<input type="number" name="timeout" min="1" max="5" required value="'+t.timeout+'"></label><small>仅允许 GET /health 和 GET /events</small></div>':'<p>'+esc(t.url)+' · 只读</p>'
 dialog(title+' · '+linkNames[k],body,'确认',async d=>{
  if(op==='save'){d.timeout=Number(d.timeout);d.url=d.url.trim()}
  if(online){
   const all=localLinks(),x=all[k]
   if(x.rev!==t.rev)throw Error('配置已变更，请刷新')
   if(op==='save'){
    if(!/^https:\/\/[a-z0-9-]+\.example(\/[\w-]+)*$/.test(d.url))throw Error('请使用 https://oa.example/api 形式的示例地址')
    Object.assign(x,d,{enabled:false,status:'待检查',tested:0})
   }else if(op==='test')Object.assign(x,{status:'格式有效',tested:Date.now()/1000})
   else x.enabled=op==='enable'
   x.rev++;localStorage.setItem('desk-links-v1',JSON.stringify(all))
  }else await api('/connectors',{...d,rev:t.rev,op,kind:k})
  await sync()
 })
}

function center(){
 const tools=view==='tools',article=view==='knowledge',kind=article?'article':'template'
 const edit=role==='local'||role==='tech'
 const review=role==='local'||role==='review'
 const intro=tools?'管理已注册的诊断工具。时限用于新任务，停用不终止已运行的进程。':article?'按来源、适用条件和风险管理条目。草稿、过期与停用条目不参与新工单匹配。':'把常用追问和排查步骤保存为模板。创建工单时带入提示，由工程师填写实际结果。'
 const top='<div class="heading"><div><h1>'+pages[view]+'</h1><p>'+intro+'</p></div>'+(tools||!edit?'':btn(configNames[kind],'cfg:'+kind,'primary','plus'))+'</div>'
 const history=panel('配置变更 · v'+config.rev,'<div class="pad">'+(config.history.slice(0,10).map(h=>'<p>'+stamp(h.at)+'　'+esc(roles[h.role])+' · '+esc(configNames[h.op])+'　'+esc(h.target)+'</p>').join('')||'暂无变更')+'</div>')
 const wrap=(x,body,ops)=>'<article class="panel pad stack"><h2>'+esc(x.title)+'</h2>'+body+'<div class="actions">'+ops+'</div></article>'
 let cards=''
 if(tools)cards=Object.entries(config.tools).map(([k,t])=>{
  const scope=k==='gateway'?'backend':'endpoint',admin=role===scope||online,imported=['gateway','endpoint'].includes(k)
  const state=!t.enabled?'已停用':online?'演练已启用':t.available?'已启用':'已允许 · 环境未启用'
  return wrap(t,'<p class="muted">'+esc(k)+' · '+roles[scope]+'</p><div class="callout">'+state+'　'+(imported?'只读导入':t.ttl+' 秒')+'</div>',admin?btn(t.enabled?'停用':'启用','cfg:toggle:'+k)+(imported?'':btn('设置时限','cfg:limit:'+k)):'仅供查看')
 }).join('')
 else cards=config[kind+'s'].map(x=>{
  const status=x.status==='published'&&x.valid*1000<Date.now()?'已过期':({published:'已发布',draft:'待审核',active:'使用中',retired:'已停用'})[x.status]
  let ops=article?(x.status==='draft'&&review?btn('审核发布','cfg:publish:'+x.id,'primary'):''):edit&&x.status==='active'?btn('用模板建单','use:'+x.id,'primary'):''
  if(edit)ops+=btn('复制修改','cfg:'+kind+':'+x.id)
  if(x.id!=='seed'&&x.status!=='retired'&&(article?review:edit))ops+=btn('停用','cfg:retire:'+x.id)
  return wrap(x,'<small>'+status+' · '+esc([x.product,x.version,x.os,x.code,x.feature].filter(Boolean).join(' / ')||'通用')+'</small><p class="copy">'+esc(x.answer)+'</p>'+(article?'<small>'+esc(x.category)+' · '+esc(x.risk)+'风险 · '+esc(x.source)+' · '+(x.valid?new Date(x.valid*1000).toLocaleDateString('zh-CN')+' 到期':x.days+' 天')+'</small>':''),ops)
 }).join('')
 $('main').innerHTML=top+'<div class="stack">'+(online?'<p class="callout">本地演练 · 仅保存在当前浏览器。审核由你模拟，工具开关只改变演练建议，不调用设备。</p>':'')+(tools?'':'<input id="lookup" placeholder="搜索标题、应用、错误码或正文" aria-label="搜索配置">')+'<div class="catalog">'+(cards||empty('暂无条目'))+'</div>'+history+'</div>'
 if(!tools)$('lookup').oninput=e=>document.querySelectorAll('.catalog article').forEach(n=>n.hidden=!n.textContent.toLowerCase().includes(e.target.value.trim().toLowerCase()))
}
function configure(op,target=''){
 const rev=config.rev,article=op==='article',add=article||op==='template'
 const x=(config[article?'articles':'templates']||[]).find(y=>y.id===target)||{}
 const pick=(k,title,a)=>'<label>'+title+'<select name="'+k+'">'+a.map(v=>'<option '+(v===x[k]?'selected':'')+'>'+v+'</option>').join('')+'</select></label>'
 const tool=config.tools[target]
 const body=add?'<div class="fields">'+field('title','标题',x.title,false,true,90)+field('product','应用',x.product,false,false,50)+field('version','版本',x.version,false,false,25)+field('os','操作系统',x.os,false,false,25)+field('code','错误码',x.code,false,false,30)+field('feature','故障特征',x.feature,false,false,50)+(article?pick('category','类型',['诊断指南','维修 SOP','官方文档','配置基线','安全策略','失败经验'])+pick('risk','风险',['中','低','高'])+field('source','来源及验证依据',x.source,false,true,150)+'<label>发布后有效天数<input type="number" name="days" min="1" max="365" required value="'+(x.days||90)+'"></label>':'')+field('answer',article?'内容及适用条件':'调查清单，每行一项',x.answer,true,true,2000)+'</div>':op==='limit'?'<label>任务有效期（60 至 300 秒）<input type="number" name="ttl" min="60" max="300" value="'+tool.ttl+'" required></label>':'<p>'+esc(tool?(tool.enabled?'停用 ':'启用 ')+tool.title:[...config.articles,...config.templates].find(y=>y.id===target)?.title)+'</p>'+(op==='publish'?'<p>请确认已验证来源、方案及适用条件。低风险维修 SOP 在严格匹配后可直接向用户显示。</p>':'')
 dialog(configNames[op],body,article?'提交审核':'确认',async d=>{
  const payload={rev,op,target}
  if(add){
   for(const k in d)d[k]=d[k].trim()
   if(d.title.length<2||d.answer.length<2||article&&(!d.source||!(d.code||d.feature)))throw Error('标题与内容至少两个字，知识需填写来源及错误码或故障特征。')
   if(article)d.days=Number(d.days)
   payload.record=d
  }
  if(op==='limit')payload.ttl=Number(d.ttl)
  if(online)window.deskDemo.configure(payload)
  else await api('/catalog',payload)
  await sync()
 })
}

let key='',role=online?'local':'',items=[],events=[],view='home',selected=null,tab=0,filter='',query='',page=0,timer,epoch=0,version=0,updating=false,lastSync=0
const mayAudit=()=>['tech','review','local'].includes(role)
const mayCreate=()=>['tech','user','local'].includes(role)
const current=()=>items.find(x=>x.id===selected)
function notice(t){
 if($('modal').open){$('err').textContent=t;return}
 clearTimeout(timer);$('toast').textContent=t;timer=setTimeout(()=>$('toast').textContent='',3800)
}
async function api(path,data){
 if(online)throw Error('在线工作区不连接设备。')
 const res=await fetch(path,{cache:'no-store',headers:{Authorization:'Bearer '+key,'Content-Type':'application/json'},method:data?'POST':'GET',body:data?JSON.stringify(data):undefined})
 if(!res.ok)throw Error(({401:'密钥未通过验证，请检查角色密钥。',403:'当前角色无权执行，或授权已过期。',409:'工单状态已更新或已过期，请刷新后重试。',422:'请检查字段长度、用户代号和请求编号，确认记录来源及格式。'})[res.status]||'服务异常，请重新连接。')
 return res.json()
}
function logout(){
 epoch++;version++;config=null;key='';role='';items=[];events=[];selected=null;view='home';filter=query='';lastSync=0;page=0
 $('modal').close();render()
}
async function sync(force=true){
 const ticket=++version
 try{
  let data
  if(online){data=window.deskDemo.read();data.config=window.deskDemo.catalog();data.config.links=localLinks();data.config.ai=localAI()}
  else{
   if(!key)return
   const me=role|| (await api('/me')).role
   if(ticket!==version)return
   const [sessions,trail]=await Promise.all([api('/sessions'),['tech','review'].includes(me)?api('/audit'):Promise.resolve([])])
   if(ticket!==version)return
   const settings=['tech','review','backend','endpoint'].includes(me)?await api('/catalog'):null
   if(ticket!==version)return
   role=me;data={items:sessions,events:trail,config:settings}
  }
  if(ticket!==version||(!force&&$('modal').open))return
  const diff=JSON.stringify([items,events,config])!==JSON.stringify([data.items,data.events,data.config])
  if(!force&&!diff)return
  config=data.config;items=data.items;events=data.events;lastSync=Date.now()
  if(selected&&!current())selected=null
  render()
 }catch(e){if(ticket===version){if(!role)key='';notice(e.message)}}
}
function go(name,groupName=''){
 view=name;selected=null;tab=0;page=0;query='';filter=groupName;render()
}
function render(){
 $('nav').innerHTML=Object.entries(pages).filter(([k])=>['links','ai'].includes(k)?['local','backend','tech','review'].includes(role):['tools','knowledge','templates'].includes(k)?canConfig(k):k!=='audit'||mayAudit()).map(([k,v],i)=>
 (i===0?'<small>工作空间</small>':k==='tools'?'<small>平台配置</small>':i===3?'<small>知识与记录</small>':'')+
 '<button type="button" data-op="go:'+k+'" class="'+(k===view?'active':'')+'" '+(!role?'disabled':'')+'>'+ic(k)+v+(k==='approvals'?'<i>'+items.filter(x=>x.state==='approval').length+'</i>':'')+'</button>').join('')
 $('sidefoot').innerHTML=btn('使用说明','help','','help')+(role&&!online?btn('退出登录','logout','','logout'):'')+'<p>DeskLab　v0.6<br>'+(online?'浏览器本地存储':'本机隔离实验')+'</p>'
 $('crumb').innerHTML='<span>IT 排障控制台　 / </span><strong>'+esc(role?pages[view]:'登录')+'</strong>'
 $('tools').innerHTML=role?'<small class="stamp">'+(online?'本地演练 · 不连接设备':'上次同步 '+new Date(lastSync).toLocaleTimeString('zh-CN'))+'</small><button class="icon" title="刷新" aria-label="刷新" data-op="refresh">'+ic('refresh')+'</button><button class="identity" data-op="'+(online?'help':'logout')+'"><span class="avatar">'+roles[role][0]+'</span>'+roles[role]+'</button>':''
 if(!role){
  $('main').innerHTML='<form id="login" class="panel pad"><h1>登录排障控制台</h1><p class="muted">仅限本机隔离实验。使用 python lab.py keys 获取角色密钥。工程师请选择 tech 对应的值。</p><label>角色密钥<input type="password" id="key" required autocomplete="off"></label><button class="primary">载入会话</button></form>'
  $('login').onsubmit=e=>{e.preventDefault();key=$('key').value.trim();sync()};return
 }
 if(view==='ai')return aiCenter()
 if(view==='links')return linkCenter()
 if(['tools','knowledge','templates'].includes(view))return center()
 if(current()){renderDetail(current());return}
 const sub={home:online?'查看隔离测试记录，管理本地演练工单。':'查看当前工单、待处理项与最近操作。',tickets:'按工单号、现象、应用或证据查找调查记录。',approvals:'核对目标、配置差异、审批与复测结果。',book:'已归档的案例和已审核的维修经验。',audit:online?'查看样本事件与本地操作记录。':'显示最近 300 条已记录的操作。'}
 const top='<div class="heading"><div><h1>'+pages[view]+'</h1><p>'+sub[view]+'</p></div><div class="actions">'+(mayCreate()?btn('新建工单','new','primary','plus'):'')+btn('导出记录','export','','down')+'</div></div>'
 if(view==='home'){
  const cards=[['全部工单',items.length,'','tickets','azure'],['进行中',count('active'),'active','pulse','violet'],['待审批',count('pending'),'pending','approvals','amber'],['已归档',count('done'),'done','check','green']]
  $('main').innerHTML=top+'<div class="cards" id="cards">'+cards.map(([n,v,k,p,c])=>'<button class="card" data-op="queue:'+k+'"><span>'+n+'<strong>'+v+'</strong></span><span class="tile '+c+'">'+ic(p,23)+'</span></button>').join('')+'</div><div class="layout"><div class="stack">'+panel('最近工单',table(items.slice(0,7)),btn('查看全部','go:tickets','link'))+'</div><div class="stack rail">'+panel('工单分布',ring())+(mayAudit()?panel('最近动态',timeline(events.slice(0,4)),btn('全部','go:audit','link')):'')+'</div></div>'
 }else{
  $('main').innerHTML=top+'<section class="panel"><div class="bar"><div class="search">'+ic('search')+'<input type="search" id="q" placeholder="搜索编号、现象或关键字" aria-label="搜索记录" value="'+esc(query)+'"></div>'+(view==='tickets'?'<select aria-label="筛选状态" id="filter"><option value="">所有状态</option>'+Object.entries(groups).map(([k,v])=>'<option value="'+k+'" '+(k===filter?'selected':'')+'>'+v+'</option>').join('')+'</select>':'')+'</div><div id="rows"></div></section>'
  $('q').oninput=e=>{query=e.target.value;page=0;rows()}
  if($('filter'))$('filter').onchange=e=>{filter=e.target.value;page=0;rows()}
  rows()
 }
}
function count(k){return items.filter(x=>group(x)===k).length}
function ring(){
 let p=0
 const colors=['#2674e8','#8969dc','#f2ab42','#15b099']
 const parts=Object.entries(groups).map(([k,v],i)=>{const n=count(k),a=p;p+=100*n/(items.length||1);return {n,v,c:colors[i],part:colors[i]+' '+a+'% '+p+'%'}})
 return '<div class="pad"><div class="ring" style="background:'+(items.length?'conic-gradient('+parts.map(x=>x.part).join(',')+')':'#eef2f6')+'"><div class="hub"><strong>'+items.length+'</strong><small>全部工单</small></div></div>'+parts.map(x=>'<div class="legend"><i style="background:'+x.c+'"></i>'+x.v+'<strong>'+x.n+'</strong></div>').join('')+'</div>'
}
function table(list){
 if(!list.length)return empty('暂无匹配工单')
 return '<div class="scroll"><table><thead><tr><th>工单 / 现象</th><th class="optional">应用</th><th>状态</th><th class="optional">证据</th><th>最近更新</th></tr></thead><tbody>'+list.map(s=>'<tr data-open="'+s.id+'"><td><button class="title" title="'+esc(s.description)+'">'+esc(s.title||s.description)+'</button><small>'+num(s.id)+(s.sample?' · 样本':'')+'</small></td><td class="optional">'+esc(s.product||(s.signals?.service==='OA'?'OA':'—'))+'</td><td>'+badge(s)+'</td><td class="optional">'+s.evidence.length+' 组</td><td class="micro">'+stamp(date(s))+'</td></tr>').join('')+'</tbody></table></div>'
}
function timeline(list){
 return list.length?'<div class="pad">'+list.map(([,id,t,r,a,st])=>'<button class="event" data-op="open:'+id+'"><span class="tile '+(st==='closed'?'green':'azure')+'">'+ic(st==='closed'?'check':'file',16)+'</span><span>'+esc(actions[a]||a)+' · '+num(id)+'<small>'+stamp(t)+'　'+esc(roles[r]||r)+' · '+esc(states[st]||st)+'</small></span></button>').join('')+'</div>':empty('暂无操作记录')
}
function filtered(){
 const q=query.toLowerCase().trim()
 if(view==='audit')return events.filter(x=>[num(x[1]),roles[x[3]],actions[x[4]],states[x[5]],...x].join(' ').toLowerCase().includes(q))
 return items.filter(s=>(view!=='book'||s.state==='closed')&&(view!=='approvals'||s.plan||s.attempts.length)&&(!filter||group(s)===filter)&&(num(s.id)+JSON.stringify(s)).toLowerCase().includes(q))
}
function rows(){
 const all=filtered(),pages=Math.max(1,Math.ceil(all.length/10))
 page=Math.min(Math.max(0,page),pages-1)
 const part=all.slice(page*10,page*10+10)
 $('rows').innerHTML=(view==='audit'?timeline(part):table(part))+'<div class="line pager"><small>共 '+all.length+' 条记录</small><div class="group">'+(page?btn('上一页','prev'):'')+'<small>'+(page+1)+' / '+pages+'</small>'+(page<pages-1?btn('下一页','next'):'')+'</div></div>'
}
function controls(s){
 if(online){
  if(s.sample)return btn('复制为演练工单','clone','primary','plus')
  return btn('添加调查记录','note','primary','file')+(s.state==='closed'?btn('重新打开','resume'):btn('归档','finish'))
 }
 const r=role,t=s.state,ops=[]
 if(s.route){
  if(r==='tech')ops.push('edit')
  if(t==='investigate'){
   if(r==='tech'&&['backend','endpoint_import'].includes(s.route))ops.push('import')
   if(r==='tech'&&s.route==='ask_endpoint')ops.push('request_endpoint')
   if(r==='user'&&s.route==='await_consent')ops.push('allow_summary')
   if(['user','tech'].includes(r))ops.push('cancel')
  }
 }else{
  if(r==='user'){
   if(t==='consent')ops.push('consent')
   if(t==='confirm')ops.push('resolved','retry')
   if(['collect','approval','approved','consent','confirm'].includes(t))ops.push('cancel')
  }
  if(r==='tech'){
   if(['approval','collect','consent','approved','paused'].includes(t))ops.push('takeover')
   if(['human','paused'].includes(t))ops.push('retry')
   const last=s.attempts.at(-1)
   if(['human','confirm'].includes(t)&&last?.after&&!last.plan.reverse)ops.push('rollback')
  }
  if(t==='approval'&&s.plan?.scope===r)ops.push('approve','deny')
  if(t==='approved'&&r==='execute')ops.push('execute')
  if(t==='review'&&r==='review')ops.push('publish','reject')
 }
 return ops.map((k,i)=>btn(({edit:'补充调查信息',import:'导入证据'})[k]||actions[k],['edit','import'].includes(k)?k:'action:'+k,i?'':'primary')).join('')||'<small>当前角色没有可执行操作</small>'
}
function renderDetail(s){
 const ctx=s.context||{},sig=s.signals||{},ev=s.evidence||[],logs=events.filter(x=>x[1]===s.id)
 const steps={consent:'用户同意后，采集本机实验配置、系统类别及测试请求状态。',collect:'在实验目录运行 python agent.py '+s.id,approval:'由'+(roles[s.plan?.scope]||'对应管理员')+'核对变更计划。',approved:'等待执行员复核并执行。',confirm:'请用户验证原始业务是否恢复。',reconcile:'执行结果未知，须人工核实，禁止重复执行。',review:'等待知识审核员复核本次案例。',closed:'工单已归档。',paused:'已经暂停，请工程师核查。'}
 const tabs=['调查概况','证据记录 '+ev.length,'维修与复测','知识与案例',...(mayAudit()?['操作记录']:[])]
 const block=(t,x)=>'<div class="block"><h3>'+esc(t)+'</h3>'+x+'</div>'
 const lines=a=>a?.length?'<ul>'+a.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul>':'<p class="muted">暂无记录</p>'
 const body=[
 ()=>block('故障描述','<p>'+esc(s.description)+'</p>')+block('工程师确认',lines(ctx.confirmed))+block('已完成的检查',lines(sig.checks_done||ctx.checks_done))+block('工程师初判 · 待核实','<p>'+esc(sig.hint||ctx.engineer_hint||'未填写')+'</p>')+block('调查假设',lines(s.hypotheses))+(s.advice?block(s.advice.mode,adviceBody(s)):'')+(s.notes?.length?block('调查记录',lines(s.notes)):'')+(s.history?.length?details('历次修订',s.history):''),
 ()=>ev.length?ev.map(e=>block('证据 #'+e.id+' · '+e.source,'<small>'+stamp(e.at)+'　'+esc(e.status||'')+'</small><p>'+esc(e.reasons?.join('、')||e.rows?.at(-1)?.code||'')+'</p>'+details('查看原始记录',e))).join(''):empty('尚无证据'),
 ()=>planView(s)+(s.attempts.length?s.attempts.map((x,i)=>block('执行 '+(i+1)+' · '+(x.result||'复测记录'),details('查看执行和复测详情',x))).join(''):''),
 ()=>block('已匹配知识',s.hits?.length?s.hits.map(x=>'<p>'+esc(x.answer)+'</p>'+details('适用条件',x)).join(''):empty('未命中知识'))+(s.case?block(s.published?'已发布案例':'案例记录','<p>'+esc(s.case.answer)+'</p>'+details('完整案例',s.case)):''),
 ()=>timeline(logs)]
 const info=def('来源',s.sample?'隔离实验样本':online?'浏览器本地':'本机后端')+def('应用',[s.product,s.version,s.os].filter(Boolean).join(' '))+def('用户代号',ctx.subject)+def('请求编号',ctx.request_id)+def('现象',s.code||sig.symptom)+def('最新操作',stamp(date(s)))+def('证据引用',s.refs?.map(x=>'#'+x).join('、')||(s.ref?'#'+s.ref:''))
 const step=s.answer||s.next_step||steps[s.state]||s.finding||'请补充调查记录。'
 $('main').innerHTML='<div id="detail">'+btn('返回'+pages[view],'back','link')+'<div class="heading"><div><h2>'+num(s.id)+' · '+esc(states[s.state])+'</h2><h1>'+esc((s.title||s.description).slice(0,60))+'</h1></div>'+badge(s)+'</div><div class="layout"><div class="stack"><section class="panel pad">'+(s.sample?'<small>历史样本只读，可复制为独立的本地演练工单。</small>':'')+'<div class="callout"><h3>下一步</h3>'+esc(step)+'</div>'+(s.finding&&s.finding!==step?'<p>'+esc(s.finding)+'</p>':'')+'<div class="actions">'+controls(s)+'</div></section><section class="panel"><div class="tabs">'+tabs.map((x,i)=>btn(x,'tab:'+i,i===tab?'selected':'')).join('')+'</div><div class="pad">'+body[tab]()+'</div></section></div>'+panel('工单信息','<dl class="pad">'+info+'</dl>')+'</div></div>'
}
function planView(s){
 const p=s.plan
 if(!p)return empty('没有维修方案')
 return '<h3>变更计划</h3><dl>'+def('目标',p.target)+def('影响范围',p.impact)+def('风险',p.risk)+def('有效期至',stamp(p.expires))+def('回滚',p.rollback)+def('复测',p.verify)+'</dl><pre>'+esc(JSON.stringify({修改前:p.old,修改后:p.new},null,2))+'</pre>'+details('完整计划及授权',{plan:p,grant:s.grant})
}
function dialog(title,body,submit,done){
 const box=$('modal')
 box.innerHTML=head('<placeholder>',btn('关闭','close','link','x')).replace('<h2>&lt;placeholder&gt;</h2>','<h2 id="dlgTitle">'+esc(title)+'</h2>')+'<form id="editor">'+body+'<p id="err" class="error" role="alert"></p><div class="actions">'+btn('取消','close')+(submit?'<button class="primary">'+esc(submit)+'</button>':'')+'</div></form>'
 $('editor').onsubmit=async e=>{
  e.preventDefault()
  if(!done||updating)return
  updating=true
  const b=e.submitter;if(b)b.disabled=true
  try{await done(Object.fromEntries(new FormData(e.target)));box.close()}
  catch(err){notice(err.message)}
  finally{updating=false;if(b)b.disabled=false}
 }
 box.showModal()
}
function field(name,label,value='',big=false,required=false,max=180){
 const attrs=' name="'+name+'" maxlength="'+max+'"'+(required?' required':'')
 return '<label class="'+(big?'wide':'')+'">'+esc(label)+(big?'<textarea'+attrs+'>'+esc(value)+'</textarea>':'<input'+attrs+' value="'+esc(value)+'">')+'</label>'
}
async function change(s,op,data={}){
 const prior=epoch
 let next
 if(online)next=window.deskDemo.change(s,op,data)
 else if(op==='new')next=await api('/sessions',data)
 else{
  const extra=op==='edit'?'/context':op==='import'?'/observations':''
  next=await api('/sessions/'+s.id+extra,{...(extra?data:{action:op,digest:s.hash||''}),rev:s.rev})
 }
 if(prior!==epoch)return
 if(op==='new'){view='tickets';query=filter='';page=0}
 selected=next.id;tab=0
 await sync()
}
function form(existing,clone=false){
 const s=existing||{},c=s.context||{},edit=existing&&!clone
 let fields=edit?'':field('description','故障现象',s.description,true,true,600)+field('product','应用',s.product,false,false,50)+field('version','版本',s.version,false,false,25)+field('os','操作系统',s.os,false,false,25)+field('code','错误码',s.code,false,false,30)+field('feature','故障特征',s.feature,false,false,50)
 fields+=field('subject','用户代号',c.subject,false,false,80)+field('request_id','请求编号',c.request_id,false,false,80)+field('checks_done','已排查项目及结果，每行一项',c.checks_done?.join('\n'),true,false,2000)
 if(s.status==='active')fields='<div class="callout wide copy">'+esc(s.answer)+'</div>'+fields
 if(role!=='user')fields+=field('confirmed','已确认事实，每行一项',c.confirmed?.join('\n'),true,false,2000)+field('engineer_hint','初步判断',c.engineer_hint)
 dialog(edit?'修订调查信息':'新建工单','<p class="muted">'+(online?'仅保存在当前浏览器，请使用虚构数据。':edit?'原证据保留，新一轮调查会重新关联证据。':'仅供隔离测试，勿填写凭据或真实员工信息。')+'</p><div class="fields">'+fields+'</div>',edit?'保存并重新调查':'提交',async d=>{
  for(const k of ['checks_done','confirmed'])d[k]=(d[k]||'').split(/\r?\n/).map(x=>x.trim()).filter(Boolean)
  if(!edit&&d.description.trim().length<2)throw Error('请填写至少两个字符的故障现象。')
  await change(s,edit?'edit':'new',d)
 })
}
function observations(s){
 const ep=s.route==='endpoint_import',sources=ep?['endpoint']:['gateway','oa']
 const opts={gateway:['RULE_BLOCK','FORWARD'],oa:['ROLE_REQUIRED'],endpoint:['LOCAL_POLICY_DENY']}
 dialog('导入本次请求的查询结果','<p class="muted">用户 '+esc(s.context.subject)+' · 请求 '+esc(s.context.request_id)+'。仅选择已核实的结果，无读取权限请选择 ACCESS_DENIED。</p><div class="fields">'+sources.map(k=>'<label>'+({gateway:'网关',oa:'OA 后台',endpoint:'终端策略'})[k]+'<select name="'+k+'" required><option value="">选择结果</option>'+[...opts[k],'NO_MATCH','ACCESS_DENIED','TIMEOUT','DATA_LOST','PARTIAL','NOT_ENABLED'].map(v=>'<option>'+v+'</option>').join('')+'</select></label>').join('')+field('raw','可选，粘贴完整 JSON 将替代上方选择','',true,false,40000)+'</div>','校验证据并分流',async d=>{
  let data={}
  if(d.raw.trim())data=JSON.parse(d.raw)
  else for(let k of sources){
   let v=d[k],ok=opts[k].includes(v)
   data[k]={status:ok||v==='NO_MATCH'?'OK':v,events:ok?[{user:s.context.subject,rid:s.context.request_id,reason:v}]:[]}
  }
  await change(s,'import',data)
 })
 $('editor').elements.raw.oninput=e=>{for(const k of sources)$('editor').elements[k].required=!e.target.value.trim()}
}
function exportData(){
 const blob=new Blob([JSON.stringify(current()||filtered(),null,2)],{type:'application/json'})
 const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='DeskLab-'+view+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)
}
function handle(op){
 const [name,v]=op.split(':'),s=current()
 if(name==='ai')return aiDialog(v,op.split(':')[2])
 if(name==='replan')return dialog('重新分析','<p>将使用当前配置复核工单，不执行维修。</p>','确认',async()=>{await api('/sessions/'+s.id+'/analyze',{rev:s.rev});await sync()})
 if(name==='link')return linkDialog(v,op.split(':')[2])
 if(name==='cfg')return configure(v,op.split(':')[2])
 if(name==='use')return form(config.templates.find(x=>x.id===v),true)
 if(name==='close')return $('modal').close()
 if(name==='go')return go(v)
 if(name==='queue')return go('tickets',v)
 if(name==='open'){selected=Number(v);tab=view==='approvals'?2:view==='book'?3:view==='audit'?4:0;render();return}
 if(name==='tab'){tab=Number(v);render();return}
 if(name==='back'){selected=null;render();return}
 if(name==='next'||name==='prev'){page+=name==='next'?1:-1;rows();return}
 if(name==='refresh')return sync()
 if(name==='logout')return logout()
 if(name==='new')return form()
 if(name==='clone'||name==='edit')return form(s,name==='clone')
 if(name==='import')return observations(s)
 if(name==='action')return dialog(actions[v],'<p>'+num(s.id)+' · '+esc(s.description)+'</p>'+(['approve','execute','rollback','deny'].includes(v)?planView(s):'<div class="callout">'+esc(actions[v])+'，请核对本次工单和操作范围。</div>'),'确认'+actions[v],()=>change(s,v))
 if(name==='note')return dialog('添加调查记录',field('note','观察、证据或下一步','',true,true,600),'保存',d=>change(s,'note',d))
 if(['finish','resume'].includes(name))return dialog(actions[name],'<p>'+esc(s.description)+'</p>','确认',()=>change(s,name))
 if(name==='export')return exportData()
 if(name==='help')return dialog('使用说明',online?'<p>这是私有演练空间。样本可查看证据、审批和审计历史。新建或复制的工单仅保存在本浏览器，可添加记录、归档和导出。没有接入企业设备、模型或维修服务。</p><p class="callout">请勿输入真实业务信息。清除站点数据会删除本地演练工单。需要真实接口时，请启动仓库中的 FastAPI 版本。</p>':'<p>用 tech 密钥创建工单。OA 403 请提供用户代号和请求编号，核对后台记录后导入证据。仅在需要时申请终端摘要。</p><p class="callout">单击右上角角色退出并切换密钥。审批、执行与审核各自独立。数据每 15 秒刷新一次，编辑期间暂停。</p>',null)
}
document.addEventListener('click',e=>{
 const a=e.target.closest('[data-op],[data-open]')
 if(a)handle(a.dataset.op||'open:'+a.dataset.open)
})
render()
if(online)sync()
else setInterval(()=>{if(role&&!document.hidden&&!$('modal').open&&!updating&&document.activeElement?.tagName!=='INPUT')sync(false)},15000)
