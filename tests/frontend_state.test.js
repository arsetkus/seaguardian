// Run the real dashboard script in a small DOM harness, without a browser/API dependency.
const {readFileSync}=require('node:fs');
const vm=require('node:vm');
const assert=require('node:assert/strict');
const elements=new Map();
function element(id='') {return {id,textContent:'',className:'',hidden:false,disabled:false,dataset:{},handlers:{},
  addEventListener(name,fn){this.handlers[name]=fn;},replaceChildren(){},append(){},click(){},setAttribute(){}};}
function get(id){if(!elements.has(id))elements.set(id,element(id));return elements.get(id);}
const buttons=['arm','recover','cruise','sos','reset','release'].map(action=>Object.assign(element(),{dataset:{action}}));
const good={run_id:'a'.repeat(32),mode:'qnx',connected:true,error:null,history:[],simulator:{heartbeat:true,gps:'healthy',auto_ack:true,link:true},
  engine:{state:'NORMAL',reason:'inputs_healthy',emergency:false,speed:12,lat:-8.65,lon:115.22,presence_ok:true,sensor_ok:true,output:'IDLE',rejected:0,received_at:'2026-11-30T00:00:00Z',uptime_ms:100,target_platform:'QNX 8.0'}};
const context=vm.createContext({console,AbortController,Blob,URL,fetch:async()=>({ok:true,json:async()=>structuredClone(good)}),
  setTimeout:()=>0,clearTimeout:()=>{},document:{getElementById:get,querySelectorAll:()=>buttons,createElement:()=>element()}});
vm.runInContext(readFileSync('app/web/app.js','utf8'),context);
const run=code=>vm.runInContext(code,context);
async function settle(){for(let i=0;i<8;i++)await Promise.resolve();}
(async()=>{
  await settle();
  assert.equal(get('sensor').textContent,'HEALTHY');
  context.fetch=async()=>{throw new Error('network unavailable');};
  await run('refresh()');
  for(const id of ['presence','sensor','output'])assert.equal(get(id).textContent,'UNKNOWN');
  for(const id of ['speed','latitude','longitude'])assert.equal(get(id).textContent,'—');
  assert.equal(get('state').textContent,'UNKNOWN');
  assert(buttons.filter(b=>['arm','recover','cruise','sos'].includes(b.dataset.action)).every(b=>b.disabled));
  for(const mode of ['paused','replay','ended']){
    run('paused=false; replay=null; ended=false;');
    let reject;
    context.fetch=()=>new Promise((_,r)=>{reject=r;});
    const pending=run('refresh()');
    run(mode==='replay'?'replay={run_id:"recorded"};':`${mode}=true;`);
    get('state').textContent=`protected-${mode}`;
    get('connection').textContent=`protected-${mode}`;
    reject(new Error('late failure')); await pending;
    assert.equal(get('state').textContent,`protected-${mode}`);
    assert.equal(get('connection').textContent,`protected-${mode}`);
  }
  run('paused=false; replay=null; ended=false;');
  context.fetch=async()=>({ok:true,json:async()=>({...structuredClone(good),connected:false,error:'adapter terminated',adapter_stop_reason:'serial_disconnect'})});
  await run('refresh()');
  assert.equal(get('output').textContent,'UNKNOWN');
  assert.equal(get('state').textContent,'UNKNOWN');
  console.log('PASS: live failure clears health; late failures preserve paused/replay/ended views; disconnected adapter is UNKNOWN');
})().catch(e=>{console.error(e);process.exitCode=1;});
