const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs')
const nodes={}, document={getElementById(id){return nodes[id]??={value:'',innerHTML:'',close(){this.open=false}}},addEventListener(){}}
const item={id:1,description:'<img src=x>',state:'investigate',route:'backend',attempts:[],evidence:[]}
const fetch=async path=>({ok:true,json:async()=>({'/me':{role:'tech'},'/sessions':[item],'/audit':[]})[path]})
const ctx=vm.createContext({document,window:{},fetch,setInterval(){},setTimeout(){},clearTimeout(){}})
const run=s=>vm.runInContext(s,ctx)
async function test(){
 run(fs.readFileSync('console.js','utf8'))
 assert.match(nodes.main.innerHTML,/登录排障控制台/)
 await run("key='test';sync()")
 assert.match(nodes.main.innerHTML,/新建工单/)
 run("handle('open:1')")
 assert.match(nodes.main.innerHTML,/导入证据/)
 assert.doesNotMatch(nodes.main.innerHTML,/<img/)
 assert.match(nodes.main.innerHTML,/&lt;img/)
 for(const role of ['tech','backend','user','execute','endpoint','review']){
  ctx.testRole=role
  assert.equal(run("role=testRole; controls({attempts:[],state:'approval',plan:{scope:'backend'}}).includes('action:approve')"),role==='backend')
  assert.equal(run("controls({attempts:[],state:'approved'}).includes('action:execute')"),role==='execute')
  assert.equal(run("controls({attempts:[],state:'review'}).includes('action:publish')"),role==='review')
 }
 run('logout()')
 assert.equal(run('items.length+events.length+key.length'),0)
 console.log('PASS console rendering, escaping, role controls and logout')
}
test().catch(e=>{console.error(e);process.exitCode=1})
