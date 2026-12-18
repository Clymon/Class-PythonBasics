"""D版课堂页：列知识点、写明操作、使用与内容对应的说明图。"""
import html
import re
from programming_pages import code_block, highlight_python

def esc(s):return html.escape(str(s))

def emphasize(text, marks):
    """仅按源稿声明强调原文，不改变题干文字或接受任意HTML。"""
    tones={m['text']:m['tone'] for m in marks}
    if not tones:return esc(text)
    pattern=re.compile('|'.join(re.escape(s) for s in sorted(tones,key=len,reverse=True)))
    out=[];start=0
    for match in pattern.finditer(text):
        out.append(esc(text[start:match.start()]))
        out.append('<strong class="prompt-emphasis prompt-emphasis--'+tones[match.group()]+'">'+esc(match.group())+'</strong>')
        start=match.end()
    out.append(esc(text[start:]))
    return ''.join(out)

def validate(data):
    allowed={'points','steps','figure','lead','tier','first_step','extend'}
    if not {'points','steps','figure'}<=set(data) or not set(data)<=allowed:raise ValueError('D版展示字段不完整')
    if 'lead' in data and (not isinstance(data['lead'],str) or not data['lead']):raise ValueError('导语必须为明确文字')
    if 'tier' in data and data['tier'] not in {'基础','进阶','挑战'}:raise ValueError('层级只能是基础/进阶/挑战')
    for k in ('first_step','extend'):
        if k in data and (not isinstance(data[k],str) or not data[k]):raise ValueError(k+'必须为明确文字')
    for key in ['points','steps']:
        if not isinstance(data[key],list) or not all(isinstance(x,str) and x for x in data[key]):raise ValueError('知识点/步骤必须为明确文字')
    f=data['figure']
    if not isinstance(f,dict) or f.get('kind') not in {'flow','syntax','pairs','update','comment','data-flow','result','screenshots','hero','grid','trial','nest','code','lesson','terminal','steps'}:raise ValueError('缺少内容配图')
    if f['kind']=='lesson':
        if not f.get('headers') or not f.get('rows') or not all(len(row)==len(f['headers']) for row in f['rows']):
            raise ValueError('讲解表须有表头及列数一致的证据行')
    if 'emphasis' in f:
        if not isinstance(f['emphasis'],list) or not all(isinstance(m,dict) and set(m)=={'text','tone'} and isinstance(m['text'],str) and m['text'] and m['tone'] in {'key','rule','success'} for m in f['emphasis']):
            raise ValueError('重点标注需给原文与key/rule/success样式')
    if f['kind'] in {'flow','data-flow'} and not 2<=len(f.get('labels',[]))<=4:raise ValueError('流程图需要2–4个节点')
    if f['kind']=='pairs' and not 1<=len(f.get('rows',[]))<=4:raise ValueError('对照图需要1–4组')
    if f['kind']=='grid':
        if not isinstance(f.get('rows'),int) or not isinstance(f.get('cols'),int) or not (1<=f['rows']<=9 and 1<=f['cols']<=9):raise ValueError('网格行数/列数无效')
        if f.get('labels') is not None and (not isinstance(f['labels'],list) or len(f['labels'])!=f['rows'] or any(not isinstance(r,list) or len(r)!=f['cols'] for r in f['labels'])):raise ValueError('网格标签无效')
    if f['kind']=='trial':
        if not isinstance(f.get('n'),int) or not 3<=f['n']<=20:raise ValueError('试除数值无效')
    if f['kind']=='hero':
        if not isinstance(f.get('num'),str) or not f.get('num'):raise ValueError('扉页需要节号')
        if not isinstance(f.get('teaser'),str):raise ValueError('扉页提示语需为字符串')
        if not isinstance(f.get('kicker',''),str):raise ValueError('扉页提示行无效')
        if not isinstance(f.get('accent',''),str):raise ValueError('扉页强调色无效')
        if f.get('chips') is not None and (not isinstance(f['chips'],list) or not all(isinstance(x,str) and x for x in f['chips'])):raise ValueError('扉页标签无效')
    if f['kind']=='screenshots':
        from pathlib import Path
        if not f.get('images'):raise ValueError('实际操作页必须配截图')
        for image in f['images']:
            if not all(k in image for k in ['src','label','crop','width','height','caption']):raise ValueError('截图需完整来源与裁切信息')
            path=(Path(__file__).resolve().parents[2]/'courseware/working'/image['src']).resolve()
            if not path.is_file():raise ValueError(f'截图不存在：{path}')
            x,y,w,h=image['crop']
            if min(x,y)<0 or min(w,h)<=0 or x+w>image['width'] or y+h>image['height']:raise ValueError('截图局部显示超出原图')
            if not 180<=image.get('display_height',278)<=350:raise ValueError('图片显示高度超出投屏范围')
        if not f.get('source') or not f.get('source_url'):raise ValueError('真实图片必须注明来源')
    if f['kind']=='result' and not f.get('filename'):raise ValueError('程序与练习页必须写明文件名')
    if f.get('operation'):validate({'points':[],'steps':[],'figure':f['operation']})

