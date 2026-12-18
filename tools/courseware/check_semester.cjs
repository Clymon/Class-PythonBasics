// Run with NODE_PATH set to the directory containing playwright.
const {chromium}=require('playwright');
const path=require('node:path'),fs=require('node:fs'),os=require('node:os');
const {pathToFileURL}=require('node:url');
const root=path.resolve(__dirname,'../..');
const source=process.env.COURSE_DECK_DIR || path.join(root,'courseware/released/2026-2027第一学期');
const output=process.env.COURSE_AUDIT_DIR || path.join(root,'.tmp/semester');
const screenshots=process.argv.includes('--shots');
fs.mkdirSync(output,{recursive:true});
async function run(){
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try{
 const ctx=await browser.newContext({offline:true,viewport:{width:1280,height:720}});
 const page=await ctx.newPage();
 const errors=[],issues=[],reports=[];
 page.on('pageerror',e=>errors.push(e.message));
 page.on('request',r=>{if(!/^(file:|blob:|data:)/.test(r.url()))errors.push(r.url())});
 const inventory=pathToFileURL(path.join(source,'学期目录.html')).href;
 await page.goto(inventory);
 const names=await page.locator('a').evaluateAll(ns=>ns.map(n=>n.getAttribute('href')));
 if(names.length!==15 || new Set(names).size!==names.length || names.some(n=>path.basename(n)!==n))throw Error('目录数量');
 const isolated=fs.mkdtempSync(path.join(os.tmpdir(),'semester-'));
 const copy=path.join(isolated,'lesson.html'),url=pathToFileURL(copy).href;
 for(let index=0;index<names.length;index++){
  const name=names[index],num=String(index+1).padStart(2,'0');
  fs.copyFileSync(path.join(source,name),copy);
  await page.goto(url+'?slide=2');
  await page.evaluate(()=>document.fonts.ready);
  const count=await page.locator('.slide').count();
  if(await page.locator('#counter').textContent()!=='2 / '+count)throw Error(name+' 深链接');
  for(const key of ['End','Home','ArrowRight']) {
   await page.keyboard.press(key);
   const current=await page.locator('#counter').textContent();
   if(current!==({End:count,Home:1,ArrowRight:2}[key]+' / '+count))errors.push(name+key+current);
  }
  if(await page.locator('#toc').count()){
   await page.locator('#toc').click();
   const jump=page.locator('dialog[open] button.jump,dialog[open] button[data-jump]').first();
   await jump.click({timeout:3000});
   await page.locator('#notes').click();
   if(!await page.locator('dialog[open]').count())errors.push(name+' 详解');
   await page.keyboard.press('Escape');
  }
  for(const [width,height] of [[1280,720],[1024,768]]){
   await page.setViewportSize({width,height});
   const result=await page.evaluate(async()=>{
    resize();
    const issues=[],shots=[];
    let states=0,fills=0,selected=0,replays=0;
    const nav=document.querySelector('nav').getBoundingClientRect();
    const rect=e=>e.getBoundingClientRect();
    for(const [i,s] of slides.entries()){
     show(i);
     const label=i+1;
     const check=(tag)=>{
      states++;
      const note=(type,el,value)=>issues.push([label,tag,type,el.className||el.tagName,value,el.textContent.trim().slice(0,24)]);
      const stage=s.querySelector('.stage,.s13-stage,.sp-stage');
      if(stage&&stage.scrollHeight>stage.clientHeight+2)note('stage',stage,stage.scrollHeight-stage.clientHeight);
      if(s.scrollHeight>s.clientHeight+2)note('slide',s,s.scrollHeight-s.clientHeight);
      const elements=s.querySelectorAll('h1,h2,pre,table,figure,svg,.bar,.delivery,.question,.tablist,.explain,.row,.why,.trace,.route,.stage p,.stage small,.stage button,.sp-lead,.s13-lead,.sp-prompt,.s13-prompt');
      const seen=[];
      for(const el of elements){
       if(el.closest('dialog'))continue;
       const r=rect(el),box=rect(s);
       if(!r.width||!r.height)continue;
       if(r.bottom>nav.top-3||r.top<box.top-1||r.right>box.right||r.left<box.left)note('bounds',el,Math.round(r.bottom-nav.top));
       if(el.tagName==='PRE'&&el.scrollWidth>el.clientWidth+2)note('wide',el,el.scrollWidth-el.clientWidth);
       for(const [other,b] of seen){
        if(other.contains(el)||el.contains(other))continue;
        if(Math.min(b.right,r.right)-Math.max(b.left,r.left)>4&&Math.min(b.bottom,r.bottom)-Math.max(b.top,r.top)>4)note('overlap',el,other.className||other.tagName);
       }
       seen.push([el,r]);
      }
     };
     check('base');
     const fill=s.querySelector('[data-fill-toggle]');
     const variants=()=>{
      for(const b of s.querySelectorAll('[data-tab],.s13-sim-btn[data-step],[data-trace]')){
       if(!rect(b).width)continue;
       b.click();selected++;check('tab '+b.textContent);
      }
      for(const bar of s.querySelectorAll('.tablist'))bar.firstElementChild.click();
     };
     variants();
     const replay=s.querySelector('[data-replay]');
     if(replay){
      const runs=JSON.parse(s.querySelector('.runs').textContent);
      for(const [j,run] of runs.entries()){
       if(runs.length>1)s.querySelector('.split>div+div [data-tab="'+j+'"]').click();
       replay.click();
       const modal=document.querySelector('dialog[open]');
       const step=modal.querySelector('[data-step]');
       for(const [k,frame] of run.frames.entries()){
        if(k)step.click();
        if((Number(modal.querySelector('.current')?.dataset.n)||0)!==frame[0]||modal.querySelector('.watch pre:last-child').textContent!==(frame[3]||'（还没有输出）'))throw Error('回放不符 '+s.id);
        replays++;
       }
       if(!step.disabled)throw Error('回放终点');
       modal.querySelector('[data-start]').click();modal.close();
      }
      if(runs.length>1)s.querySelector('.split>div+div [data-tab]').click();
     }
     if(fill){
      fill.click();fills++;check('fill');variants();
      if(s.querySelector('[data-fill]')?.hidden)throw Error('填空未切换');
      fill.click();
     }
     for(const b of s.querySelectorAll('[data-open]')){
      b.click();
      if(!document.querySelector('dialog[open] article')?.childElementCount)throw Error('空对话框');
      document.querySelector('dialog[open]').close();
     }
     if(s.querySelector('svg')||s.classList.contains('cover')||i===0||fill||s.querySelector('pre.py'))shots.push(i);
    }
    return {states,fills,selected,issues,shots,replays};
   });
   issues.push(...result.issues.map(x=>[name,width,...x]));
   reports.push({name,width,count,states:result.states,fills:result.fills,tabs:result.selected,frames:result.replays,issues:result.issues.length});
   if(screenshots&&width===1280){
    for(let i=0;i<count;i++){
     const file=path.join(output,num+'-'+String(i+1).padStart(2,'0'));
     await page.evaluate(i=>show(i),i);
     await page.screenshot({path:file+'.png'});
     if(['03-18','04-17','07-02','11-10'].includes(path.basename(file))){
      await page.evaluate(()=>{document.querySelector('.active.slide [data-replay]').click();for(let j=0;j<4;j++)document.querySelector('[data-step]').click()});
      await page.screenshot({path:file+'-replay.png'});await page.keyboard.press('Escape');
     }
     if(await page.locator('.active.slide [data-fill-toggle]').count()){
      await page.evaluate(()=>document.querySelector('.active.slide [data-fill-toggle]').click());
      await page.screenshot({path:file+'-fill.png'});
      await page.evaluate(()=>document.querySelector('.active.slide [data-fill-toggle]').click());
     }
    }
   }
  }
  const missing=await page.evaluate(async()=>{
   const bad=[];
   for(const img of document.images)try{await img.decode()}catch{bad.push(img.alt)}
   return bad;
  });
  if(missing.length)errors.push([name,missing]);
  await page.emulateMedia({media:'print'});
  if(await page.locator('.slide:visible').count()!==count)errors.push(name+' 打印');
  await page.emulateMedia({media:'screen'});
  console.log(name,count,reports.at(-1).issues);
 }
 fs.unlinkSync(copy);fs.rmdirSync(isolated);
 fs.writeFileSync(path.join(output,'audit.json'),JSON.stringify({reports,issues,errors},null,2));
 console.log('states',reports.reduce((n,x)=>n+x.states,0),'issues',issues.length,'errors',errors);
 if(issues.length||errors.length)process.exitCode=1;
 }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1});
