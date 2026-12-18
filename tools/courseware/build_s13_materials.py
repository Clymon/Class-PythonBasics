"""Build the S13 interactive offline deck, Word guide and teaching package from classroom notes."""
import ast
from base64 import b64encode
from hashlib import sha256
from html import escape
import io
import json
import keyword
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import tokenize
from zipfile import ZIP_DEFLATED, ZipFile

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

from build_first_session import ROOT, render
from build_lesson_packages import PACKS
from build_s11_party_materials import configure, table
from build_s12_materials import SCRIPT, unbox
from verify_s13_materials import capture_overview, verify_examples, verify_project

TITLE = '借书登记系统'
BASENAME = 'S13-借书登记系统'
NOTES = ROOT / 'course-design/teaching-notes' / BASENAME
STUDENT = ROOT / 'course-design/exercise-bank' / BASENAME
TEACHER = ROOT / 'course-design/teacher-resources' / BASENAME
PLAN = ROOT / 'course-design/lesson-plans/S13-第十三课-借书登记系统.md'
DECK = ROOT / 'courseware/历史工作稿/课堂展示_第13课_借书登记系统.html'
GUIDE = STUDENT.with_name(BASENAME + '实训指导书.docx')
PACKAGE = PACKS / '第13课_借书登记系统_教学资料包.zip'
SOURCES = [NOTES / f'第{i}小节.md' for i in range(1, 5)]
COVER_IMAGE = ROOT / 'assets/courseware/图书角交班漫画.jpg'

BUILTINS = {
    'print', 'input', 'int', 'str', 'len', 'open', 'type', 'isinstance',
    'ValueError', 'FileNotFoundError', 'OSError', 'NotImplementedError', 'None', 'True', 'False',
}
STAGES = ['1 登记', '2 归还', '3 保存', '4 恢复']


def pages_from_notes():
    pages = []
    for lesson, path in enumerate(SOURCES, start=1):
        source = path.read_text(encoding='utf-8')
        sections = re.split(r'^## 页面 ([a-z0-9_]+)\n', source, flags=re.M)
        total = 0
        for key, section in zip(sections[1::2], sections[2::2]):
            header, *parts = re.split(r'^### (.+)\n', section, flags=re.M)
            fields = dict(re.findall(r'^- ([^：\n]+)：(.+)$', header, re.M))
            content = {name: value.strip() for name, value in zip(parts[::2], parts[1::2])}
            total += int(fields['用时分钟'])
            code = unbox(content['代码'], 'python') if content['代码'] != '无。' else ''
            if code:
                ast.parse(code)
            pages.append(dict(
                id=key, lesson=lesson, type=fields['页型'], title=fields['标题'],
                body=content['上屏内容'], code=code, task=content['学生任务'],
                evidence=unbox(content['运行证据'], 'text'), fields=fields,
            ))
        assert total == 45, (path.name, total)
    assert len({p['id'] for p in pages}) == len(pages)
    return pages


def highlight_python_line(line, *, allow_blanks=False):
    """Lightweight PyCharm-Darkula syntax highlighter supporting ______ blanks."""
    if not line.strip():
        return ''
    placeholder = '__BLANK_TOKEN__'
    work = line.replace('______', placeholder) if allow_blanks else line
    out = []
    last_col = 0
    prev_tok = ''
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(work).readline))
    except tokenize.TokenError:
        escaped = escape(line)
        if allow_blanks:
            escaped = escaped.replace('______', '<span class="tok-blank">______</span>')
        return escaped
    for tok in tokens:
        if tok.type in (tokenize.ENDMARKER, tokenize.NEWLINE, tokenize.NL, tokenize.INDENT, tokenize.DEDENT):
            continue
        start_col = tok.start[1]
        end_col = tok.end[1]
        if start_col > last_col:
            out.append(escape(work[last_col:start_col]))
        text = tok.string
        esc = escape(text)
        if allow_blanks and text == placeholder:
            out.append('<span class="tok-blank">______</span>')
        elif tok.type == tokenize.COMMENT:
            out.append(f'<span class="tok-c">{esc}</span>')
        elif tok.type == tokenize.STRING:
            if allow_blanks and placeholder in text:
                esc = esc.replace(placeholder, '<span class="tok-blank">______</span>')
            out.append(f'<span class="tok-s">{esc}</span>')
        elif tok.type == tokenize.NUMBER:
            out.append(f'<span class="tok-n">{esc}</span>')
        elif tok.type == tokenize.NAME:
            if keyword.iskeyword(text):
                out.append(f'<span class="tok-k">{esc}</span>')
            elif prev_tok in ('def', 'class'):
                out.append(f'<span class="tok-f">{esc}</span>')
            elif text in BUILTINS:
                out.append(f'<span class="tok-b">{esc}</span>')
            else:
                out.append(esc)
        else:
            out.append(esc)
        last_col = end_col
        if tok.type != tokenize.OP or text != '.':
            prev_tok = text
    if last_col < len(work):
        out.append(escape(work[last_col:]))
    return ''.join(out)


def code_block(source, *, key_lines='', compact=False, allow_blanks=False, show_numbers=True):
    indices = {int(n) for n in key_lines.split(',') if n.strip()} if key_lines else set()
    lines = source.splitlines()
    if indices:
        assert indices <= set(range(1, len(lines) + 1)), (indices, len(lines))
    rows = []
    for i, line in enumerate(lines, start=1):
        hl = ' hl' if i in indices else ''
        ln = f'<span class="s13-ln" aria-hidden="true">{i}</span>' if show_numbers else ''
        rows.append(f'<span class="s13-code-line{hl}">{ln}{highlight_python_line(line, allow_blanks=allow_blanks)}</span>')
    cls = 's13-code compact' if compact else 's13-code'
    return f'<pre class="{cls}"><code>' + ''.join(rows) + '</code></pre>'


def progress_rail(lesson):
    items = []
    for idx, name in enumerate(STAGES, start=1):
        if idx < lesson:
            cls = 'done'
            prefix = '✓ '
        elif idx == lesson:
            cls = 'now'
            prefix = '▶ '
        else:
            cls = ''
            prefix = ''
        items.append(f'<span class="{cls}">{prefix}{escape(name)}</span>')
    return '<div class="s13-rail" aria-label="四节进度">' + ''.join(items) + '</div>'


def console_markup(text):
    lines = []
    for line in text.splitlines():
        prompt, sep, ans = line.partition('：')
        if sep and ans and prompt in ('选择功能', '借书人', '书名', '归还编号'):
            lines.append(escape(prompt + sep) + f'<mark>{escape(ans)}</mark>')
        else:
            lines.append(escape(line))
    return '\n'.join(lines)


