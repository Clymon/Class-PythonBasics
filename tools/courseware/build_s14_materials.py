"""从 S14 逐页讲稿构建一份离线 HTML，包含练习、工作单和自评。"""
import argparse
from html import escape as esc
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from s14_art import icon, icon_defs, landscape, portrait
from build_sp01_knowledge import ROOT, rich_inline as rich, code_block

ASSETS = ROOT / 'assets/courseware'
DESIGN = ROOT / 'course-design'
NOTES = DESIGN / 'teaching-notes/S14-AI编程入门与期末大作业'
WORK = ROOT / 'courseware/working'
DECK = WORK / '课堂展示_第14课_AI编程入门与期末大作业.html'
SECTIONS = ['阶段一　明确需求', '阶段二　拆分任务', '阶段三　测试与复核']
FENCE = '`' * 3


def check_output(filename, source, output):
    assert max(map(len, source.splitlines())) <= 62, source
    with TemporaryDirectory() as directory:
        (Path(directory) / filename).write_text(source + '\n', encoding='utf-8')
        proc = subprocess.run([sys.executable, '-I', filename], cwd=directory,
                              capture_output=True, text=True, timeout=4, check=True)
    assert proc.stdout == output + '\n', (source, proc.stdout, output)


def manuscript():
    pages = []
    for part in range(1, 4):
        source = (NOTES / f'第{part}小节.md').read_text(encoding='utf-8')
        chunks = re.split(r'^## 页面 (\w+)\n', source, flags=re.M)
        minutes = 0
        for key, chunk in zip(chunks[1::2], chunks[2::2]):
            head, *parts = re.split(r'^### (.+)\n', chunk, flags=re.M)
            p = dict(re.findall(r'^- (.+?)：(.+)$', head, re.M), id=key, part=part)
            p.update(dict(zip(parts[::2], map(str.strip, parts[1::2]))))
            minutes += int(p['用时分钟'])
            assert p['标题']
            assert p['承接问题'] and p['教师备注（不上屏）'] and p['学生任务']
            for field in ['运行证据', '骨架输出', '代码', '关键行填空']:
                if field in p and p[field] != '无。':
                    p[field] = re.fullmatch(FENCE + r'(?:python|text)\n(.*)\n' + FENCE,
                                            p[field], re.S)[1]
            if p['代码'] != '无。':
                check_output(p['文件'], p['代码'], p.get('骨架输出', p['运行证据']))
            if p['展示方式'] == 'lab':
                assert '★' in p['代码'] and '______' in p['关键行填空']
                answer = p['教师备注（不上屏）'].split(FENCE + 'python\n')[1].split(FENCE)[0].strip()
                check_output(p['文件'], answer, p['运行证据'])
                fills = {'s14_green': ['q.pop(0)'], 's14_fix': ['q'], 's14_check': ['["乙"]', '[]']}
                completed = p['关键行填空']
                for value in fills[key]:
                    completed = completed.replace('______', value, 1)
                assert '______' not in completed
                check_output(p['文件'], completed, p['运行证据'])
                if key == 's14_check':
                    faulty = answer.replace('a.remove(who)', 'pass')
                    check_output(p['文件'], faulty, "['甲', '乙'] []\nFalse")
                    check_output(p['文件'], answer, p['运行证据'])
                if key == 's14_fix':
                    checks = answer.split('a, q = [')[0] + '\n'.join([
                        'print(cancel(["甲","乙"], ["丙","丁"], "甲"))',
                        'print(cancel(["甲","乙"], [], "甲"))',
                        'print(cancel(["乙","丙"], ["丁"], "甲"))',
                    ])
                    check_output(p['文件'], checks,
                                 "(['乙', '丙'], ['丁'])\n(['乙'], [])\n(['乙', '丙'], ['丁'])")
            pages.append(p)
        assert minutes == 45, (part, minutes)
        assert len(pages) == (9, 16, 28)[part - 1]
    assert len({p['id'] for p in pages}) == len(pages) == 28
    return pages


def copy_button(value, label):
    return f'<button type="button" data-copy="{esc(value)}">{label}</button>'


def table(rows):
    def row(data, tag):
        return '<tr>' + ''.join(f'<{tag}>{rich(cell.strip())}</{tag}>' for cell in data) + '</tr>'
    assert all(len(r) == len(rows[0]) for r in rows)
    return ('<table><thead>' + row(rows[0], 'th') + '</thead><tbody>'
            + ''.join(row(r, 'td') for r in rows[1:]) + '</tbody></table>')


