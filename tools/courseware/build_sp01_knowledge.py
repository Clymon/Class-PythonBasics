"""Build and verify the standalone SP01 benchmark deck: Exceptions, File I/O & Modules."""
import ast
from hashlib import sha256
from html import escape
import io
import keyword
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import tokenize

from build_first_session import ROOT, render

DIALOG_SCRIPT = """
for (const button of document.querySelectorAll('[data-reference]')) {
  const dialog = document.getElementById(button.dataset.reference);
  button.addEventListener('click', () => dialog.showModal());
  dialog.addEventListener('keydown', event => event.stopPropagation());
}
"""


def unbox(text, language):
    return text.removeprefix(f'```{language}\n').removesuffix('\n```')


TITLE = 'Python 进阶三件套：异常、文件与模块'
NOTES_DIR = ROOT / 'course-design/teaching-notes/SP01-异常文件与模块'
SOURCES = [
    NOTES_DIR / '第1章_异常捕获.md',
    NOTES_DIR / '第2章_文件读写.md',
    NOTES_DIR / '第3章_模块与包.md',
]
DECK = ROOT / 'courseware/历史工作稿/课堂展示_专题_异常文件与模块.html'

BUILTINS = {
    'print', 'input', 'int', 'float', 'str', 'len', 'open', 'type', 'sum', 'enumerate',
    'ValueError', 'ZeroDivisionError', 'IndexError', 'KeyError', 'FileNotFoundError',
    'NameError', 'AttributeError', 'ModuleNotFoundError', 'None', 'True', 'False',
}


def parse_pages():
    pages = []
    for ch_idx, path in enumerate(SOURCES, start=1):
        text = path.read_text(encoding='utf-8')
        chunks = re.split(r'^## 页面 ([a-z0-9_]+)\n', text, flags=re.M)
        for key, section in zip(chunks[1::2], chunks[2::2]):
            header, *parts = re.split(r'^### (.+)\n', section, flags=re.M)
            fields = dict(re.findall(r'^- ([^：\n]+)：(.+)$', header, re.M))
            content = {k: v.strip() for k, v in zip(parts[::2], parts[1::2])}
            code = unbox(content['代码'], 'python') if content['代码'] != '无。' else ''
            if code:
                ast.parse(code)
            ch = 0 if key in ('sp01_cover', 'sp01_why') else (4 if key == 'sp01_cheatsheet' else ch_idx)
            pages.append(dict(
                id=key, lesson=ch_idx, ch=ch, type=fields['页型'], title=fields['标题'],
                body=content['上屏内容'], code=code, task=content['学生任务'],
                evidence=unbox(content['运行证据'], 'text'),
                drawer=content.get('详解抽屉', ''),
                fields=fields,
            ))
    assert len(pages) == 24, len(pages)
    assert len({p['id'] for p in pages}) == 24
    return pages


def highlight_line(line, *, allow_blanks=False):
    if not line.strip():
        return ''
    ph = '__BLANK_TOK__'
    work = line.replace('______', ph) if allow_blanks else line
    out, last_col, prev = [], 0, ''
    try:
        toks = list(tokenize.generate_tokens(io.StringIO(work).readline))
    except tokenize.TokenError:
        e = escape(line)
        return e.replace('______', '<span class="tok-blank">______</span>') if allow_blanks else e
    for tok in toks:
        if tok.type in (tokenize.ENDMARKER, tokenize.NEWLINE, tokenize.NL, tokenize.INDENT, tokenize.DEDENT):
            continue
        sc, ec = tok.start[1], tok.end[1]
        if sc > last_col:
            out.append(escape(work[last_col:sc]))
        t, e = tok.string, escape(tok.string)
        if allow_blanks and t == ph:
            out.append('<span class="tok-blank">______</span>')
        elif tok.type == tokenize.COMMENT:
            out.append(f'<span class="tok-c">{e}</span>')
        elif tok.type == tokenize.STRING:
            if allow_blanks and ph in t:
                e = e.replace(ph, '<span class="tok-blank">______</span>')
            out.append(f'<span class="tok-s">{e}</span>')
        elif tok.type == tokenize.NUMBER:
            out.append(f'<span class="tok-n">{e}</span>')
        elif tok.type == tokenize.NAME:
            if keyword.iskeyword(t):
                out.append(f'<span class="tok-k">{e}</span>')
            elif prev in ('def', 'class'):
                out.append(f'<span class="tok-f">{e}</span>')
            elif t in BUILTINS:
                out.append(f'<span class="tok-b">{e}</span>')
            else:
                out.append(e)
        else:
            out.append(e)
        last_col = ec
        if tok.type != tokenize.OP or t != '.':
            prev = t
    if last_col < len(work):
        out.append(escape(work[last_col:]))
    return ''.join(out)


def code_block(src, *, key_lines='', size='', allow_blanks=False, numbers=True):
    hl_set = {int(n) for n in key_lines.split(',') if n.strip()} if key_lines else set()
    rows = []
    for i, line in enumerate(src.splitlines(), start=1):
        hl = ' hl' if i in hl_set else ''
        ln = f'<span class="sp-ln" aria-hidden="true">{i}</span>' if numbers else ''
        rows.append(f'<span class="sp-code-line{hl}">{ln}{highlight_line(line, allow_blanks=allow_blanks)}</span>')
    cls = f'sp-code {size}'.strip()
    return f'<pre class="{cls}"><code>' + ''.join(rows) + '</code></pre>'


def rich_inline(text):
    s = escape(text)
    s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'`([^`]+)`', r'<code class="sp-inline">\1</code>', s)
    return s


def kicker_bar(page, index):
    names = {
        0: 'PYTHON HANDBOOK · 全景',
        1: '01 · 异常捕获 / EXCEPTIONS',
        2: '02 · 文件读写 / FILE I/O & JSON',
        3: '03 · 模块与包 / MODULES',
        4: 'QUICK REFERENCE · 口袋速查卡',
    }
    return (
        f'<div class="sp-kicker">'
        f'<span><i class="ch-dot"></i>{names[page["ch"]]}</span>'
        f'<span>{index:02d} / 24</span>'
        '</div>'
    )


def drawer_data_html(raw):
    cards = []
    for line in raw.splitlines():
        line = line.strip()
        if not line.startswith('- '):
            continue
        body = line[2:]
        k, sep, v = body.partition('：')
        if sep:
            cards.append(f'<div class="sp-note-card"><strong>{escape(k)}</strong><p>{rich_inline(v)}</p></div>')
        else:
            cards.append(f'<div class="sp-note-card"><p>{rich_inline(body)}</p></div>')
    return '<div class="sp-drawer-data" hidden>' + ''.join(cards) + '</div>'


