const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright');
const fs=require('fs'),path=require('path'),os=require('os');const {pathToFileURL}=require('url');
(async()=>{
 const root=path.resolve(__dirname,'../..'),out=root+'/.tmp/s03-browser';fs.mkdirSync(out,{recursive:true});
 const browser=await chromium.launch({headless:true,...(process.env.COURSEWARE_BROWSER?{executablePath:process.env.COURSEWARE_BROWSER}:{channel:'chrome'})});
 const issues=[],errors=[],unexpectedRequests=[];let states=0,pages=0;
 for(const offline of [false,true]){
  const context=await browser.newContext({offline,viewport:{width:1280,height:720}}),page=await context.newPage();
  page.on('pageerror',e=>errors.push(e.message));
  let filename=root+'/courseware/历史工作稿/课堂展示_第3课_分支程序控制结构.html';
  if(offline){const dir=fs.mkdtempSync(path.join(os.tmpdir(),'s03-isolated-'));filename=dir+'/lesson.html';fs.copyFileSync(root+'/courseware/历史工作稿/课堂展示_第3课_分支程序控制结构_单文件.html',filename);}
  const url=pathToFileURL(filename).href;
  if(offline)context.on('request',r=>{if(!r.url().startsWith('blob:')&&r.url().split('?')[0]!==url)unexpectedRequests.push(r.url());});
  await page.goto(url);await page.evaluate(()=>document.fonts.ready);
  const ids=await page.locator('.slide').evaluateAll(ns=>ns.map(n=>n.id));pages=ids.length;
  for(const size of (offline?[{width:1280,height:720}]:[{width:1280,height:720},{width:1024,height:768}])){
   await page.setViewportSize(size);
   for(let n=0;n<ids.length;n++){
    await page.goto(url+'?slide='+(n+1));
    const buttons=page.locator('.slide.active [data-shot-select]'),count=await buttons.count();
    for(let k=0;k<Math.max(1,count);k++){
     if(count){await buttons.nth(k).click();states++;}
     const problem=await page.locator('.slide.active').evaluate(s=>{const b=s.getBoundingClientRect();return [...s.querySelectorAll('h1,h2,.clear-points,.clear-operation-list,.clear-standards,figure,pre,.shot-caption,.shot-source,figcaption')].filter(e=>{const r=e.getBoundingClientRect();return r.width&&r.height&&(r.bottom>b.bottom-20||r.right>b.right+1||r.left<b.left-1||(e.tagName==='PRE'&&e.scrollWidth>e.clientWidth+2));}).map(e=>({tag:e.tagName,text:e.textContent.slice(0,60)}));});
     if(problem.length)issues.push({offline,size,id:ids[n],state:k,problem});
     if(size.width===1280&&!offline)await page.screenshot({path:out+'/'+String(n+1).padStart(2,'0')+'-'+ids[n]+'-'+k+'.png'});
    }
   }
  }
  await page.keyboard.press('Home');await page.keyboard.press('ArrowRight');if(await page.locator('#counter').textContent()!=='2 / '+pages)errors.push('键盘翻页异常');
  await page.keyboard.press('End');if(await page.locator('#counter').textContent()!==pages+' / '+pages)errors.push('End导航异常');
  await page.emulateMedia({media:'print'});if(!await page.locator('.slide').evaluateAll(ns=>ns.every(n=>getComputedStyle(n).display==='block')))errors.push('打印未展开');await page.emulateMedia({media:'screen'});
  if(offline){await page.screenshot({path:out+'/第三讲单文件离线运行.png'});const refs=await page.locator('[src],[href]').evaluateAll(ns=>ns.flatMap(n=>['src','href'].map(k=>n.getAttribute(k)).filter(v=>v&&!/^(blob:|data:|https?:|#)/.test(v))));if(refs.length)errors.push('单文件仍有相对依赖');}
  await context.close();
 }
 const report={pages,states,issues,errors,unexpectedRequests,offline:true};fs.writeFileSync(out+'/report.json',JSON.stringify(report,null,2));console.log(JSON.stringify(report));await browser.close();if(pages!==34||issues.length||errors.length||unexpectedRequests.length)process.exitCode=1;
})().catch(e=>{console.error(e);process.exit(1)});
