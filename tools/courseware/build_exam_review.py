"""Build the offline final review directly from the two lesson manuscripts."""
from html import escape as e
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from build_sp01_knowledge import code_block, ROOT

ASSETS = ROOT / 'assets/courseware'
SOURCE = ROOT / 'course-design/teaching-notes/期末编程题精讲'
OUT = ROOT / 'courseware/历史工作稿/课堂展示_专题_期末编程题精讲.html'


def load():
    pages = []
    for file in sorted(SOURCE.glob('第*小节.md')):
        chunks = re.split(r'^## 页面 (\w+)\n', file.read_text(), flags=re.M)
        minutes = 0
        for key, chunk in zip(chunks[1::2], chunks[2::2]):
            head, *parts = re.split(r'^### (.+)\n', chunk, flags=re.M)
            p = dict(re.findall(r'^- (.+?)：(.+)$', head, re.M))
            p.update({k: v.strip() for k, v in zip(parts[::2], parts[1::2])})
            p['id'] = key
            minutes += int(p['用时分钟'])
            p['运行证据'] = p['运行证据'].removeprefix('```text\n').removesuffix('\n```')
            p['note'], _, answer = p['教师备注（不上屏）'].partition('\n\n```python\n')
            p['src'] = p['代码'].removeprefix('```python\n').removesuffix('\n```')
            if p['页型'] in ('practice', 'example'):
                p['full'] = answer.removesuffix('\n```') if answer else p['src']
                assert max(map(len, p['full'].splitlines())) <= 62
                if answer:
                    line = int(p['行号']) - 1
                    assert '______' in p['src'].splitlines()[line]
                    assert all(a == b or j == line for j, (a,b) in enumerate(zip(p['src'].splitlines(),p['full'].splitlines())))
                for case in p['运行证据'].splitlines():
                    value, output = case.split(' → ')
                    with TemporaryDirectory() as tmp:
                        result = subprocess.run([sys.executable, '-I', '-c', p['full']], cwd=tmp,
                                                input=value.replace('|','\n')+'\n', capture_output=True, text=True, timeout=5)
                    assert result.returncode == 0 and result.stdout == output+'\n', (key,result)
            pages.append(p)
        assert minutes == 45, (file, minutes)
    for p, following in zip(pages, pages[1:]):
        if p['页型'] == 'intro':
            assert p['运行证据'] == following['运行证据']
    return pages


def sample(case):
    a, b = case.split(' → ')
    data = e(a.replace('|','\n'))
    return f'<div class="io"><div>输入<pre>{data}</pre></div><div>输出<pre>{e(b)}</pre></div></div>'


def rows(spec):
    return ''.join(f'<div><b>{e(label)}</b><span>{e(detail)}</span></div>'
                   for label, detail in (part.split('~') for part in spec.split('|')))


def jumps(pages):
    return ''.join(f'<button data-jump="{i}">{e(p["组别"])}<small>{i+1:02}</small></button>'
                   for i,p in enumerate(pages) if p['页型']=='intro')


def copy_button(src):
    return f'<button data-copy="{e(src)}">复制代码</button>'