def figure(data):
    k=data['kind']
    if k in {'flow','data-flow'}:
        xs=data['labels'];n=len(xs);width=450;gap=22;w=(width-(n-1)*gap)/n
        items=[]
        for i,label in enumerate(xs):
            x=15+i*(w+gap)
            items.append(f'<rect x="{x}" y="72" width="{w}" height="102" rx="3"/><text x="{x+w/2}" y="128" text-anchor="middle">{esc(label)}</text>')
            if i<n-1:items.append(f'<path d="M{x+w+3} 123h{gap-6}m-6 -5 6 5-6 5"/>')
        return '<svg viewBox="0 0 480 245" role="img" aria-label="'+esc('→'.join(xs))+'">'+''.join(items)+'</svg>'
    if k=='syntax':
        return '<svg viewBox="0 0 520 290" role="img" aria-label="print函数名、英文括号、引号中的文字组成输出语句"><text x="22" y="145" class="syntax-big">print("你好")</text><path d="M82 110V52H25 M280 110V52H338 M165 174V220H65 M330 174V220H405"/><text x="23" y="35">函数名</text><text x="338" y="35">文字</text><text x="23" y="256">英文括号</text><text x="350" y="256">英文引号</text></svg>'
    if k=='pairs':
        return '<div class="clear-pairs">'+''.join('<div><code>'+esc(row[0])+'</code><span>→</span><strong>'+esc(row[1])+'</strong></div>' for row in data['rows'])+'</div>'
    if k=='update':
        return '<div class="clear-update"><code>'+esc(data['code'])+'</code><div>'+''.join('<span>'+esc(x)+'</span>' for x in data['labels'])+'</div></div>'
    if k=='comment':
        return '<div class="clear-comment"><code># 总座位减去空位</code><span>给人看的说明，不显示在运行结果中</span><code>present = 8 * 6 - 5</code><strong>计算得到 43</strong></div>'
    if k=='grid':
        rows=data['rows'];cols=data['cols'];labels=data.get('labels');order=data.get('order');row_labels=data.get('row_labels')
        cell=92;gap=10;x0=118 if row_labels else 18;y0=18
        w=x0+cols*cell+(cols-1)*gap+18;h=y0*2+rows*cell+(rows-1)*gap
        items=[]
        for r in range(rows):
            if row_labels:
                items.append(f'<text x="8" y="{y0+r*(cell+gap)+cell//2+6}" class="grid-row-label">{esc(row_labels[r])}</text>')
            for c in range(cols):
                x=x0+c*(cell+gap);y=y0+r*(cell+gap)
                lab=labels[r][c] if labels else ''
                cls='grid-cell'+(' grid-star' if lab=='*' else '')
                tint=['#eaf4fb','#fff6e6','#eaf7ef','#f3ecfb'][r%4]
                items.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="10" class="{cls}" style="fill:{tint}"/><text x="{x+cell/2}" y="{y+cell/2+9}" text-anchor="middle">{esc(lab)}</text>')
                if order:
                    items.append(f'<circle cx="{x+17}" cy="{y+17}" r="14" class="grid-badge"/><text x="{x+17}" y="{y+22}" class="grid-badge-text">{order[r][c]}</text>')
        cap=esc(data.get('caption',''))
        return '<svg class="grid-figure" viewBox="0 0 '+str(w)+' '+str(h)+'" role="img" aria-label="'+cap+'">'+''.join(items)+'</svg>'
    if k=='trial':
        n=data['n'];hit=data.get('hit');ds=list(range(2,n))
        w=110+len(ds)*62+20;h=180
        items=[f'<text x="16" y="92" class="trial-n">{n}</text>',f'<text x="18" y="128" class="trial-label">试除</text>']
        for i,d in enumerate(ds):
            x=110+i*62+31
            cls='trial-div'+(' trial-hit' if d==hit else '')
            items.append(f'<rect x="{x-28}" y="56" width="56" height="56" rx="28" class="{cls}"/><text x="{x}" y="93" text-anchor="middle">{d}</text>')
            if d==hit:
                items.append(f'<text x="{x}" y="140" text-anchor="middle" class="trial-x">✗</text>')
        if hit is None:
            items.append('<text x="18" y="165" class="trial-ok">2 到 '+str(n-1)+' 都不整除 → 是素数</text>')
        else:
            items.append('<text x="18" y="165" class="trial-bad">被 '+str(hit)+' 整除 → 不是素数</text>')
        return '<svg class="trial-figure" viewBox="0 0 '+str(w)+' '+str(h)+'" role="img" aria-label="'+esc(data.get('caption',''))+'">'+''.join(items)+'</svg>'
    if k=='terminal':
        return '<div class="terminal-box">'+''.join('<div class="terminal-line">'+esc(x)+'</div>' for x in data.get('lines',[]))+'</div>'
    if k=='steps':
        return '<div class="step-map">'+''.join('<div class="step-card"><span class="step-no">'+str(i+1)+'</span><span class="step-label">'+esc(x)+'</span></div>' for i,x in enumerate(data.get('items',[])))+'</div>'
    if k=='code':
        return '<div class="code-figure">'+code_block(data['code'])+'</div>'
    if k=='nest':
        groups=data['outer'];row_h=210;W=920;H=len(groups)*row_h+10
        defs='<defs><marker id="nesta" markerWidth="8" markerHeight="8" refX="4" refY="4" orient="auto"><path d="M0 0 L8 4 L0 8 Z" fill="#f54e00"/></marker></defs>'
        items=[]
        for gi,g in enumerate(groups):
            y=10+gi*row_h
            items.append(f'<rect x="16" y="{y}" width="888" height="180" rx="18" class="nest-outer"/>')
            items.append(f'<text x="40" y="{y+34}" class="nest-label">{esc(g["label"])}</text>')
            items.append(f'<text x="884" y="{y+34}" text-anchor="end" class="nest-count">{len(g["items"])} 次</text>')
            for ii,item in enumerate(g['items']):
                x=40+ii*280;num=chr(0x2460+(g.get('start',1)-1)+ii)
                items.append(f'<rect x="{x}" y="{y+52}" width="252" height="108" rx="12" class="nest-item"/>')
                items.append(f'<text x="{x+26}" y="{y+98}" class="nest-badge">{num}</text>')
                items.append(f'<text x="{x+126}" y="{y+124}" text-anchor="middle" class="nest-text">{esc(item)}</text>')
            if gi<len(groups)-1:
                items.append(f'<line x1="460" y1="{y+182}" x2="460" y2="{y+206}" class="nest-arrow" marker-end="url(#nesta)"/>')
                items.append(f'<text x="484" y="{y+202}" class="nest-note">内层跑完，外层才换下一排</text>')
        return '<svg class="nest-figure" viewBox="0 0 '+str(W)+' '+str(H)+'" role="img" aria-label="'+esc(data.get('caption',''))+'">'+defs+''.join(items)+'</svg>'
    raise ValueError('result配图由运行数据生成')

