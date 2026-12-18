#!/usr/bin/env python3
"""校验首次课MD并生成课堂展示页；不生成教师备注。"""
from pathlib import Path
import argparse
import ast
import hashlib
import html
import json
from programming_pages import validate, render as render_programming
from knowledge_pages import validate as validate_knowledge, render_general
import re
from clear_pages import validate as validate_clear, render as render_clear

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ROOT / 'course-design/teaching-notes/S01-首次课4小节'
OUTPUT = ROOT / 'courseware/历史工作稿/课堂展示_第1课_输入输出.html'
GALLERY = ROOT / 'courseware/templates/编程课件五类页型范本.html'
CLEAR_GALLERY = ROOT / 'courseware/templates/课堂展示_D版范本.html'
KNOWLEDGE_GALLERY = ROOT / 'courseware/templates/知识讲解页型范本.html'
TYPES = {'cover', 'intro', 'example', 'practice', 'concept', 'summary'}
PARTS = ['上屏内容', '代码', '运行证据', '学生任务', '教师备注（不上屏）']


def parse_sources(source_dir=None, *, require_clear=True):
    pages = []
    fingerprints = []
    paths = sorted((Path(source_dir) if source_dir is not None else SOURCES).glob('*.md'))
    if len(paths) != 4:
        raise ValueError('首次课必须恰有四份源稿')
    for lesson, path in enumerate(paths, 1):
        source = path.read_text()
        fingerprints.append(source)
        if '- 课时分钟：45' not in source:
            raise ValueError(f'{path.name}：缺少45分钟声明')
        duration = 0
        current = []
        for match in re.finditer(r'^## 页面 ([a-z][a-z0-9-]*)\n(.*?)(?=^## 页面 |\Z)', source, re.M | re.S):
            page_id, body = match.groups()
            def field(name):
                value = re.search(rf'^- {name}：(.+)$', body, re.M)
                if not value:
                    raise ValueError(f'{page_id}：缺少{name}')
                return value[1]
            typ, title, minutes = field('页型'), field('标题'), int(field('用时分钟'))
            optional = bool(re.search(r'^- 安排：课后选做$', body, re.M))
            if typ not in TYPES or minutes < 0 or (minutes == 0 and not optional):
                raise ValueError(f'{page_id}：页型或时间无效')
            chunks = re.split(r'^### (.+)\n', body, flags=re.M)
            if [x for x in chunks[1::2] if x != '展示页数据'] not in (PARTS, PARTS[:-1] + ['编程页数据'] + PARTS[-1:], PARTS[:-1] + ['知识页数据'] + PARTS[-1:]):
                raise ValueError(f'{page_id}：内容部分不完整或顺序错误')
            content = dict(zip(chunks[1::2], (x.strip() for x in chunks[2::2])))
            if any(not x for x in content.values()):
                raise ValueError(f'{page_id}：有空内容')
            def fenced(name, language):
                value = content[name]
                if name == '代码' and value == '无。':
                    return ''
                block = re.fullmatch(rf'```{language}\n(.*?)\n```', value, re.S)
                if not block:
                    raise ValueError(f'{page_id}：{name}围栏无效')
                return block[1]
            code = fenced('代码', 'python')
            if code:
                ast.parse(code)
            page = dict(id=page_id, lesson=lesson, type=typ, title=title,
                        optional=optional,
                        minutes=minutes, body=content['上屏内容'], code=code,
                        requirements=field('对应要求').split(','), execution=field('执行方式'),
                        problem=field('承接问题'),
                        evidence=fenced('运行证据', 'text'), task=content['学生任务'])
            if '编程页数据' in content:
                block = re.fullmatch(r'```json\n(.*?)\n```', content['编程页数据'], re.S)
                if not block:
                    raise ValueError(f'{page_id}：编程页数据需要JSON围栏')
                page['programming'] = json.loads(block[1])
                validate(page['programming'], code)
            if '知识页数据' in content:
                block = re.fullmatch(r'```json\n(.*?)\n```', content['知识页数据'], re.S)
                if not block:
                    raise ValueError(f'{page_id}：知识页数据需要JSON围栏')
                page['knowledge'] = json.loads(block[1])
                validate_knowledge(page['knowledge'])
                if typ in {'cover', 'intro'} and page['knowledge']['kind'] != 'roadmap':
                    raise ValueError(f'{page_id}：定位页须使用roadmap')
                if typ == 'concept' and page['knowledge']['kind'] == 'roadmap':
                    raise ValueError(f'{page_id}：概念页须选择知识关系结构')
            needs_knowledge = typ in {'intro', 'cover'} or (
                typ == 'concept' and (require_clear or 'programming' not in page)
            )
            if needs_knowledge and 'knowledge' not in page:
                raise ValueError(f'{page_id}：知识/定位页须显式选择信息结构')
            if '展示页数据' in content:
                page['clear'] = json.loads(fenced('展示页数据', 'json'))
                validate_clear(page['clear'])
            elif require_clear:
                raise ValueError(f'{page_id}：现行课堂页必须使用D版展示数据')
            pages.append(page)
            current.append(page)
            duration += minutes
        if duration != 45 or not current:
            raise ValueError(f'{path.name}：需要完整页序/45分钟，实际{len(current)}页/{duration}分钟')
        if current[0]['type'] not in {'cover', 'intro'}:
            raise ValueError(f'{path.name}：缺少定位页')
        for i, p in enumerate(current):
            if p['type'] == 'example' and (i == len(current)-1 or current[i+1]['type'] != 'practice'):
                raise ValueError(f"{p['id']}：示范后必须立即跟练")
    if len({p['id'] for p in pages}) != len(pages):
        raise ValueError('页面ID重复')
    return pages, hashlib.sha256('\n'.join(fingerprints).encode()).hexdigest()