# ===== 极简建筑制图风 SVG（黑白线稿 + 单强调色，零外框冗余） =====
def svg_cover_art():
    return """
<div class="sp-cover-graphic">
<svg viewBox="0 0 360 320" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
  <defs>
    <marker id="cov-arr" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M0 1L10 5L0 9z" fill="#e84c1e"/>
    </marker>
  </defs>
  <circle cx="180" cy="160" r="118" fill="none" stroke="rgba(255,255,255,0.12)" stroke-width="1.5" stroke-dasharray="4 6"/>
  <path d="M 180 42 A 118 118 0 0 1 286 212" fill="none" stroke="#e84c1e" stroke-width="2.5" marker-end="url(#cov-arr)"/>
  <path d="M 274 228 A 118 118 0 0 1 82 224" fill="none" stroke="rgba(255,255,255,0.45)" stroke-width="2" marker-end="url(#cov-arr)"/>
  <path d="M 74 206 A 118 118 0 0 1 168 44" fill="none" stroke="rgba(255,255,255,0.45)" stroke-width="2" marker-end="url(#cov-arr)"/>

  <circle cx="180" cy="48" r="42" fill="#171a21" stroke="#e84c1e" stroke-width="2.5"/>
  <text x="180" y="45" text-anchor="middle" fill="#ff8c61" font-size="11" font-weight="700" font-family="ui-monospace,Menlo,monospace">01</text>
  <text x="180" y="63" text-anchor="middle" fill="#fff" font-size="16" font-weight="700">异常</text>

  <circle cx="280" cy="220" r="42" fill="#171a21" stroke="rgba(255,255,255,0.35)" stroke-width="2"/>
  <text x="280" y="217" text-anchor="middle" fill="#4fd1c5" font-size="11" font-weight="700" font-family="ui-monospace,Menlo,monospace">02</text>
  <text x="280" y="235" text-anchor="middle" fill="#fff" font-size="16" font-weight="700">文件</text>

  <circle cx="80" cy="220" r="42" fill="#171a21" stroke="rgba(255,255,255,0.35)" stroke-width="2"/>
  <text x="80" y="217" text-anchor="middle" fill="#8da2fb" font-size="11" font-weight="700" font-family="ui-monospace,Menlo,monospace">03</text>
  <text x="80" y="235" text-anchor="middle" fill="#fff" font-size="16" font-weight="700">模块</text>

  <text x="180" y="156" text-anchor="middle" fill="rgba(255,255,255,0.45)" font-size="11" letter-spacing="2" font-family="ui-monospace,Menlo,monospace">PYTHON</text>
  <text x="180" y="177" text-anchor="middle" fill="#fff" font-size="17" font-weight="700">实用程序</text>
</svg>
</div>
"""


def svg_try_else_finally():
    return """
<div class="sp-svg-clean">
<svg viewBox="0 0 1140 270" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="try except else finally 四段执行流程图">
  <defs>
    <marker id="ef-ink" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 1L10 5L0 9z" fill="#111315"/></marker>
    <marker id="ef-acc" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 1L10 5L0 9z" fill="#e84c1e"/></marker>
  </defs>
  <!-- try -->
  <rect x="12" y="76" width="234" height="118" rx="10" fill="#ffffff" stroke="#111315" stroke-width="2.2"/>
  <text x="32" y="112" fill="#111315" font-size="22" font-weight="800" font-family="ui-monospace,Menlo,monospace">try:</text>
  <text x="32" y="142" fill="#3f4246" font-size="15.5" font-weight="600">放可能出错的语句</text>
  <text x="32" y="168" fill="#76746e" font-size="13.5">如 int() 转换 / open() 读档</text>

  <!-- branch up: except -->
  <path d="M 246 112 C 306 112, 316 62, 378 62" fill="none" stroke="#e84c1e" stroke-width="2.6" marker-end="url(#ef-acc)"/>
  <text x="312" y="54" text-anchor="middle" fill="#e84c1e" font-size="13.5" font-weight="800">发生异常</text>
  <rect x="388" y="14" width="320" height="100" rx="10" fill="#ffffff" stroke="#e84c1e" stroke-width="2.4"/>
  <text x="410" y="49" fill="#e84c1e" font-size="20" font-weight="800" font-family="ui-monospace,Menlo,monospace">except 具体异常:</text>
  <text x="410" y="78" fill="#111315" font-size="15" font-weight="600">立刻跳转兜底，给出友好提示</text>
  <text x="410" y="100" fill="#e84c1e" font-size="13" font-weight="700">核心必备 · 日常 90% 场景只写这两段</text>

  <!-- branch down: else -->
  <path d="M 246 158 C 306 158, 316 206, 378 206" fill="none" stroke="#111315" stroke-width="2" marker-end="url(#ef-ink)"/>
  <text x="312" y="226" text-anchor="middle" fill="#3f4246" font-size="13.5" font-weight="700">平安无事</text>
  <rect x="388" y="156" width="320" height="100" rx="10" fill="none" stroke="#76746e" stroke-width="1.8" stroke-dasharray="6 4"/>
  <text x="410" y="191" fill="#111315" font-size="20" font-weight="800" font-family="ui-monospace,Menlo,monospace">else: （可选）</text>
  <text x="410" y="220" fill="#3f4246" font-size="15">仅在 try 完全没报错时执行</text>
  <text x="410" y="242" fill="#76746e" font-size="13">看得懂即可，不必刻意凑齐</text>

  <!-- merge to finally -->
  <path d="M 708 62 C 772 62, 782 114, 844 118" fill="none" stroke="#111315" stroke-width="2" marker-end="url(#ef-ink)"/>
  <path d="M 708 206 C 772 206, 782 154, 844 150" fill="none" stroke="#111315" stroke-width="2" marker-end="url(#ef-ink)"/>
  <text x="778" y="139" text-anchor="middle" fill="#76746e" font-size="13" font-weight="700">无论成败</text>

  <rect x="854" y="74" width="272" height="122" rx="10" fill="#15181e"/>
  <text x="876" y="110" fill="#ffffff" font-size="20" font-weight="800" font-family="ui-monospace,Menlo,monospace">finally: （可选）</text>
  <text x="876" y="140" fill="#d4d7dc" font-size="15">最后必然执行的收尾逻辑</text>
  <text x="876" y="168" fill="#8b909a" font-size="13.5">如释放连接、清理临时状态</text>
</svg>
</div>
"""