def hero_art(accent):
    return ('<svg viewBox="0 0 420 320" role="img" aria-label="编程编辑器与几何图形装饰">'
'<circle cx="332" cy="66" r="92" fill="none" stroke="'+accent+'" stroke-width="2" opacity=".5"/>'
'<circle cx="58" cy="262" r="76" fill="none" stroke="#3f7fa6" stroke-width="2" opacity=".38"/>'
'<circle cx="392" cy="238" r="10" fill="'+accent+'" opacity=".75"/>'
'<rect x="62" y="76" width="292" height="186" rx="14" fill="#0d1720" stroke="#2f4659" stroke-width="1.5"/>'
'<circle cx="82" cy="96" r="5" fill="#ff5f57"/><circle cx="98" cy="96" r="5" fill="#febc2e"/><circle cx="114" cy="96" r="5" fill="#28c840"/>'
'<rect x="82" y="120" width="116" height="9" rx="4.5" fill="#6a8759"/>'
'<rect x="98" y="140" width="168" height="9" rx="4.5" fill="#6897bb"/>'
'<rect x="98" y="160" width="86" height="9" rx="4.5" fill="#cc7832"/>'
'<rect x="82" y="180" width="150" height="9" rx="4.5" fill="#ffc66d"/>'
'<rect x="98" y="200" width="110" height="9" rx="4.5" fill="#6a8759"/>'
'<rect x="98" y="220" width="130" height="9" rx="4.5" fill="#5f7fa0"/>'
'</svg>')

