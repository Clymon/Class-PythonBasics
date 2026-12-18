"""离线投影候选稿。读取现行讲稿和题库，不覆盖原课件及 released。"""
import argparse
from base64 import b64encode
from html import escape as e
import json
import mimetypes
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from collections import defaultdict
from build_first_session import ROOT, parse_sources, SOURCES
from build_sp01_knowledge import highlight_line

DESIGN = ROOT / 'course-design'
NOTES = DESIGN / 'teaching-notes'
ED = NOTES / '学期发布候选版'
BANK = DESIGN / 'teacher-resources'
ASSETS = ROOT / 'assets/courseware'
WORK = ROOT / 'courseware/working'
DEST = WORK / '学期发布候选版'
TITLES = ['', '输入输出','数字与运算符','分支程序控制结构','循环程序控制结构','循环综合','猜拳游戏',
          '字符串切片','列表与元组','字典','函数','雾岭小队','继承与多态','借书登记系统','异常文件与模块','期末编程题精讲']
DISPLAY = TITLES.copy()
DISPLAY[7] = '字符串与格式化'
DISPLAY[10:12] = ['函数与街机投篮','类与对象 · 雾岭小队']
DISPLAY[14] = '异常、文件与模块'
ORDER = [*range(1,13),14,13,15]
ROUTE = defaultdict(list)
EXTRA, GUIDE, LAB = {}, {}, {}
COUNTS = defaultdict(int)


def table(name):
    for row in (ED / (name+'.md')).read_text().splitlines():
        if row.startswith('|'):
            yield [x.strip() for x in row[1:-1].split('|')]


for k, *cols in table('讲述线'):
    if k.isdecimal():
        ROUTE[int(k)].append(cols)
for k, *cols in table('讲评与实训'):
    if len(cols) == 2:
        GUIDE[k] = cols
    else:
        LAB[k] = cols
for chunk in (ED/'示范.md').read_text().split('\n## ')[1:]:
    head, src = chunk.split('\n```python\n')
    key, title, ask, explain, *inputs = head.split(' | ')
    EXTRA[key] = (title, ask, explain, src.split('\n```')[0], inputs[0] if inputs else '')


PROMPTS = {k:v.replace("／","\n") for k,v in table("练习校订") if k.startswith("S")}


def execute(src, inputs=(), fault='', seed=None):
    """Use separate working directories even for two cases of the same exercise."""
    with TemporaryDirectory() as tmp:
        stdin = ''.join(v+'\n' for v in inputs)
        prefix = '' if seed is None else f'import random; random.seed({seed})\n'
        proc = subprocess.run([sys.executable, '-I', '-X', 'utf8', '-c',prefix+src],
                              cwd=tmp, input=stdin, capture_output=True, text=True, timeout=4)
        assert (proc.returncode == 0 if not fault else
                proc.returncode != 0 and proc.stderr.splitlines()[-1].startswith(fault+':')), (src,proc.stderr)
        files = {f.name:f.read_text() for f in Path(tmp).glob('*.txt')}
        COUNTS['执行'] += 1
        return proc.stdout, files


def bank(n):
    questions = json.loads(next(BANK.glob(f'S{n:02}-*练习*json')).read_text())
    for q in questions:
        key = q['id']
        if key in PROMPTS:
            q['prompt'] = PROMPTS[key]
        if key == 'S05-16':
            q['checks'][-1] = '共 25 个素数，最后一个是 97'
            q['cases'][0]['explanation'] = '2 到 100 有 25 个素数。与第 12 题相比，检查范围扩大到 100。'
        if key in GUIDE:
            case, explanation = GUIDE[key]
            if key == 'S03-14':
                q['hint'] = explanation
            else:
                q['cases'][int(case)-1]['explanation'] = explanation
        if key == 'S09-13':
            q['answer'] = q['answer'].split('\n')[0] + '\nprint(max(scores, key=scores.get))'
        if q.get('starter'):
            fault = {'S02-16':'TypeError','S03-12':'IndentationError','S04-12':'EOFError',
                     'S07-04':'IndexError','S07-12':'TypeError','S07-28':'','S08-14':'TypeError','S09-03':'KeyError'}[key]
            wrong,_ = execute(q['starter'],q['cases'][0]['input'],fault)
            if key == 'S07-28':
                assert wrong == '你好，{name}\n'
            if key == 'S04-12':
                assert wrong == '还剩： 3\n'*3
        for case in q['cases']:
            check = case.get('check', {'type':'exact'})
            random = check['type'] != 'exact'
            actual, files = execute(q['answer'],case['input'],seed=3 if random else None)
            if random:
                if check['type'] == 'allowed':
                    assert actual.rstrip() in check['values']
                else:
                    assert re.fullmatch(check['regex'],actual), (key,actual)
                case['output'] = actual
            assert actual == case['output'] and files == case.get('files',{}), (key,actual,case,files)
            COUNTS['题库样例'] += 1
        COUNTS['题目'] += 1
    return questions