def svg_with_open_anatomy():
    return """
<div class="sp-svg-clean">
<svg viewBox="0 0 1152 136" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="with open 四要素解剖图">
  <rect x="0" y="6" width="1152" height="54" rx="10" fill="#15181e"/>
  <text x="28" y="41" font-size="22" font-weight="700" font-family="ui-monospace,Menlo,monospace">
    <tspan fill="#f28b72">with</tspan>
    <tspan fill="#7dc4e4"> open</tspan><tspan fill="#e7ebf0">(</tspan><tspan fill="#a6da95">"欢迎.txt"</tspan><tspan fill="#e7ebf0">, </tspan><tspan fill="#eed49f">"w"</tspan><tspan fill="#e7ebf0">, </tspan><tspan fill="#a6da95">encoding="utf-8"</tspan><tspan fill="#e7ebf0">) </tspan><tspan fill="#f28b72">as</tspan><tspan fill="#e7ebf0"> f:</tspan>
  </text>

  <line x1="200" y1="60" x2="140" y2="88" stroke="#111315" stroke-width="1.6"/>
  <circle cx="200" cy="60" r="3.5" fill="#111315"/>
  <text x="16" y="108" fill="#111315" font-size="14.5" font-weight="800">01  文件路径</text>
  <text x="16" y="128" fill="#76746e" font-size="13">要读写的目标文件名</text>

  <line x1="346" y1="60" x2="346" y2="88" stroke="#111315" stroke-width="1.6"/>
  <circle cx="346" cy="60" r="3.5" fill="#111315"/>
  <text x="292" y="108" fill="#111315" font-size="14.5" font-weight="800">02  打开模式</text>
  <text x="292" y="128" fill="#76746e" font-size="13">"r" 读 / "w" 覆写 / "a" 追加</text>

  <line x1="510" y1="60" x2="620" y2="88" stroke="#0f766e" stroke-width="2"/>
  <circle cx="510" cy="60" r="3.5" fill="#0f766e"/>
  <text x="580" y="108" fill="#0f766e" font-size="14.5" font-weight="800">03  字符编码（必写）</text>
  <text x="580" y="128" fill="#3f4246" font-size="13">显式指定 utf-8 防止中文乱码</text>

  <line x1="636" y1="60" x2="900" y2="88" stroke="#e84c1e" stroke-width="2"/>
  <circle cx="636" cy="60" r="3.5" fill="#e84c1e"/>
  <text x="872" y="108" fill="#e84c1e" font-size="14.5" font-weight="800">04  自动关门</text>
  <text x="872" y="128" fill="#3f4246" font-size="13">离开缩进块自动关闭，无需 close()</text>
</svg>
</div>
"""


def svg_json_bridge():
    return """
<div class="sp-svg-clean">
<svg viewBox="0 0 1152 124" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Python 列表字典与硬盘 JSON 双向转换图">
  <defs>
    <marker id="jb-1" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 1L10 5L0 9z" fill="#0f766e"/></marker>
    <marker id="jb-2" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 1L10 5L0 9z" fill="#111315"/></marker>
  </defs>
  <rect x="0" y="10" width="356" height="104" rx="10" fill="#ffffff" stroke="#111315" stroke-width="2"/>
  <text x="20" y="38" fill="#76746e" font-size="12" font-weight="800" letter-spacing="1.2">MEMORY · PYTHON</text>
  <text x="20" y="68" fill="#111315" font-size="14" font-weight="700" font-family="ui-monospace,Menlo,monospace">[{"name":"小林","score":92,"pass":True}]</text>
  <text x="20" y="96" fill="#76746e" font-size="13.5">数字可直接运算 · 布尔值大写 True</text>

  <path d="M 370 40 L 774 40" stroke="#0f766e" stroke-width="2.4" marker-end="url(#jb-1)"/>
  <text x="572" y="29" text-anchor="middle" fill="#0f766e" font-size="13.5" font-weight="800" font-family="ui-monospace,Menlo,monospace">写入：json.dump(data, f, ensure_ascii=False)</text>

  <path d="M 774 86 L 376 86" stroke="#111315" stroke-width="2.4" marker-end="url(#jb-2)"/>
  <text x="572" y="110" text-anchor="middle" fill="#111315" font-size="13.5" font-weight="700" font-family="ui-monospace,Menlo,monospace">读回：data = json.load(f)（类型原样还原）</text>

  <rect x="790" y="10" width="362" height="104" rx="10" fill="#15181e"/>
  <text x="810" y="38" fill="#4fd1c5" font-size="12" font-weight="800" letter-spacing="1.2">DISK · 成绩.JSON</text>
  <text x="810" y="68" fill="#f6f4ef" font-size="14" font-family="ui-monospace,Menlo,monospace">[{"name":"小林","score":92,"pass":true}]</text>
  <text x="810" y="96" fill="#9ca3af" font-size="13.5">双引号 + 小写 true · 关机永久保留</text>
</svg>
</div>
"""


def svg_module_hierarchy():
    return """
<div class="sp-svg-clean">
<svg viewBox="0 0 1152 320" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="模块、包、标准库、第三方库层级关系图">
  <!-- Left: 包 含 模块 -->
  <rect x="0" y="8" width="546" height="304" rx="12" fill="#ffffff" stroke="#111315" stroke-width="2"/>
  <text x="26" y="42" fill="#76746e" font-size="12" font-weight="800" letter-spacing="1.4">BY STRUCTURE · 按文件组织形态</text>
  <text x="26" y="72" fill="#111315" font-size="22" font-weight="800">模块（单文件） ⊂ 包（文件夹）</text>

  <rect x="26" y="92" width="494" height="198" rx="10" fill="#f6f4ef" stroke="#111315" stroke-width="1.5" stroke-dasharray="6 4"/>
  <text x="44" y="122" fill="#2845b8" font-size="16" font-weight="800">包 Package = 装了多个 .py 的文件夹</text>
  <text x="44" y="144" fill="#76746e" font-size="13.5">例如 school_app/ 或 pygame/</text>

  <rect x="44" y="162" width="218" height="108" rx="8" fill="#ffffff" stroke="#111315" stroke-width="1.8"/>
  <text x="60" y="190" fill="#111315" font-size="16" font-weight="800" font-family="ui-monospace,Menlo,monospace">loans.py</text>
  <text x="60" y="216" fill="#3f4246" font-size="14">单个 .py 就是模块</text>
  <text x="60" y="246" fill="#2845b8" font-size="13" font-family="ui-monospace,Menlo,monospace">from loans import Loan</text>

  <rect x="284" y="162" width="218" height="108" rx="8" fill="#ffffff" stroke="#111315" stroke-width="1.8"/>
  <text x="300" y="190" fill="#111315" font-size="16" font-weight="800" font-family="ui-monospace,Menlo,monospace">storage.py</text>
  <text x="300" y="216" fill="#3f4246" font-size="14">每个模块管一类职责</text>
  <text x="300" y="246" fill="#2845b8" font-size="13" font-family="ui-monospace,Menlo,monospace">import storage</text>

  <!-- Right: 来源分 标准库 vs 第三方库 -->
  <rect x="582" y="8" width="570" height="142" rx="12" fill="#15181e"/>
  <text x="608" y="38" fill="#4fd1c5" font-size="12" font-weight="800" letter-spacing="1.4">STANDARD LIBRARY · 装 PYTHON 就自带</text>
  <text x="608" y="68" fill="#ffffff" font-size="21" font-weight="800">标准库：直接 import，离线零安装</text>
  <text x="608" y="106" fill="#e7ebf0" font-size="16" font-weight="700" font-family="ui-monospace,Menlo,monospace">random  ·  math  ·  json  ·  datetime  ·  pathlib</text>

  <rect x="582" y="170" width="570" height="142" rx="12" fill="#ffffff" stroke="#e84c1e" stroke-width="2"/>
  <text x="608" y="200" fill="#e84c1e" font-size="12" font-weight="800" letter-spacing="1.4">THIRD-PARTY · 需先 PIP INSTALL</text>
  <text x="608" y="230" fill="#111315" font-size="21" font-weight="800">第三方库：全球开发者开源工具</text>
  <text x="608" y="268" fill="#3f4246" font-size="16" font-weight="700" font-family="ui-monospace,Menlo,monospace">pygame（游戏） ·  requests（网络） ·  pandas（数据）</text>
</svg>
</div>
"""


