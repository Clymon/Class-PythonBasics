"""深海寻宝课堂图示、试玩和与同一题库生成的学生任务页。"""
from html import escape
import json
from urllib.parse import quote

from programming_pages import render as render_programming
from s11_pygame import STUDENT_ZIP

ASSETS = '../../assets/courseware/'
ART = ASSETS + 's11-dive/航程海域.png'
SCRIPT = ASSETS + 's11-dive/dive.js'
MISSION_PAGE = '学生任务_第11课_深海寻宝.html'
DECK_PAGE = '课堂展示_第11课_类与对象.html'
LAB_GUIDE = '../../course-design/exercise-bank/S11-深海寻宝Pygame实训指导书.docx'


def paragraphs(text):
    return ''.join(f'<p>{escape(line)}</p>' for line in text.splitlines())


def choose_buttons(options, label):
    buttons = []
    for index, (name, detail) in enumerate(options):
        selected = str(index == 0).lower()
        buttons.append(f'<button type="button" class="dive-option" aria-pressed="{selected}" data-choice="{index}">'
                       f'<strong>{escape(name)}</strong><span>{escape(detail)}</span></button>')
    return f'<fieldset><legend>{escape(label)}</legend><div class="dive-choices">{"".join(buttons)}</div></fieldset>'


def robot_card(robot, index):
    name = escape(robot['name'])
    energy = robot['energy']
    return f'''<article class="dive-robot" data-robot="{index}">
<h2>{name}</h2>
<div class="dive-metrics"><span>电量 <strong data-energy>{energy}</strong> 格</span><span>积分 <strong data-score>0</strong></span></div>
<progress max="{energy}" value="{energy}" aria-label="{name} 剩余电量"></progress>
</article>'''


def player(game):
    robots = game['robots']
    zones = game['zones']
    options = choose_buttons(((r['name'], f"开机 {r['energy']} 格") for r in robots), '选机器人')
    sites = choose_buttons(((z['name'], f"耗 {z['cost']} 格 · 得 {z['points']} 分") for z in zones), '选海域')
    cards = ''.join(robot_card(robot, index) for index, robot in enumerate(robots))
    data = json.dumps(game, ensure_ascii=False).replace('<', '\\u003c')
    return f'''<div class="dive-console" data-dive>
<div class="dive-stats">{cards}<div class="dive-score"><span>全队积分</span><strong data-team>0</strong></div></div>
<div class="dive-controls">
<div data-robots>{options}</div>
<div data-zones>{sites}</div>
<div class="dive-actions"><span data-turn>第 1 / {game['turns']} 回合</span>
<button type="button" class="dive-primary" data-launch>出发</button>
<button type="button" class="dive-reset" data-reset>重开</button></div>
</div>
<p class="dive-log" data-log aria-live="polite">先选一台机器和一个海域。失败也占用一次出发机会。</p>
</div><script type="application/json" id="dive-rules">{data}</script><script src="{SCRIPT}" defer></script>'''


def graphic(page, steps, caption=None):
    nodes = ''.join(f'<div><strong>{escape(title)}</strong><span>{escape(detail)}</span></div>' for title, detail in steps)
    explanation = escape(caption or page['task'])
    return (f'<div class="dive-lead">{paragraphs(page["body"])}</div>'
            f'<div class="dive-path">{nodes}</div><p class="dive-figure-note">{explanation}</p>')


