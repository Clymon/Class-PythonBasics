const {chromium}=require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const fs=require('fs'),path=require('path');
(async()=>{
 const root=path.resolve(__dirname,'../..'),out=root+'/.tmp/s01-intro-browser';fs.mkdirSync(out,{recursive:true});
 const browser=await chromium.launch({headless:true,...(process.env.COURSEWARE_BROWSER ? {executablePath:process.env.COURSEWARE_BROWSER} : {channel:'chrome'})});
 const page=await browser.newPage({viewport:{width:1280,height:800}});const errors=[];page.on('pageerror',e=>errors.push(e.message));
 const url='file://'+root+'/courseware/历史工作稿/'+encodeURIComponent('课堂展示_第1课_输入输出.html');
 await page.goto(url);let shotChecks=0;const ids=await page.locator('.slide').evaluateAll(ss=>ss.map(s=>s.id));const issues=[];
 const imageIssues=await page.locator('svg image').evaluateAll(async images=>{
  const unique=new Map(images.map(e=>[e.getAttribute('href'),e]));
  return (await Promise.all([...unique].map(async ([src,e])=>{
   const img=new Image();img.src=new URL(src,document.baseURI).href;
   try{await img.decode();}catch{return {src,error:'图片未能载入'};}
   return img.naturalWidth!==Number(e.getAttribute('width'))||img.naturalHeight!==Number(e.getAttribute('height'))?{src,error:'声明尺寸与原图不符'}:null;
  }))).filter(Boolean);
 });
 async function measure(size,id,state){
  const problem=await page.locator('.slide.active').evaluate(s=>{
   const b=s.getBoundingClientRect();const footer=s.querySelector('.clear-footer')?.getBoundingClientRect();
   return [...s.querySelectorAll('h1,.body,.panel,.task,.step-controls,.numbered-code,.code-line code,pre,.visual-block,.knowledge-question,.knowledge-content,.clear-operation-list,figure,.clear-footer,.clear-standards,.clear-points')].filter(e=>{const x=e.getBoundingClientRect();const panel=e.closest('.panel');const inner=panel?.getBoundingClientRect();return x.width&&x.height&&((e.matches('.code-line code')&&inner&&x.right>inner.right-10)||x.bottom>b.bottom-20||(footer&&!e.classList.contains('clear-footer')&&x.bottom>footer.top-8)||x.right>b.right+1||x.left<b.left-1||e.scrollWidth>e.clientWidth+2&&(e.classList.contains('numbered-code')||e.tagName==='PRE'))}).map(e=>({tag:e.tagName,cls:e.className,text:e.textContent.slice(0,35)}));
  });
  if(problem.length)issues.push({size,id,state,problem});
 }
 for(const size of [{width:1280,height:720},{width:1024,height:768}]){
  await page.setViewportSize(size);
  for(let i=0;i<ids.length;i++){
   await page.goto(url+'?slide='+(i+1));
   const steps=await page.locator('.slide.active .step-frame').count();
   if(steps){
    for(let k=0;k<steps;k++){
     if(k)await page.locator('.slide.active [data-step-next]').click();
     await measure(size,ids[i],k);
     if(size.width===1280)await page.screenshot({path:out+'/'+ids[i]+'-state-'+k+'.png'});
    }
   }else await measure(size,ids[i],0);
   const shotButtons=await page.locator('.slide.active [data-shot-select]').count();
   for(let shot=0;shot<shotButtons;shot++){
    await page.locator('.slide.active [data-shot-select]').nth(shot).click();
    await measure(size,ids[i],'shot-'+shot);shotChecks++;
    if(size.width===1280)await page.screenshot({path:out+'/'+ids[i]+'-shot-'+shot+'.png'});
   }
   if(size.width===1280)await page.screenshot({path:out+'/'+String(i+1).padStart(2,'0')+'-'+ids[i]+'.png'});
  }
 }
 const number=id=>ids.indexOf(id)+1;
 await page.goto(url+'?slide='+number('s01-h05'));
 const readableInput=await page.locator('.slide.active .clear-input').textContent();
 const currentFigures=await page.locator('.slide').evaluateAll(ss=>ss.every(s=>s.querySelector('figure')));
 const noOldTask=await page.locator('.slide > .task,.slide > .knowledge-question').count()===0;
 await page.keyboard.press('End');const end=await page.locator('#counter').textContent();await page.keyboard.press('Home');await page.keyboard.press('Space');const space=await page.locator('#counter').textContent();await page.locator('#next').click();await page.locator('#prev').click();
 await page.emulateMedia({media:'print'});const printAll=await page.locator('.slide').evaluateAll(ss=>ss.every(s=>getComputedStyle(s).display==='block'));
 await page.emulateMedia({media:'screen'});await page.goto('file://'+root+'/courseware/templates/'+encodeURIComponent('编程课件五类页型范本.html'));const gallery=await page.locator('.slide').evaluateAll(ss=>ss.map(s=>s.dataset.layout));
 await page.goto('file://'+root+'/courseware/templates/'+encodeURIComponent('知识讲解页型范本.html'));
 const knowledgeGallery=await page.locator('.slide').evaluateAll(ss=>ss.map(s=>s.dataset.layout));
 const knowledgeIssues=[];
 for(let i=1;i<=knowledgeGallery.length;i++){
  await page.goto('file://'+root+'/courseware/templates/'+encodeURIComponent('知识讲解页型范本.html')+'?slide='+i);
  const problem=await page.locator('.slide.active').evaluate(s=>{const b=s.getBoundingClientRect();return [...s.querySelectorAll('h1,.visual-block,.knowledge-content,.knowledge-question')].some(e=>{const r=e.getBoundingClientRect();return r.width&&r.height&&(r.right>b.right+1||r.bottom>b.bottom-30)})});
  if(problem)knowledgeIssues.push(i);
 }
 await page.goto('file://'+root+'/courseware/templates/'+encodeURIComponent('课堂展示_D版范本.html'));
 const clearGalleryCount=await page.locator('.slide').count();
 for(let i=1;i<=clearGalleryCount;i++){
  await page.goto('file://'+root+'/courseware/templates/'+encodeURIComponent('课堂展示_D版范本.html')+'?slide='+i);
  await measure({width:1024,height:768},'D-gallery-'+i,0);
 }
 const report={shotChecks,clearGalleryCount,pages:ids.length,issues,imageIssues,errors,readableInput,currentFigures,noOldTask,end,space,printAll,gallery,knowledgeGallery,knowledgeIssues};fs.writeFileSync(out+'/report.json',JSON.stringify(report,null,2));console.log(JSON.stringify(report));await browser.close();if(clearGalleryCount!==4||issues.length||imageIssues.length||knowledgeIssues.length||knowledgeGallery.length!==8||errors.length||!currentFigures||!noOldTask||!printAll)process.exitCode=1;
})().catch(e=>{console.error(e);process.exit(1)});