def paragraphs(text):
    return ''.join(f'<p>{html.escape(line)}</p>' for line in text.splitlines())


def render(pages, fingerprint, title='首次课4小节 · 从输出到输入与计算', *,
           layout_stylesheet='', page_view=None):
    labels = {'cover': '课程定位', 'intro': '定位', 'example': '示范', 'practice': '动手实践', 'concept': '观察与归纳', 'summary': '小结'}
    sections = []
    for p in pages:
        code = f'<pre class="code"><code>{html.escape(p["code"])}</code></pre>' if p['code'] else ''
        lead = f'<div class="body">{paragraphs(p["body"])}</div>'
        # 代码页呈现代码与证据；无代码页呈现任务说明与证据。
        left = code if code else lead
        top = lead if code else ''
        override = page_view(p) if page_view else None
        if override is not None:
            visual, layout = override
            top = ''
        elif 'clear' in p:
            visual, layout = render_clear(p)
            top = ''
        elif 'programming' in p:
            visual = render_programming(p)
            top = lead
            layout = p['programming']['layout']
        else:
            visual, layout = render_general(p)
            top = ''
        knowledge_page = p['type'] in {'cover', 'intro', 'concept', 'summary'}
        task_class = 'knowledge-question' if knowledge_page else 'task'
        task_label = '想一想' if p['type'] == 'concept' else ('本节行动' if knowledge_page else '你的任务')
        footer = '' if override is not None or 'clear' in p else f'<div class="{task_class}"><strong>{task_label}</strong><p>{html.escape(p["task"])}</p></div>'
        type_label = '课后选做' if p.get('optional') else p.get('type_label', labels[p['type']])
        sections.append(f'''<section class="slide{' active' if not sections else ''} layout-{layout}" id="{p['id']}" data-page-type="{p['type']}" data-layout="{layout}" data-lesson="{p['lesson']}">
<header><span>PYTHON / 编程实践</span><span>第 {p['lesson']} 小节 · {html.escape(type_label)}</span></header>
<h1>{html.escape(p['title'])}</h1>{top}{visual}
{footer}
</section>''')
    layout_link = (
        f'<link rel="stylesheet" href="../../assets/courseware/{html.escape(layout_stylesheet)}">'
        if layout_stylesheet else ''
    )
    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="source-sha256" content="{fingerprint}"><title>{html.escape(title)}</title>
<link rel="stylesheet" href="../../assets/courseware/classroom.css">{layout_link}</head>
<body class="{"clear-deck" if any("clear" in p for p in pages) else "legacy-deck"}"><div class="viewport"><main class="deck">{''.join(sections)}</main></div>
<nav aria-label="课件导航"><button id="prev" type="button">← 上一页</button><span id="counter" aria-live="polite"></span><button id="next" type="button">下一页 →</button></nav>
<script src="../../assets/courseware/classroom.js"></script></body></html>
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    pages, fingerprint = parse_sources()
    result = render(pages, fingerprint)
    clear_gallery = render([next(p for p in pages if p['id']==key) for key in ['s01-program','s01-create-file','s01-file','s01-h01']], fingerprint, 'D版课堂范本 · 知识、操作、程序、练习')
    # 范本具有独立来源，避免教学顺序改变后把旧机制页塞回首讲。
    template_pages = json.loads((ROOT / 'courseware/templates/页型范本源数据.json').read_text())
    template_hash = hashlib.sha256(json.dumps(template_pages, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    gallery = render(template_pages[:5], template_hash, '编程课件五类页型范本')
    knowledge_gallery = render(template_pages[5:], template_hash, '知识讲解页型范本')
    if args.check:
        if not CLEAR_GALLERY.exists() or CLEAR_GALLERY.read_text() != clear_gallery:
            raise SystemExit('失败：D版范本与源稿不一致，请先生成')
        if not KNOWLEDGE_GALLERY.exists() or KNOWLEDGE_GALLERY.read_text() != knowledge_gallery:
            raise SystemExit('失败：知识范本与源稿不一致，请先生成')
        if not GALLERY.exists() or GALLERY.read_text() != gallery:
            raise SystemExit('失败：范本与源稿不一致，请先生成')
        if not OUTPUT.exists() or OUTPUT.read_text() != result:
            raise SystemExit('失败：HTML与源稿不一致，请先生成')
        print(f'通过：4份源稿，{len(pages)}页，4×45分钟；示范代码语法、页序与HTML内容一致。浏览器和试讲另验。')
    else:
        CLEAR_GALLERY.write_text(clear_gallery)
        KNOWLEDGE_GALLERY.write_text(knowledge_gallery)
        OUTPUT.write_text(result)
        GALLERY.write_text(gallery)
        print(f'已生成：{OUTPUT}（{len(pages)}页）')


if __name__ == '__main__':
    main()
