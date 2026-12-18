const {chromium}=require('playwright');(async()=>{const b=await chromium.launch({channel:'chrome'});
const errs=[];const p=await b.newPage({viewport:{width:1400,height:820}});p.on('pageerror',e=>errs.push(e.message));
await p.goto('http://localhost:8765/');await p.waitForSelector('#load',{state:'detached'});
await p.click('#flat');await p.click('#places button:nth-child(2)');
for(const v of [500,250,0]){await p.$eval('#t',(e,v)=>{e.value=v;e.dispatchEvent(new Event('input'))},v);await p.waitForTimeout(1500);await p.screenshot({path:`build/m${v}.png`})}
await p.mouse.move(500,400);await p.mouse.down();await p.mouse.move(700,400,{steps:5});await p.mouse.up();await p.waitForTimeout(300);await p.screenshot({path:'build/mdrag.png'});
await p.setViewportSize({width:400,height:850});await p.waitForTimeout(500);await p.screenshot({path:'build/mmob.png'});
console.log('scrollW',await p.evaluate(()=>document.documentElement.scrollWidth),'errors',errs);await b.close()})();