def rich(s):
    return re.sub(r'`([^`\n]+)`',r'<code>\1</code>',e(s.strip()))


def para(s):
    return ''.join('<p>'+rich(x)+'</p>' for x in s.splitlines() if x.strip())


def rows(data):
    return ''.join(f'<div class="row"><b>{j:02}</b><div>{rich(x)}</div></div>'
                   for j,x in enumerate(data,1) if x)


def tabs(panels, labels=None):
    if len(panels) == 1:
        return panels[0]
    labels = labels or list(map(str,range(1,len(panels)+1)))
    buttons = ''.join(f'<button data-tab="{i}" aria-pressed="{str(i==0).lower()}">{e(text)}</button>'
                      for i,text in enumerate(labels))
    views = ''.join(f'<div data-pane="{i}"{"" if i==0 else " hidden"}>{panel}</div>'
                    for i,panel in enumerate(panels))
    return f'<div class="tabs"><div class="tablist">{buttons}</div>{views}</div>'


def code(src, limit=9):
    src = src.strip('\n')
    lines = src.splitlines()
    panels,labels = [],[]
    start = 0
    while start < len(lines):
        end = min(start+limit,len(lines))
        if end < len(lines):
            # Keep a branch header with its body and avoid one-line continuations.
            end = min(end,len(lines)-3)
            while end > start+4 and (lines[end-1].split('#')[0].rstrip().endswith(':')
                                     or not lines[end].strip()):
                end -= 1
        part = lines[start:end]
        labels.append(f'{start+1}–{start+len(part)} 行')
        rendered = []
        for j,line in enumerate(part,start+1):
            hl = highlight_line(line)
            hl = re.sub('_{4,}',r'<mark>\g<0></mark>',hl)
            rendered.append(f'<span class="line" data-n="{j}">{hl}</span>')
        panels.append('<pre class="py"><code>'+''.join(rendered)+'</code></pre>')
        start = end
    return tabs(panels,labels)


def detail(label, body):
    return f'<button class="link" data-open>{label}</button><template>{body}</template>'


def run_panel(cases, demo=False, random=False):
    panels = []
    for case in cases:
        ins = case['input']
        inputs = ''
        if ins:
            values = '<i>↵</i>'.join(e(v) for v in ins)
            inputs = '<small>输入 · 每项回车</small><pre class="in">'+values+'</pre>'
        label = '本次输出' if demo else '目标输出'
        if random:
            label = '一次随机结果 · 每次可能不同'
        output = e(case['output'].removesuffix('\n')) or '（无输出）'
        files = ''.join(f'<small>{e(name)} 与屏幕相同</small>' for name in case.get('files',{}))
        why = case.get('explanation','')
        panels.append(f'<div class="io">{inputs}<small>{label}</small><pre class="out">{output}</pre>{files}</div>'
                      + (f'<p class="why">{rich(why)}</p>' if why else ''))
    return ('<small>换组后重新运行</small>' if len(cases)>1 else '')+tabs(panels)


def filebar(filename, anchor, extra=''):
    return f'<div class="bar"><b>{e(filename)}</b><span>{rich(anchor)}</span>{extra}</div>'


def split(left,right,cls=''):
    return f'<div class="split {cls}"><div>{left}</div><div>{right}</div></div>'


def practice(filename,anchor,body,fill,right):
    toggle = '<button class="accent" data-fill-toggle aria-expanded="false">关键行填空</button>'
    left = (filebar(filename,anchor,toggle)+f'<div class="question" data-task>{body}</div>'
            +f'<div data-fill hidden>{code(fill,10)}</div>')
    return split(left,right,'practice')


def scaffold(q):
    if q.get('fill') and '____' in q['fill']:
        return q['fill']
    src = q['answer'].strip().splitlines()
    # Preserve the data and the surrounding structure, withhold the operation.
    for j,line in enumerate(src):
        if line.lstrip().startswith('print('):
            src[j] = line[:line.index('print(')]+'print(______)'
        elif j and re.search(r'\.(append|pop|insert|remove)\(|^del |^\w+\[.*\] = ',line):
            src[j] = ' '*(len(line)-len(line.lstrip()))+'______'
    if not any('____' in x for x in src):
        src[-1] = '______'
    return '\n'.join(src)


