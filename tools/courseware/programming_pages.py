"""编程课五类页型：显示教学快照，不在浏览器执行Python。"""
import ast
import html
import re

LAYOUTS = {'code-output', 'execution', 'comparison', 'debug', 'independent', 'exercise'}
KINDS = {'prompt': '程序提示', 'input': '键盘输入', 'output': '程序输出', 'error': '异常信息', 'target': '目标输出'}


def esc(value):
    return html.escape(str(value))

_PY_KW={'and','or','not','in','is','if','elif','else','for','while','def','return','True','False','None'}
_PY_FN={'print','input','int','float','str','round','eval','abs','len','type','open','range'}

def highlight_python(code):
    out=[];i=0;n=len(code)
    while i<n:
        c=code[i]
        if c=='#':
            j=code.find('\n',i)
            if j<0:j=n
            out.append('<span class="py-c">'+esc(code[i:j])+'</span>');i=j;continue
        if c in "'\"":
            j=i+1
            while j<n and code[j]!=c:j+=1
            if j<n:j+=1
            out.append('<span class="py-s">'+esc(code[i:j])+'</span>');i=j;continue
        m=re.match(r'_+',code[i:])
        if m:
            out.append('<span class="py-b">'+m.group(0)+'</span>');i+=len(m.group(0));continue
        m=re.match(r'\d+\.?\d*',code[i:])
        if m:
            out.append('<span class="py-n">'+m.group(0)+'</span>');i+=len(m.group(0));continue
        m=re.match(r'[A-Za-z_]\w*',code[i:])
        if m:
            w=m.group(0)
            cls='py-k' if w in _PY_KW else ('py-f' if w in _PY_FN else '')
            out.append(('<span class="'+cls+'">'+w+'</span>') if cls else esc(w));i+=len(w);continue
        out.append(esc(c));i+=1
    return ''.join(out)



def code_block(code, active=None, changed=None, indent_line=None):
    rows = []
    for n, line in enumerate(code.splitlines(), 1):
        cls = ' current' if n == active else ''
        cls += ' changed' if n in (changed or []) else ''
        cls += ' indent-focus' if n == indent_line else ''
        rows.append(f'<span class="code-line{cls}" data-code-line="{n}" tabindex="0"><span class="line-no">{n}</span><code>{highlight_python(line) or " "}</code></span>')
    return '<div class="numbered-code">' + ''.join(rows) + '</div>'


def transcript(rows):
    return '<div class="transcript">' + ''.join(
        f'<div class="transcript-row {esc(r["kind"])}" data-output-line="{r.get("line", "")}"><span class="io-label">{KINDS[r["kind"]]}</span><pre>{esc(r["text"])}</pre></div>' for r in rows) + '</div>'


def validate(data, code):
    layout = data.get('layout')
    if layout not in LAYOUTS:
        raise ValueError('未知编程页型')
    keys = {
        'code-output': {'layout', 'transcript'},
        'execution': {'layout', 'steps'},
        'comparison': {'layout', 'before', 'after', 'changed'},
        'debug': {'layout', 'steps'},
        'independent': {'layout', 'checks'},
        'exercise': {'layout', 'sample', 'checks'},
    }
    optional = {'orientation'} if layout == 'code-output' else set()
    if layout == 'exercise':
        optional = {'fill','starter','samples','explanations'}
    if not keys[layout] <= set(data) or set(data) - keys[layout] - optional:
        raise ValueError(f'{layout}字段不完整或含未知字段')
    def check_rows(rows):
        if not isinstance(rows, list) or not rows:
            raise ValueError('需要输入输出记录')
        for r in rows:
            if not {'kind', 'text'} <= set(r) or set(r) - {'kind', 'text', 'line'} or r['kind'] not in KINDS or not isinstance(r['text'], str):
                raise ValueError('输入输出类型无效')
    if layout == 'exercise':
        if 'explanations' in data:
            if not isinstance(data['explanations'],list) or len(data['explanations']) != len(data.get('samples',[data['sample']])) or not all(isinstance(x,str) and x.strip() for x in data['explanations']):
                raise ValueError('每个示例须对应一条非空解释')
        if 'samples' in data:
            if not isinstance(data['samples'], list) or not data['samples'] or data['samples'][0] != data['sample']:
                raise ValueError('全部样例必须包含首组且与sample一致')
            for sample_item in data['samples']:
                validate({'layout':'exercise','sample':sample_item,'checks':data['checks']}, code)
        sample = data['sample']
        if not {'input','output'} <= set(sample) or set(sample)-{'input','output','files'} or not all(isinstance(sample[k], str) for k in ['input','output']) or not sample['output']:
            raise ValueError('练习样例须分开写输入和输出')
        if 'files' in sample and (not isinstance(sample['files'],dict) or not sample['files'] or not all(isinstance(k,str) and isinstance(v,str) and v for k,v in sample['files'].items())):
            raise ValueError('文件练习须给出文件名与准确内容')
        if not data['checks'] or not all(isinstance(v, str) and v for v in data['checks']):
            raise ValueError('练习需要自查标准')
        if 'fill' in data and (not isinstance(data['fill'], str) or not data['fill']):
            raise ValueError('填空骨架须为非空字符串')
        if 'starter' in data and (not isinstance(data['starter'], str) or not data['starter']):
            raise ValueError('待审查代码须为非空字符串')
    elif layout == 'code-output':
        if data.get('orientation', 'split') not in {'split', 'stacked'}:
            raise ValueError('代码输出方向无效')
        if not code:
            raise ValueError('代码输出页需要代码')
        check_rows(data['transcript'])
        for row in data['transcript']:
            if 'line' in row and (not isinstance(row['line'], int) or not 1 <= row['line'] <= len(code.splitlines())):
                raise ValueError('输出对应行号越界')
    elif layout == 'comparison':
        for key in ['before', 'after']:
            c = data[key]
            if set(c) != {'label', 'code', 'output'}:
                raise ValueError('修改对照字段无效')
            ast.parse(c['code'])
        for n in data['changed']:
            if not isinstance(n, int) or not 1 <= n <= min(len(data[k]['code'].splitlines()) for k in ['before', 'after']):
                raise ValueError('改动行号越界')
    elif layout in {'execution', 'debug'}:
        if not data['steps']:
            raise ValueError('需要执行/排错步骤')
        for s in data['steps']:
            if set(s) != {'label', 'code', 'active', 'variables', 'transcript'}:
                raise ValueError('步骤字段无效')
            if not 1 <= s['active'] <= len(s['code'].splitlines()):
                raise ValueError('当前行越界')
            if not isinstance(s['variables'], dict):
                raise ValueError('变量状态须为字典')
            check_rows(s['transcript'])
            if layout == 'execution':
                ast.parse(s['code'])
        if layout == 'debug':
            ast.parse(data['steps'][-1]['code'])
    elif not data['checks'] or not all(isinstance(x, str) for x in data['checks']):
        raise ValueError('独立任务须提供验收清单')


