#!/usr/bin/env python3
"""生成 S10 课堂课件、学生任务页及双方 Pygame 工程。"""
import argparse
from contextlib import redirect_stdout
from html import escape
from io import BytesIO, StringIO
from pathlib import Path
import json
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from build_first_session import ROOT, paragraphs, parse_sources, render

DESIGN = ROOT / 'course-design'
BANK = DESIGN / 'teacher-resources/S10-街机投篮题库.json'
NOTES = DESIGN / 'teaching-notes/S10-第十讲4小节'
ASSETS = ROOT / 'assets/courseware/s10-hoops'
WORKING = ROOT / 'courseware/历史工作稿'
DECK = '课堂展示_第10课_函数.html'
GUIDE = '学生自学_第10课_函数.html'
STUDENT = '街机投篮_Pygame学生工程.zip'
TEACHER = '街机投篮_Pygame教师演示.zip'
DOCX = '../../course-design/exercise-bank/S10-街机投篮Pygame实训指导书.docx'
DRILLS = '../../course-design/exercise-bank/S10-第十讲配套习题-模板版.txt'
CSS = '../../assets/courseware/s10-hoops/hoops.css'
IMAGES = '../../assets/courseware/s10-hoops/'
FILES = ('play.py', 'requirements.txt', '开始前先看.txt')
STEP_HEADERS = ('操作步骤', '预期结果 / 原因')
TASK_HEADERS = ('这一步要完成什么', '怎样验证')
PREP_STEPS = (
    ('解压并打开工程', '下载学生工程 ZIP 并解压。在 PyCharm 点「文件 → 打开」，选择解压后的整个「街机投篮」文件夹。',
     '左侧项目栏能看到 `play.py`、`requirements.txt` 和四个 `s10_shot` 文件。'),
    ('核对项目解释器', '确认 PyCharm 项目使用课堂的 Python 3.11 解释器。在项目终端运行 `python -c "import sys; print(sys.executable)"`。',
     '终端输出的 Python 路径与项目解释器一致，再执行下一步。'),
    ('安装 Pygame', '在这个终端运行 `python -m pip install -r requirements.txt`。',
     '安装成功，或提示 Pygame 已安装。若找不到 requirements.txt，回到工程根目录再开终端。'),
    ('启动游戏', '在项目栏右键 `play.py`，选择「运行」。',
     '窗口内左上角显示「街机投篮挑战」，顶部有 F1 至 F4 四个入口。'),
)
PROJECT = (
    '这台投篮机有两个位置。近投命中得 2 分，远投命中得 3 分，投偏得 0 分。每局投三球，挑战局在整局结算时额外加 2 分。',
    '四个实验依次完成开机广播、按位置查分、单球计分和整局结算。游戏窗口负责按钮、动画和显示，你在 PyCharm 中补全对应的函数。',
    '每次改完文件先保存，再点击游戏窗口按 R，最后按当步要求点击或投篮。R 会清空本关状态。',
    '每步先读左栏，自己写代码或作预测。右栏给出测试方法和预期结果。需要帮忙时，按步骤编号查看操作提示。每关最后可换一组数据独立试一次。',
)


def sequence(values, tag='ol'):
    return f'<{tag}>' + ''.join(f'<li>{escape(v)}</li>' for v in values) + f'</{tag}>'


def inline_code(value):
    return ''.join(f'<code>{escape(part)}</code>' if i % 2 else escape(part)
                   for i, part in enumerate(re.split(r'`([^`]+)`', value)))


def step_table(headers, rows):
    head = ''.join(f'<th scope="col">{escape(label)}</th>' for label in headers)
    return f'<table class="hoops-step-table"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>'


def instruction_steps(steps):
    rows = ''.join(
        f'<tr><td><strong>{number}. {escape(label)}</strong>'
        + ''.join(f'<p>{inline_code(line)}</p>' for line in action.splitlines()) + '</td>'
        f'<td>{inline_code(result)}</td></tr>'
        for number, (label, action, result) in enumerate(steps, 1)
    )
    return step_table(STEP_HEADERS, rows)