class Lesson:
    def __init__(self,n):
        self.n = n
        self.pages = []
        self.images = {}
        self.routes = ROUTE[n]

    def add(self,title,stage,kind='讲解',notes='',style='',key=''):
        index = len(self.pages)+1
        self.pages.append(dict(title=title,stage=stage,kind=kind,notes=notes,style=style,
                               key=key or f's{self.n:02}-{index:02}',unit=self.unit))

    def cover(self,unit):
        self.unit = unit
        name,question,rule,test = self.routes[unit-1]
        roadmap = ''.join(f'<li class="{"here" if i==unit else ""}"><b>{i:02}</b>{e(x[0])}</li>'
                          for i,x in enumerate(self.routes,1))
        title = DISPLAY[self.n] if unit==1 else name
        stage = f'<div class="route"><div><small>第 {unit:02} 站　/　课堂问题</small><p>{e(question)}</p></div><ol>{roadmap}</ol></div>'
        self.add(title,stage,'路线',para(rule+'\n'+test),'cover',f's{self.n:02}-unit-{unit}')

    def recap(self,files):
        name,question,rule,test = self.routes[self.unit-1]
        stage = split(f'<small>回到开头的问题</small><p class="ask">{rich(question)}</p><p>{rich(rule)}</p>',
                      f'<small>换一组数据</small><p>{rich(test)}</p><small>课堂练习系统</small><p>{rich(files)}</p>','equal')
        self.add(name,stage,'验收',para('未通过时，先记下异常类型和出错行，说明改动后再运行。没有报错时，对照第一处不同的输出检查变量。'),'review')

    def photo(self,path,caption='',spec=None):
        path = path.resolve()
        if path not in self.images:
            mime = mimetypes.guess_type(path)[0]
            self.images[path] = 'data:'+mime+';base64,'+b64encode(path.read_bytes()).decode()
        i = list(self.images).index(path)
        frame = f'<img data-picture="{i}" alt="{e(caption)}">'
        if spec and spec.get('crop'):
            x,y,w,h=spec['crop']
            scale = min(600/w,305/h)
            frame = (f'<div class="crop" style="width:{w*scale}px;height:{h*scale}px">'
                     f'<img data-picture="{i}" alt="{e(caption)}" style="width:{spec["width"]*scale}px;left:{-x*scale}px;top:{-y*scale}px"></div>')
        return f'<figure>{frame}<figcaption>{rich(caption)}</figcaption></figure>'

    def shots(self,p):
        fig = p['clear']['figure']
        if not fig.get('images'):
            return ''
        images = [self.photo(WORK / item['src'],item['caption'],item) for item in fig['images']]
        return tabs(images) + '<small>'+e(fig.get('source','点击图片查看原图'))+'</small>'

    def demo(self,title,src,explain,inputs='',filename='',ask='',notes='',photo='',key='',target=None):
        random = 'import random' in src
        cases, runs = [], []
        for group in inputs.split('/'):
            args = group.split(',') if group else []
            out,files = execute(src,args,seed=7 if random else None)
            with TemporaryDirectory() as tmp:
                trace = subprocess.run([sys.executable,'-I',Path(__file__).with_name('semester_trace.py').resolve(),src],
                                       cwd=tmp,input=''.join(v+'\n' for v in args),capture_output=True,
                                       text=True,check=True,timeout=5)
            frames = json.loads(trace.stdout)
            assert frames[-1][-1] == out, (title,frames[-1],out)
            runs.append(dict(inputs=args,frames=frames))
            if target is not None:
                assert out.rstrip('\n') == target.strip(),(title,out,target)
            if '你的昵称：' in src:
                assert out.startswith('你的昵称：')
                out = out.removeprefix('你的昵称：')
                explain = '看到“你的昵称：”再输入。'+explain
            cases.append(dict(input=args,output=out,files=files))
            COUNTS['示范运行'] += 1
        filename = filename or f's{self.n:02}_demo.py'
        replay = '<button data-replay>逐步执行</button>'
        left = filebar(filename,'整段运行',replay+(detail('操作实拍',photo) if photo else ''))+code(src)
        left += '<script class="runs" type="application/json">'+json.dumps(runs,ensure_ascii=False).replace('</','<\\/')+'</script>'
        right = run_panel(cases,True,random)+'<p class="explain">'+rich(explain)+'</p>'
        self.add(title,(f'<p class="lead">{rich(ask)}</p>' if ask else '')+split(left,right),
                 '示范',para(notes or explain)+f'<h3>{e(filename)} · 完整代码</h3>'+code(src,100),key=key)

    def extra(self,k):
        title,ask,explain,src,inputs = EXTRA[k]
        self.demo(title,src,explain,inputs,ask=ask)

    def exercise(self,q,p=None):
        n,key = self.n,q['id']
        source = q.get('starter','')
        preset = ''
        if n in (8,9) and not source:
            preset = q['template'].split('# 目标')[0].strip()
        fill = p.get('programming',{}).get('fill') if p else None
        fill = fill or scaffold(q)
        if key == 'S06-14':
            fill = fill.replace('________   # 输出胜率','print("玩家胜：", win)\nprint("平局：", tie)\nprint("电脑胜：", lose)\n________   # 输出胜率')
        if key == 'S03-12':
            fill = 'score = int(input())\nif score >= 60:\n______print("及格")  # 补缩进\nelse:\n    print("不及格")'
        if key == 'S09-13':
            fill = preset+'\nprint(max(scores, key=______))'
        data = source or preset
        prompt = q['prompt']
        if key == 'S07-04':
            prompt = prompt.replace('运行会报','输入不足 101 个字符时会报')
        if key == 'S03-14':
            prompt += '\n'+q['hint']
        content = para(prompt)
        if data:
            content += code(data)
        hints = [q.get('first_step',''),q.get('hint',''),*q['checks']]
        if key == 'S09-13':
            hints.insert(0,'max 遍历姓名，用 key 指定按哪个值比较。scores.get 能根据姓名查到分数。')
        right = run_panel(q['cases'],random='import random' in q['answer'])
        anchor = '修复原代码' if source else ('接在给定数据后' if preset else '第 1 行起')
        level = q.get('level') or q.get('mode','必做')
        if q.get('tier') and n == 6:
            level += ' · '+q['tier']
        stage = practice(q['filename'],anchor,content,fill,right)
        stage += '<div class="delivery">课堂练习系统　交本题 .py 和运行记录，逐组核对输入、输出及文件要求。</div>'
        self.add(q['title'],stage,key+'　/　'+level,rows([x for x in hints if x])+
                 '<h3>完整题面</h3>'+para(prompt)+code(fill,100),'lab',key.lower())


    def render(self):
        parts = []
        for i,p in enumerate(self.pages,1):
            title = e(p['title'])
            label = f'{self.n:02}　/　{DISPLAY[self.n]}　　 {p["unit"]:02} · {p["kind"]}'
            parts.append(f'''<section class="slide {p["style"]}" id="{p["key"]}" data-unit="{p["unit"]}">
<header><span>{e(label)}</span><span>{i:02} / {len(self.pages):02}</span></header>
<h1>{title}</h1><div class="stage">{p["stage"]}</div>
<template class="notes">{p["notes"]}</template></section>''')
        return f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{DISPLAY[self.n]} · Python 编程基础</title>