def hero_block(page):
    d=page['clear']['figure'];accent=d.get('accent','#f54e00')
    chips=''.join('<span>'+esc(c)+'</span>' for c in d.get('chips',[]))
    return ('<div class="hero-block"><div class="hero-left">'
            '<div class="hero-num" style="-webkit-text-stroke-color:'+esc(accent)+'">'+esc(d.get('num',''))+'</div>'
            '<div class="hero-kicker" style="color:'+esc(accent)+'">'+esc(d.get('kicker',''))+'</div>'
            '<p class="hero-teaser">'+esc(d.get('teaser',''))+'</p>'
            '<div class="hero-chips">'+chips+'</div></div>'
            '<div class="hero-art">'+hero_art(accent)+'</div></div>')

def code_figure(page):
    data=page['programming'];rows=data['steps'][-1]['transcript'] if data['layout']=='execution' else data['transcript']
    inputs=[r['text'] for r in rows if r['kind']=='input'];out='\n'.join(r['text'] for r in rows if r['kind']=='output')
    io=('<div class="clear-input"><h3>运行后，依次输入</h3><pre>'+esc('\n'.join(inputs))+'</pre></div>') if inputs else ''
    cls='clear-program visual-block'+(' long-code' if len(page['code'].splitlines())>6 else '')+(' long-out' if len(out.splitlines())>5 else '')
    return '<figure class="'+cls+'"><div class="clear-source"><h2>'+esc(page['clear']['figure']['filename'])+'</h2>'+code_block(page['code'])+'</div><div class="clear-run-arrow">运行 →</div><div class="clear-console">'+io+'<h3>屏幕上应显示</h3><pre>'+esc(out)+'</pre></div></figure>'

def exercise_figure(page):
    if page['clear']['figure'].get('full_prompt'):
        return complete_exercise_figure(page)
    sample=page['programming']['sample'];entry=('<div class="clear-input"><h3>运行后，依次输入</h3><p class="clear-input-help">每输一行，按一次回车。</p><pre>'+esc(sample['input'])+'</pre></div>') if sample['input'] else ''
    saved=''.join('<div class="clear-file-output"><h3>'+esc(name)+' 中应保存</h3>'+('<p>与上方屏幕输出逐行相同。</p>' if page['clear']['figure'].get('compact_files') and content == sample['output'] else '<pre>'+esc(content)+'</pre>')+'</div>' for name,content in sample.get('files',{}).items())
    starter=page['programming'].get('starter')
    review=('<div class="review-code"><h3>待审查的代码</h3><pre>'+esc(starter)+'</pre></div>') if starter else ''
    title=esc(page['clear']['figure']['filename'])+(' · 待改代码与目标结果' if starter else ' 运行结果示意')
    return '<figure class="clear-result visual-block"><h2>'+title+'</h2>'+review+'<div class="clear-result-body'+(' multi-input' if len(sample['input'].splitlines()) >= 3 else '')+(' has-file' if saved else '')+'">'+entry+'<div class="clear-output"><h3>屏幕上应显示</h3><pre>'+esc(sample['output'])+'</pre></div>'+saved+'</div></figure>'