def svg_two_files():
    return """
<div class="sp-svg-clean">
<svg viewBox="0 0 1152 148" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="双文件模块拆分与查找顺序图">
  <defs><marker id="tf-arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 1L10 5L0 9z" fill="#111315"/></marker></defs>
  <rect x="0" y="6" width="336" height="136" rx="10" fill="#15181e"/>
  <text x="20" y="32" fill="#4fd1c5" font-size="13" font-weight="800" font-family="ui-monospace,Menlo,monospace">tools.py  · 工具模块</text>
  <text x="20" y="66" fill="#f28b72" font-size="14.5" font-family="ui-monospace,Menlo,monospace">def <tspan fill="#eed49f">calc_avg</tspan><tspan fill="#e7ebf0">(nums):</tspan></text>
  <text x="20" y="92" fill="#f28b72" font-size="14.5" font-family="ui-monospace,Menlo,monospace">    return <tspan fill="#7dc4e4">sum</tspan><tspan fill="#e7ebf0">(nums) / </tspan><tspan fill="#7dc4e4">len</tspan><tspan fill="#e7ebf0">(nums)</tspan></text>
  <text x="20" y="124" fill="#8b909a" font-size="13">纯规则函数，可被任意程序复用</text>

  <path d="M 346 74 L 466 74" stroke="#111315" stroke-width="2.2" marker-end="url(#tf-arr)"/>
  <text x="406" y="62" text-anchor="middle" fill="#111315" font-size="13" font-weight="800">同目录导入</text>

  <rect x="476" y="6" width="346" height="136" rx="10" fill="#15181e"/>
  <text x="496" y="32" fill="#8da2fb" font-size="13" font-weight="800" font-family="ui-monospace,Menlo,monospace">main.py  · 主入口</text>
  <text x="496" y="66" fill="#f28b72" font-size="14.5" font-family="ui-monospace,Menlo,monospace">from <tspan fill="#e7ebf0">tools </tspan>import <tspan fill="#e7ebf0">calc_avg</tspan></text>
  <text x="496" y="92" fill="#e7ebf0" font-size="14.5" font-family="ui-monospace,Menlo,monospace">avg = calc_avg([80, 90, 85])</text>
  <text x="496" y="118" fill="#7dc4e4" font-size="14.5" font-family="ui-monospace,Menlo,monospace">print<tspan fill="#e7ebf0">(f"平均分：{avg:.1f}")</tspan></text>

  <rect x="844" y="6" width="308" height="136" rx="10" fill="#ffffff" stroke="#e84c1e" stroke-width="2"/>
  <text x="864" y="34" fill="#e84c1e" font-size="13" font-weight="800" letter-spacing="1">LOOKUP ORDER · 查找顺序</text>
  <text x="864" y="64" fill="#111315" font-size="14.5" font-weight="600">01  先找当前同级文件夹</text>
  <text x="864" y="90" fill="#3f4246" font-size="14.5">02  再找标准库 → 03 第三方库</text>
  <text x="864" y="122" fill="#e84c1e" font-size="13.5" font-weight="800">禁区：勿命名为 random.py / json.py</text>
</svg>
</div>
"""