def teaching_view(page, game, tasks):
    slug = page['id'].removeprefix('s11-')
    if slug == 'map':
        zones = ''.join(f'<span><strong>{escape(z["name"])}</strong> 耗 {z["cost"]} 格 · 得 {z["points"]} 分</span>'
                        for z in game['zones'])
        content = f'''<div class="dive-cover">
<div class="dive-cover-copy"><p>{escape(page["body"])}</p>
<div class="dive-map-zones">{zones}</div>
<div class="dive-cover-route">{' → '.join(map(escape, page['knowledge']['steps']))}</div></div>
<img src="{ART}" alt="探索号母船停在上方，珊瑚区和沉船区位于下方"></div>'''
        return content, 'dive-cover'
    if slug == 'play':
        return (f'<div class="dive-native">'
                f'<img src="{ASSETS}s11-dive/实训指导书/学生工程首次启动.png" alt="左侧蓝鲸号去珊瑚区的首航航线与出航键，右侧为航海日志">'
                '<div><h2>点「出航」，看蓝鲸下潜</h2>'
                '<p>蓝鲸去珊瑚区。归港后，看哪艘船少了 2 格电、多了 10 分。</p>'
                '<h2>两趟怎样拿到 40 分？</h2>'
                '<p>从「港口作业」开新一局并确认。</p>'
                '<p>点「调整航线」选船和海域，确认后出航。</p>'
                '<p>写代码时，从右侧航海日志打开编程实验台。</p></div></div>'), 'dive-play'
    if slug == 'objects':
        cards = ''.join(robot_card(robot, i) for i, robot in enumerate(game['robots']))
        return (f'<div class="dive-lead">{paragraphs(page["body"])}</div>'
                '<div class="dive-fork"><strong>class Diver</strong><span>两次创建 ↓</span></div>'
                f'<div class="dive-object-pair"><div><code>blue →</code></div>{cards}'
                '<div><code>← bubble</code></div></div>'
                f'<p class="dive-figure-note">{escape(page["task"])}</p>'), 'dive-figure'
    if slug == 'binding':
        columns = zip(('blue', '2', '10'), page['knowledge']['rows'])
        arguments = ''.join(f'<div><code>{argument}</code><span aria-hidden="true">↓</span>'
                            f'<strong>{escape(key)}</strong><p>{escape(value)} · {escape(use)}</p></div>'
                            for argument, (key, value, use) in columns)
        return (f'<div class="dive-lead">{paragraphs(page["body"])}</div>'
                f'<div class="dive-arguments">{arguments}</div>'
                f'<p class="dive-figure-note">{escape(page["evidence"])}</p>'), 'dive-figure'
    if slug == 'map-2':
        return graphic(page, [
            ('珊瑚区成功', '蓝鲸 6 格 / 0 分 → 4 格 / 10 分'),
            ('然后去沉船区', '需要 5 格，蓝鲸只有 4 格'),
            ('电量不足', '仍是 4 格 / 10 分'),
        ]), 'dive-figure'
    if slug == 'map-3':
        return graphic(page, [
            ('蓝鲸', '沉船区 → 30 分'),
            ('泡泡', '珊瑚区 → 10 分'),
            ('结算', '30 + 10 = 40 分'),
        ]), 'dive-figure'
    if slug == 'routes':
        return graphic(page, [(choice, result) for _, choice, result in page['knowledge']['rows']],
                       page['evidence']), 'dive-figure'
    if slug == 'references':
        alias = ('<p class="dive-alias"><span>blue</span> → <strong>蓝鲸 · 剩 4 格</strong>'
                 ' ← <span>robots[0]</span></p>')
        return (f'<div class="body">{paragraphs(page["body"])}</div>{render_programming(page)}{alias}'), 'dive-reference'
    if slug.startswith('rewrite-'):
        _, number, flavor = slug.split('-')
        task = tasks['S11-' + number]
        item = task['rewrites'][('a', 'b').index(flavor)]
        return (f'<div class="body">{paragraphs(page["body"])}</div><div class="split independent">'
                f'<div class="panel"><h2>先决定改哪里</h2><p>基础文件另存为</p>'
                f'<p><code>{escape(item["filename"])}</code></p><p>在本模块点「切换文件」选改写 {flavor.upper()}，保存后应用。</p>'
                '<p>按 C 找到自己改的那一行，回看它执行前后的数。</p></div>'
                f'<div class="panel"><h2>游戏里核对</h2><p>{escape(item["test"])}</p></div></div>'
                f'<div class="dive-task-foot"><p>提交 {escape(item["filename"])}</p>'
                f'<a class="dive-primary" href="{MISSION_PAGE}#{task["id"].lower()}">任务与提示</a></div>'), 'dive-task'
    if slug.startswith('task-') or slug == 'challenge':
        key = 'S11-05' if slug == 'challenge' else 'S11-' + slug[-2:]
        goals = ''.join(f'<p>{escape(row["goal"])}</p>' for row in tasks[key]['practice'])
        checks = ''.join(f'<label><input type="checkbox"><span>{escape(check)}</span></label>'
                         for check in page['programming']['checks'])
        return (f'<div class="body">{paragraphs(page["body"])}</div><div class="split independent">'
                f'<div class="panel dive-in-game"><h2>要让游戏发生什么变化</h2>{goals}</div>'
                f'<div class="panel checklist"><h2>游戏内验收</h2>{checks}</div></div>'
                f'<div class="dive-task-foot"><p>{escape(page["task"])}</p>'
                f'<a class="dive-primary" href="{MISSION_PAGE}#{key.lower()}">打开 {key} 完整任务</a>'
                '</div>'), 'dive-task'
    return None