def scoring_summary(pages):
    rubric = next(p for p in pages if p['展示方式'] == 'grade')
    rows = [line.split('|') for line in rubric['运行证据'].splitlines()]
    assert len(rows) == 5 and all(len(row) == 7 for row in rows)
    return [(f'{name} {20 * len(group)} 分', '、'.join(row[0] + ' 20' for row in group))
            for name, group in [('小组', rows[:3]), ('个人', rows[3:])]]


def skill_map(p, rows):
    trouble = ''.join(f'<li>{bad}</li>' for bad, *_ in rows)
    steps = ''.join(f'<div><b>0{i}　{stage}</b><p>{a} → {b}</p></div>'
                    for i, (_, stage, a, b) in enumerate(rows, 1))
    return (f'<div class="blueprint"><article><h2>一句话，三个坑</h2><blockquote>{p["一句话"]}</blockquote>'
            f'<ol>{trouble}</ol></article><article><h2>{icon("robot")} Matt Skills · 三阶段六步</h2>'
            f'{steps}<p class="definition">{p["定义"]}</p></article></div>'
            f'<div class="task-line"><button data-skills>查看六条完整指令</button>{p["学生任务"]}</div>')


def phase(p, rows):
    if p['id'] == 's14_open':
        links = ''.join(f'<button data-jump="{n}"><i>{i:02}</i><b>{r[0]}</b><span>{r[1]}</span></button>'
                        for i,(n,r) in enumerate(zip((2,10,17),rows),1))
        return (f'<div class="itinerary"><h2>三个阶段</h2>{links}</div>'
                f'<p class="byline">{p["技能说明"]}</p>{landscape("home")}')
    if p['id'] == 's14_work':
        stops = ''.join(f'<div><b><i>0{i}</i>{t}</b><p>{desc}</p></div>'
                        for i,(t,desc) in enumerate(rows,1))
        return f'{landscape("bridge")}<div class="stops">{stops}</div>'
    def roster(label, active, queued):
        def people(names):
            return ''.join(f'<span class="person who-{n}">{n}</span>' for n in names.split('、'))
        return (f'<div class="roster"><b>{label}</b><div>{people(active)}</div>'
                f'<div>{people(queued)}</div></div>')
    return (f'<div class="predict"><div class="roster"><b>操作</b><div>已经约到</div><div>正在候补</div></div>'
            f'{roster(*rows[0])}<div class="answer">{roster(*rows[1])}</div>'
            '<button data-predict aria-expanded="false">核对我写的名单</button></div>'
            f'<p class="test-intro">{icon("gem")}{p["行动"]}</p>')


def listings(p):
    filename = p['文件']
    def layout(source, blanks=False):
        code = code_block(source, key_lines=p['关键行'], allow_blanks=blanks)
        action = copy_button(source, '复制填空' if blanks else '复制代码')
        left = f'<div class="editor"><div class="bar"><b>{filename}</b>{action}</div>{code}</div>'
        headline = p.get('输出标题','运行结果')
        output = '\n'.join(f'<span class="out-{s.lower()}">{s}</span>' if s in ('True','False')
                           else esc(s) for s in p['运行证据'].splitlines())
        if p['id'] == 's14_repeat':
            headline = '<span class="out-true">True ✓</span> → <span class="out-false">False ✗</span>'
        right = (f'<div class="result"><div class="verdict">{p["状态"]}</div>'
                 f'<h2>{headline}</h2><pre>{output}</pre><p>{rich(p["学生任务"])}</p></div>')
        return f'<div class="coding">{left}{right}</div>'
    base = layout(p['代码'])
    if p['展示方式'] != 'lab':
        return base
    return ('<div class="switch"><button data-fill-toggle aria-pressed="false">关键行填空</button></div>'
            f'<div data-panel>{base}</div><div data-panel hidden>{layout(p["关键行填空"], True)}</div>')