def render_slide(page, index):
    f = page['fields']
    mode = f.get('展示方式', '')
    kind = page['type']

    kicker = kicker_bar(page, index)
    lead = ''.join(f'<p class="sp-lead">{rich_inline(l)}</p>' for l in page['body'].splitlines())
    prompt = ''
    if kind != 'practice' and page['task']:
        tag = 'NOTE' if kind in ('cover', 'summary') else 'THINK'
        prompt = f'<div class="sp-prompt"><strong>{tag}</strong><span>{rich_inline(page["task"])}</span></div>'
    drawer = drawer_data_html(page['drawer'])

    # 1. P01 总封面
    if mode == '总封面':
        left = (
            f'<div><p class="sp-cover-lead-big">{escape(f["副标题"])}</p>'
            '<div class="sp-trio">'
            '<button type="button" class="sp-trio-card k1" data-jump-slide="3">'
            '<span class="num">01 · EXCEPTIONS</span><strong>异常捕获</strong>'
            '<p>看懂红字报错，用安全网接住乱输与除零。</p>'
            '<span class="kw">try / except / ValueError</span></button>'
            '<button type="button" class="sp-trio-card k2" data-jump-slide="10">'
            '<span class="num">02 · FILE I/O</span><strong>文件读写</strong>'
            '<p>自动关门读写文本，用 JSON 永久保存列表字典。</p>'
            '<span class="kw">with open / r·w·a / json</span></button>'
            '<button type="button" class="sp-trio-card k3" data-jump-slide="17">'
            '<span class="num">03 · MODULES</span><strong>模块与包</strong>'
            '<p>分清模块与库，亲手拆文件并守住入口开关。</p>'
            '<span class="kw">import / from / __main__</span></button>'
            '</div></div>'
        )
        stage = f'<div class="sp-cover-main">{left}{svg_cover_art()}</div>'
        return kicker + f'<div class="sp-stage">{stage}</div>' + prompt + drawer, 'sp01'

    # 2. 章节深色扉页 (P03 / P10 / P17)
    if mode == '章节封面':
        num = escape(f['节号'])
        items = []
        for idx, item in enumerate(f['路线'].split('|'), start=1):
            t, d = map(escape, item.split('~', 1))
            items.append(f'<div class="sp-route-item"><b>STEP 0{idx}</b><strong>{t}</strong><span>{d}</span></div>')
        stage = (
            '<div class="sp-ch-wrap">'
            f'<div class="sp-ch-top"><div class="sp-ch-num">{num}</div>{lead}</div>'
            f'<div class="sp-route-grid">{"".join(items)}</div>'
            '</div>'
        )
        return kicker + f'<div class="sp-stage">{stage}</div>' + prompt + drawer, 'sp01'

    # 3. P02 三痛点切换
    if mode == '三痛点切换':
        cases = [
            ('01 · 用户乱输直接闪退',
             'age = int(input("年龄："))\n# 输入 abc → 程序直接红字崩溃',
             'ValueError: invalid literal for int() with base 10: \'abc\'',
             'try:\n    age = int(input("年龄："))\nexcept ValueError:\n    print("请输入整数，程序继续运行！")',
             '请输入整数，程序继续运行！'),
            ('02 · 关掉程序数据清零',
             'records = ["西游记", "三国演义"]\n# 关闭 PyCharm → 内存清空，数据丢失',
             '重新打开运行 → records = []',
             'with open("data.json", "w", encoding="utf-8") as f:\n    json.dump(records, f, ensure_ascii=False)\n# 重开用 json.load(f) 原样读回',
             '重新打开运行 → 读回 ["西游记", "三国演义"]'),
            ('03 · 500 行代码挤在一起',
             '# all_in_one.py (520 行)\n# 菜单、规则、存盘混杂，改一行牵一片',
             '维护困难，无法跨项目复用',
             '# loans.py 管规则 · storage.py 管存盘 · main.py 管菜单\nfrom loans import borrow_book\nfrom storage import save_records',
             '每个文件约 50 行，职责清晰，随时复用'),
        ]
        tabs_html = ''.join(
            f'<button type="button" class="sp-seg-btn{" active" if i == 0 else ""}">{c[0]}</button>'
            for i, c in enumerate(cases)
        )
        panels_html = ''.join(
            f'<div class="sp-cmp-grid" data-why-panel{" hidden" if i else ""}>'
            f'<div class="sp-cmp-col"><p class="sp-col-label bad">没学之前 · 直接翻车</p>'
            f'{code_block(c[1], size="compact", numbers=False)}'
            f'<div class="sp-out err"><h3>Result</h3><pre>{escape(c[2])}</pre></div></div>'
            f'<div class="sp-cmp-col right"><p class="sp-col-label good">装上拼图 · 优雅化解</p>'
            f'{code_block(c[3], size="compact", numbers=False)}'
            f'<div class="sp-out"><h3>Result</h3><pre>{escape(c[4])}</pre></div></div></div>'
            for i, c in enumerate(cases)
        )
        stage = f'<div data-sp-why><div class="sp-seg-bar">{tabs_html}</div>{panels_html}</div>'
        return kicker + lead + f'<div class="sp-stage">{stage}</div>' + prompt + drawer, 'sp01'

    # 4. P04 Traceback 放大镜
    if mode == '报错解剖':
        stage = (
            '<div class="sp-tb-grid" data-sp-tb>'
            '<div class="sp-tb-term">'
            '<span class="sp-tb-line">Traceback (most recent call last):</span>'
            '<span class="sp-tb-line" data-tb-line="3">  File "age_calc.py", line 2, in &lt;module&gt;</span>'
            '<span class="sp-tb-line" data-tb-line="2">    age = int(text)</span>'
            '<span class="sp-tb-line lit" data-tb-line="1">ValueError: invalid literal for int() with base 10: \'abc\'</span>'
            '</div>'
            '<div class="sp-tb-steps">'
            '<button type="button" class="sp-tb-btn active" data-tb-step="1"><strong>01  先看最后一行：错误类型与原因</strong>'
            '<span>冒号前是异常名 <code class="sp-inline">ValueError</code>，冒号后直接点出 <code class="sp-inline">\'abc\'</code> 无法转为整数。</span></button>'
            '<button type="button" class="sp-tb-btn" data-tb-step="2"><strong>02  再看倒数第二行：出错代码</strong>'
            '<span>直接贴出闯祸的那一句：<code class="sp-inline">age = int(text)</code>。</span></button>'
            '<button type="button" class="sp-tb-btn" data-tb-step="3"><strong>03  最后看行号：精准定位文件</strong>'
            '<span>锁定在 <code class="sp-inline">age_calc.py</code> 第 2 行，在 PyCharm 里点击行号即可直达。</span></button>'
            '</div></div>'
        )
        return kicker + lead + f'<div class="sp-stage">{stage}</div>' + prompt + drawer, 'sp01'

    # 5. P05 异常单步模拟器
    if mode == '异常单步器':
        stage = (
            '<div data-sp-tryflow>'
            '<div class="sp-seg-bar">'
            '<button type="button" class="sp-seg-btn" data-tf-input="4">输入 "4"（正常）</button>'
            '<button type="button" class="sp-seg-btn active" data-tf-input="abc">输入 "abc"（接住 ValueError）</button>'
            '<button type="button" class="sp-seg-btn" data-tf-input="0">输入 "0"（穿透报错）</button>'
            '<div class="sp-action-group">'
            '<button type="button" class="sp-run-btn" data-tf-next>单步执行</button>'
            '<button type="button" class="sp-reset-btn" data-tf-reset>重置</button>'
            '</div></div>'
            '<div class="sp-ex-grid">'
            '<pre class="sp-code" data-tf-code></pre>'
            '<div class="sp-right-stack"><div class="sp-state-panel" data-tf-state></div>'
            '<div class="sp-out" data-tf-out></div></div>'
            '</div></div>'
        )
        return kicker + lead + f'<div class="sp-stage">{stage}</div>' + prompt + drawer, 'sp01'

    # 6. P06 常见异常图鉴
    if mode == '异常图鉴':
        cards = [
            ('ValueError', '值不合法（最常见）', 'int("abc")\n# 字母无法转整数'),
            ('ZeroDivisionError', '除数为 0', '100 / 0\n# 不允许除以 0'),
            ('IndexError', '序列下标越界', 'nums = [10, 20]\nnums[5]  # 只有 0 和 1'),
            ('KeyError', '字典缺少该键', 'stu = {"name": "小林"}\nstu["age"]  # 建议用 .get()'),
            ('FileNotFoundError', '要读的文件不存在', 'open("不存在.txt", "r")\n# 第 2 章重点处理'),
        ]
        html_cards = ''.join(
            f'<div class="sp-err-item"><code class="name">{n}</code><strong>{d}</strong><pre>{escape(c)}</pre></div>'
            for n, d, c in cards
        ) + (
            '<div class="sp-err-item warn"><code class="name">拒绝裸 except:</code>'
            '<strong>务必指定具体异常名</strong>'
            '<p>写裸 <code class="sp-inline">except:</code> 会把拼写错（NameError）一起悄悄吞掉，让 Bug 彻底隐身。请精准写 <code class="sp-inline">except ValueError:</code>。</p></div>'
        )
        return kicker + lead + f'<div class="sp-stage"><div class="sp-err-grid">{html_cards}</div></div>' + prompt + drawer, 'sp01'

    # 7. P07 标准范例
    if mode == '标准范例':
        pts = ''.join(f'<li>{rich_inline(x)}</li>' for x in f['右侧要点'].split('|'))
        stage = (
            '<div class="sp-ex-grid">'
            f'{code_block(page["code"], key_lines=f.get("关键行", ""), size="compact")}'
            f'<div class="sp-right-stack">'
            f'<div class="sp-notes-block"><h2>{escape(f["右侧卡片标题"])}</h2><ul>{pts}</ul></div>'
            f'<div class="sp-out"><h3>Console Output</h3><pre>{escape(page["evidence"])}</pre></div>'
            '</div></div>'
        )
        return kicker + lead + f'<div class="sp-stage">{stage}</div>' + prompt + drawer, 'sp01'

    # 8. P08 四段流程图
    if mode == '四段流程图':
        return kicker + lead + f'<div class="sp-stage">{svg_try_else_finally()}</div>' + prompt + drawer, 'sp01'

    # 9. P11 with open 解剖对比
    if mode == 'with解剖对比':
        old = 'f = open("欢迎.txt", "w", encoding="utf-8")\nf.write("你好")\n# 若中途报错，下面这行永远不会执行\nf.close()'
        stage = (
            svg_with_open_anatomy() +
            '<div class="sp-cmp-grid">'
            f'<div class="sp-cmp-col"><p class="sp-col-label bad">旧写法 · 易漏关文件</p>{code_block(old, size="compact", numbers=False)}</div>'
            f'<div class="sp-cmp-col right"><p class="sp-col-label good">黄金写法 · 出缩进自动关闭</p>'
            f'{code_block(page["code"], key_lines=f.get("关键行", ""), size="compact")}'
            f'<div class="sp-out"><h3>Console Output</h3><pre>{escape(page["evidence"])}</pre></div></div>'
            '</div>'
        )
        return kicker + lead + f'<div class="sp-stage">{stage}</div>' + prompt + drawer, 'sp01'

    # 10. P12 文件模式实验室
    if mode == '文件模式实验室':
        stage = (
            '<div class="sp-fmode-grid" data-sp-fmode>'
            '<div class="sp-fmode-btns">'
            '<button type="button" class="sp-fmode-btn" data-fm-act="w"><code>open("笔记.txt", "w", encoding="utf-8")</code><span>清空旧内容，整份重写「交 Python 实训作业」</span></button>'
            '<button type="button" class="sp-fmode-btn" data-fm-act="a"><code>open("笔记.txt", "a", encoding="utf-8")</code><span>保留旧内容，在末尾追加一行新记录</span></button>'
            '<button type="button" class="sp-fmode-btn" data-fm-act="r"><code>open("笔记.txt", "r", encoding="utf-8")</code><span>只读打开（不修改；文件不存在会报错）</span></button>'
            '<button type="button" class="sp-fmode-btn" data-fm-act="del"><code>删除硬盘中的 笔记.txt</code><span>删档后再分别试 "r" 与 "w"，对比差异</span></button>'
            '<button type="button" class="sp-fmode-btn" data-fm-act="reset"><code>恢复初始 笔记.txt</code><span>重置回仅含「第 1 条：买牛奶」</span></button>'
            '</div>'
            '<div class="sp-notepad">'
            '<div class="sp-notepad-bar"><span>笔记.txt  ·  实时硬盘预览</span><span class="sp-notepad-tag" data-fm-tag></span></div>'
            '<div class="sp-notepad-body" data-fm-body></div>'
            '<div class="sp-notepad-msg" data-fm-msg></div>'
            '</div></div>'
        )
        return kicker + lead + f'<div class="sp-stage">{stage}</div>' + prompt + drawer, 'sp01'

    # 11. P13 读文件三种姿势
    if mode == '三姿势对比':
        right = (
            '<div class="sp-right-stack">'
            '<div class="sp-notes-block"><h2>三种读法如何选</h2><ul>'
            '<li><strong><code class="sp-inline">for line in f:</code>（首选）</strong>：逐行读省内存，配合 <code class="sp-inline">line.strip()</code> 去尾部换行</li>'
            '<li><strong><code class="sp-inline">f.read()</code></strong>：一次读成整段字符串（小文本全文读取）</li>'
            '<li><strong><code class="sp-inline">f.readlines()</code></strong>：一次读成列表，每项末尾保留 <code class="sp-inline">\\n</code></li>'
            '</ul></div>'
            f'<div class="sp-out"><h3>Console Output</h3><pre>{escape(page["evidence"])}</pre></div>'
            '</div>'
        )
        stage = f'<div class="sp-ex-grid">{code_block(page["code"], key_lines=f.get("关键行", ""))}{right}</div>'
        return kicker + lead + f'<div class="sp-stage">{stage}</div>' + prompt + drawer, 'sp01'

    # 12. P14 JSON 双向流水线
    if mode == 'JSON双流图':
        stage = (
            svg_json_bridge() +
            '<div class="sp-ex-grid">'
            f'{code_block(page["code"], key_lines=f.get("关键行", ""), size="compact")}'
            '<div class="sp-right-stack">'
            f'<div class="sp-out"><h3>Console Output</h3><pre>{escape(page["evidence"])}</pre></div>'
            '<div class="sp-notes-block"><h2>四兄弟秒分口诀</h2><ul>'
            '<li><strong>无 s 管文件</strong>：<code class="sp-inline">json.dump</code> 写 / <code class="sp-inline">json.load</code> 读</li>'
            '<li><strong>带 s 管字符串</strong>：<code class="sp-inline">json.dumps</code> / <code class="sp-inline">json.loads</code></li>'
            '</ul></div></div></div>'
        )
        return kicker + lead + f'<div class="sp-stage">{stage}</div>' + prompt + drawer, 'sp01'

    # 13. P15 三雷区卡
    if mode == '三雷区卡':
        pits = [
            ('01', '中文乱码或 \\u897f',
             'Windows 默认编码常为 GBK；不指定编码或未关闭 ASCII 转义，打开文件全是乱码。',
             'open(path, "w", encoding="utf-8")\njson.dump(data, f, ensure_ascii=False)'),
            ('02', '文件在旁边却找不到',
             '相对路径 "data.json" 会随运行目录漂移，换个入口启动就触发 FileNotFoundError。',
             'from pathlib import Path\nDATA = Path(__file__).with_name("data.json")'),
            ('03', '首次运行无存档闪退',
             '新电脑第一次启动时还没有存档文件，直接用 "r" 打开会立刻红字退出。',
             'try:\n    with open(DATA, "r", encoding="utf-8") as f:\n        return json.load(f)\nexcept FileNotFoundError:\n    return []'),
        ]
        cards = ''.join(
            f'<div class="sp-pit-col"><span class="sp-pit-num">PITFALL {num}</span><h2>{t}</h2><p>{d}</p>'
            f'<div class="sp-pit-fix"><b>FIX</b><code>{escape(fix)}</code></div></div>'
            for num, t, d, fix in pits
        )
        return kicker + lead + f'<div class="sp-stage"><div class="sp-3col">{cards}</div></div>' + prompt + drawer, 'sp01'

    # 14. P18 层级图
    if mode == '层级图':
        return kicker + lead + f'<div class="sp-stage">{svg_module_hierarchy()}</div>' + prompt + drawer, 'sp01'

    # 15. P19 四种导入卡
    if mode == '四种导入卡':
        styles = [
            ('01  导入整个模块', 'RECOMMENDED · 最稳妥', False,
             'import math\nprint(math.sqrt(9))  # 3.0',
             '调用带前缀 math.，出处一目了然，永远不会与自定义函数重名。'),
            ('02  按需导入 1~2 个函数', 'CLEAN · 项目常用', False,
             'from loans import borrow_book, return_book\nborrow_book(records, "小林", "西游记")',
             '适合高频调用自己拆分出来的项目函数，写法简洁清晰。'),
            ('03  起一个短别名', 'CONVENIENT · 省字顺手', False,
             'import datetime as dt\nprint(dt.date.today())',
             '数据分析界通用惯例：import numpy as np、import pandas as pd。'),
            ('04  通配符全部倒入', 'AVOID · 正式项目禁用', True,
             'from math import *   # 不推荐',
             '极易悄悄覆盖已有变量名，报错时根本无法追溯函数来源。'),
        ]
        cards = ''.join(
            f'<div class="sp-imp-item{" ban" if ban else ""}">'
            f'<div class="sp-imp-head"><strong>{t}</strong><span class="sp-imp-tag">{st}</span></div>'
            f'<pre>{escape(code)}</pre><p>{desc}</p></div>'
            for t, st, ban, code, desc in styles
        )
        return kicker + lead + f'<div class="sp-stage"><div class="sp-4col">{cards}</div></div>' + prompt + drawer, 'sp01'

    # 16. P20 双文件拆解
    if mode == '双文件拆解':
        stage = (
            svg_two_files() +
            '<div class="sp-ex-grid">'
            f'{code_block(page["code"], key_lines=f.get("关键行", ""), size="compact")}'
            f'<div class="sp-out"><h3>Console Output</h3><pre>{escape(page["evidence"])}</pre></div>'
            '</div>'
        )
        return kicker + lead + f'<div class="sp-stage">{stage}</div>' + prompt + drawer, 'sp01'

    # 17. P21 __main__ 切换器
    if mode == '入口切换器':
        top_code = 'def calc_avg(nums):\n    return sum(nums) / len(nums)'
        guard_code = 'if __name__ == "__main__":\n    print("模块自测：平均分 =", calc_avg([80, 90]))'
        stage = (
            '<div data-sp-main>'
            '<div class="sp-seg-bar">'
            '<button type="button" class="sp-seg-btn active" data-main-mode="direct">场景 A · 直接右键运行 tools.py</button>'
            '<button type="button" class="sp-seg-btn" data-main-mode="imported">场景 B · 被 main.py 导入 (import tools)</button>'
            '</div>'
            '<div class="sp-ex-grid">'
            '<div>'
            f'<div style="margin-bottom:10px">{code_block(top_code, size="compact")}</div>'
            f'<div data-main-block style="transition:opacity .2s">{code_block(guard_code, key_lines="1", size="compact", numbers=False)}</div>'
            '</div>'
            '<div class="sp-right-stack">'
            '<div class="sp-notes-block"><h2>当前 Python 赋予的 __name__</h2>'
            '<div data-main-badge style="padding:8px 12px;border-radius:6px;font:700 14.5px ui-monospace,Menlo,monospace;margin-bottom:8px"></div>'
            '<p data-main-explain style="margin:0;font-size:15px;line-height:1.5;color:var(--ink-2)"></p></div>'
            '<div class="sp-out" data-main-out></div>'
            '</div></div></div>'
        )
        return kicker + lead + f'<div class="sp-stage">{stage}</div>' + prompt + drawer, 'sp01'

    # 18. P22 4 题互动快检
    if mode == '快检互动':
        qs = [
            ('01  防止 int(input()) 输错字母崩溃，该用？', [
                ('try / except ValueError', 1, 'ValueError 精准接住整数转换失败。'),
                ('try / except KeyError', 0, 'KeyError 是字典查不到键，不是 int() 转换错。'),
            ]),
            ('02  写中文 JSON 防止乱码，最关键的一对参数是？', [
                ('encoding="utf-8" + ensure_ascii=False', 1, '前者防文件乱码，后者防中文被转成 \\uXXXX。'),
                ('mode="a" + indent=2', 0, '"a" 追加会破坏 JSON 格式，且不管中文编码。'),
            ]),
            ('03  同目录建了 helper.py，想在 main.py 调 greet？', [
                ('from helper import greet', 1, '同级目录按文件名（不带 .py）直接导入。'),
                ('from helper.py import *', 0, '导入不加 .py 后缀，且禁用 import *。'),
            ]),
            ('04  为什么不能把练习文件起名叫 random.py？', [
                ('Python 先查当前目录，会遮盖官方 random 库', 1, '同目录优先，import random 会导成自己而报错。'),
                ('Python 禁止文件名包含 6 个字母', 0, '文件名无此限制，核心原因是与标准库撞名。'),
            ]),
        ]
        cards = []
        for title, opts in qs:
            btns = ''.join(
                f'<button type="button" class="sp-q-opt" data-correct="{ok}" data-tip="{escape(tip)}">{escape(txt)}</button>'
                for txt, ok, tip in opts
            )
            cards.append(f'<div class="sp-q-card"><h2>{escape(title)}</h2><div class="sp-q-opts">{btns}</div><div class="sp-q-msg">点击选项即时核对</div></div>')
        return kicker + lead + f'<div class="sp-stage"><div class="sp-quiz-grid" data-sp-quiz>{"".join(cards)}</div></div>' + prompt + drawer, 'sp01'

    # 19. 微练页 (P09 / P16 / P23)
    if kind == 'practice':
        skel_id, fill_id, dlg_id = f'skel-{page["id"]}', f'fill-{page["id"]}', f'ans-{page["id"]}'
        skel = f['骨架代码'].replace('\\n', '\n')
        fill = f['填空代码'].replace('\\n', '\n')
        ref = f['参考代码'].replace('\\n', '\n')
        steps = ''.join(f'<li>{rich_inline(s)}</li>' for s in page['task'].split('|'))
        res = ''.join(f'<li>{rich_inline(l)}</li>' for l in page['evidence'].splitlines())
        stage = (
            '<div class="sp-lab-grid">'
            '<div class="sp-lab-left">'
            f'<div class="sp-lab-default" id="{skel_id}">'
            f'{code_block(skel, size="compact", numbers=False)}'
            f'<ol class="sp-lab-steps">{steps}</ol></div>'
            f'<div class="sp-fill-box" id="{fill_id}" hidden>'
            '<div class="sp-fill-head">KEY-LINE SCAFFOLD · 关键行填空提示</div>'
            f'{code_block(fill, size="compact", allow_blanks=True, numbers=False)}</div>'
            '<div class="sp-lab-actions">'
            f'<button type="button" class="sp-fill-btn" data-fill-toggle aria-expanded="false" '
            f'aria-controls="{fill_id}" data-hide-target="{skel_id}">卡住了？看关键行填空</button>'
            f'<button type="button" class="sp-ref-btn" data-reference="{dlg_id}" aria-haspopup="dialog" aria-controls="{dlg_id}">查看参考代码</button>'
            '</div>'
            f'<dialog id="{dlg_id}" aria-labelledby="{dlg_id}-t"><header><h2 id="{dlg_id}-t">参考代码 · {escape(f["目标文件"])}</h2>'
            '<form method="dialog"><button autofocus>关闭</button></form></header>'
            f'{code_block(ref, size="compact")}</dialog>'
            '</div>'
            f'<div class="sp-lab-right"><h2>CHECKLIST · {escape(f["目标文件"])}</h2><ul>{res}</ul></div>'
            '</div>'
        )
        return kicker + lead + f'<div class="sp-stage">{stage}</div>' + drawer, 'sp01'

    # 20. P24 终极口袋速查卡
    if mode == '口袋速查卡':
        templates = [
            ('01  防崩输入循环（输到对为止）',
             'while True:\n    try:\n        num = int(input("请输入整数："))\n        break\n    except ValueError:\n        print("格式不对，请重输！")'),
            ('02  写入与读取 JSON（中文不乱码）',
             'import json\nwith open("data.json", "w", encoding="utf-8") as f:\n    json.dump(data, f, ensure_ascii=False, indent=2)\n\nwith open("data.json", "r", encoding="utf-8") as f:\n    data = json.load(f)'),
            ('03  首次无文件安全读档',
             'import json\ndef load_data(path):\n    try:\n        with open(path, "r", encoding="utf-8") as f:\n            return json.load(f)\n    except FileNotFoundError:\n        return []'),
            ('04  模块导入与入口保护',
             'from pathlib import Path\nfrom my_tools import calc_avg\n\nDATA = Path(__file__).with_name("data.json")\nif __name__ == "__main__":\n    print("仅直接运行本文件时执行")'),
        ]
        cards = []
        for title, code in templates:
            safe_raw = code.replace('</', '<\\/')
            cards.append(
                '<div class="sp-cheat-card">'
                f'<script type="text/plain">{safe_raw}</script>'
                f'<div class="sp-cheat-head"><span>{title}</span>'
                '<button type="button" class="sp-copy-btn" data-copy-code>复制</button></div>'
                f'{code_block(code, size="mini", numbers=False)}</div>'
            )
        return kicker + lead + f'<div class="sp-stage"><div class="sp-cheat-grid">{"".join(cards)}</div></div>' + prompt + drawer, 'sp01'

    raise ValueError(f'Unknown display mode: {mode} on {page["id"]}')