def sample_blocks(cases):
    blocks = []
    for i, test in enumerate(cases, 1):
        inputs = '\n'.join(test['input']) or '无需键盘输入'
        edit = ''
        if 'replace' in test:
            old, new = test['replace']
            edit = (f'<p>另存副本，把 <code>{escape(old.strip())}</code> 改为 '
                    f'<code>{escape(new.strip())}</code>，再重新运行。</p>')
        blocks.append(f'''<div class="mission-sample">
<h4>样例 {i}</h4>{edit}<div class="mission-io">
<div><span>输入</span><pre>{escape(inputs)}</pre></div>
<div><span>预期输出</span><pre>{escape(test['output'].rstrip())}</pre></div>
</div><p>{escape(test['explanation'])}</p></div>''')
    return ''.join(blocks)


def practice_table(steps):
    rows = []
    for n, step in enumerate(steps, 1):
        snippet = (f'<pre><code>{escape(step["code"])}</code></pre>' if step['code'] else '')
        rows.append(f'<tr><td><strong>{n}. {escape(step["goal"])}</strong>'
                    f'<p>{escape(step["think"])}</p><details class="mission-hint">'
                    f'<summary>第 {n} 步提示</summary><p>{escape(step["where"])}</p>{snippet}</details>'
                    f'</td><td>{escape(step["test"])}</td></tr>')
    return ('<table class="practice"><thead><tr><th scope="col">要让游戏发生什么变化</th>'
            '<th scope="col">怎么操作，画面怎样算通过</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table>')


def rewrite_tasks(task):
    sections = []
    for item in task.get('rewrites', []):
        sections.append(f'<section class="rewrite"><h4>{escape(item["title"])}</h4>'
                        f'<p>把验收通过的 {escape(task["filename"])} 另存为 <code>{escape(item["filename"])}</code>，从基础规则开始改。</p>'
                        f'<p>{escape(item["goal"])}</p><p><strong>游戏验收</strong> {escape(item["test"])}</p>'
                        f'<details><summary>定位和代码提示</summary><p>{escape(item["hint"])}</p>'
                        f'<pre>{escape(item["code"])}</pre></details>'
                        f'<p>提交 <code>{escape(item["filename"])}</code>，附上一句说明改变了哪个对象的哪个数。</p></section>')
    return ''.join(sections)


def mission_section(task, page_number):
    key = task['id'].lower()
    filename = escape(task['filename'])
    template = escape(task['template'])
    data_url = 'data:text/plain;charset=utf-8,' + quote(task['template'], safe='')
    steps = practice_table(task['practice'])
    checks = ''.join(f'<label><input type="checkbox"> {escape(check)}</label>' for check in task['game_checks'])
    cases = sample_blocks([test for test in task['cases'] if not test.get('extra')])
    extra = [test for test in task['cases'] if test.get('extra')]
    extras = '<details><summary>换数据复测</summary>' + sample_blocks(extra) + '</details>' if extra else ''
    return f'''<article id="{key}" class="mission">
<div class="mission-head"><div><p>{task['id']} · {escape(task['mode'])}</p>
<h2>{escape(task['title'])}</h2></div><a href="{DECK_PAGE}?slide={page_number}">回到投屏页</a></div>
<h3>任务描述</h3><p class="mission-brief">{escape(task['brief'])}</p>
<p>在 PyCharm 打开 <code>{filename}</code>，游戏中按 {int(key[-2:])} 进入对应模块，保存后应用代码。</p>
<h3>前置准备</h3>{"".join("<p>"+escape(s)+"</p>" for s in task["setup"])}
<h3>验收条件</h3><div class="mission-checks">{checks}</div>
<h3>详细步骤</h3>{steps}
<figure><img src="{ASSETS}s11-dive/实训指导书/{escape(task['figure'])}.png" alt="{escape(task['caption'])}"><figcaption>{escape(task['caption'])}</figcaption></figure>
<h3>改写练习</h3>{rewrite_tasks(task)}<h3>独立试一试</h3><p>{escape(task['transfer'])}</p>
<p>验收后向课堂练习系统 {task['id']} 提交 <code>{filename}</code>。</p>
<details class="mission-code"><summary>查看或下载本关起步文件</summary>
<div class="mission-start">
<a class="mission-primary" download="{filename}" href="{data_url}">下载 {filename}</a>
<button type="button" data-copy="code-{key}">复制起步代码</button><span role="status" data-copy-status></span>
<p>完整工程已经带有本文件。也可以单独运行此文件做文字验收。</p>
</div>
<pre id="code-{key}">{template}</pre></details>
<details class="mission-samples"><summary>在 PyCharm 单独运行的文字复测</summary>{cases}{extras}</details>
</article>'''


