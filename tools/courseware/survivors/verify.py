"""Smoke checks for a built local copy. Needs playwright and installed Chrome."""
from pathlib import Path
from playwright.sync_api import sync_playwright

page = Path(__file__).resolve().parents[3] / 'courseware/working/代码幸存者.html'
with sync_playwright() as manager:
    browser = manager.chromium.launch(channel='chrome', headless=True)
    tab = browser.new_page()
    tab.context.set_offline(True)
    errors = []
    tab.on('pageerror', lambda e: errors.append(str(e)))
    tab.goto(page.as_uri())
    ev = tab.evaluate
    assert ev('[Q.length,P.length]') == [255,159]
    ev("""()=>{
        for(let i=0;i<500;i++){
            const a=compose(), counts={}
            if(new Set(a).size!==7 || a.map(k=>k[0]).join('')!=='EEEEMMH'
               ||a.reduce((n,k)=>n+all[k].points,0)!==100)throw Error('组卷结构')
            for(const k of a){
                const t=all[k].tag
                counts[t]=(counts[t]||0)+1
                if(counts[t]>2)throw Error('知识点重复')
            }
            zone=db.area=i%8
            for(const m of [0,1,2,4]){
                const a=wave(m)
                if(a.length!==[17,8,4,0,8][m]||a.some(k=>!all[k]))throw Error('局长')
            }
        }
    }""")
    for w,h in [(1280,720),(1024,768),(390,844)]:
        tab.set_viewport_size({'width':w,'height':h})
        ev("""()=>{
            function audit(k){
                const els=[...document.querySelectorAll('button,pre,.question,select,input,textarea,h1,h2,.hud,.bottom')]
                    .filter(e=>e.getBoundingClientRect().width)
                if(document.documentElement.scrollWidth>innerWidth||els.some(e=>e.scrollWidth>e.clientWidth+2))
                    throw Error('横向溢出 '+k)
                const boxes=els.map(e=>e.getBoundingClientRect())
                boxes.forEach((x,i)=>boxes.slice(0,i).forEach(y=>{
                    if(Math.min(x.right,y.right)-Math.max(x.left,y.left)>2
                       && Math.min(x.bottom,y.bottom)-Math.max(x.top,y.top)>2)throw Error('重叠 '+k)
                }))
            }
            home();audit('大厅');start(0,0,true)
            for(const q of [...Q,...P]){
                run.ids=[q.id];run.i=0;run.help={};run.answers={};show();audit(q.id)
                if(frames[q.id]){toggleFrame();audit(q.id+'填空')}
            }
        }""")
    for n in [1,2,3]:
        ev(f'start(5,{n},true)')
        ev("run.ids.forEach((k,i)=>run.answers[i]=all[k].a.split('|')[0]);submitExam();grade()")
        assert ev('db.logs[0].score') == 100
    assert ev("evaluate(all.E61,'print(sum(range(1,int(input())+1)))')")['ok']
    assert not ev("evaluate(all.E61,'print(55)')")['ok']
    ev('start(1,0,true);writeAnswer(current().a.split("|")[0]);check();advance();home()')
    tab.reload()
    ev('resume()')
    assert ev('run.i') == 1
    assert not errors, errors
    browser.close()
    print('PASS')