<style>{(ASSETS/'semester.css').read_text()}</style></head><body>
<main class="deck">{"".join(parts)}</main>
<nav><button id="prev">← 上一页</button><span id="counter"></span><button id="next">下一页 →</button>
<button id="toc">目录</button><button id="notes">详解</button></nav>
<dialog id="reader"><form method="dialog"><button>关闭</button></form><h2></h2><article></article></dialog>
<script>const pictures = {json.dumps(list(self.images.values()))};
{(ASSETS/'classroom.js').read_text()}
{(ASSETS/'semester.js').read_text()}\n{(ASSETS/'semester-trace.js').read_text()}</script></body></html>'''


def basics(n):
    deck = Lesson(n)
    tasks = bank(n)
    if n >= 7:
        for unit in range(1,len(ROUTE[n])+1):
            deck.cover(unit)
            deck.extra(f'{n:02}.{unit}')
            group = [x for x in tasks if x['section']==unit]
            for q in sorted(group,key=lambda x:x['level']!='核心'):
                if q['id'] in {'S07-17','S08-06'}:
                    deck.extra(f'{n:02}.{unit}1')
                deck.exercise(q)
            core = '、'.join(x['id'] for x in group if x['level']=='核心')
            deck.recap('提交 '+core+' 的源码和运行记录。拓展题另交。')
        return deck
    pages,_ = parse_sources(SOURCES if n==1 else next(NOTES.glob(f'S0{n}-*')))
    by_file = {q['filename']:q for q in tasks}
    for j,p in enumerate(pages,1):
        k = f'{n:02}.{j}'
        unit = p['lesson']
        if not deck.pages or unit != deck.unit:
            deck.cover(unit)
        fig = p['clear']['figure']
        points = p['clear']['points']
        steps = p['clear']['steps']
        title = p['title']
        if k in EXTRA:
            deck.extra(k)
        elif p['type']=='practice' and fig.get('filename'):
            deck.exercise(by_file.pop(fig['filename']),p)
        elif k == '04.33':
            out,_ = execute(p['code'],['第一份','第二份'],'EOFError')
            assert out == '还剩： 3\n'*2
            left = filebar('s04demo.py','反例 · 手动停止',detail('操作实拍',deck.shots(p)))+code(p['code'])
            right = '<small>连续输入两次后，仍在等待</small><pre class="out">'+out+'</pre>'+para('点击停止。检查循环中的 left，每轮都读到 3，条件一直成立。下一题补上更新。')
            deck.add(title,split(left,right),'排错',para(p['body']))
        elif p['type']=='example' and p['code']:
            src = p['code']
            ins = ','.join(t['text'] for t in p.get('programming',{}).get('transcript',[]) if t['kind']=='input').replace('\n',',')
            if k=='01.20':
                ins = '小雨'
            if k=='06.18':
                src = src.replace('if (p ==','if ((p ==').replace(' or (p',' or\n    (p').replace('c == 1):','c == 1)):')
            ins,explain = GUIDE.get(k,(ins,p['body']))
            if n==4:
                explain = explain.splitlines()[-1].split('：',1)[-1]
            if k=='05.5':
                explain = points[0]+explain
            if k=='05.20':
                explain = '第 i 行只打印 i 个积，每个积后有一个空格。移出内层的 print() 负责换行。'
            if k=='02.2':
                explain = '单价 2.5 乘数量 4，得到 10.0。接下来把两个固定值改为键盘输入。'
            filename = ('demo01.py' if j==38 else f'demo{unit:02}.py') if n==1 else ('s04demo.py' if n==4 else '')
            deck.demo(title,src,explain,ins,filename,notes='\n'.join(points+steps) if n!=3 else explain,
                      photo=deck.shots(p),key=p['id'])
        elif fig['kind']=='screenshots':
            extra = ''
            if k=='01.5':
                extra = f'<p><a href="{e(fig["source_url"])}">PyCharm 下载页（需联网）</a></p>'
            if k=='01.10':
                src = 'print("你好，Python")'
                assert execute(src)[0]=='你好，Python\n'
                deck.add(title,practice('demo01.py','第 1 行',code(src)+rows(steps),
                                       'print("______")',deck.shots(p)),'操作',para(p['task']),'lab')
            else:
                deck.add(title,split(rows((points[:4] if k=='01.26' else points) or steps)+extra,deck.shots(p),'photo'),
                         '操作',para(p['body']+'\n'+p['task']+'\n'+'\n'.join(steps)))
        elif fig['kind']=='lesson' and p['type']!='summary':
            table_html = '<table>'+''.join('<tr>'+''.join(f'<td>{e(str(x))}</td>' for x in row)+'</tr>'
                                           for row in [fig['headers'],*fig['rows']])+'</table>'
            deck.add(title,split(table_html,para('\n'.join(points))),'推演',para(fig.get('note') or p['body']))
        elif k=='01.48':
            deck.add(title,rows(points),'推演',para(p['body']))
        elif k=='06.2':
            q = next(q for q in tasks if q['id']=='S06-10')
            deck.add('打完两局，战绩怎么算？',split(rows(points),run_panel(q['cases'],True,True),'equal'),
                     '成品',para(q['prompt']))
        elif (n==5 and p['type']=='concept') or k in {'06.3','06.4','06.8','06.17','06.21','06.23','06.30','06.36'}:
            visuals = {
                '05.2':'第 1 排　 1　2　3\n第 2 排　 1　2　3',
                '05.10':'****\n****\n****','05.19':'1\n2  4\n3  6  9\n4  8 12 16',
                '05.27':'9 % 2　→　1\n9 % 3　→　0',
                '06.3':'出拳　→　判定\n  ↑　　 　 ↓\n下一局 ←　计分',
                '06.4':'0　剪刀\n1　石头\n2　布','06.8':'0 → 剪刀\n1 → 石头\n2 → 布',
                '06.17':'玩家　　电脑\n剪刀　胜　布\n石头　胜　剪刀\n布　　胜　石头',
                '06.21':'1　　→　记录\n2　　→　记录\n结束 →　退出',
                '06.23':'胜　平　负\n1　 2　 0\n合计 3 局',
                '06.30':'输入 → 判定 → 计分\n结束 → 打印战绩',
                '06.36':'先指定对手出拳\n再接回随机出拳'}
            if k=='06.3':
                points = ['电脑出拳、玩家出拳、判断胜负。','再接上多局循环和计分，最后组装。']
            deck.add(title,split(rows(points),'<pre class="trace">'+e(visuals[k])+'</pre>','equal'),'推演',para('\n'.join(points)))
        if j==len(pages) or pages[j]['lesson']!=unit:
            ids = '、'.join(q['id'] for q in tasks if q['section']==unit and q.get('mode')!='选做')
            deck.recap('提交 '+ids+' 的源码和运行记录。选做另交。')
    assert not by_file,by_file
    return deck


def project_pages(n):
    folder = next(NOTES.glob({10:'S10-*',11:'S11-雾*',12:'S12-*'}[n]))
    files = sorted(folder.glob('S*.md' if n==10 else '第*小节.md'))
    assert len(files)==4
    for unit,path in enumerate(files,1):
        text = path.read_text()
        submit = re.search(r'^- 提交物：(.+)',text,re.M)[1].replace('第 8 页','别名示例')
        minutes = 0
        for chunk in text.split('## 页面 ')[1:]:
            key = chunk.splitlines()[0]
            head,*parts = re.split(r'^### (.+)\n',chunk,flags=re.M)
            meta = dict(re.findall(r'^- (.+?)：(.+)$', head,re.M))
            data = {k:v.strip() for k,v in zip(parts[::2],parts[1::2])}
            minutes += int(meta['用时分钟'])
            def unbox(field):
                return '\n'.join(data[field].splitlines()[1:-1])
            yield unit,submit,key,meta,data['上屏内容'],unbox('代码'),unbox('运行证据'),data['学生任务']
        assert minutes==45


def projects(n):
    d = Lesson(n)
    if n==10:
        hoops = json.loads((BANK/'S10-街机投篮题库.json').read_text())
    pictures = {'g3map':'open-board','first':'first-star','inspect':'slot-error',
                'formation':'formation-impact','gear':'iron-guard','gate':'arrow-named','method':'arrow-default'}
    for unit,submit,key,meta,body,src,ev,task in project_pages(n):
        if not d.pages or unit!=d.unit:
            d.cover(unit)
        title,kind = meta['标题'],meta['页型']
        pic = ''
        if key in pictures:
            pic = d.photo(NOTES/'S11-雾岭小队/配图'/(pictures[key]+'.jpg'))
        if meta.get('配图'):
            pic = d.photo(NOTES/'S12-继承与多态/配图'/meta['配图'])
        if key=='why_class':
            for label,part in zip(['先把字典传给函数','让计数器自己增加'],src.split('# ===== 类版 =====')):
                d.demo(label,part.strip(),body,filename='counter.py',notes=ev,target='5')
        elif kind=='example' or (n==11 and unit==1):
            if key=='instance_read':
                body = '先读完类定义，再执行最后两行。Counter(2) 创建实例，初始化时把起点 2 存进 value。'
            if key=='class_definition':
                definition = src
            if key in ('instance_read','method_call','alias_trace'):
                src = definition+'\n'+src
                task = {'instance_read':'把 Counter(2) 改成 Counter(6)，重跑核对新起点。',
                        'method_call':'对照两次输出，分别指出哪一次读属性、哪一次读返回值。',
                        'alias_trace':'把 other = a 改成 other = b，再打印三个值。'}[key]
            filename = 'counter.py' if n==11 else f's{n}_demo.py'
            task = re.sub('本页[四六五七]行','本页代码',task)
            d.demo(title,src,body,filename=filename,notes=ev+'\n'+task,key=key,target=ev if n!=11 else None)
            if n==10:
                last = src
            else:
                # 将逐页跟写的操作保留在投影上。
                d.pages[-1]['stage'] += '<div class="delivery">'+rich(task)+'</div>'
        elif key in LAB or (n==10 and kind=='practice'):
            reference = ''
            if n==10:
                q = hoops[unit-1]
                if '-task-' in key:
                    filename = q['file']
                    anchor = ['show_ready','show_zone','score_shot','round_total'][unit-1]
                    fill = ['def show_ready():\n    print(______)\n\n______()',
                            'def show_zone(zone):\n    points = ZONE_POINTS[______]\n    print(zone, ______, "分")',
                            'def score_shot(zone, hit):\n    if ______:\n        return ZONE_POINTS[______]\n    return ______',
                            'def round_total(shots, bonus=0):\n    return sum(______) + ______'][unit-1]
                    pic = d.photo(ASSETS/'s10-hoops'/q['image'],q['caption'])
                    body = q['goal']
                    task = task.replace('按 R','保存后按 R')
                    tests = ['','show_zone("近投")\nshow_zone("远投")',
                             'print(score_shot("近投", True), score_shot("远投", True), score_shot("远投", False))',
                             'print(round_total([2,3,0]),round_total([2,3,0],2))']
                    actual,_ = execute(q['answer']+'\n'+tests[unit-1])
                    assert actual.strip()==['投篮机已就绪','近投 2 分\n远投 3 分','2 3 0','5 7'][unit-1]
                    reference = rows([x['attempt']+' '+x['check'] for x in q['steps']])
                else:
                    filename,anchor = 's10_demo.py','从示范改起'
                    fill = [last.rstrip().rsplit('\n',1)[0]+'\n______()',
                            last.rsplit('\n',1)[0]+"\nshow('加练球', ______)",
                            last.replace('return 3','return ______'),last+'\nprint(add_bonus(4, bonus=______))'][unit-1]
            else:
                filename,anchor,fill = LAB[key]
                fill = fill.replace('\\n','\n')
                if filename.startswith('练习'):
                    answer = src if n==11 else (BANK/'S12-继承与多态/纯代码参考'/filename).read_text()
                    assert execute(answer)[0].strip()==ev.strip(), key
                    reference = detail('讲评参考',code(re.sub(r'^""".*?"""','',answer,flags=re.S).strip(),100))
            links = detail('界面原图',pic) if pic else ''
            if n!=10 and reference:
                links += reference
            right = '<small>验收时应看到</small>'+para(ev)+links
            stage = practice(filename,anchor,para(body)+para(task),fill,right)
            stage += '<div class="delivery">课堂练习系统　提交本节源码与复测记录，详见本站验收页。</div>'
            d.add(title,stage,'实训',para(body+'\n'+task+'\n'+ev)+(reference if n==10 else '')+pic,'lab',key)
        else:
            if n==10 and unit==1 and kind=='cover':
                pic = d.photo(ASSETS/'s10-hoops/00-启动界面.png')
                task = '解压学生工程，启动投篮机。点开 F1，试一次启动按钮。'
            left = para(body)+'<small>接下来</small>'+para(task)
            right = '<small>核对结果</small>'+para(ev)
            if pic:
                right += detail('界面原图',pic)
            d.add(title,split(left,right,'equal'),'观察',para(body+'\n'+ev+'\n'+task)+pic,key=key)
        if kind=='summary' and key!='s12_design_summary':
            d.recap(submit)
    return d


def interactive(n):
    """Keep the original live simulations and build them with the edited manuscript."""
    import build_exam_review as exam
    import build_sp01_knowledge as sp
    import build_s13_materials as library
    import shutil
    edits = {key:(lead,task) for key,lead,task in table('专题校订')}
    if n==15:
        pages = exam.load()
        pages[0]['上屏内容'] = GUIDE['overview'][1]
        for item in pages:
            if item['id'] in edits:
                item['学生任务'] = edits[item['id']][0]
            if item['页型']=='example':
                item['note'] = item['易错']+'\n'+item['note']
        return exam.render(pages),len(pages)
    module = library if n==13 else sp
    source = library.pages_from_notes() if n==13 else sp.parse_pages()
    for item in source:
        if item['id'] in GUIDE:
            title,lead = GUIDE[item['id']]
            item['title'] = title
            if lead:
                item['body'] = lead
        if item['id'] in edits:
            lead,task = edits[item['id']]
            item['body'] = lead
            if task:
                item['task'] = task.replace(';','|')
        if n==14:
            if item['id']=='sp01_cover':
                item['fields']['副标题'] = item['body']
                item['task'] = '点击三个章节中的任意一章。右下角的目录可以随时切换主题。'
                item['drawer'] = '- 观察：'+item['body']+'\n- 复习：'+item['task']
            if item['fields'].get('展示方式')=='章节封面':
                chapter = item['lesson']
                route,task = (ED/'专题讲述.md').read_text().split('\n## ')[chapter].strip().splitlines()[1:]
                item['fields']['路线'] = route
                item['task'] = task
            if item['type']=='practice':
                item['body'] += ' 在课堂练习系统交源码和复测记录。'
            # Keep the detailed examples, remove the old slogan line.
            item['drawer'] = '\n'.join(t for t in item['drawer'].splitlines() if not t.startswith(('- 口诀','- 实际使用时')))
            if not item['drawer']:
                item['drawer'] = '- 核对：'+item['task']

        if item['code']:
            with TemporaryDirectory() as folder:
                path = Path(folder)
                result = subprocess.run([sys.executable,'-I','-c',item['code']],cwd=path,
                                        capture_output=True,text=True,check=True,timeout=5)
                filename = item['fields'].get('结果文件')
                out = (path/filename).read_text() if filename else result.stdout
                assert out.strip()==item['evidence'].strip(),item['id']
                COUNTS['示范运行'] += 1
    with TemporaryDirectory() as temp:
        saved = module.DECK
        module.DECK = Path(temp)/'deck.html'
        try:
            if n==13:
                shutil.copytree(library.STUDENT,Path(temp)/'学生实训')
                library.verify_project(Path(temp),teacher=library.TEACHER)
                library.build_deck(source)
            else:
                parser = sp.parse_pages
                try:
                    sp.parse_pages = lambda:source
                    sp.build()
                finally:
                    sp.parse_pages = parser
            html = module.DECK.read_text()
        finally:
            module.DECK = saved
    if n==13:
        drawer = '<button id="toc">目录</button><button id="notes">详解</button></nav>'
        notes = []
        for item in source:
            _,ask,rule,test = ROUTE[n][item['lesson']-1]
            contents = para(ask+'\n'+rule+'\n'+test)
            if item['code']:
                contents += '<h3>独立示范</h3>'+code(item['code'],100)
            notes.append(contents)
        payload = json.dumps(notes,ensure_ascii=False).replace('</','<\\/')
        html = html.replace('</nav>',drawer).replace('</body>',f'''