def simulator_widget(overview):
    f = overview['features']
    json_two = json.dumps([
        {'number': 1, 'reader': '小林', 'title': '西游记', 'returned': True},
        {'number': 2, 'reader': '小陈', 'title': '三国演义', 'returned': False},
    ], ensure_ascii=False, indent=2)
    json_three = json.dumps([
        {'number': 1, 'reader': '小林', 'title': '西游记', 'returned': True},
        {'number': 2, 'reader': '小陈', 'title': '三国演义', 'returned': False},
        {'number': 3, 'reader': '小周', 'title': '水浒传', 'returned': False},
    ], ensure_ascii=False, indent=2)

    steps = [
        {
            'label': '① 登记两笔',
            'caption': '第 1 步：登记小林《西游记》和小陈《三国演义》——记录只活在内存里，硬盘还是空的！',
            'terminalHtml': console_markup(f['登记借书'][0][1]),
            'memTag': '2 条（内存中）', 'memTagClass': 'live', 'memDim': False,
            'records': [
                {'number': 1, 'reader': '小林', 'title': '西游记', 'returned': False, 'isNew': True},
                {'number': 2, 'reader': '小陈', 'title': '三国演义', 'returned': False, 'isNew': True},
            ],
            'diskTag': '未保存', 'diskTagClass': 'warn', 'diskJson': '',
        },
        {
            'label': '② 归还 1 号',
            'caption': '第 2 步：输入 3 → 归还编号 1——只翻转 1 号的状态，不删记录，2 号不受影响。',
            'terminalHtml': console_markup(f['归还书籍'][0][1]),
            'memTag': '1 号已更新', 'memTagClass': 'live', 'memDim': False,
            'records': [
                {'number': 1, 'reader': '小林', 'title': '西游记', 'returned': True, 'isNew': True},
                {'number': 2, 'reader': '小陈', 'title': '三国演义', 'returned': False, 'isNew': False},
            ],
            'diskTag': '未保存', 'diskTagClass': 'warn', 'diskJson': '',
        },
        {
            'label': '③ 查看记录',
            'caption': '第 3 步：输入 2 查看——菜单直接读取内存列表 records，把每条记录逐行打印出来。',
            'terminalHtml': console_markup(f['查看记录'][0][1]),
            'memTag': '读取展示', 'memTagClass': 'live', 'memDim': False,
            'records': [
                {'number': 1, 'reader': '小林', 'title': '西游记', 'returned': True, 'isNew': False},
                {'number': 2, 'reader': '小陈', 'title': '三国演义', 'returned': False, 'isNew': False},
            ],
            'diskTag': '未保存', 'diskTagClass': 'warn', 'diskJson': '',
        },
        {
            'label': '④ 按 0 退出保存',
            'caption': '第 4 步：按 0 退出——退出前把内存列表写成 JSON 文件，随后程序关闭、内存清空。',
            'terminalHtml': console_markup(f['保存与恢复'][0][1]),
            'memTag': '程序关闭（已清空）', 'memTagClass': 'off', 'memDim': True,
            'records': [
                {'number': 1, 'reader': '小林', 'title': '西游记', 'returned': True, 'isNew': False},
                {'number': 2, 'reader': '小陈', 'title': '三国演义', 'returned': False, 'isNew': False},
            ],
            'diskTag': '已落盘 ✓', 'diskTagClass': 'live', 'diskJson': escape(json_two),
        },
        {
            'label': '⑤ 重开并续登 3 号',
            'caption': '第 5 步：换班重开 main.py——自动从硬盘读回 2 条原状态，再借《水浒传》自然拿到 3 号！',
            'terminalHtml': console_markup(f['保存与恢复'][1][1]),
            'memTag': '已读回 + 新增 3 号', 'memTagClass': 'live', 'memDim': False,
            'records': [
                {'number': 1, 'reader': '小林', 'title': '西游记', 'returned': True, 'isNew': False},
                {'number': 2, 'reader': '小陈', 'title': '三国演义', 'returned': False, 'isNew': False},
                {'number': 3, 'reader': '小周', 'title': '水浒传', 'returned': False, 'isNew': True},
            ],
            'diskTag': '启动读回来源', 'diskTagClass': 'live', 'diskJson': escape(json_three),
        },
    ]

    btns = ''.join(
        f'<button type="button" class="s13-sim-btn{" active" if i == 0 else ""}" data-step="{i}">{escape(s["label"])}</button>'
        for i, s in enumerate(steps)
    ) + '<button type="button" class="s13-sim-btn reset">↺ 回到第 1 步</button>'

    excerpts = ''.join(
        f'<div class="s13-out"><h3>{escape(title)}</h3><pre>{escape(lines)}</pre></div>'
        for title, lines in overview['excerpts']
    )

    payload = json.dumps(steps, ensure_ascii=False).replace('</', '<\\/')
    return (
        f'<div data-s13-sim><script type="application/json">{payload}</script>'
        f'<div class="s13-sim-bar">{btns}</div>'
        '<p class="s13-sim-caption" data-sim-caption></p>'
        '<div class="s13-sim-cols">'
        '<section class="s13-sim-panel term"><h2>PyCharm 控制台 <span class="s13-tag live">交互运行</span></h2>'
        '<pre data-sim-term></pre></section>'
        '<section class="s13-sim-panel"><h2>内存列表 <code>records</code> <span class="s13-tag" data-sim-mem-tag></span></h2>'
        '<div class="s13-mem-cards" data-sim-mem-body></div></section>'
        '<section class="s13-sim-panel"><h2>硬盘 <code>借阅记录.json</code> <span class="s13-tag" data-sim-disk-tag></span></h2>'
        '<div style="display:flex;flex-direction:column;flex:1;min-height:0;overflow:hidden" data-sim-disk-body></div></section>'
        '</div>'
        f'<div class="s13-demo-print">{excerpts}</div></div>'
    )


