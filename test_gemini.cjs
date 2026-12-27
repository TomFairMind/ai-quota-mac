const fs=require('node:fs'), path=require('node:path'),vm=require('node:vm'), assert=require('node:assert/strict');
const root=path.resolve(__dirname,'GeminiUsage');
const source=f=>fs.readFileSync(path.join(root,f),'utf8');
const loc=new URL('https://gemini.google.com/usage');
const read=vm.runInNewContext(source('values.js')+'\ngeminiReading');
const cn=['当前用量\ninfo\n已使用 0%\n重置时间：4:17','每周限额\n重置时间：1月2日22:17\n已使用 0%'];
const en=['Current usage\n25% used\nResets at 12:08 AM','Weekly limit\nResets Jan 2, 10:17 PM\n100% used'];
function fixture(rows=cn,fresh='刚刚更新',status='额外用量\n已关闭arrow_forward_ios') {
 const area={innerText:'PRO\n'+fresh,querySelectorAll:()=>[{innerText:status}]};
 const list={closest:()=>area,children:rows.map(innerText=>({innerText}))};
 return {body:area,querySelector:s=>s.includes('aria-label')?list:null};
}
const parse=(doc,zone='Asia/Tokyo')=>JSON.parse(JSON.stringify(read(doc,loc,zone)));
assert.deepEqual(parse(fixture()),{short:[0,'4:17'],week:[0,'1月2日22:17'],zone:'Asia/Tokyo'});
assert.deepEqual(parse(fixture(en,'Updated just now','Extra usage Off'),'America/New_York'),{short:[25,'0:08'],week:[100,'1月2日22:17'],zone:'America/New_York'});
assert.deepEqual(parse(fixture([en[0].replace('12:08 AM','12:08 PM'),en[1].replace('Jan 2, 10:17 PM','2 Jan at 22:17')],'Just updated','Extra usage Off'),'Europe/London'),{short:[25,'12:08'],week:[100,'1月2日22:17'],zone:'Europe/London'});
for (const doc of [fixture(cn,'1 分钟前更新'),fixture(cn,undefined,'额外用量 已开启'), fixture([cn[0]]),fixture([cn[0],cn[1],cn[1]]),fixture([cn[0],cn[1].replace('0%','101%')]),fixture([cn[0],cn[1].replace('1月2日','')]),fixture([en[0],en[1].replace('Jan','aaa')]),fixture([cn[0],cn[1].replace('22:17','31:17')])]) assert.equal(parse(doc),null);
async function cycle({tag=true,touch=false,switchDoc=false,signIn=false}={}) {
 const request=''+Date.now(),url=new URL(loc);if(tag)url.hash='#aiquota-mac-'+request;
 const sender={frameId:0,origin:url.origin,documentId:'same',tab:{id:71},url:url.href};
 let receive,check,timer,pointer,removed,native;
 const runtime={onMessage:{addListener:fn=>receive=fn},sendNativeMessage:async(host,msg)=>{assert.equal(host,'org.aiquota.mac.gemini');native=msg;return {ok:true}}};
 const tabs={sendMessage:async(id,note,opt)=>{assert.equal(id,71);assert.equal(opt.documentId,'same');if(switchDoc) throw Error('changed');return new Promise(done=>check(note,{},done));},remove:async id=>{removed=id;}};
 vm.runInNewContext(source('return.js'),{chrome:{runtime,tabs},URL});
 const mock={onMessage:{addListener:fn=>check=fn},sendMessage:msg=>new Promise(done=>receive(msg,sender,done))};
 const context={chrome:{runtime:mock},Intl,location:url,document:signIn?{body:{},querySelector:s=>s.startsWith('a[')?{}:null}:fixture(),setInterval:fn=>timer=fn,clearInterval:()=>{},addEventListener:(event,fn)=>{if(event==='pointerdown')pointer=fn}};
 vm.runInNewContext(source('values.js')+'\n'+source('read.js'),context);
 if(!tag){assert(!timer);return}
 if(touch)pointer();
 await timer();if(signIn){assert(!native&&!removed);return;}
 assert.equal(native.request,request);assert.equal(native.result.short[0],0);assert.equal(removed,touch||switchDoc?undefined:71);
}
(async()=>{for(const opt of [{},{tag:false},{touch:true},{switchDoc:true},{signIn:true}])await cycle(opt);console.log('Passed: CN, US, UK, 8 exclusions, 5 tab scenarios')})().catch(e=>{console.error(e);process.exitCode=1});
