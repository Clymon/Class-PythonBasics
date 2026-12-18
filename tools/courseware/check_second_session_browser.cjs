const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright');
const fs=require('fs'),path=require('path'),os=require('os');const {pathToFileURL}=require('url');
(async()=>{
 const root=path.resolve(__dirname,'../..'),out=root+'/.tmp/s02-browser';fs.mkdirSync(out,{recursive:true});
 const browser=await chromium.launch({headless:true,...(process.env.COURSEWARE_BROWSER?{executablePath:process.env.COURSEWARE_BROWSER}:{channel:'chrome'})});
 const issues=[],errors=[],imageIssues=[],unexpectedRequests=[];let states=0,pages=0;
 for(const offline of [false,true]){
  const context=await browser.newContext({offline,viewport:{width:1280,height:720}}),page=await context.newPage();
  page.on('pageerror',e=>errors.push(e.message));
  let filename=root+'/courseware/历史工作稿/课堂展示_第2课_数字与运算符.html';
  if(offline){const dir=fs.mkdtempSync(path.join(os.tmpdir(),'s02-isolated-'));filename=dir+'/lesson.html';fs.copyFileSync(root+'/courseware/历史工作稿/课堂展示_第2课_数字与运算符_单文件.html',filename);}
  const url=pathToFileURL(filename).href;
  if(offline)context.on('request',r=>{if(!r.url().startsWith('blob:')&&r.url().split('?')[0]!==url)unexpectedRequests.push(r.url());});
  await page.goto(url);await page.evaluate(()=>document.fonts.ready);
  imageIssues.push(...await page.locator('svg image').evaluateAll(async nodes=>{
   const unique=[...new Map(nodes.map(n=>[n.getAttribute('href'),n])).values()];
   return (await Promise.all(unique.map(async n=>{const src=n.getAttribute('href'),img=new Image();img.src=new URL(src,document.baseURI).href;try{await img.decode();}catch{return {src,error:'解码失败'};}return img.naturalWidth===Number(n.getAttribute('width'))&&img.naturalHeight===Number(n.getAttribute('height'))?null:{src,error:'尺寸不符'};}))).filter(Boolean);
  }));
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
  const demoNumber=ids.indexOf('s02-division')+1;await page.goto(url+'?slide='+demoNumber);
  let opened=context.waitForEvent('page');await page.locator('.slide.active .shot-frame:not([hidden]) > a').click();let popup=await opened;await popup.waitForLoadState();if(!await popup.locator('img').count())errors.push('原图未打开');await popup.close();
  opened=context.waitForEvent('page');await page.locator('.slide.active figcaption a').click();popup=await opened;await popup.waitForLoadState();if(!(await popup.locator('body').textContent()).includes('第二讲本机实拍'))errors.push('来源说明未内嵌');await popup.close();
  if(offline){await page.screenshot({path:out+'/第二讲单文件离线运行.png'});const refs=await page.locator('[src],[href]').evaluateAll(ns=>ns.flatMap(n=>['src','href'].map(k=>n.getAttribute(k)).filter(v=>v&&!/^(blob:|data:|https?:|#)/.test(v))));if(refs.length)errors.push('单文件仍有相对依赖');}
  await context.close();
 }
 const report={pages,states,issues,errors,imageIssues,unexpectedRequests,offline:true};fs.writeFileSync(out+'/report.json',JSON.stringify(report,null,2));console.log(JSON.stringify(report));await browser.close();if(pages!==42||issues.length||errors.length||imageIssues.length||unexpectedRequests.length)process.exitCode=1;
})().catch(e=>{console.error(e);process.exit(1)});