def arch_widget(milestones_spec):
    svg = """
<svg class="s13-arch-svg" viewBox="0 0 1180 278" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="三个Python文件与存档文件的数据流关系图">
  <defs>
    <marker id="arr-orange" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#e8590c"/>
    </marker>
    <marker id="arr-teal" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#0b7268"/>
    </marker>
    <marker id="arr-blue" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#1e5fa8"/>
    </marker>
  </defs>

  <!-- main.py -->
  <g data-node="main">
    <rect x="16" y="38" width="260" height="200" rx="14" fill="#eaf2fc" stroke="#1e5fa8" stroke-width="2.5"/>
    <rect x="16" y="38" width="260" height="40" rx="14" fill="#1e5fa8"/>
    <text x="34" y="64" fill="#ffffff" font-size="19" font-weight="800" font-family="ui-monospace,Menlo,monospace">main.py · 前台菜单</text>
    <text x="34" y="104" fill="#172329" font-size="16" font-weight="700">持有内存列表 records</text>
    <text x="34" y="132" fill="#4b5d67" font-size="15">• show_records() 打印列表</text>
    <text x="34" y="158" fill="#c92a2a" font-size="15" font-weight="700">★ read_number() 防崩输入</text>
    <text x="34" y="184" fill="#c92a2a" font-size="15" font-weight="700">★ save_on_exit() 退出保存</text>
    <text x="34" y="210" fill="#c92a2a" font-size="15" font-weight="700">★ load_at_start() 启动读回</text>
  </g>

  <!-- loans.py -->
  <g data-node="loans">
    <rect x="478" y="16" width="286" height="114" rx="14" fill="#fff3e6" stroke="#e8590c" stroke-width="2.5"/>
    <rect x="478" y="16" width="286" height="36" rx="14" fill="#e8590c"/>
    <text x="494" y="40" fill="#ffffff" font-size="18" font-weight="800" font-family="ui-monospace,Menlo,monospace">loans.py · 借还规则</text>
    <text x="494" y="76" fill="#4b5d67" font-size="14.5">已写好：Loan 类 + next_number()</text>
    <text x="494" y="104" fill="#c92a2a" font-size="14.5" font-weight="700">★ borrow_book()  ★ return_book()</text>
  </g>

  <!-- storage.py -->
  <g data-node="storage">
    <rect x="478" y="148" width="286" height="114" rx="14" fill="#e6f5f2" stroke="#0b7268" stroke-width="2.5"/>
    <rect x="478" y="148" width="286" height="36" rx="14" fill="#0b7268"/>
    <text x="494" y="172" fill="#ffffff" font-size="18" font-weight="800" font-family="ui-monospace,Menlo,monospace">storage.py · 存档管家</text>
    <text x="494" y="208" fill="#4b5d67" font-size="13.5">已写好：save_records / decode_records</text>
    <text x="494" y="236" fill="#c92a2a" font-size="14.5" font-weight="700">★ write_json()   ★ load_records()</text>
  </g>

  <!-- disk json -->
  <g data-node="disk">
    <rect x="912" y="148" width="252" height="114" rx="14" fill="#1c2026" stroke="#495057" stroke-width="2.5"/>
    <text x="930" y="182" fill="#ffd479" font-size="18" font-weight="800" font-family="ui-monospace,Menlo,monospace">借阅记录.json</text>
    <text x="930" y="210" fill="#b7d9ce" font-size="14.5">关掉程序也不会丢失</text>
    <text x="930" y="238" fill="#e6edf3" font-size="12.5" font-family="ui-monospace,Menlo,monospace">[{"number":1,"returned":true}]</text>
  </g>

  <!-- Edges (wide 202px gap between main.py and middle column, 148px to disk) -->
  <g data-edge="e-borrow">
    <path d="M 276 80 C 345 56, 405 50, 472 54" fill="none" stroke="#e8590c" stroke-width="3" marker-end="url(#arr-orange)"/>
    <text x="374" y="44" text-anchor="middle" fill="#e8590c" font-size="14" font-weight="700">1 登记 borrow_book()</text>
  </g>
  <g data-edge="e-return">
    <path d="M 276 108 C 345 104, 405 98, 472 94" fill="none" stroke="#e8590c" stroke-width="3" marker-end="url(#arr-orange)"/>
    <text x="374" y="122" text-anchor="middle" fill="#c92a2a" font-size="14" font-weight="700">3 归还 return_book()</text>
  </g>
  <g data-edge="e-view">
    <path d="M 276 132 C 350 132, 350 158, 282 158" fill="none" stroke="#1e5fa8" stroke-width="3" marker-end="url(#arr-blue)"/>
    <text x="352" y="150" fill="#1e5fa8" font-size="13.5" font-weight="700">2 读 records</text>
  </g>
  <g data-edge="e-save">
    <path d="M 276 186 L 472 186" fill="none" stroke="#0b7268" stroke-width="3" marker-end="url(#arr-teal)"/>
    <text x="374" y="176" text-anchor="middle" fill="#0b7268" font-size="14" font-weight="700">0 退出 save_records()</text>
  </g>
  <g data-edge="e-load">
    <path d="M 472 224 L 282 224" fill="none" stroke="#1e5fa8" stroke-width="3" marker-end="url(#arr-blue)"/>
    <text x="374" y="246" text-anchor="middle" fill="#1e5fa8" font-size="14" font-weight="700">启动 load_records()</text>
  </g>
  <g data-edge="e-disk-w">
    <path d="M 764 186 L 906 186" fill="none" stroke="#0b7268" stroke-width="3" marker-end="url(#arr-teal)"/>
    <text x="836" y="175" text-anchor="middle" fill="#0b7268" font-size="14" font-weight="700">json.dump 写入</text>
  </g>
  <g data-edge="e-disk-r">
    <path d="M 906 224 L 770 224" fill="none" stroke="#1e5fa8" stroke-width="3" marker-end="url(#arr-blue)"/>
    <text x="836" y="246" text-anchor="middle" fill="#1e5fa8" font-size="14" font-weight="700">json.load 读回</text>
  </g>
</svg>
"""
    cards = []
    for item in milestones_spec.split('|'):
        title, files, goal = map(escape, item.split('~'))
        cards.append(f'<div class="s13-ms-card"><strong>{title}</strong><code>{files}</code><span>{goal}</span></div>')

    return (
        '<div data-s13-arch>'
        '<div class="s13-arch-controls">'
        '<button type="button" class="s13-arch-btn active" data-route="borrow">1 登记借书</button>'
        '<button type="button" class="s13-arch-btn" data-route="view">2 查看记录</button>'
        '<button type="button" class="s13-arch-btn" data-route="ret">3 归还书籍</button>'
        '<button type="button" class="s13-arch-btn" data-route="save">0 退出保存</button>'
        '<button type="button" class="s13-arch-btn" data-route="load">重开恢复</button>'
        '</div>'
        + svg +
        '<p class="s13-arch-note" data-arch-note></p>'
        '<div class="s13-milestones">' + ''.join(cards) + '</div>'
        '</div>'
    )


def loan_card_svg(spec):
    caption, *pairs = spec.split('|')
    var, sub = map(escape, caption.split('~'))
    rows = []
    y = 58
    for item in pairs:
        k, v = map(escape, item.split('~'))
        bg = '#fff3e6' if 'False' in v else '#f8fbfc'
        rows.append(
            f'<rect x="14" y="{y}" width="412" height="36" rx="8" fill="{bg}" stroke="#d5dfe4"/>'
            f'<text x="28" y="{y+23}" fill="#0b7268" font-size="17" font-weight="700" font-family="ui-monospace,Menlo,monospace">{k}</text>'
            f'<text x="150" y="{y+23}" fill="#172329" font-size="17" font-weight="600">{v}</text>'
        )
        y += 44
    h = y + 8
    return (
        f'<div class="s13-visual-box"><svg viewBox="0 0 440 {h}" xmlns="http://www.w3.org/2000/svg">'
        f'<rect x="2" y="2" width="436" height="{h-4}" rx="12" fill="#ffffff" stroke="#0b7268" stroke-width="2"/>'
        f'<rect x="2" y="2" width="436" height="44" rx="12" fill="#0b7268"/>'
        f'<text x="18" y="30" fill="#ffffff" font-size="18" font-weight="800" font-family="ui-monospace,Menlo,monospace">{var}</text>'
        f'<text x="130" y="30" fill="#d3f9e8" font-size="15">{sub}</text>'
        + ''.join(rows) + '</svg></div>'
    )