def models(kind, lines):
    steps = ''.join(f'<p><i>{i}</i><span>{rich(line)}</span></p>' for i,line in enumerate(lines,1))
    if kind == 'tower':
        towers = ''.join(f'<button class="tower" data-place="{i}"><span class="levels"></span>'
                         f'<b>{name}号塔</b><span class="level"></span></button>'
                         for i, name in enumerate('一二三'))
        model = f"""<div class="playfield">
            <div class="hud"><div id="pieces"></div><div id="turn"></div></div>
            <div class="towers">{towers}</div>
            <div class="controls"><button id="flip">使用翻面</button>
            <button id="replay">回到第 3 块</button><button id="restart">重新开局</button></div></div>"""
    else:
        buttons = ''.join(f'<button data-person="{x}">{x}预约</button>' for x in '甲乙丙丁')
        model = f"""<div class="scheduler">
        <div id="places" role="group" aria-label="选择面试场次">
        <button data-slot="开发岗">开发岗 14:00</button>
        <button data-slot="测试岗">测试岗 16:00</button>每场 2 人</div>
        <table class="booking"><thead><tr><th>本场面试</th>
        <th>约满即止</th><th>按序候补</th></tr></thead><tbody>
        <tr><td>已经约到</td><td id="original"></td><td id="active"></td></tr>
        <tr><td>还在排队</td><td>不排队</td><td><span id="waiting"></span></td></tr>
        <tr><td>空位</td><td id="open-before"></td><td id="open-after"></td></tr>
        </tbody></table>
        <div class="controls">{buttons}</div>
        <div class="controls"><label for="name">代号</label><input id="name" value="甲" maxlength="1">
        <button id="join">预约</button><button id="cancel">取消预约</button>
        <button id="clear">重置本场</button></div></div>"""
    return (f'<div class="model">{model}<div class="state">{steps}'
            '<div class="response" aria-live="polite"></div></div></div>')


def tabs(names):
    return '<div class="tabs">' + ''.join(
        f'<button data-pick="{i}" aria-pressed="{str(i==0).lower()}">{label}</button>'
        for i,label in enumerate(names)) + '</div>'


def worksheet(p, rows):
    labels = {
        's14_write_spec': ('出处与原规则痛点', '改进理由与同情境对比', '例外与修订'),
        's14_write_tasks': ('任务编号 · 负责人 → 检查人', '依赖与决策', '合并后怎么验'),
        's14_write_test': ('本人模块 · 正常与边界', '例外 · 修复与复测', '队友互测 · AI 协作复盘'),
    }[p['id']]
    samples = ''
    for i, (_, *data) in enumerate(rows):
        steps = ''.join(f'<b>{k}</b><p>{v}</p>' for k,v in zip(labels, data, strict=True))
        samples += f'<div class="sample" data-view="{i}" {"" if not i else "hidden"}>{steps}</div>'
    return (f'<div class="writing" data-switch><aside><div class="bar"><h2>课堂示范</h2>{tabs([r[0] for r in rows])}</div>'
            f'<small>仅看格式，本组须自拟题目</small>{samples}</aside>'
            f'<div class="paper"><div class="bar"><h2>{p["记录"]}</h2>'
            f'<button data-copy-field>复制本段</button></div><textarea aria-label="{p["记录"]}" '
            f'data-record="{p["记录"]}" spellcheck="false">{esc(p["工作单"])}</textarea></div></div>')


def examples(p, rows):
    key = p['id'][4:]
    tools = ''
    if '技能' in p:
        tools = (f'<button class="prompt-open" data-prompt>{p["技能"]}　查看指令</button>'
                 + copy_button(p['指令'], '复制指令'))
    show_all = key in ('slice', 'cases', 'implement')
    assert len(rows) == (1 if key == 'implement' else 3)
    choices = '' if show_all else tabs([rows[0][0] + ' + ' + rows[1][0], rows[2][0]])
    title = {'grill':'一次只问一件事', 'spec':'起点 → 动作 → 应该看到', 'slice':'能演示的积木',
             'handoff':'队友拿来就能做', 'implement':'先复述，再开工', 'cases':'三道测试关',
             'review':'用实测做判断'}[key]
    body = ''
    for i,(label,bad,cost,good,gain) in enumerate(rows):
        if key == 'spec':
            good = '<span class="flow">' + ''.join(f'<span>{v}</span>' for v in good.split('~')) + '</span>'
        elif key == 'implement':
            good = ''.join(f'<span class="chat">{turn}</span>' for turn in good.split('~'))
        if key == 'cases':
            bad = '✗ ' + bad
            good = '✓ ' + good
        body += (f'<div class="pair-case"><div class="pit"><b>{label}</b>　{bad}'
                 f'<small>翻车后果　{cost}</small></div><div class="solution"><span>{good}</span>'
                 f'<small><span>效果　{gain}</span></small></div></div>')
        if not show_all and i == 1:
            body += '</div><div data-view="1" hidden>'
    if not show_all:
        body = '<div data-view="0">' + body + '</div>'
    mark = icon("robot") if key in ('grill','implement') else icon("gem")
    headings = f'<div class="contrast"><b>✗　坏做法</b><b>{mark}　✓ 好做法 · {title}</b></div>'
    if key == 'cases':
        headings = '<div class="contrast"><b>✗ 坏做法 · 漏掉什么</b><b>✓ 好做法 · 三道测试关逐一核对</b></div>'
    return (f'<div data-examples data-switch><div class="toolstrip">{choices}'
            f'<button data-mask aria-pressed="false">遮住正例</button><div class="tools">{tools}</div></div>'
            f'<div class="pairs">{headings}{body}</div>'
            f'<div class="task-line">{icon("sprout")}<p>{p["行动"]}</p></div></div>')


