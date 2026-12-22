// Playwright check: page loads, Earth-then facts match data/env/env.json at a few ages, strips + cursor, no errors, no phone overflow.
// Run: python3 -m http.server 8765 -d app &   then   NODE_PATH=~/node_modules node build/test.js
const {chromium}=require('playwright'),fs=require('fs'),assert=require('assert');
const src=fs.existsSync('data/env/env.json')?'data/env/env.json':'app/env.json';   // data/ is gitignored; fall back to the packed copy
const env=JSON.parse(fs.readFileSync(src));
const T=env.temp||[],SEA=env.sea_vdm_m||env.sea,G=env.genera_stage||env.gen.map(g=>({max:g[0],min:g[1],genera:g[2]}));
const lerp=(s,t)=>{s=[...s].sort((a,b)=>a[0]-b[0]);const hi=s.findIndex(p=>p[0]>=t);if(hi<=0)return s[Math.max(hi,0)][1];const a=s[hi-1],b=s[hi];return a[1]+(b[1]-a[1])*(t-a[0])/(b[0]-a[0])};
const expect={
 66:{temp:lerp(T,66).toFixed(1)+' °C',ext:'End-Cretaceous'},
 252:{temp:lerp(T,252).toFixed(1)+' °C',ext:'End-Permian'},
 445:{temp:lerp(T,445).toFixed(1)+' °C',ext:'End-Ordovician'},
 120:{temp:lerp(T,120).toFixed(1)+' °C',ext:null}};
for(const a in expect){expect[a].sea=Math.round(lerp(SEA,+a));expect[a].gen=G.find(g=>a>=g.min&&a<g.max).genera.toLocaleString('en')}
(async()=>{const b=await chromium.launch({channel:'chrome'});const errs=[];
for(const [w,h] of [[1440,900],[390,844]]){
 const p=await b.newPage({viewport:{width:w,height:h}});
 p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>m.type()==='error'&&errs.push(m.text()));
 await p.goto('http://localhost:8765/');await p.waitForSelector('#load',{state:'detached',timeout:60000});
 await p.waitForSelector('#f-temp b:not(:empty)');
 assert.equal(await p.locator('#strips button').count(),4,'4 strips');
 for(const a of Object.keys(expect)){
  await p.$eval('#t',(e,a)=>{e.value=500-a;e.dispatchEvent(new Event('input'))},+a);
  const g=await p.evaluate(()=>{const v=k=>{const d=document.getElementById('f-'+k);return d.hidden?null:d.querySelector('b').textContent};
   return{temp:v('temp'),co2:v('co2'),o2:v('o2'),sea:v('sea'),div:v('div'),nl:v('nl'),ext:v('ext'),extName:document.querySelector('#f-ext span').textContent,co2Label:document.querySelector('#f-co2 span').textContent,cur:document.getElementById('cur').style.left}});
  const x=expect[a];
  assert.equal(g.temp,x.temp,`temp @${a}`);
  assert.ok(g.sea.startsWith((x.sea>0?'+':'')+x.sea+' m'),`sea @${a}: ${g.sea} vs ${x.sea}`);
  assert.ok(g.div.startsWith(x.gen),`genera @${a}: ${g.div} vs ${x.gen}`);
  assert.ok(x.ext?g.extName===x.ext&&/% of species lost/.test(g.ext):g.ext===null,`extinction @${a}: ${g.ext}`);
  assert.ok(+a<=66?/ppm$/.test(g.co2)&&g.co2Label==='CO₂':/pre-industrial$/.test(g.co2)&&g.co2Label==='CO₂, model',`co2 unit @${a}: ${g.co2}`);
  assert.ok(/coarse|about/.test(g.o2),`o2 @${a}`);
  assert.equal(parseFloat(g.cur).toFixed(1),((500-a)/5).toFixed(1),`cursor @${a}`);
  if(w===1440)console.log(a,JSON.stringify(g));
 }
 await p.$eval('#t',e=>{e.value=500-252;e.dispatchEvent(new Event('input'))});await p.waitForTimeout(600);
 const r=await p.evaluate(()=>{const a=document.querySelector('aside');return{scrollW:document.documentElement.scrollWidth,docH:document.documentElement.scrollHeight,asideH:a.offsetHeight,asideS:a.scrollHeight}});
 console.log(w,h,JSON.stringify(r));
 assert.ok(r.scrollW<=w,'no horizontal overflow');
 if(w>800)assert.ok(r.docH<=h&&r.asideS<=r.asideH+1,'desktop: page and side panel fit without scrolling');
 // tap a strip opens its fact row with the source
 await p.click('#strips button[data-f="sea"]');assert.ok(await p.$eval('#f-sea',d=>d.open),'strip tap opens row');
 await p.screenshot({path:`build/env-${w}.png`,fullPage:w<800});
}
console.log('errors',errs);assert.equal(errs.length,0,'console errors');await b.close();console.log('PASS')})().catch(e=>{console.error('FAIL',e.message);process.exit(1)});