def practice_steps(steps):
    rows = []
    for number, step in enumerate(steps, 1):
        hint = ''.join(f'<p>{inline_code(line)}</p>' for line in step['hint'].splitlines())
        rows.append(f'<tr><td><strong>{number}. {escape(step["goal"])}</strong>'
                    f'<p>{inline_code(step["attempt"])}</p><details>'
                    f'<summary>第 {number} 步操作提示</summary>{hint}</details></td>'
                    f'<td>{inline_code(step["check"])}</td></tr>')
    return step_table(TASK_HEADERS, ''.join(rows))


def troubleshooting(hints, number):
    return f'<aside class="hoops-help" aria-labelledby="help-{number}"><h3 id="help-{number}">按现象排错</h3>' + ''.join(
        f'<details><summary>{escape(symptom)}</summary><p>{inline_code(action)}</p></details>'
        for symptom, action in hints) + '</aside>'


def figure(source, caption):
    return (f'<figure class="hoops-figure"><img src="{IMAGES}{escape(source)}" alt="{escape(caption)}">'
            f'<figcaption>{escape(caption)}</figcaption></figure>')


def links():
    return (f'<div class="hoops-links"><a href="{STUDENT}" download>下载学生工程</a>'
            f'<a href="{DOCX}" download>下载 Word 实训指导书</a></div>')


def deck_view(page, tasks):
    slug = page['id']
    if slug == 's10-map':
        path = sequence(page['knowledge']['steps'])
        return (f'<div class="hoops-cover"><div>{paragraphs(page["body"])}{path}'
                f'<a class="hoops-link" href="{GUIDE}">打开学生任务页</a></div>'
                f'{figure("04-挑战局结算.png", "三球挑战的目标画面。")}</div>'), 'hoops-cover'
    if slug.startswith('s10-task-'):
        task = tasks[page['lesson'] - 1]
        actions = page['body'].splitlines()
        return (f'<div class="hoops-task"><div><code>{task["file"]}</code>'
                f'{sequence(actions)}<a class="hoops-link" href="{GUIDE}#task-{page["lesson"]}">查看操作步骤和排错</a>'
                f'</div><div class="hoops-check"><h2>游戏内验收</h2>{sequence(task["checks"], "ul")}'
                f'<p>提交 <code>{task["file"]}</code></p></div></div>'), 'hoops-task'
    return None


def render_guide(tasks, pages):
    sections = []
    for number, task in enumerate(tasks, 1):
        demo = next(page for page in pages if page['lesson'] == number and page['type'] == 'example')
        sections.append(f'''<section class="hoops-card" id="task-{number}">
<header><h2>实验 {number}：{escape(task["title"])}</h2></header>
<h3>任务描述</h3><p>{inline_code(task["goal"])}</p>
<h3>验收条件</h3>{sequence(task["checks"], "ul")}
<p>通过后向课堂练习系统提交 <code>{task["file"]}</code>。</p>
<h3>详细步骤</h3>{practice_steps(task["steps"])}
<h3>独立试一试（选做）</h3><p>{inline_code(task["transfer"])}</p>
<details class="hoops-demo"><summary>对照代码位置和缩进</summary>
<p>在 PyCharm 修改本实验文件。横线处由你补全。</p><pre><code>{escape(task["scaffold"])}</code></pre></details>
{figure(task["image"], task["caption"])}
<details class="hoops-demo"><summary>复习课堂示范</summary>
<p>{escape(demo["body"])}</p><pre><code>{escape(demo["code"])}</code></pre>
<p>运行结果</p><pre>{escape(demo["evidence"])}</pre></details>
{troubleshooting(task["hints"], number)}
</section>''')
    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>函数实训 · 街机投篮挑战</title><link rel="stylesheet" href="{CSS}"></head>