def body(p, pages):
    kind = p['页型']
    evidence = p['运行证据']
    if kind == 'cover':
        scores = ''.join(f'<p>{e(s)}</p>' for s in evidence.split('|'))
        return f'<div class="covergrid"><div>{scores}</div><div class="index">{jumps(pages)}</div></div><p class="road">{p["学生任务"].replace("|","　→　")}</p>'
    if kind == 'summary':
        return f'<div class="checks">{rows(evidence)}</div><p>{p["学生任务"]}</p><button data-copy="{e(evidence.replace("|",chr(10)).replace("~","　"))}">复制检查清单</button>'
    first, second = evidence.splitlines()
    if kind == 'intro':
        header, *data = p['轨迹'].split(';')
        heads = ''.join(f'<th>{e(t)}</th>' for t in header.split('|'))
        trace = ''
        for row, hint in zip(data,p['行说明'].split('|'),strict=True):
            value, *other = row.split('|')
            cells = ''.join(f'<td>{e(t)}</td>' for t in other)
            trace += f'<tr><td><button data-trace="{e(hint)}">{e(value)}</button></td>{cells}</tr>'
        return (f'<div class="split question"><div><h2>样例</h2>{sample(first)}<p>{e(p["学生任务"])}</p></div>'
                f'<div><h2>{e(p["推演"])}</h2><table><thead><tr>{heads}</tr></thead><tbody>{trace}</tbody></table>'
                f'<p class="explain" aria-live="polite">{e(p["行说明"].split("|")[-1])}</p></div></div>')
    if kind == 'example':
        code = code_block(p['full'],key_lines=p['重点行'])
        return (f'<div class="split"><div>{code}<div class="run">{sample(first)}{copy_button(p["full"])}</div></div>'
                f'<div class="guide">{rows(p["行解"])}</div></div><p class="error"><b>易错点</b>{e(p["易错"])}</p>')
    file = p['文件']
    fill = code_block(p['src'],key_lines=p['行号'],allow_blanks=True)
    start = p['src'].splitlines()[int(p['行号'])-1].strip()
    return (f'<div class="split lab"><div><h2>{file}</h2><div class="actions"><button data-fill-toggle aria-expanded="false">关键行填空</button>'
            f'<button data-answer>查看参考代码</button></div><div data-normal><p>{e(p["学生任务"])}</p>'
            f'<p>按样例输入一次，再用复测数据重新运行。逐行核对输出。</p>'
            f'<p class="anchor">填空位置　示例第 {p["行号"]} 行　<code>{e(start)}</code></p></div>'
            f'<div data-fill hidden>{fill}</div></div><div><h2>样例</h2>{sample(first)}<h2>复测</h2>{sample(second)}</div></div>'
            f'<p class="submit">两次输出都正确后，将 {file} 和两次运行结果提交到课堂练习系统。</p>'
            f'<dialog><form method="dialog"><button>关闭</button></form><h2>{file}　参考代码</h2>'
            f'{code_block(p["full"],key_lines=p["行号"])}<p>{e(p["提示"])}</p>{copy_button(p["full"])}</dialog>')


def render(pages):
    slides = []
    for i,p in enumerate(pages):
        kind = p['页型']
        category = {'cover':'期末复习　/　编程部分','intro':'例题与手算','example':'代码讲解','practice':'变式练习' if p['id'].startswith('b') else '独立练习','summary':'复习清单'}[kind]
        tag = category if '组别' not in p or kind == 'example' else p['组别']+'　/　'+category
        slides.append(f'<section class="slide {kind}" id="{p["id"]}"><header>{e(tag)}<span>{i+1:02} / {len(pages)}</span></header>'
                      f'<h1>{e(p["标题"])}</h1><p class="sp-lead">{e(p["上屏内容"])}</p>'
                      f'<div class="sp-stage">{body(p,pages)}</div><template>{e(p["note"])}</template></section>')
    css = (ASSETS/'exam-review.css').read_text()
    script = (ASSETS/'classroom.js').read_text() + '\n' + (ASSETS/'exam-review.js').read_text()
    return f'''<!DOCTYPE html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>期末编程题精讲</title><style>{css}</style><body><main class="deck">{''.join(slides)}</main>
<nav><button id="prev">← 上一页</button><span id="counter"></span><button id="next">下一页 →</button><button id="toc">目录</button><button id="notes">详解</button></nav>
<dialog id="drawer"><form method="dialog"><button>关闭</button></form><h2></h2><div class="index"></div></dialog>
<template id="menu"><button data-jump="0">复习安排</button>{jumps(pages)}<button data-jump="{len(pages)-1}">交卷检查</button></template>
<script>{script}</script></body></html>'''


if __name__ == '__main__':
    pages = load()
    OUT.write_text(render(pages))
    print(len(pages), 'pages, verified',sum('full' in p for p in pages),'programs with two inputs each')