def pipeline_svg(reverse=False):
    if not reverse:
        return """
<svg class="s13-pipeline-svg" viewBox="0 0 1180 124" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="对象转字典再写JSON流水线">
  <defs><marker id="pa1" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 1L10 5L0 9z" fill="#0b7268"/></marker></defs>
  <rect x="14" y="16" width="302" height="92" rx="12" fill="#eaf2fc" stroke="#1e5fa8" stroke-width="2"/>
  <text x="30" y="43" fill="#1e5fa8" font-size="17" font-weight="800">① 内存里的 Loan 对象</text>
  <text x="30" y="70" fill="#172329" font-size="14" font-family="ui-monospace,Menlo,monospace">Loan(1,"小林","西游记",True)</text>
  <text x="30" y="94" fill="#c92a2a" font-size="14" font-weight="700">json 库直接写会报错！</text>

  <path d="M 322 62 L 424 62" stroke="#0b7268" stroke-width="3" marker-end="url(#pa1)"/>
  <text x="373" y="49" text-anchor="middle" fill="#0b7268" font-size="14" font-weight="800" font-family="ui-monospace,Menlo,monospace">.to_dict()</text>

  <rect x="432" y="16" width="304" height="92" rx="12" fill="#fff3e6" stroke="#e8590c" stroke-width="2"/>
  <text x="448" y="43" fill="#b84205" font-size="17" font-weight="800">② Python 字典列表</text>
  <text x="448" y="70" fill="#172329" font-size="13.5" font-family="ui-monospace,Menlo,monospace">{"number":1, "returned":True}</text>
  <text x="448" y="94" fill="#4b5d67" font-size="14">Python 布尔值是大写 True</text>

  <path d="M 742 62 L 850 62" stroke="#0b7268" stroke-width="3" marker-end="url(#pa1)"/>
  <text x="796" y="49" text-anchor="middle" fill="#0b7268" font-size="14" font-weight="800" font-family="ui-monospace,Menlo,monospace">json.dump()</text>

  <rect x="858" y="16" width="308" height="92" rx="12" fill="#1c2026" stroke="#0b7268" stroke-width="2"/>
  <text x="874" y="43" fill="#7ee2c8" font-size="17" font-weight="800">③ 硬盘 借阅记录.json</text>
  <text x="874" y="70" fill="#eef5f8" font-size="13.5" font-family="ui-monospace,Menlo,monospace">{"number":1, "returned":true}</text>
  <text x="874" y="94" fill="#ffd479" font-size="14">双引号 + 小写 true，可永久保存</text>
</svg>
"""
    return """
<svg class="s13-pipeline-svg" viewBox="0 0 1180 124" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="JSON文件读回并还原Loan对象流水线">
  <defs><marker id="pa2" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 1L10 5L0 9z" fill="#1e5fa8"/></marker></defs>
  <rect x="14" y="16" width="296" height="92" rx="12" fill="#1c2026" stroke="#495057" stroke-width="2"/>
  <text x="30" y="43" fill="#ffd479" font-size="17" font-weight="800">① 硬盘 借阅记录.json</text>
  <text x="30" y="70" fill="#eef5f8" font-size="13.5" font-family="ui-monospace,Menlo,monospace">[{"number":1,"returned":true}]</text>
  <text x="30" y="94" fill="#b7d9ce" font-size="14">第 3 节退出时留下的存档</text>

  <path d="M 316 62 L 420 62" stroke="#1e5fa8" stroke-width="3" marker-end="url(#pa2)"/>
  <text x="368" y="49" text-anchor="middle" fill="#1e5fa8" font-size="14" font-weight="800" font-family="ui-monospace,Menlo,monospace">json.load()</text>

  <rect x="428" y="16" width="298" height="92" rx="12" fill="#fff3e6" stroke="#e8590c" stroke-width="2"/>
  <text x="444" y="43" fill="#b84205" font-size="17" font-weight="800">② Python 字典列表 rows</text>
  <text x="444" y="70" fill="#172329" font-size="13.5" font-family="ui-monospace,Menlo,monospace">[{"number":1,"returned":True}]</text>
  <text x="444" y="94" fill="#c92a2a" font-size="14" font-weight="700">还不能直接 .title 取属性！</text>

  <path d="M 732 62 L 856 62" stroke="#1e5fa8" stroke-width="3" marker-end="url(#pa2)"/>
  <text x="794" y="49" text-anchor="middle" fill="#1e5fa8" font-size="13" font-weight="800" font-family="ui-monospace,Menlo,monospace">decode_records()</text>

  <rect x="864" y="16" width="302" height="92" rx="12" fill="#e9f9f0" stroke="#1b7f4c" stroke-width="2"/>
  <text x="880" y="43" fill="#1b7f4c" font-size="17" font-weight="800">③ 还原成 Loan 对象列表</text>
  <text x="880" y="70" fill="#172329" font-size="13.5" font-family="ui-monospace,Menlo,monospace">[Loan(1,"小林","西游记",True)]</text>
  <text x="880" y="94" fill="#1b7f4c" font-size="14" font-weight="700">主菜单无缝继续查看和续登！</text>
</svg>
"""


def return_branch_svg():
    return """
<div class="s13-visual-box">
<svg viewBox="0 0 460 174" xmlns="http://www.w3.org/2000/svg">
  <rect x="46" y="6" width="368" height="38" rx="19" fill="#1e5fa8"/>
  <text x="230" y="30" text-anchor="middle" fill="#fff" font-size="16" font-weight="700">已找到 record.number == number</text>
  <path d="M 184 44 L 112 78" stroke="#c92a2a" stroke-width="2.5"/>
  <path d="M 276 44 L 348 78" stroke="#1b7f4c" stroke-width="2.5"/>
  <rect x="6" y="78" width="214" height="88" rx="10" fill="#fff0f0" stroke="#e03131" stroke-width="1.8"/>
  <text x="18" y="102" fill="#c92a2a" font-size="13.5" font-weight="800" font-family="ui-monospace,Menlo,monospace">record.returned == True</text>
  <text x="18" y="127" fill="#172329" font-size="15">早已经还过了！</text>
  <text x="18" y="151" fill="#c92a2a" font-size="13.5" font-family="ui-monospace,Menlo,monospace">→ "编号 X 已经归还。"</text>

  <rect x="240" y="78" width="214" height="88" rx="10" fill="#e9f9f0" stroke="#1b7f4c" stroke-width="1.8"/>
  <text x="252" y="102" fill="#1b7f4c" font-size="13.5" font-weight="800" font-family="ui-monospace,Menlo,monospace">record.returned == False</text>
  <text x="252" y="127" fill="#172329" font-size="15">改 record.returned = True</text>
  <text x="252" y="151" fill="#1b7f4c" font-size="13.5" font-family="ui-monospace,Menlo,monospace">→ "已归还，编号 X。"</text>
</svg>
</div>
"""


def tracer_widget():
    return """
<div data-s13-tracer>
  <div class="s13-tracer-bar">
    <button type="button" class="s13-tr-pill bad active" data-tr-mode="bug">❌ 踩坑写法（for 里写 else）</button>
    <button type="button" class="s13-tr-pill good" data-tr-mode="good">✅ 正确写法（循环外兜底）</button>
    <button type="button" class="s13-tr-pill q active" data-tr-target="2">查编号 2（小陈）</button>
    <button type="button" class="s13-tr-pill q" data-tr-target="99">查编号 99（不存在）</button>
    <button type="button" class="s13-tr-step-btn" data-tr-next>▶ 单步执行</button>
    <button type="button" class="s13-tr-reset-btn" data-tr-reset>↺ 重置</button>
  </div>
  <div class="s13-tracer-grid">
    <pre class="s13-tr-code" data-tr-code></pre>
    <div>
      <div class="s13-tr-cards">
        <div class="s13-tr-card" data-tr-card="0"><strong>[0] 编号 1 · 小林</strong><span>《西游记》</span></div>
        <div class="s13-tr-card" data-tr-card="1"><strong>[1] 编号 2 · 小陈</strong><span>《三国演义》</span></div>
      </div>
      <div class="s13-tr-log" data-tr-log></div>
    </div>
  </div>
</div>
"""