def complete_exercise_figure(page):
    """题目规则默认完整显示；各次运行独立切换，不把第二组输入追加给第一次。"""
    data=page['programming']; samples=data.get('samples',[data['sample']])
    problem=page['clear']['figure'].get('statement_style')=='problem'
    starter=data.get('starter')
    offset=1 if starter else 0
    tabs=('<button type="button" data-shot-select="0" aria-pressed="true">原始代码</button>' if starter else '')+''.join('<button type="button" data-shot-select="'+str(i+offset)+'" aria-pressed="'+str(i==0 and not starter).lower()+'">第'+str(i+1)+('次复测' if starter else '次运行')+'</button>' for i in range(len(samples)))
    if problem:
        tabs=('<button type="button" data-shot-select="0" aria-pressed="true">原始代码</button>' if starter else '')+''.join('<button type="button" data-shot-select="'+str(i+offset)+'" aria-pressed="'+str(i==0 and not starter).lower()+'">'+('复测' if starter else '示例')+str(i+1)+'</button>' for i in range(len(samples)))
    frames=['<div data-shot-frame="0"><div class="review-code"><h3>先原样运行，保存报错，再修改</h3><pre>'+esc(starter)+'</pre></div></div>'] if starter else []
    for i,sample in enumerate(samples):
        entry=('<div class="clear-input"><h3>'+('输入（每项一行）' if problem else '依次输入，每行后按回车')+'</h3><pre>'+esc(sample['input'])+'</pre></div>') if sample['input'] else ''
        saved=''.join('<div class="clear-file-output"><h3>'+esc(name)+' 中应保存</h3>'+('<p>与本次屏幕输出逐行相同。</p>' if content==sample['output'] else '<pre>'+esc(content)+'</pre>')+'</div>' for name,content in sample.get('files',{}).items())
        # 文件目标已在题面和本次示例解释说明；屏幕与文件完全相同时避免重复占位。
        if problem and data.get('explanations') and sample.get('files') and all(content==sample['output'] for content in sample['files'].values()):
            saved=''
        explanation=('<div class="exercise-explanation"><h3>为什么得到这个结果</h3><p>'+emphasize(data['explanations'][i],page['clear']['figure'].get('emphasis',[]))+'</p></div>') if data.get('explanations') else ''
        frames.append('<div data-shot-frame="'+str(i+offset)+'"'+(' hidden' if i or starter else '')+'><div class="clear-result-body'+(' multi-input' if len(sample['input'].splitlines())>=3 or (problem and sample['input']) else '')+(' has-file' if saved else '')+'">'+entry+'<div class="clear-output"><h3>'+('修好后应显示' if starter else '屏幕上应显示')+'</h3><pre>'+esc(sample['output'])+'</pre></div>'+saved+'</div>'+explanation+'</div>')
    instruction='修复后，按各组数据分别重新运行。' if starter else ('每组重新运行程序，代码不变。' if len(samples)>1 else ('写好后直接运行，不需要键盘输入。' if not samples[0]['input'] else '输入完成后核对下面的结果。'))
    max_out=max(len(x['output'].splitlines()) for x in samples)
    return '<figure class="clear-result operation-gallery exercise-runs'+(' problem-examples' if problem else '')+(' long-out' if max_out>8 else '')+' visual-block"><h2>文件：'+esc(page['clear']['figure']['filename'])+'</h2><div class="shot-tabs">'+tabs+'</div><p class="exercise-run-help">'+instruction+'</p>'+''.join(frames)+'</figure>'

