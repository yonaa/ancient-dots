const {chromium}=require('playwright');(async()=>{const b=await chromium.launch({channel:'chrome',args:['--allow-file-access-from-files']});
const p=await b.newPage({viewport:{width:1500,height:700}});await p.goto('file://'+process.argv[2]);await p.waitForTimeout(1500);
await p.screenshot({path:process.argv[3],fullPage:true});await b.close()})();
