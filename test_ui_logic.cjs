// Plain JS unit test, no browser. Stub only DOM and network boundaries.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const data=JSON.parse(fs.readFileSync('results/software.json')).cases
const nodes={}
function element(tag){return {tag,style:{},value:'',children:[],append(v){this.children.push(v)},replaceChildren(){this.children=[]}}}
const document={getElementById:id=>nodes[id]??=element(id),createElement:element}
const ctx=vm.createContext({document,fetch:async path=>({ok:true,json:async()=>path==='/sessions'?data.map(x=>x.session):data[0].events})})
vm.runInContext(fs.readFileSync('index.html','utf8').split('<script>')[1].split('</script>')[0],ctx)
;(async()=>{
 await nodes.refresh.onclick()
 assert.equal(nodes.list.children.length,4)
 for(let i=0;i<4;i++){
  nodes.list.children[i].onclick()
  assert.ok(nodes.detail.children.some(x=>x.textContent.includes('已归档')))
 }
 nodes.filter.value='unexpected end of file'
 nodes.filter.oninput()
 assert.equal(nodes.list.children.length,1)
 await nodes.audit.onclick()
 assert.ok(nodes.log.textContent.includes('consume'))
 const investigation={id:77,state:'investigate',description:'OA 403',route:'backend',next_step:'导入记录',
  context:{subject:'A',request_id:'req',confirmed:[],checks_done:[],engineer_hint:''},
  signals:{symptom:'403',checks_done:[]},refs:[],attempts:[],rev:1}
 let last
 ctx.fetch=async (path,options)=>{
  if(options.body) last={path,...JSON.parse(options.body)}
  return {ok:true,json:async()=>[investigation]}
 }
 nodes.filter.value=''
 await nodes.refresh.onclick()
 const findButton=label=>nodes.detail.children.find(x=>x.tag==='button'&&x.textContent===label)
 assert.ok(findButton('校验证据并分流'))
 nodes.detail.children.find(x=>x.tag==='textarea').value=JSON.stringify({oa:{status:'OK',events:[]},gateway:{status:'OK',events:[]}})
 await findButton('校验证据并分流').onclick()
 assert.equal(last.path,'/sessions/77/observations')
 assert.equal(last.rev,1)
 investigation.route='ask_endpoint'
 await nodes.refresh.onclick()
 await findButton('工程师申请终端摘要').onclick()
 assert.equal(last.action,'request_endpoint')
 investigation.state='human'
 investigation.route='conflict'
 await nodes.refresh.onclick()
 assert.ok(!findButton('执行变更')&&!findButton('重新调查'))
 console.log('PASS JS unit: OA evidence import, request and conflict controls.')
 console.log('PASS JS unit: archived sessions, selection, evidence filtering, audit rendering. Stub DOM and fetch.')
})().catch(e=>{console.error(e);process.exitCode=1})