<body class="hoops-guide"><header class="hoops-hero"><div class="hoops-wrap">
<p>Python 编程基础 · 第十讲</p><h1>街机投篮挑战</h1>
{links()}<nav aria-label="实训目录"><a href="#prep">前置准备</a><a href="#project">项目介绍</a>
{''.join(f'<a href="#task-{i}">实验 {i} {escape(t["title"])}</a>' for i, t in enumerate(tasks, 1))}</nav></div></header>
<main class="hoops-wrap">
<section class="hoops-card" id="prep"><h2>前置准备</h2>{instruction_steps(PREP_STEPS)}
{figure("00-启动界面.png", "首次运行 play.py 后，顶部可选择四关。")}</section>
<section class="hoops-card" id="project"><h2>项目介绍</h2>{''.join(f'<p>{inline_code(paragraph)}</p>' for paragraph in PROJECT)}</section>
{''.join(sections)}
<section class="hoops-card"><h2>遇到问题</h2><ul>
<li>提示找不到 pygame 时，核对项目解释器与终端 <code>python -c "import sys; print(sys.executable)"</code> 显示的路径，再用同一个解释器安装。</li>
<li>窗口出现文件名、行号或异常名时，回 PyCharm 按提示查找。若显示收到 None，检查对应分支的 return。</li>
<li>第四关按 R 会回到实战模式。做固定样例时，每次重开后再按 T，核对按钮为「T 校准」。</li>
</ul><a href="{DRILLS}">查看原 14 道函数短题</a> · <a href="{DECK}">回到课堂课件</a></section>
</main></body></html>'''


def archive(tasks, kind):
    files = {name: (ASSETS / 'pygame' / name).read_bytes() for name in FILES}
    files.update({task['file']: task[kind].encode() for task in tasks})
    buffer = BytesIO()
    with ZipFile(buffer, 'w') as output:
        for name, data in files.items():
            item = ZipInfo('街机投篮/' + name)
            item.compress_type = ZIP_DEFLATED
            output.writestr(item, data)
    return buffer.getvalue()


def execute(source):
    log = StringIO()
    namespace = {}
    with redirect_stdout(log):
        exec(source, namespace)
    return namespace, log.getvalue()


def verify(tasks, pages):
    for task in tasks:
        execute(task['starter'])
        assert task['steps'] and task['transfer']
        for step in task['steps']:
            assert all(step[key] for key in ('goal', 'attempt', 'check', 'hint'))
            for anchor in re.findall(r'`(# [\u4e00-\u9fff]+)`', step['hint']):
                assert anchor in task['starter'], (task['file'], anchor)
        assert (ASSETS / task['image']).is_file(), task['image']
    assert (ASSETS / '00-启动界面.png').is_file()
    assert execute(tasks[0]['answer'])[1] == '投篮机已就绪\n'
    log = StringIO()
    with redirect_stdout(log):
        show = execute(tasks[1]['answer'])[0]['show_zone']
        show('近投')
        show('远投')
    assert log.getvalue().splitlines() == ['近投 2 分', '远投 3 分']
    funcs = execute(tasks[3]['answer'])[0]
    for score in (execute(tasks[2]['answer'])[0]['score_shot'], funcs['score_shot']):
        assert [score(zone, hit) for zone in ('近投', '远投') for hit in (True, False)] == [2, 0, 3, 0]
    total = funcs['round_total']
    assert (total([2, 3, 0]), total([2, 3, 0], bonus=2), total([3, 3, 3], 2)) == (5, 7, 11)
    for page in pages:
        if page['type'] == 'example':
            assert execute(page['code'])[1].rstrip() == page['evidence'], page['id']
    assert (DESIGN / 'exercise-bank' / Path(DOCX).name).is_file()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    tasks = json.loads(BANK.read_text())
    pages, fingerprint = parse_sources(NOTES, require_clear=False)
    deck = render(pages, fingerprint, '函数 · 街机投篮挑战',
                  layout_stylesheet='s10-hoops/hoops.css',
                  page_view=lambda page: deck_view(page, tasks))
    outputs = {
        DECK: deck.encode(),
        GUIDE: render_guide(tasks, pages).encode(),
        STUDENT: archive(tasks, 'starter'),
        TEACHER: archive(tasks, 'answer'),
    }
    for name, data in outputs.items():
        path = WORKING / name
        if args.check:
            assert path.read_bytes() == data, f'{name} 需要重新生成'
        else:
            path.write_bytes(data)
    if args.check:
        verify(tasks, pages)
    print(f'S10 {len(pages)} 页、4 个实训任务、2 份工程。')


if __name__ == '__main__':
    main()