def screenshot_figure(data,leading_html=None):
    offset=1 if leading_html else 0
    tabs=('<button type="button" data-shot-select="0" aria-pressed="true">目标结果</button>' if leading_html else '')+''.join('<button type="button" data-shot-select="'+str(i+offset)+'" aria-pressed="'+('true' if i==0 and not offset else 'false')+'">'+esc(img['label'])+'</button>' for i,img in enumerate(data['images']))
    frames=['<div data-shot-frame="0">'+leading_html+'</div>'] if leading_html else []
    for i,img in enumerate(data['images']):
        crop=' '.join(str(v) for v in img['crop'])
        marks=''.join('<rect x="'+str(x)+'" y="'+str(y)+'" width="'+str(w)+'" height="'+str(h)+'" class="shot-mark"/>' for x,y,w,h in img.get('marks',[]))
        expected=('<div class="shot-expected"><h3>本课应显示（示意）</h3><pre>'+esc(img['expected'])+'</pre></div>') if img.get('expected') else ''
        source=('<p class="shot-source"><a href="'+esc(img['source_url'])+'" target="_blank" rel="noopener">图片来源：'+esc(img['source'])+'</a></p>') if img.get('source_url') else ''
        height=(' style="height:'+str(img['display_height'])+'px"') if img.get('display_height') else ''
        frames.append('<div class="shot-frame'+(' shot-with-expected' if img.get('expected') else '')+'" data-shot-frame="'+str(i+offset)+'"'+(' hidden' if i or offset else '')+'><a href="'+esc(img['src'])+'" target="_blank" rel="noopener" title="打开完整截图"><svg'+height+' viewBox="'+crop+'" role="img" aria-label="'+esc(img['label']+'：'+img['caption'])+'"><image href="'+esc(img['src'])+'" width="'+str(img['width'])+'" height="'+str(img['height'])+'"/>'+marks+'</svg></a><p class="shot-caption">'+esc(img['caption'])+'</p>'+expected+source+'</div>')
    credit='' if all(img.get('source_url') for img in data['images']) else '<figcaption><a href="'+esc(data['source_url'])+'" target="_blank" rel="noopener">'+esc(data['source'])+'</a> · 点击图片看完整原图</figcaption>'
    return '<figure class="operation-gallery visual-block"><div class="shot-tabs">'+tabs+'</div>'+''.join(frames)+credit+'</figure>'