<dialog id="reader"><form method="dialog"><button>关闭</button></form><h2></h2><article></article></dialog>
<style>{(ASSETS/'semester-library.css').read_text()}</style>
<script>const pictures = [];
const explanations={payload};
slides.forEach((slide,i)=>{{let t=document.createElement("template");t.className="notes";t.innerHTML=explanations[i];slide.append(t)}});
{(ASSETS/'semester.js').read_text()}</script></body>''')
    html = html.replace('用 JSON 永久保存列表字典','保存并读回 JSON 清单').replace('看懂红字报错，用安全网接住乱输与除零。','分清格式错误和除零错误。').replace('自动关门读写文本，','读写文本，')
    return re.sub('[\U0001f300-\U0001faff\u2600-\u27bf\ufe0f]','',html),len(source)


def filename(i):
    return '课堂展示_'+(f'第{i}课' if i<=13 else '专题')+'_'+TITLES[i]+'.html'


def landing(counts):
    lines = []
    for i in ORDER:
        label = f'{i:02}' if i<14 else ('专题' if i==14 else '复习')
        hint = ROUTE[i][0][1]
        if i==14:
            hint = '先练异常、文件与导入，再打开第 13 课的三文件工程。'
        lines.append(f'<a href="{filename(i)}"><b>{label}</b><strong>{DISPLAY[i]}</strong><span>{e(hint)}</span><small>{counts[i]} 页　↗</small></a>')
    return f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Python 编程基础 · 学期目录</title><style>{(ASSETS/'semester-index.css').read_text()}</style>
<main><header>2026 — 2027　 /　第一学期<span>发布候选版　 RC 01</span></header>
<h1>Python 编程基础</h1><p>13 讲　 /　2 个专题　 /　{sum(counts.values())} 页</p>
<p>选课后用方向键翻页，点「目录」跳转。单份 HTML 可独立投影。第 10–13 课上机另用各课学生工程。</p>
{''.join(lines)}</main></html>'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    parser.add_argument('--only',type=int,nargs='+',choices=ORDER)
    args = parser.parse_args()
    build(DEST, only=args.only, check=args.check)


def build(destination, *, only=None, check=False):
    COUNTS.clear()
    destination.mkdir(parents=True, exist_ok=True)
    def save(name,data):
        path = destination/name
        if check:
            assert path.read_text()==data, path
        else:
            path.write_text(data)
    counts = {}
    for n in only or ORDER:
        if n<=12:
            d = basics(n) if n<10 else projects(n)
            data,count = d.render(),len(d.pages)
        else:
            data,count = interactive(n)
        counts[n] = count
        save(filename(n),data)
        print(n,DISPLAY[n],count,flush=True)
    if not only:
        save('学期目录.html',landing(counts))
    print(sum(counts.values()),dict(COUNTS))
    return counts


if __name__=='__main__':
    main()

