const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright');
const fs=require('fs'),path=require('path'),os=require('os');
(async()=>{
 const root=path.resolve(__dirname,'../..'),out=root+'/.tmp/s01-standalone-browser';fs.mkdirSync(out,{recursive:true});
 const isolated=fs.mkdtempSync(path.join(os.tmpdir(),'s01-standalone-'));
 const filename=path.join(isolated,'lesson.html');
 fs.copyFileSync(root+'/courseware/历史工作稿/课堂展示_第1课_输入输出_单文件.html',filename);
 const browser=await chromium.launch({headless:true,...(process.env.COURSEWARE_BROWSER?{executablePath:process.env.COURSEWARE_BROWSER}:{channel:'chrome'})});
 const context=await browser.newContext({offline:true,viewport:{width:1280,height:720}});
 const page=await context.newPage(),errors=[],unexpectedRequests=[];
 page.on('pageerror',e=>errors.push(e.message));
 context.on('request',r=>{if(!r.url().startsWith('blob:')&&r.url().split('?')[0]!=='file://'+filename)unexpectedRequests.push(r.url());});
 await page.goto('file://'+filename);
 const imageIssues=await page.locator('svg image').evaluateAll(async nodes=>{
  const urls=[...new Set(nodes.map(n=>n.getAttribute('href')))];
  return (await Promise.all(urls.map(async src=>{const img=new Image();img.src=src;try{await img.decode();return img.naturalWidth?null:src;}catch{return src;}}))).filter(Boolean);
 });
 const pages=await page.locator('.slide').count();const expectedPages=(fs.readFileSync(root+'/courseware/历史工作稿/课堂展示_第1课_输入输出.html','utf8').match(/<section class="slide/g)||[]).length;const expectedStates=await page.locator('[data-shot-select]').count();let states=0;
 for(let n=1;n<=pages;n++){
  if(n>1)await page.locator('#next').click();
  if(await page.locator('.slide.active').count()!==1)throw new Error('翻页状态错误');
  const buttons=page.locator('.slide.active [data-shot-select]');
  for(let k=0;k<await buttons.count();k++){
   await buttons.nth(k).click();
   const selected=await buttons.nth(k).getAttribute('data-shot-select');
   if(!await page.locator('.slide.active [data-shot-frame="'+selected+'"]').isVisible())throw new Error('图片切换错误');
   states++;
  }
 }
 await page.keyboard.press('Home');await page.keyboard.press('ArrowRight');
 const keyboard=await page.locator('#counter').textContent();
 await page.goto('file://'+filename+'?slide=20');
 await page.locator('.slide.active [data-shot-select]').last().click();
 await page.screenshot({path:out+'/单文件离线运行.png'});
 const popupPromise=context.waitForEvent('page');
 await page.locator('.slide.active .shot-frame:not([hidden]) > a').click();
 const popup=await popupPromise;await popup.waitForLoadState();
 const originalImage=await popup.locator('img').evaluate(img=>img.complete&&img.naturalWidth>0);
 await popup.close();
 const sourcePromise=context.waitForEvent('page');
 await page.locator('.slide.active figcaption a').click();
 const source=await sourcePromise;await source.waitForLoadState();
 const embeddedProvenance=(await source.locator('body').textContent()).includes('本机PyCharm实拍');await source.close();
 await page.emulateMedia({media:'print'});
 const printAll=await page.locator('.slide').evaluateAll(nodes=>nodes.every(n=>getComputedStyle(n).display==='block'));
 const localReferences=await page.locator('[src],[href]').evaluateAll(nodes=>nodes.map(n=>n.getAttribute('src')||n.getAttribute('href')).filter(v=>! /^(blob:|data:|https?:|#)/.test(v)));
 const report={pages,states,offline:true,isolatedFiles:fs.readdirSync(isolated),imageIssues,errors,unexpectedRequests,keyboard,originalImage,embeddedProvenance,printAll,localReferences};
 fs.writeFileSync(out+'/report.json',JSON.stringify(report,null,2));console.log(JSON.stringify(report));await browser.close();
 if(pages!==expectedPages||states!==expectedStates||imageIssues.length||errors.length||unexpectedRequests.length||!originalImage||!embeddedProvenance||!printAll||localReferences.length)process.exitCode=1;
})().catch(e=>{console.error(e);process.exit(1)});