def verify_all_code(pages):
    checked = 0
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        for p in pages:
            if p['fields'].get('执行校验') == '是':
                script = work / f'{p["id"]}.py'
                script.write_text(p['code'] + '\n', encoding='utf-8')
                out = subprocess.check_output([sys.executable, '-X', 'utf8', script.name], cwd=work, text=True, timeout=10)
                assert out.strip() == p['evidence'].strip(), (p['id'], out, p['evidence'])
                checked += 1
        lab1 = next(p for p in pages if p['id'] == 'sp01_c1_lab')
        s1 = work / 'split_bill.py'
        s1.write_text(lab1['fields']['参考代码'].replace('\\n', '\n') + '\n', encoding='utf-8')
        out1 = subprocess.check_output([sys.executable, '-X', 'utf8', s1.name], cwd=work, text=True, timeout=10)
        assert '每人 25.00 元' in out1 and '金额和人数必须是数字！' in out1 and '人数不能为 0！' in out1, out1

        lab2 = next(p for p in pages if p['id'] == 'sp01_c2_lab')
        s2 = work / 'todo_demo.py'
        s2.write_text(lab2['fields']['参考代码'].replace('\\n', '\n') + '\n', encoding='utf-8')
        out2 = subprocess.check_output([sys.executable, '-X', 'utf8', s2.name], cwd=work, text=True, timeout=10)
        assert '无文件测试： []' in out2 and "读回待办： ['复习异常捕获', '练习 JSON 读写']" in out2, out2

        lab3 = next(p for p in pages if p['id'] == 'sp01_c3_lab')
        parts = lab3['fields']['参考代码'].replace('\\n', '\n').split('# ====== app.py ======\n')
        (work / 'score_tools.py').write_text(parts[0], encoding='utf-8')
        (work / 'app.py').write_text(parts[1], encoding='utf-8')
        o3a = subprocess.check_output([sys.executable, '-X', 'utf8', 'score_tools.py'], cwd=work, text=True, timeout=10)
        assert '模块自测： 及格' in o3a, o3a
        o3b = subprocess.check_output([sys.executable, '-X', 'utf8', 'app.py'], cwd=work, input='95\n', text=True, timeout=10)
        assert '等级： 优秀' in o3b and '模块自测' not in o3b, o3b
        o3c = subprocess.check_output([sys.executable, '-X', 'utf8', 'app.py'], cwd=work, input='abc\n', text=True, timeout=10)
        assert '请输入整数成绩！' in o3c and '模块自测' not in o3c, o3c
    print(f'校验通过：{checked} 组课堂示范 + 3 道微练参考代码（含双文件模块 __main__ 实测）全部在空沙箱跑通！')


