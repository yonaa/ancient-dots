const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch({channel:'chrome'});const errs=[];
for(const [w,h] of [[1440,900],[1280,800],[390,844]]){
 const p=await b.newPage({viewport:{width:w,height:h}});p.on('pageerror',e=>errs.push(e.message));
 await p.goto('http://localhost:8765/');await p.waitForSelector('#load',{state:'detached',timeout:60000});
 await p.selectOption('#places',{index:3});await p.waitForTimeout(300);
 const pinned=await p.textContent('#pin b');
 await p.selectOption('#places','');await p.waitForTimeout(200);
 const off=await p.textContent('#pin b');
 const r=await p.evaluate(()=>{const a=document.querySelector('aside');return{docH:document.documentElement.scrollHeight,vh:innerHeight,asideH:a.offsetHeight,asideScroll:a.scrollHeight}});
 console.log(w,h,pinned,'|',off,JSON.stringify(r));await p.screenshot({path:`build/compact-${w}.png`,fullPage:true});}
console.log('errors',errs);await b.close()})();
