const {chromium}=require('playwright');(async()=>{const b=await chromium.launch({channel:'chrome'});const p=await b.newPage({viewport:{width:1440,height:900}});
await p.goto('http://localhost:8765/');await p.waitForSelector('#load',{state:'detached',timeout:60000});
console.log(await p.evaluate(()=>{const m=document.querySelector('main'),a=document.querySelector('aside');return JSON.stringify({rows:getComputedStyle(m).gridTemplateRows,mainH:m.offsetHeight,asideH:a.offsetHeight,asideScroll:a.scrollHeight,kids:[...m.children].map(e=>e.tagName)})}));await b.close()})();