def reference_dialog(page, spec):
    snippets = []
    for item in spec.split('|'):
        filename, names = item.split(':')
        source = (TEACHER / filename).read_text(encoding='utf-8')
        functions = {
            node.name: ast.get_source_segment(source, node)
            for node in ast.parse(source).body if isinstance(node, ast.FunctionDef)
        }
        snippets.append(f'# ====== {filename} ======')
        if filename == 'main.py' and names == 'save_on_exit':
            snippets.append('from storage import save_records')
        if filename == 'main.py' and names == 'load_at_start':
            snippets.append('from storage import load_records, save_records')
        snippets.extend(functions[name] for name in names.split(','))
    reference = '\n\n'.join(snippets)
    target = f'answer-{page["id"]}'
    highlighted = code_block(reference, show_numbers=True)
    highlighted = highlighted.replace('class="s13-code"', 'class="s13-answer"')
    return (
        f'<button type="button" class="s13-ref-btn" data-reference="{target}" aria-haspopup="dialog" '
        f'aria-controls="{target}">查看本节参考代码（教师讲评用）</button>'
        f'<dialog id="{target}" aria-labelledby="{target}-title"><header>'
        f'<h2 id="{target}-title">本节参考代码</h2>'
        '<form method="dialog"><button autofocus>关闭</button></form></header>'
        f'{highlighted}</dialog>'
    )


def evidence_table(spec):
    caption, headings, *rows = (item.split(',') for item in spec.split('|'))
    header = ''.join(f'<th scope="col">{escape(h)}</th>' for h in headings)
    body = ''.join('<tr>' + ''.join(f'<td>{escape(c)}</td>' for c in row) + '</tr>' for row in rows)
    return (
        f'<table class="s13-table"><caption>{escape(caption[0])}</caption>'
        f'<thead><tr>{header}</tr></thead><tbody>{body}</tbody></table>'
    )


def practice_checks(evidence, label):
    lines = evidence.splitlines()
    if all(' → ' in line for line in lines):
        rows = []
        for line in lines:
            k, v = map(escape, line.split(' → ', 1))
            rows.append(f'<div><dt>{k}</dt><dd>{v}</dd></div>')
        return f'<h2>{escape(label)}</h2><dl class="s13-check-dl">' + ''.join(rows) + '</dl>'
    items = ''.join(f'<li>{escape(line)}</li>' for line in lines)
    return f'<h2>{escape(label)}</h2><ul class="s13-res-ul">{items}</ul>'


