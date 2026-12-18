"""知识页按信息关系排版：时间、过程、规则、结构、引用与原则。"""
import ast
import html
from programming_pages import code_block

KINDS = {'timeline', 'flow', 'rules', 'structure', 'references', 'principles', 'boundary', 'roadmap'}


def esc(value):
    return html.escape(str(value))


def paragraphs(text):
    return ''.join(f'<p>{esc(line)}</p>' for line in text.splitlines())


def validate(data):
    kind = data.get('kind')
    allowed = {'timeline': {'kind', 'events'}, 'flow': {'kind', 'steps'},
               'rules': {'kind', 'headers', 'rows'}, 'structure': {'kind', 'code', 'annotations'},
               'references': {'kind', 'stages'}, 'principles': {'kind'}, 'boundary': {'kind', 'steps'}, 'roadmap': {'kind', 'steps'}}
    extra = {'indent_line'} if kind == 'structure' else ({'value'} if kind == 'references' else set())
    if kind not in KINDS or not allowed[kind] <= set(data) or set(data) - allowed[kind] - extra:
        raise ValueError('知识页类型或字段无效')
    if kind == 'timeline':
        if not 2 <= len(data['events']) <= 4 or any(set(e) != {'date', 'label'} for e in data['events']):
            raise ValueError('时间线需要2–4个日期/说明节点')
    elif kind in {'flow', 'boundary', 'roadmap'}:
        if not 2 <= len(data['steps']) <= 5 or not all(isinstance(s, str) and s for s in data['steps']):
            raise ValueError('流程需要2–5个明确步骤')
    elif kind == 'rules':
        if not 2 <= len(data['headers']) <= 4 or not 1 <= len(data['rows']) <= 4 or any(len(r) != len(data['headers']) for r in data['rows']):
            raise ValueError('规则表列数或行数无效')
    elif kind == 'structure':
        ast.parse(data['code'])
        if 'indent_line' in data and not 1 <= data['indent_line'] <= len(data['code'].splitlines()):
            raise ValueError('缩进标注行号越界')
        if not data['annotations']:
            raise ValueError('结构页需要注释说明')
    elif kind == 'references':
        if len(data['stages']) != 3:
            raise ValueError('引用关系需要三个明确状态')
        for s in data['stages']:
            if set(s) != {'label', 'names', 'object'} or len(s['names']) > 2:
                raise ValueError('引用图字段无效')


def flow(steps):
    return '<ol class="concept-flow visual-block">' + ''.join(f'<li><span class="flow-index">{i:02d}</span><strong>{esc(s)}</strong></li>' for i, s in enumerate(steps, 1)) + '</ol>'


def reference_graph(data, page_id):
    # 所有标签均为SVG文本，箭头指向同一对象，而不是复制对象。
    groups = []
    marker = 'arrow-' + page_id
    for i, stage in enumerate(data['stages']):
        x = i * 390
        names = stage['names']
        nodes = []
        for j, name in enumerate(names):
            y = 78 if len(names) == 1 else 58 + j * 58
            nodes.append(f'<rect x="14" y="{y-23}" width="112" height="42" rx="8" class="name-node"/><text x="70" y="{y+6}" text-anchor="middle">{esc(name)}</text><path d="M130 {y} L157 95" marker-end="url(#{marker})"/>')
        if not names:
            nodes.append('<text x="16" y="68" class="graph-note">本例名称</text><text x="16" y="105" class="graph-note">引用消失</text>')
        groups.append(f'<g transform="translate({x},0)"><text x="14" y="24" class="graph-stage">{esc(stage["label"])}</text>{"".join(nodes)}<rect x="166" y="48" width="198" height="94" rx="16" class="object-node{ " unbound" if not names else ""}"/><text x="265" y="87" text-anchor="middle">{esc(stage["object"])}</text><text x="265" y="121" text-anchor="middle" class="graph-note">{esc(data.get("value", "列表"))}</text></g>')
    return f'<svg class="reference-graph visual-block" viewBox="0 0 1170 163" role="img" aria-label="两个名称引用同一列表，依次删除名称后本例引用消失"><defs><marker id="{marker}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 Z" fill="#1d6feb"/></marker></defs>{"".join(groups)}</svg>'


def render_concept(page):
    data = page['knowledge']
    kind = data['kind']
    lead = '<div class="knowledge-lead visual-block">' + paragraphs(page['body']) + '</div>'
    evidence = f'<div class="knowledge-caption visual-block"><pre>{esc(page["evidence"])}</pre></div>'
    if kind == 'timeline':
        visual = '<ol class="concept-timeline visual-block">' + ''.join(f'<li><strong>{esc(e["date"])}</strong><span>{esc(e["label"])}</span></li>' for e in data['events']) + '</ol>'
    elif kind in {'flow', 'boundary', 'roadmap'}:
        visual = flow(data['steps'])
    elif kind == 'rules':
        visual = '<table class="knowledge-table visual-block"><thead><tr>' + ''.join(f'<th>{esc(h)}</th>' for h in data['headers']) + '</tr></thead><tbody>' + ''.join('<tr>' + ''.join(f'<td>{esc(v)}</td>' for v in row) + '</tr>' for row in data['rows']) + '</tbody></table>'
        # 题面示例已逐项进入表格，避免再抄一份相同例子。
        evidence = ''
    elif kind == 'structure':
        visual = '<div class="indent-structure visual-block">' + code_block(data['code'], indent_line=data.get('indent_line', 2)) + '</div><div class="structure-labels visual-block">' + ''.join(f'<span>{esc(a)}</span>' for a in data['annotations']) + '</div>'
        evidence = ''  # 相同两行证据已改成带缩进标记的代码结构。
    elif kind == 'references':
        visual = reference_graph(data, page['id'])
    else:
        lead = ''
        visual = '<ol class="principle-lines visual-block">' + ''.join(f'<li><span>{i:02d}</span><p>{esc(line)}</p></li>' for i, line in enumerate(page['body'].splitlines(), 1)) + '</ol>'
    return f'<div class="knowledge-content">{lead}{visual}{evidence}</div>', 'knowledge-' + kind


def render_general(page):
    typ = page['type']
    if typ == 'concept':
        return render_concept(page)
    if typ == 'summary':
        raw = page['body'].strip('。')
        steps = raw.split(' → ') if ' → ' in raw else (raw.splitlines() if '\n' in raw else raw.split('；'))
        visual = '<ol class="recap-flow visual-block">' + ''.join(f'<li><span>{i:02d}</span><p>{esc(s)}</p></li>' for i, s in enumerate(steps, 1)) + '</ol>'
        return visual + f'<div class="recap-evidence visual-block"><pre>{esc(page["evidence"])}</pre></div>', 'recap'
    if typ in {'intro', 'cover'}:
        lead = '<div class="map-lead visual-block">' + paragraphs(page['body']) + '</div>'
        return lead + flow(page['knowledge']['steps']) + f'<div class="map-result visual-block"><pre>{esc(page["evidence"])}</pre></div>', 'lesson-map'

    return '<div class="practice-brief visual-block">' + paragraphs(page['body']) + f'</div><div class="practice-evidence visual-block"><h2>核对结果 / 观察目标</h2><pre>{esc(page["evidence"])}</pre></div>', 'practice-board'