def topics(p, rows, scores):
    _, *directions = p['列名'].split('|')
    refs = p['参考资料'].splitlines()
    *examples, requirement = rows
    assert requirement[0] == '核心要求'
    editions = ''
    for i, (name,reference,symbol) in enumerate(zip(directions,refs,('game','calendar'),strict=True),1):
        brief = [name, p['上屏内容'].replace('**',''), *(r[i] for r in rows), p['红线'],
                 '评分标准', *[f'{k}　{v}' for k,v in scores], '参考资料', reference]
        copy = copy_button('\n'.join(brief),'复制要求和出处')
        details = ''.join(f'<p>{line[i]}</p>' for line in examples)
        details += f'<strong>{requirement[i]}</strong>'
        editions += (f'<article><div class="topic-head">{icon(symbol)}<h2>{name}</h2></div>'
                     f'<div class="topic-desc">{details}</div>{copy}</article>')
    return f'<div class="directions">{editions}</div><div class="grading-line">{p["红线"]}</div>'


def row_page(p, rows):
    if p['id']=='s14_review_spec':
        head = ''.join(f'<th>{t}</th>' for t in p['列名'].split('|'))
        data = ''.join(f'<tr><td>{a}</td><td>{b}</td><td><button data-uncover aria-expanded="false">'
                       f'核对结果</button><span hidden>{c}</span></td></tr>' for a,b,c in rows)
        return (f'<table class="uncover"><thead><tr>{head}</tr></thead><tbody>{data}</tbody></table>'
                f'<div class="task-line">{icon("sprout")}<p>{p["行动"]}</p><button data-hide-results>再试一次</button><button data-jump="8">回去修改</button></div>')
    if p['id']=='s14_ticket':
        first,second=p['列名'].split('|')
        def paragraphs(table):
            return ''.join(f'<b>{key}</b><p>{value}</p>' for key,value in table)
        return (f'<div class="ticket"><div><h2>{first}　{second}</h2>{paragraphs(rows[:2])}</div>'
                f'<div><h2>小林的两次检查</h2>{paragraphs(rows[2:])}</div></div>'
                f'<div class="task-line">{icon("sprout")}<p>{p["行动"]}</p></div>')
    selectors = ''.join(f'<button data-owner="{n}" aria-pressed="false">{portrait(n)}{n}</button>' for n in ('小林','小安','小周','小陈'))
    return (f'<div class="members">{selectors}<span>三人组和四人组都要让每个人有机会动手。</span></div>'
            +table([p['列名'].split('|'),*rows]))


def task_graph(p, rows):
    boards = ''
    for name, data in [('面试',rows),('游戏',[s.split('|') for s in p['游戏任务'].splitlines()])]:
        items = ''
        for n,title,outcome,dep in data:
            items += (f'<div class="node" data-id="{n}" data-prereq="{dep}"><h2><i>{n}</i>{title}</h2>'
                      f'<p>{outcome}</p><button></button></div>')
        boards += f'<div class="branches" data-topic="{name}" {"" if name=="面试" else "hidden"}>{items}</div>'
    return ('<div class="board"><div class="board-footer"><div class="tabs">'
            '<button data-topic-select="面试">面试预约</button><button data-topic-select="游戏">方块游戏</button></div>'
            '<b id="ready" aria-live="polite"></b><button id="rewind">重新开始</button></div>'+boards+'</div>')


def grade(p,rows):
    groups = []
    for i,(title,a,b,materials,base,solid,excellent) in enumerate(rows):
        section = '小组' if i < 3 else '个人'
        checks = ''.join(f'<label><input type="checkbox" data-grade="{section}">{item}</label>' for item in (a,b))
        groups.append(f'<div class="criterion"><b>{title} · 20</b><span>{checks}</span>'
                      f'<span>{materials}</span><span>{base}</span><span>{solid}</span><span>{excellent}</span></div>')
    return ('<div class="grade"><div class="criterion"><b>每维 20 分</b><span>每项 10 分</span>'
            '<span>AI 看什么</span><span>基础 6–7</span><span>扎实 8–9</span><span>亮眼 10</span></div>'
            + ''.join(groups) + '</div><div class="score-meter"><div class="meter-cubes" aria-hidden="true">'
            + '<i></i>' * 10 + '</div><output aria-live="polite"></output></div>'
            + f'<p class="grade-rule">{p["学生任务"]}</p>')