def render_slide(page, overview):
    fields = page['fields']
    kind = page['type']
    mode = fields.get('展示方式', '')

    kind_map = {'intro': ('项目全景', 'intro'), 'example': ('知识讲解', ''),
                'concept': ('读懂工程', 'intro'), 'practice': ('动手实训', 'practice'),
                'summary': ('验收与讲评', 'summary')}
    meta_html = ''
    if kind == 'cover':
        meta_html = f'<div class="s13-top-meta">{progress_rail(page["lesson"])}</div>'
    elif kind in kind_map:
        label, cls = kind_map[kind]
        file_pill = f'<span class="s13-file-pill">📄 {escape(fields["目标文件"])}</span>' if '目标文件' in fields else ''
        meta_html = f'<div class="s13-top-meta"><span class="s13-badge {cls}">{label}</span>{file_pill}</div>'

    lead = ''.join(f'<p class="s13-lead">{escape(line)}</p>' for line in page['body'].splitlines())
    prompt = ''
    if kind != 'practice' and page['task']:
        tag = '本节准备' if kind == 'cover' else ('提交与思考' if kind == 'summary' else '课堂观察')
        prompt = f'<div class="s13-prompt"><strong>{tag}</strong><span>{escape(page["task"])}</span></div>'

    # 1. P01 项目主封面
    if mode == '封面':
        reqs = ''.join(
            f'<div class="s13-req-card"><strong>{escape(k)}</strong><span>{escape(v)}</span></div>'
            for k, v in (item.split('~', 1) for item in fields['项目要求'].split('|'))
        )
        img_b64 = b64encode(COVER_IMAGE.read_bytes()).decode('ascii')
        stage = (
            '<div class="s13-cover-grid">'
            f'<div><div class="s13-story-box"><h2>值班交接情境</h2><p>{escape(fields["背景"])}</p></div>'
            f'<div class="s13-req-grid">{reqs}</div></div>'
            f'<figure class="s13-cover-art"><img src="data:image/jpeg;base64,{img_b64}" '
            'alt="两名同学在图书角书架前交班查看笔记本电脑">'
            f'<figcaption>{escape(fields["情境图"])} · 四节课逐步建成</figcaption></figure>'
            '</div>'
        )
        return meta_html + lead + f'<div class="s13-stage">{stage}</div>' + prompt, 's13'

    # 2. 第 2/4 节深色扉页
    if mode == '章节封面':
        num = escape(fields.get('节号', f'0{page["lesson"]}'))
        if '状态图' in fields:
            label, before, action, after, note = map(escape, fields['状态图'].split('|'))
            right = (
                f'<div class="s13-story-box"><h2>{label}</h2>'
                f'<div class="s13-state-hero"><span class="s13-chip loan">{before}</span>'
                f'<span class="s13-state-mid">{action}</span>'
                f'<span class="s13-chip back">{after}</span></div>'
                f'<p style="margin-top:12px;color:#b7d9ce;font-size:18px">{note}</p></div>'
            )
        else:
            steps = ''.join(
                f'<div class="s13-dark-step"><strong>{escape(t)}</strong><span>{escape(d)}</span></div>'
                for t, d in (item.split('~', 1) for item in fields['流程'].split('|'))
            )
            right = f'<div class="s13-dark-steps">{steps}</div>'
        stage = f'<div class="s13-sec-hero"><div class="s13-sec-num">{num}</div>{right}</div>'
        return meta_html + lead + f'<div class="s13-stage">{stage}</div>' + prompt, 's13'

    # 3. 第 3 节痛点封面
    if mode == '痛点封面':
        left_txt = escape(fields['痛点左内容'].replace('\\n', '\n'))
        right_txt = escape(fields['痛点右内容'].replace('\\n', '\n'))
        stage = (
            '<div class="s13-pain-grid">'
            f'<div class="s13-pain-card"><h2>✓ {escape(fields["痛点左标题"])}</h2><pre>{left_txt}</pre></div>'
            f'<div class="s13-pain-card bad"><h2>✕ {escape(fields["痛点右标题"])}</h2><pre>{right_txt}</pre></div>'
            '</div>'
        )
        return meta_html + lead + f'<div class="s13-stage">{stage}</div>' + prompt, 's13'

    # 4. P02 三联动模拟器
    if mode == '模拟器':
        return meta_html + lead + f'<div class="s13-stage">{simulator_widget(overview)}</div>' + prompt, 's13'

    # 5. P03 交互架构图
    if mode == '架构图':
        return meta_html + lead + f'<div class="s13-stage">{arch_widget(fields["路线图"])}</div>' + prompt, 's13'

    # 6. 红绿踩坑对比页 (P07 / P11)
    if mode == '红绿对比':
        bad_code = fields['错误代码'].replace('\\n', '\n')
        bad_out = fields['错误结果'].replace('\\n', '\n')
        stage = (
            '<div class="s13-cmp-grid">'
            f'<div class="s13-cmp-card bad"><h2>❌ {escape(fields["错误标题"])}</h2>'
            f'{code_block(bad_code, compact=True)}'
            f'<div class="s13-out err"><h3>出问题的运行结果</h3><pre>{escape(bad_out)}</pre></div></div>'
            f'<div class="s13-cmp-card good"><h2>✅ 正确写法（可直接运行）</h2>'
            f'{code_block(page["code"], key_lines=fields.get("关键行", ""), compact=True)}'
            f'<div class="s13-out"><h3>真实运行输出</h3><pre>{escape(page["evidence"])}</pre></div></div>'
            '</div>'
        )
        return meta_html + lead + f'<div class="s13-stage">{stage}</div>' + prompt, 's13'

    # 7. P13 单步追踪器
    if mode == '单步追踪':
        return meta_html + lead + f'<div class="s13-stage">{tracer_widget()}</div>' + prompt, 's13'

    # 8. P19 / P24 数据变形流水线
    if mode in ('正向变形图', '逆向变形图'):
        pipe = pipeline_svg(reverse=(mode == '逆向变形图'))
        stage = (
            pipe +
            '<div class="s13-ex-grid">'
            f'{code_block(page["code"], key_lines=fields.get("关键行", ""), compact=True)}'
            f'<div class="s13-out"><h3>真实运行输出</h3><pre>{escape(page["evidence"])}</pre></div>'
            '</div>'
        )
        return meta_html + lead + f'<div class="s13-stage">{stage}</div>' + prompt, 's13'

    # 9. P18 三模式卡
    if mode == '三模式卡':
        cards = (
            '<div class="s13-mode-cards">'
            '<div class="s13-mode-card rec"><code>"w"</code><strong>覆盖重写（本课用它）</strong><span>每次写入清空旧文件，存整份最新清单</span></div>'
            '<div class="s13-mode-card"><code>"a"</code><strong>末尾追加</strong><span>保留旧内容并在后面续写，易重复</span></div>'
            '<div class="s13-mode-card"><code>"r"</code><strong>只读打开</strong><span>第 4 节启动读回时使用</span></div>'
            '</div>'
        )
        stage = (
            '<div class="s13-ex-grid">'
            f'{code_block(page["code"], key_lines=fields.get("关键行", ""))}'
            f'<div class="s13-ex-right">{cards}'
            f'<div class="s13-out"><h3>真实运行输出</h3><pre>{escape(page["evidence"])}</pre></div></div>'
            '</div>'
        )
        return meta_html + lead + f'<div class="s13-stage">{stage}</div>' + prompt, 's13'

    # 10. P20 storage.py 拆解双栏
    if mode == '双栏拆解':
        stage = (
            '<div class="s13-split-cards">'
            '<div class="s13-box-card"><h2>🔒 系统已写好，直接调用（不用改）</h2><ul>'
            '<li><code>DATA_FILE</code>（main.py）：自动指向同目录的 <code>借阅记录.json</code></li>'
            '<li><code>save_records(path, records)</code>：自动循环调用 <code>to_dict()</code> 拼出字典列表</li>'
            '<li><code>.tmp</code> + <code>replace()</code>：先写临时文件再替换，防止写一半断电把存档写坏</li>'
            '<li><code>decode_records(rows)</code>：第 4 节负责校验字段并还原成 <code>Loan</code> 对象</li>'
            '</ul></div>'
            '<div class="s13-box-card todo"><h2>★ 你这节只需写 4 行代码！</h2><ul>'
            '<li><strong>任务 3A（storage.py · 2 行）</strong>：补全 <code>write_json(path, rows)</code>，用 <code>with open</code> + <code>json.dump</code> 写出 UTF-8 JSON</li>'
            '<li><strong>任务 3B（main.py · 2 处）</strong>：第 6 行 <code>from storage import save_records</code>；在 <code>save_on_exit</code> 调用它并打印条数</li>'
            '</ul></div></div>'
        )
        return meta_html + lead + f'<div class="s13-stage">{stage}</div>' + prompt, 's13'

    # 11. P25 三分支安全页
    if mode == '三分支安全页':
        _, *cases = fields['分支图'].split('|')
        bcards = []
        for idx, item in enumerate(cases, start=1):
            t, d = map(escape, item.split('~', 1))
            bcards.append(f'<div class="s13-branch-card c{idx}"><strong>{t}</strong><span>{d}</span></div>')
        stage = (
            '<div class="s13-branch-cards">' + ''.join(bcards) + '</div>'
            '<div class="s13-ex-grid">'
            f'{code_block(page["code"], key_lines=fields.get("关键行", ""), compact=True)}'
            f'<div class="s13-out"><h3>真实运行输出</h3><pre>{escape(page["evidence"])}</pre></div>'
            '</div>'
        )
        return meta_html + lead + f'<div class="s13-stage">{stage}</div>' + prompt, 's13'

    # 12. P26 接线对照
    if mode == '接线对照':
        before = '# main.py（原来占位代码）\nfrom storage import save_records\n\ndef load_at_start():\n    if DATA_FILE.exists():\n        print("发现已有存档...")\n        return None\n    return []'
        after = '# main.py（改完只需这两处）\nfrom storage import load_records, save_records\n\ndef load_at_start():\n    return load_records(DATA_FILE)'
        stage = (
            '<div class="s13-cmp-grid">'
            f'<div class="s13-cmp-card bad"><h2>改前：只挡不读的占位代码</h2>{code_block(before, compact=True)}</div>'
            f'<div class="s13-cmp-card good"><h2>改后：直接调用 storage.load_records</h2>{code_block(after, key_lines="2,5", compact=True)}'
            f'<div class="s13-out"><h3>启动后立刻生效</h3><pre>已读取 2 条记录。</pre></div></div>'
            '</div>'
        )
        return meta_html + lead + f'<div class="s13-stage">{stage}</div>' + prompt, 's13'

    # 13. 常规知识讲解页（代码 + 可视化图 + 真实输出 全部保留！）
    if page['code']:
        right_parts = []
        if '数据图' in fields:
            right_parts.append(loan_card_svg(fields['数据图']))
        elif '状态图' in fields:
            right_parts.append(return_branch_svg())
        right_parts.append(f'<div class="s13-out"><h3>真实运行输出</h3><pre>{escape(page["evidence"])}</pre></div>')
        compact = len(page['code'].splitlines()) > 10
        stage = (
            '<div class="s13-ex-grid">'
            f'{code_block(page["code"], key_lines=fields.get("关键行", ""), compact=compact)}'
            f'<div class="s13-ex-right">{"".join(right_parts)}</div>'
            '</div>'
        )
        return meta_html + lead + f'<div class="s13-stage">{stage}</div>' + prompt, 's13'

    # 14. 动手实训页（含骨架代码 + 红色关键行填空开关）
    if kind == 'practice':
        steps = ''.join(f'<li>{escape(s)}</li>' for s in page['task'].split('|'))
        if mode == '破冰微操':
            left = (
                '<div class="s13-lab-left">'
                f'<ol class="s13-lab-steps">{steps}</ol>'
                '<div class="s13-box-card"><h2>📁 解压后三个文件怎么看？</h2>'
                '<ul><li><code>main.py</code>：主入口（右键运行它）</li>'
                '<li><code>loans.py</code>：第 1、2 节改它</li>'
                '<li><code>storage.py</code>：第 3、4 节改它</li></ul></div>'
                '</div>'
            )
            right = f'<div class="s13-out"><h3>跑通后应该看到的终端画面</h3><pre>{console_markup(page["evidence"])}</pre></div>'
            stage = f'<div class="s13-lab-grid">{left}{right}</div>'
            return meta_html + lead + f'<div class="s13-stage">{stage}</div>', 's13'

        skel_id = f'skel-{page["id"]}'
        fill_id = f'fill-{page["id"]}'
        skel_code = fields['骨架代码'].replace('\\n', '\n')
        fill_code = fields['填空代码'].replace('\\n', '\n')
        left = (
            '<div class="s13-lab-left">'
            f'<div class="s13-lab-default" id="{skel_id}">'
            f'{code_block(skel_code, compact=True, show_numbers=False)}'
            f'<ol class="s13-lab-steps">{steps}</ol>'
            '</div>'
            f'<div class="s13-fill-box" id="{fill_id}" hidden>'
            '<div class="s13-fill-head">关键行填空提示（先填通逻辑，再点下方按钮返回并独立复测）</div>'
            f'{code_block(fill_code, compact=True, allow_blanks=True, show_numbers=False)}</div>'
            f'<button type="button" class="s13-fill-btn" data-fill-toggle aria-expanded="false" '
            f'aria-controls="{fill_id}" data-hide-target="{skel_id}">＋ 卡住了？点这里看关键行填空</button>'
            '</div>'
        )
        right_inner = ''
        if '结果表' in fields:
            right_inner += evidence_table(fields['结果表'])
        right_inner += practice_checks(page['evidence'], fields.get('结果标签', '运行验收对照'))
        right = f'<div class="s13-lab-right">{right_inner}</div>'
        stage = f'<div class="s13-lab-grid">{left}{right}</div>'
        return meta_html + lead + f'<div class="s13-stage">{stage}</div>', 's13'

    # 15. 验收与讲评页（可勾选清单 + 讲评参考代码弹窗）
    checks = ''.join(
        f'<label><input type="checkbox"><span>{escape(item)}</span></label>'
        for item in fields.get('核对清单', '').split('|') if item
    )
    stage = (
        '<div class="s13-sum-grid">'
        f'<div class="s13-checklist"><h2>提交前逐项自查（可点击打勾）</h2>{checks}</div>'
        f'<div><div class="s13-out"><h3>核心验收对照</h3><pre>{escape(page["evidence"])}</pre></div>'
        f'{reference_dialog(page, fields["参考函数"])}</div>'
        '</div>'
    )
    return meta_html + lead + f'<div class="s13-stage">{stage}</div>' + prompt, 's13'