def render(page):
    d=page['clear'];typ=page['type'];points='<ul class="clear-points">'+''.join('<li>'+emphasize(x,d['figure'].get('emphasis',[]))+'</li>' for x in d['points'])+'</ul>'
    steps='<ol class="clear-operation-list">'+''.join('<li>'+esc(x)+'</li>' for x in d['steps'])+'</ol>'
    if d['figure']['kind']=='lesson':
        f=d['figure']
        table='<table class="lesson-table"><thead><tr>'+''.join('<th>'+esc(x)+'</th>' for x in f['headers'])+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+esc(x)+'</td>' for x in row)+'</tr>' for row in f['rows'])+'</tbody></table>'
        code=('<div class="lesson-code">'+code_block(page['code'])+'</div>') if page['code'] else ''
        note='<p class="lesson-note">'+esc(f.get('note',''))+'</p>' if f.get('note') else ''
        return '<div class="lesson-board">'+points+'<div class="lesson-evidence'+(' with-code' if code else '')+'">'+code+table+'</div>'+note+'</div>','clear-lesson'
    if d['figure']['kind']=='screenshots' and typ=='example':
        if d['figure'].get('teaching'):
            content='<div class="clear-explanation teaching-explanation">'+points+'</div><p class="teaching-run">'+esc(' '.join(d['steps']))+'</p>'+screenshot_figure(d['figure'])
        else:
            content='<div class="clear-explanation">'+points+'</div><div class="clear-operations"><h2>操作步骤</h2>'+steps+'</div>'+screenshot_figure(d['figure'])
    elif d['figure']['kind']=='screenshots':
        content='<div class="operation-columns"><section>'+('<h2>操作步骤</h2>'+steps if d['steps'] else points)+'</section>'+screenshot_figure(d['figure'])+'</div>'
    elif typ=='example':
        if d['figure'].get('art'):
            art=figure(d['figure'])
            cap=d['figure'].get('caption','')
            lead=('<p class="demo-lead">'+emphasize(d.get('lead',''), d['figure'].get('emphasis',[]))+'</p>') if d.get('lead') else ''
            content=lead+'<div class="demo-art-only">'+art+'</div>'+('<p class="demo-caption">'+esc(cap)+'</p>' if cap else '')
        else:
            content='<div class="clear-explanation">'+points+'</div><div class="clear-operations"><h2>操作步骤</h2>'+steps+'</div>'+code_figure(page)
    elif d['figure']['kind']=='result':
        standards=page['programming']['checks']
        fid='fill-toggle-'+page['id']
        fill=('<div class="fill-widget"><input type="checkbox" id="'+fid+'" class="fill-toggle"><label for="'+fid+'" class="fill-btn fill-btn--open">不会写？点这里看「关键行填空」</label><label for="'+fid+'" class="fill-btn fill-btn--close">返回</label><div class="fill-panel"><pre>'+highlight_python(page['programming']['fill'])+'</pre></div></div>') if page['programming'].get('fill') else ''
        if d['figure'].get('full_prompt'):
            requirements='<ol class="exercise-requirements">'+''.join('<li>'+emphasize(line,d['figure'].get('emphasis',[]))+'</li>' for line in page['body'].splitlines() if line.strip())+'</ol>'
            problem=d['figure'].get('statement_style')=='problem'
            tier=d.get('tier','')
            badge=('<span class="tier-badge tier-'+tier+'">'+esc(tier)+'</span>') if tier else ''
            fst=d.get('first_step','').removeprefix('第一步：')
            ext=d.get('extend','').removeprefix('拓展：')
            first=('<p class="first-step"><b>第一步</b>'+emphasize(fst,d['figure'].get('emphasis',[]))+'</p>') if fst else ''
            extend=('<p class="extend-line"><b>拓展</b>'+emphasize(ext,d['figure'].get('emphasis',[]))+'</p>') if ext else ''
            content='<div class="clear-columns complete-exercise'+(' problem-statement' if problem else '')+'"><section><h2>'+('题目描述' if problem else '题目要求')+' '+badge+'</h2>'+requirements+first+fill+extend+'</section>'+exercise_figure(page)+'</div>'
        else:
            content='<div class="clear-columns"><section><h2>编程要求</h2>'+steps+'<h2 class="standard-title">完成标准</h2><ul class="clear-standards">'+''.join('<li>'+esc(x)+'</li>' for x in standards)+'</ul>'+fill+'</section>'+exercise_figure(page)+'</div>'
    elif d['figure']['kind']=='hero':
        return hero_block(page), 'clear-hero'
    else:
        if d['figure']['kind']=='code':
            rows='';lead=''
            for x in d['points']:
                if '：' in x:
                    lab,val=x.split('：',1)
                    rows+='<div class="concept-row"><dt>'+esc(lab)+'</dt><dd>'+emphasize(val,d['figure'].get('emphasis',[]))+'</dd></div>'
                else:
                    lead='<p class="concept-lead">'+emphasize(x,d['figure'].get('emphasis',[]))+'</p>'
            content='<div class="code-concept"><div class="concept-text">'+lead+'<dl class="concept-list">'+rows+'</dl></div><figure class="clear-diagram visual-block">'+figure(d['figure'])+'<figcaption>'+esc(d['figure'].get('caption',''))+'</figcaption></figure></div>'
        else:
            content='<div class="clear-columns"><section>'+('<h2>操作步骤</h2>'+steps if d['steps'] else points)+'</section><figure class="clear-diagram visual-block">'+figure(d['figure'])+'<figcaption>'+esc(d['figure'].get('caption',''))+'</figcaption></figure></div>'
    return content, ('clear-live-demo' if typ=='example' and d['figure'].get('compact') else 'clear-'+('program' if typ=='example' else 'exercise' if d['figure']['kind']=='result' else 'knowledge'))
