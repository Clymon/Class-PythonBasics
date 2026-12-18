from pathlib import Path
from playwright.sync_api import sync_playwright
import sys
file=Path(__file__).resolve().parents[3]/'courseware/working/Python期末自练与组卷.html'
out=Path(sys.argv[1]) if len(sys.argv)>1 else None
with sync_playwright() as p:
 b=p.chromium.launch(channel='chrome',headless=True)
 x=b.new_page();x.set_default_timeout(3500)
 x.context.set_offline(True)
 errors=[]
 x.on('pageerror',lambda e: errors.append(str(e)))
 x.goto(file.as_uri())
 ev=x.evaluate
 def snap(name):
  if out:x.screenshot(path=out/(name+'.png'),full_page=True)
 assert not errors, errors
 snap('home')
 assert ev("page===4 && new Set(core).size===48 && core.every((k,i)=>!!byId[k].kind===(i%3!==2))")
 x.locator('.lead button').click()
 assert ev("session.ids.join()==='108,157,E24'")
 pos="['.question','.rightBtns button:last-child'].map(k=>document.querySelector(k).getBoundingClientRect().top)"
 before=ev(pos)
 x.keyboard.press(ev('byId[108].a.toLowerCase()'))
 print(before,ev(pos)); assert ev('session.res[108].ok') and ev(pos)==before
 x.keyboard.press('Enter')
 x.locator('#work input').fill('wrong')
 x.keyboard.press('Enter')
 assert ev('!session.res[157].ok')
 x.keyboard.press('Enter')
 x.get_by_text('提示',exact=True).click()
 assert ev("!dlg.open && !!document.querySelector('.tipText')")
 ev("writeDraft(byId.E24.solution)")
 x.reload()
 assert ev("recommend().resume && session.a.E24")
 ev("startUnit();runCode()")
 assert ev("level(108)==='solo'&&level(157)==='wrong'&&level('E24')==='help'&&recommend().ids.join()==='157,E24'")
 x.locator('.rightBtns .solid').click()
 assert ev('!dlg.open && session.guided')
 assert ev("session.ids.join()==='157,E24'&&!session.assisted.E24")
 ev("session.a[157]=byId[157].a.split('|')[0];check();forward();writeDraft(byId.E24.solution);runCode()")
 x.locator('.rightBtns .solid').click()
 assert ev("!dlg.open && session.ids.join()==='207,241,E28'")
 ev("go(4);unitDetail(0)")
 assert ev("plan(0).ids.join()==='207,241,E28'")
 ev("db.history[108]={independent:1,right:1,tries:1}")
 assert ev("passed(108)")
 ev("localStorage.clear()");x.reload()

 ev("go(2);seedInput()")
 x.locator('#seed').fill('260101')
 x.get_by_text('打开试卷',exact=True).click()
 assert ev("db.seed==='260101'")
 ev("preview(1)")
 assert ev("main.querySelectorAll('details').length") == 85
 ev('main.querySelector("details").open=true')
 assert ev("!paperBody(1).includes('参考答案') && !paperBody(0).includes('示例程序')")
 for n in (1,0):
  ev(f'preview({n})')
  ev('main.querySelector("details").open=true')
  ev("window.tracePrint=[];window.addEventListener('beforeprint',()=>{let sheet=document.querySelector('.printonly');tracePrint.push([sheet.querySelectorAll('section').length,sheet.querySelectorAll('details').length])},{once:true})")
  pdf=x.pdf(format='A4')
  print(n,len(pdf),ev('tracePrint'))
  assert len(pdf)>12000 and ev("tracePrint[0]")==[85 if n else 7,0]
 ev("go(0);focusMode=true;layout();theme();dlg.close()")
 snap('focus')
 ev("focusMode=false;theme();dlg.close();go(0)")
 x.locator('.choice').nth(1).click()
 assert ev('!dlg.open && !scrollY && !document.body.innerText.includes("核对答案")')
 snap('answered')
 assert ev('session.res["223"].ok')
 x.reload()
 assert ev('session.res["223"].ok')
 ev('go(1)');snap('browse')
 x.locator('#kind').select_option('5')
 assert ev('results.length')==159
 x.locator('#search').fill('E61')
 x.locator('.listing').first.click()
 x.get_by_text('关键行填空',exact=True).click()
 snap('code')
 x.locator('textarea').fill('print(55)')
 ev('runCode()')
 assert ev('!session.res.E61.ok')
 ev('blank()')
 x.locator('textarea').fill('n=int(input())\nprint(sum(range(1,n+1)))')
 ev('runCode()')
 assert ev('session.res.E61.ok&&session.res.E61.assist&&db.wrong.E61')
 ev('go(2)');snap('generator')
 ev('preview(0)');assert ev("document.querySelectorAll('main section').length")==7
 ev('exam(0)')
 ev("session.ids.forEach(k=>session.a[k]=byId[k].solution);confirmExam();grade()")
 print(ev("db.log[0]"))
 assert ev('points(session)')==100
 ev("dlg.close();go(2);exam(2);choose(0);choose(1)")
 assert ev("!session.res[current().id] && session.a[current().id]==='B'")
 ev("session.ids.forEach(k=>session.a[k]=byId[k].a.split('|')[0]);confirmExam();grade()")
 assert ev('points(session)')==100
 ev("""()=>{
 for(let i=0;i<1000;i++){
 let a=compose(i),c={}
 if(a.join()!=compose(i).join()||new Set(a).size!==7||a.map(k=>k[0]).join('')!=='EEEEMMH'||a.reduce((t,k)=>t+score(byId[k]),0)!==100)throw Error('结构')
 for(let k of a){let key=byId[k].tag;c[key]=(c[key]||0)+1;if(c[key]>2)throw Error('考点')}
 }}""")
 for w,h in [(1280,720),(1024,768),(390,844)]:
  x.set_viewport_size(dict(width=w,height=h))
  ev("go(4)");snap("guide"+str(w))
  ev("dlg.close();switchTo('daily');jump(0);retry()")
  snap(str(w))
  issues=ev("""()=>{
  let bad=[]
  function audit(k){
   let els=[...document.querySelectorAll('header button,aside button,main button,main pre,main .question,main input,main textarea,main select')].filter(e=>e.offsetWidth)
   if(document.documentElement.scrollWidth>innerWidth||els.some(e=>e.tagName!=='SELECT'&&e.scrollWidth>e.clientWidth+2))bad.push(k)
   let boxes=els.map(e=>e.getBoundingClientRect())
   let task=document.querySelector('.task')
   if(task){
    if(task.scrollWidth>task.clientWidth+2||document.querySelector('#nav').getBoundingClientRect().bottom>innerHeight+1)bad.push(k+' bounds')
    boxes=boxes.filter((box,i)=>!task.contains(els[i])||box.bottom<=task.getBoundingClientRect().bottom)
   }
   boxes.forEach((x,i)=>boxes.slice(0,i).forEach(y=>{
   if(Math.min(x.right,y.right)-Math.max(x.left,y.left)>2&&Math.min(x.bottom,y.bottom)-Math.max(x.top,y.top)>2)bad.push(k+' overlap')
   }))
  }
  for(let p of [1,2,3,4]){go(p);audit('page'+p)}
  practice(bank.map(q=>q.id),'检查')
  for(let [i,q] of bank.entries()){
   session.i=i;reader();audit(q.id)
   if(!q.kind){session.help[q.id]=true;session.a[q.id]=q.blank;reader();audit(q.id+'fill')}
  }
  return bad.slice(0,10)
  }""")
  print(w,issues);assert not issues
 print('errors',errors)
 assert not errors
 b.close()