def build_deck(pages):
    assert len(pages) == 28, len(pages)
    reviews = [p for p in pages if '参考函数' in p['fields']]
    assert len(reviews) == 4 and all(p['type'] == 'summary' for p in reviews)
    for lesson in range(1, 5):
        types = [p['type'] for p in pages if p['lesson'] == lesson]
        assert types[0] == 'cover' and types[-1] == 'summary'
        assert 'practice' in types

    source_text = ''.join(path.read_text(encoding='utf-8') for path in SOURCES)
    fingerprint = sha256(source_text.encode() + COVER_IMAGE.read_bytes()).hexdigest()
    overview = capture_overview(TEACHER)

    document = render(pages, fingerprint, TITLE, page_view=lambda p: render_slide(p, overview))
    document = document.replace('PYTHON / 编程实践', '第 13 讲 · 借书登记系统')
    shared = ROOT / 'assets/courseware'
    document = document.replace(
        '<link rel="stylesheet" href="../../assets/courseware/classroom.css">',
        '<style>' + (shared / 'classroom.css').read_text(encoding='utf-8')
        + '\n' + (shared / 's13.css').read_text(encoding='utf-8') + '</style>',
    )
    document = document.replace(
        '<script src="../../assets/courseware/classroom.js"></script>',
        '<script>' + (shared / 'classroom.js').read_text(encoding='utf-8')
        + '\n' + SCRIPT + '\n' + (shared / 's13-demo.js').read_text(encoding='utf-8') + '</script>',
    )
    DECK.write_text(document, encoding='utf-8')


def _shade_paragraph(paragraph, fill_hex, border_hex=None):
    pPr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:fill'), fill_hex)
    pPr.append(shd)
    pBdr = OxmlElement('w:pBdr')
    # Subtle matching top/bottom/right borders give shaded boxes clean padding in Word/WPS
    for side, sz, sp, col in (
        ('top', '24', '4', fill_hex),
        ('bottom', '24', '4', fill_hex),
        ('right', '24', '6', fill_hex),
        ('left', '24' if border_hex else '24', '8', border_hex or fill_hex),
    ):
        el = OxmlElement(f'w:{side}')
        el.set(qn('w:val'), 'single')
        el.set(qn('w:sz'), sz)
        el.set(qn('w:space'), sp)
        el.set(qn('w:color'), col)
        pBdr.append(el)
    pPr.append(pBdr)


def _add_inline_runs(paragraph, text, *, bold_prefix=None, force_bold=False):
    if bold_prefix:
        r = paragraph.add_run(bold_prefix)
        r.bold = True
    parts = re.split(r'(\*\*.*?\*\*|`[^`]+`)', text)
    for part in parts:
        if not part:
            continue
        if part.startswith('**') and part.endswith('**'):
            _add_inline_runs(paragraph, part[2:-2], force_bold=True)
        elif part.startswith('`') and part.endswith('`'):
            r = paragraph.add_run(part[1:-1])
            r.font.name = 'Consolas'
            r.font.color.rgb = RGBColor(0x0B, 0x5D, 0x54)
            if force_bold:
                r.bold = True
        else:
            r = paragraph.add_run(part)
            if force_bold:
                r.bold = True


def parse_step_labs(path):
    """Parse practitioner-oriented step-by-step lab markdown (no dense tables)."""
    source = path.read_text(encoding='utf-8')
    sections = re.split(r'^## (.+)\n', source, flags=re.M)
    labs = []
    for title, body in zip(sections[1::2], sections[2::2]):
        head, *subs = re.split(r'^### (.+)\n', body, flags=re.M)
        meta = {}
        for line in head.strip().splitlines():
            if '：' in line:
                k, v = line.split('：', 1)
                meta[k.strip()] = v.strip()
        blocks = [(name.strip(), content.strip()) for name, content in zip(subs[::2], subs[1::2])]
        labs.append((title.strip(), meta, blocks))
    assert len(labs) == 4, len(labs)
    return labs