def build():
    pages = parse_pages()
    verify_all_code(pages)

    source_text = ''.join(p.read_text(encoding='utf-8') for p in SOURCES)
    fp = sha256(source_text.encode()).hexdigest()
    index_map = {p['id']: i for i, p in enumerate(pages, start=1)}
    doc = render(pages, fp, TITLE, page_view=lambda p: render_slide(p, index_map[p['id']]))

    for p in pages:
        theme = p['fields'].get('主题色', '')
        extra = f' data-ch="{p["ch"]}"' + (f' data-theme="{theme}"' if theme else '')
        doc = doc.replace(f'id="{p["id"]}"', f'id="{p["id"]}"{extra}', 1)

    fab_and_drawer = (
        '<div class="sp-fab-dock">'
        '<button type="button" class="sp-fab" id="sp-open-toc">目录</button>'
        '<button type="button" class="sp-fab" id="sp-open-notes">详解</button>'
        '</div>'
        '<div id="sp-backdrop" class="sp-backdrop" hidden></div>'
        '<aside id="sp-drawer" class="sp-drawer" hidden aria-label="目录与详解">'
        '<header><h2 id="sp-drawer-title">详解与速查</h2>'
        '<button type="button" id="sp-drawer-close">关闭</button></header>'
        '<div id="sp-drawer-body" class="sp-drawer-body"></div></aside>'
    )
    doc = doc.replace('</main>', '</main>' + fab_and_drawer)

    shared = ROOT / 'assets/courseware'
    doc = doc.replace(
        '<link rel="stylesheet" href="../../assets/courseware/classroom.css">',
        '<style>' + (shared / 'classroom.css').read_text(encoding='utf-8')
        + '\n' + (shared / 'sp01.css').read_text(encoding='utf-8') + '</style>',
    )
    doc = doc.replace(
        '<script src="../../assets/courseware/classroom.js"></script>',
        '<script>' + (shared / 'classroom.js').read_text(encoding='utf-8')
        + '\n' + DIALOG_SCRIPT + '\n' + (shared / 'sp01.js').read_text(encoding='utf-8') + '</script>',
    )
    DECK.write_text(doc, encoding='utf-8')
    print(f'已生成瑞士极简标杆课件：{DECK} ({DECK.stat().st_size / 1024:.1f} KB, 24 页)')


if __name__ == '__main__':
    build()