def render_missions(tasks, pages, game, stylesheet, client_script):
    task_indexes = {page['id']: i for i, page in enumerate(pages, 1)}
    nav = ''.join(f'<a href="#{t["id"].lower()}">{escape(t["id"])} {escape(t["title"])}</a>' for t in tasks)
    rules = ' · '.join(f'{z["name"]}耗 {z["cost"]} 格得 {z["points"]} 分' for z in game['zones'])
    sections = ''.join(mission_section(t, task_indexes[
        's11-challenge' if t['mode'] == '选做' else 's11-task-' + t['id'][-2:]]) for t in tasks)
    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>深海寻宝 · Python 闯关任务</title><style>{stylesheet}</style></head>
<body class="mission-page"><header class="mission-banner"><div>
<h1>深海寻宝</h1><p>Python 闯关任务 · {escape(rules)}</p>
<a class="mission-package" href="{STUDENT_ZIP}" download>下载 Pygame 学生工程</a>
<a class="mission-guide" href="{LAB_GUIDE}" download>下载实训指导书</a>
<p>解压后用 PyCharm 打开文件夹。安装 requirements.txt 中的 Pygame，运行 play.py 进入母船指挥台。</p>
<nav aria-label="跳到任务">{nav}</nav></div></header>
<main><section class="mission"><h2>前置准备</h2>
<ol><li>解压学生工程，用 PyCharm 打开包含 play.py 的「深海寻宝」文件夹。</li>
<li>选课堂的 Python 3.11 解释器，在项目终端运行 <code>python -m pip install -r requirements.txt</code>。</li>
<li>右击运行 play.py。当前航线为蓝鲸去珊瑚区。点「出航」，看蓝鲸带回 10 分、泡泡仍为 0 分。</li></ol>
<h2>把点击和代码对起来</h2>
<p>接入采集模块并出航后，按 C 查看这次执行的文件、行号、self 和参数。用左右箭头比较相邻两步的对象快照。</p>
<figure><img src="{ASSETS}s11-dive/实训指导书/真实调用过程.png" alt="蓝鲸试沉船区时的真实 collect 源码与对象快照"><figcaption>蓝鲸剩 4 格，收到 cost=5。下一步会返回 False，电量与积分保留。</figcaption></figure>
<h2>项目介绍</h2><p>蓝鲸号和泡泡号是两艘无人潜航器，停在探索号母船。Diver 表示潜航器，每个对象保存自己的名字、电量和积分。五个练习模块分别控制船体、采集、战报、调度和充电。游戏默认使用框架规则，可以先完整试玩；完成一个模块，就把自己的代码接入同一局。充电模块为选做。</p>
<p>要换船或目的地，打开「调整航线」，选船、选海域并点「确认航线」。试潜、充电、刷新全队战报和新一局都在「港口作业」。开新一局要确认重新整备。</p><p>要接入代码，点航海日志里的「打开编程实验台」，从目录选模块。改写 A/B 在模块内点「切换文件」选择。文件保存后点「应用保存的代码」或按 R，归港后验证效果。按 C 回看本次执行的代码与对象快照。</p></section>{sections}</main><script>{client_script}</script></body></html>
'''