def build_guide(pages):
    doc = Document()
    configure(doc)
    title = TITLE + ' · 动手实训手册'
    doc.core_properties.title = title
    doc.sections[0].footer.paragraphs[0].runs[0].text = title + '     '
    doc.add_heading(title, 0)

    # 半页极简开篇：3 步准备 + 4 关打卡总览，绝不废话
    intro = doc.add_paragraph()
    _add_inline_runs(
        intro,
        '先解压资料包，用 PyCharm 直接打开里面的 **`学生实训`** 文件夹（不要只拖单个文件）。'
        '代码里标了「系统已写好，不用改」的部分跳过即可；4 节课一直改同一套文件，右键运行 **`main.py`** 测试。'
    )
    _shade_paragraph(intro, 'F6F4EF', 'E84C1E')

    tip = doc.add_paragraph()
    _add_inline_runs(
        tip,
        '从学期目录打开 **异常、文件与模块**，末页可以复制速查卡。'
        '需要提示时，打开 **第 13 课《借书登记系统》**，在实训页点「关键行填空」。'
    )

    doc.add_heading('四节闯关总览', level=2)
    table(doc, [
        ('小节', '改哪个文件', '做到什么效果', '交什么'),
        ('实训 1', 'loans.py', '能登记编号 1、2，拦住空白输入', 'loans.py + 截图'),
        ('实训 2', 'main.py + loans.py', '输 abc 不崩，按号归还 1、2 号', '两份代码 + 截图'),
        ('实训 3', 'storage.py + main.py', '按 0 退出写出 借阅记录.json', '两份代码 + JSON + 截图'),
        ('实训 4', 'storage.py + main.py', '重开读回 2 条，续登拿到 3 号', '三份代码 + JSON + 截图'),
    ], (2.0, 4.1, 6.2, 4.9))

    for lab_title, meta, blocks in parse_step_labs(NOTES / '实训.md'):
        h1 = doc.add_heading(lab_title, level=1)
        h1.paragraph_format.page_break_before = True

        # 顶部一句话定位条
        bar = doc.add_paragraph()
        bar.paragraph_format.space_after = Pt(6)
        _add_inline_runs(bar, f'**改：**{meta["改动"]}　｜　**交：**{meta["提交"]}')
        _shade_paragraph(bar, 'EEF4F2', '0B7268')

        goal = doc.add_paragraph()
        goal.paragraph_format.space_after = Pt(8)
        _add_inline_runs(goal, meta['目标'], bold_prefix='本节目标：')

        for sub_name, sub_body in blocks:
            if sub_name == '翻车速查':
                fh = doc.add_heading('遇到报错先看这几条', level=2)
                fh.paragraph_format.keep_with_next = True
                for line in sub_body.splitlines():
                    if line.startswith('- '):
                        p = doc.add_paragraph(style='List Bullet')
                        p.paragraph_format.space_after = Pt(3)
                        _add_inline_runs(p, line[2:])
                continue

            if sub_name == '过关打勾':
                ch = doc.add_heading('交作业前逐项打勾', level=2)
                ch.paragraph_format.keep_with_next = True
                for line in sub_body.splitlines():
                    if line.startswith('- '):
                        p = doc.add_paragraph()
                        p.paragraph_format.space_after = Pt(3)
                        _add_inline_runs(p, '☐  ' + line[2:])
                continue

            # 核心实操步骤（步骤 1 / 2 / 3 / 4）
            sh = doc.add_heading(sub_name, level=2)
            sh.paragraph_format.space_before = Pt(8)
            sh.paragraph_format.space_after = Pt(4)
            sh.paragraph_format.keep_with_next = True

            # Parse prose bullets + fenced python/output blocks in exact order
            tokens = re.split(r'(```(?:python|output)\n.*?\n```)', sub_body, flags=re.S)
            for tok in tokens:
                tok = tok.strip()
                if not tok:
                    continue
                if tok.startswith('```python\n'):
                    code_txt = tok.removeprefix('```python\n').removesuffix('\n```')
                    cp = doc.add_paragraph(code_txt, style='Code')
                    cp.paragraph_format.space_before = Pt(3)
                    cp.paragraph_format.space_after = Pt(5)
                    cp.paragraph_format.keep_together = True
                    _shade_paragraph(cp, 'F2F4F7', '364FC7')
                elif tok.startswith('```output\n'):
                    out_txt = tok.removeprefix('```output\n').removesuffix('\n```')
                    op = doc.add_paragraph(style='Code')
                    op.paragraph_format.space_before = Pt(2)
                    op.paragraph_format.space_after = Pt(6)
                    op.paragraph_format.keep_together = True
                    hdr = op.add_run('▶ 应该看到：\n')
                    hdr.bold = True
                    hdr.font.color.rgb = RGBColor(0x12, 0x71, 0x4A)
                    op.add_run(out_txt)
                    _shade_paragraph(op, 'ECF8F2', '12714A')
                else:
                    for line in tok.splitlines():
                        s = line.strip()
                        if not s:
                            continue
                        if s.startswith('- '):
                            p = doc.add_paragraph(style='List Bullet')
                            p.paragraph_format.space_after = Pt(3)
                            _add_inline_runs(p, s[2:])
                        elif re.match(r'^\d+\.\s+', s):
                            p = doc.add_paragraph()
                            p.paragraph_format.left_indent = Pt(18)
                            p.paragraph_format.space_after = Pt(2)
                            _add_inline_runs(p, s)
                        else:
                            p = doc.add_paragraph()
                            p.paragraph_format.space_after = Pt(3)
                            _add_inline_runs(p, s)
    doc.save(GUIDE)


def build_package(pages, output_dir=PACKS):
    folder = '第13课_借书登记系统'
    files = {
        '借书登记系统实训指导书.docx': GUIDE,
    }
    files.update({f'学生实训/{path.name}': path for path in sorted(STUDENT.glob('*.py'))})
    with TemporaryDirectory() as temp:
        candidate = Path(temp) / PACKAGE.name
        with ZipFile(candidate, 'w', ZIP_DEFLATED) as archive:
            for name, source in files.items():
                archive.write(source, f'{folder}/{name}')
        with ZipFile(candidate) as archive:
            assert not any(n.endswith('.html') for n in archive.namelist())
            assert archive.testzip() is None
            archive.extractall(temp)
        extracted = Path(temp) / folder
        verify_project(extracted, teacher=TEACHER)
        verify_examples(extracted, pages)
        output_dir.mkdir(parents=True, exist_ok=True)
        target = output_dir / PACKAGE.name
        target.write_bytes(candidate.read_bytes())
    print(f'{target} · {len(files)} 个文件（指导书 + 3 份学生代码）')
    return target


if __name__ == '__main__':
    pages = pages_from_notes()
    build_deck(pages)
    build_guide(pages)
    build_package(pages)