def content(p,scores):
    kind = p['展示方式']
    lines = p['运行证据'].splitlines()
    rows = [line.split('|') for line in lines]
    if kind=='cover':
        return phase(p,rows)
    if kind=='map':
        return skill_map(p,rows)
    if kind=='choice':
        return topics(p,rows,scores)
    if kind=='rows':
        return row_page(p,rows)
    if kind=='pairs':
        return examples(p,rows)
    if kind in ('code','lab'):
        return listings(p)
    if kind in ('tower','interview'):
        return models(kind,lines)
    if kind=='entry':
        return worksheet(p,rows)
    if kind=='board':
        return task_graph(p,rows)
    if kind=='grade':
        return grade(p,rows)
    if kind=='hand':
        checks=''.join(f'<label><input type="checkbox"><b>{a}</b><span>{b}</span></label>' for a,b in rows)
        tips = ''.join(f'<span>0{i}　{t}</span>' for i,t in enumerate(p['锦囊'].split('|'),1))
        return (f'<div class="tips">{tips}</div><div class="finish"><div class="check">{checks}</div>'
                f'<div class="finish-art">{icon("star")}{icon("chest")}<b id="collected" aria-live="polite">已核对 0 / 4</b></div></div>'
                '<div class="controls"><button data-save>保存工作单</button>'
                +copy_button(p['锦囊'].replace('|','　') + '\n' + p['运行证据'].replace('|','　'),'复制提交清单')
                +copy_button(p['可复制模板'],'复制 Skills 速查')+'</div>')
    raise ValueError(kind)

def assets(*names):
    return '\n'.join((ASSETS / name).read_text(encoding='utf-8') for name in names)


def build_deck(pages):
    slides = []
    scores = scoring_summary(pages)
    in_review = False
    for i, p in enumerate(pages, 1):
        label = '课程概览' if i == 1 else SECTIONS[p['part'] - 1]
        if p['展示方式'] == 'grade':
            in_review = True
        if in_review:
            label = '期末大作业　评分与提交'
        sym = 'flag' if in_review else ('sprout','grass','gem')[p['part']-1]
        title = rich(p['标题'])
        lead = rich(p['上屏内容'])
        if p['id'] == 's14_ticket':
            for name in ('小周','小林'):
                lead = lead.replace(name, portrait(name) + name)
            lead = lead.replace('甲乙丙丁', ''.join(f'<span class="who-{n}">{n}</span>' for n in '甲乙丙丁'))
        if i == 1:
            title = title.replace('与期末', '<br>与期末', 1)
            lead = lead.replace('。','。<br>',1)
        slides.append(f"""<section class="slide part-{4 if in_review else p['part']} {p['页型']} kind-{p['展示方式']}" id="{p['id']}">
        <header><span>{icon(sym)}{label}</span><span>{i:02} / {len(pages)}</span></header>
        <h1>{title}</h1><p class="sp-lead">{lead}</p>
        <div class="sp-stage">{content(p, scores)}</div>
        </section>""")
    guide = next(p['可复制模板'] for p in pages if p['展示方式'] == 'hand')
    css = assets('exam-review.css', 's14.css')
    js = assets('classroom.js', 's14.js')
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>第 14 课　AI 编程入门与期末大作业</title><style>{css}</style></head>
<body>{icon_defs()}<main class="deck">{''.join(slides)}</main>
<nav><div class="rail" aria-hidden="true"><i></i></div><button id="toc">目录</button><button id="skills">Skills 指令</button>
<button id="sheet">工作单</button>
<button id="prev">上一页</button><span id="counter"></span><button id="next">下一页</button></nav>
<dialog id="drawer"><form method="dialog"><button>关闭</button></form><div id="notes"></div></dialog>
<template id="guide">{esc(guide)}</template><script>{js}</script></body></html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    pages = manuscript()
    data = build_deck(pages).encode()
    if args.check:
        assert DECK.read_bytes() == data, DECK
    else:
        DECK.write_bytes(data)
    print(f'S14: {len(pages)} slides, 3 x 45 min. One offline HTML. All Python outputs verified.')


if __name__ == '__main__':
    main()
