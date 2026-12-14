// Captures one JPEG per scene (1280x720) for each training video, logged in as that role.
const {chromium}=require('playwright');const fs=require('fs');const S=JSON.parse(fs.readFileSync('scenes.json'));
(async()=>{const b=await chromium.launch();
for (const [k,v] of Object.entries(S)){const ctx=await b.newContext({viewport:{width:1280,height:720}});const p=await ctx.newPage();const err=[];p.on('pageerror',x=>err.push(x.message));
 await p.goto('http://127.0.0.1:5077/account/login');await p.fill('input[name=email]',v.login);await p.fill('input[name=password]','demo12345');
 await p.press('input[name=password]','Enter');await p.waitForLoadState('networkidle').catch(()=>{});
 let i=0;for (const [u,c] of v.scenes){i++;const r=await p.goto('http://127.0.0.1:5077'+u,{waitUntil:'networkidle'}).catch(e=>null);
  const h=u.split('#')[1];if(h){await p.evaluate(x=>{const e=document.getElementById(x);if(e)e.scrollIntoView({block:'start'});window.scrollBy(0,-90)},h);}
  await p.waitForTimeout(300);await p.screenshot({path:`${k}_${String(i).padStart(2,'0')}.jpg`,type:'jpeg',quality:92});
  console.log(k,i,u,r&&r.status(),p.url().replace('http://127.0.0.1:5077',''));}
 if(err.length)console.log('ERR',k,err);await ctx.close();}
await b.close();})();