def render(page):
    data = page['programming']
    layout = data['layout']
    if layout == 'exercise':
        sample = data['sample']
        has_input = bool(sample['input'])
        input_panel = ('<div class="exercise-input"><h2>运行后，依次输入</h2><p class="exercise-input-help">每输入一行，按一次回车。</p><pre>' + esc(sample['input']) + '</pre></div>') if has_input else ''
        footnote = '再用题卡里的另一组内容试一次，代码不用改。' if has_input else '写好代码后点击运行，看看显示的内容是否和上面一样。'
        return ('<div class="exercise-board visual-block"><div class="exercise-samples' + ('' if has_input else ' output-only') + '">' + input_panel +
                '<div class="exercise-output"><h2>屏幕上应显示</h2><pre>' + esc(sample['output']) + '</pre></div></div>'
                '<div class="exercise-checks">' + ''.join('<label><input type="checkbox"><span>' + esc(c) + '</span></label>' for c in data['checks']) + '</div>'
                '<p class="exercise-footnote">' + footnote + '</p></div>')
    if layout == 'code-output':
        kinds = {r['kind'] for r in data['transcript']}
        heading = '目标输出 · 完成代码后核对' if kinds == {'target'} else ('候选记录与需求目标' if 'target' in kinds else '运行记录 · 按出现顺序')
        if data.get('orientation') == 'stacked':
            return f'<div class="stacked-programming visual-block"><div class="panel"><h2>源代码 · 按顺序执行</h2>{code_block(page["code"])}</div><div class="stacked-record">{transcript(data["transcript"])}</div></div>'
        return f'<div class="split programming"><div class="panel"><h2>源代码 · 行号</h2>{code_block(page["code"])}</div><div class="panel evidence"><h2>{heading}</h2>{transcript(data["transcript"])}</div></div>'
    if layout == 'comparison':
        panels = []
        for key in ['before', 'after']:
            c = data[key]
            panels.append(f'<div class="panel"><h2>{esc(c["label"])}</h2>{code_block(c["code"], changed=data["changed"])}<div class="comparison-output"><span class="io-label">程序输出</span><pre>{esc(c["output"])}</pre></div></div>')
        return '<div class="split comparison">' + ''.join(panels) + '</div>'
    if layout in {'execution', 'debug'}:
        frames = []
        for i, s in enumerate(data['steps']):
            variables = ''.join(f'<div><code>{esc(k)}</code><span>{esc(v)}</span></div>' for k, v in s['variables'].items())
            frames.append(f'<div class="step-frame{ " final-frame" if i == len(data["steps"])-1 else ""}" data-step="{i}"{ " hidden" if i else ""}><div class="step-label">{esc(s["label"])}</div><div class="split"><div class="panel"><h2>{"错误 / 修复代码" if layout == "debug" else "代码 · 高亮当前行"}</h2>{code_block(s["code"], active=s["active"])}</div><div class="panel evidence"><h2>{"定位与运行结果" if layout == "debug" else "变量当前值与运行记录"}</h2><div class="variables">{variables}</div>{transcript(s["transcript"])}</div></div></div>')
        return '<div class="stepper" data-step-index="0">' + ''.join(frames) + f'<div class="step-controls"><button type="button" data-step-prev disabled>← 上一步</button><span class="step-count" aria-live="polite">1 / {len(frames)}</span><button type="button" data-step-next>下一步 →</button><span class="step-hint">逐步展示教学快照</span></div></div>'
    return '<div class="split independent"><div class="panel"><h2>输入与输出样例</h2><pre>' + esc(page['evidence']) + '</pre></div><div class="panel checklist"><h2>完成后逐项自查</h2>' + ''.join(f'<label><input type="checkbox"><span>{esc(x)}</span></label>' for x in data['checks']) + '</div></div>'
