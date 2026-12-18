"""从四小节教师讲稿和关卡实训源生成可独立分发的 HTML 与 DOCX。"""
from base64 import b64encode
from html import escape
from pathlib import Path
import re
import sys

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor
from PIL import Image

from build_first_session import ROOT, render

SOURCES = ROOT / 'course-design/teaching-notes/S11-雾岭小队'
SHOTS = SOURCES / '配图'
DECK = ROOT / 'courseware/历史工作稿/课堂展示_第11课_雾岭小队.html'
GUIDE = ROOT / 'course-design/exercise-bank/S11-雾岭小队实训指导书.docx'
sys.path.insert(0, str(ROOT / 'course-design/exercise-bank/S11-雾岭小队'))
from engine import ROLES, SKILLS, STAGES, star_goals


def shots():
    """Keep the small, actually rendered evidence with the source for future builds."""
    SHOTS.mkdir(exist_ok=True)
    for key in ('open-board','battle','result','magic','class-start','ally-detail','enemy-hover','slot-error','first-star','formation-impact','full-party','hero-heal','cooldown-inspect','frost','iron-guard','fire-wave','arrow-default','arrow-named','boss-charge','boss-wave','boss-ready','action-order','action-axis-arrive','stage07-ready','stage08-ready','stage09-ready'):
        source = ROOT / f'.tmp/s11-party/{key}.png'
        if source.exists():
            with Image.open(source) as im:
                image = im.convert('RGB')
                if key in ('arrow-default','arrow-named','boss-charge','boss-wave','boss-ready'):
                    image = image.crop((128, 78, 850, 314))
                elif key == 'action-order':
                    image = image.crop((24, 78, 866, 503))
                elif key == 'action-axis-arrive':
                    image = image.crop((24, 78, 866, 142))
                elif key == 'first-star':
                    image = image.crop((24, 510, 866, 750))
                elif key == 'hero-heal':
                    image = image.crop((24, 300, 866, 751))
                elif key == 'cooldown-inspect':
                    image = image.crop((28, 508, 865, 749))
                elif key == 'iron-guard':
                    image = image.crop((24, 89, 866, 751))
                elif key in ('formation-impact','battle','magic','full-party','fire-wave'):
                    # Enlarge the actual playfield for projection and print.
                    image = image.crop((24, 78, 866, 503))
                elif key in ('stage07-ready','stage08-ready','stage09-ready'):
                    image = image.crop((24, 78, 866, 503))
                image.save(SHOTS/f'{key}.jpg',quality=90,optimize=True)


def lessons():
    pages = []
    for i in range(1,5):
        path = SOURCES/f'第{i}小节.md'
        total = 0
        for key, body in re.findall(r'^## 页面 (\S+)\n(.*?)(?=^## 页面 |\Z)', path.read_text(),re.S|re.M):
            def field(name):
                return re.search('^- '+name+'：(.+)$',body,re.M)[1]
            fields = re.split(r'^### (.+)\n',body,flags=re.M)
            parts = {name:value.strip() for name,value in zip(fields[1::2],fields[2::2])}
            code = parts['代码']
            code = '' if code=='无。' else code.removeprefix('```python\n').removesuffix('\n```')
            evidence = parts['运行证据'].removeprefix('```text\n').removesuffix('\n```')
            pages.append(dict(id=key,lesson=i,title=field('标题'),type=field('页型'),body=parts['上屏内容'],
                              task=parts['学生任务'],code=code,evidence=evidence))
            if i <= 2:
                pages[-1]['type_label'] = {'concept':'概念讲解', 'example':'代码讲解', 'practice':'应用练习',
                                           'summary':'代码回顾' if i == 1 else '练习验收',
                                           'intro':'定位'}[field('页型')]
            total += int(field('用时分钟'))
        assert total==45, path
    assert len({page["id"] for page in pages}) == len(pages)
    return pages


def slide_view(page):
    key = page['id']
    body = '<p class="lead">'+escape(page['body'])+'</p>'
    if 'exercise_file' in page:
        dialog_id = 'ref-'+key
        exercise = escape(page['exercise_file'])
        visual = (body+
                  f'<p class="exercise-instruction">{escape(page["task"])}</p>'
                  f'<h2 class="output-label">预期输出</h2><pre class="expected">{escape(page["evidence"])}</pre>'
                  f'<button class="ref-open" type="button" aria-haspopup="dialog" aria-controls="{dialog_id}">查看参考代码</button>'
                  f'<dialog id="{dialog_id}" aria-labelledby="title-{key}"><div class="ref-header">'
                  f'<h2 id="title-{key}">{exercise} · 参考代码</h2>'
                  '<form method="dialog"><button type="submit" autofocus>返回题目</button></form></div>'
                  f'<pre class="ref-code"><code>{escape(page["code"])}</code></pre></dialog>')
        return visual, 'question'
    lines = ''.join(f'<li>{escape(s)}</li>' for s in page['evidence'].splitlines())
    observation=f'<div class="obs"><h2>观察与核对</h2><ul>{lines}</ul></div>'
    concepts = key in ('class_object', 'attribute_method', 'initialization')
    walkthrough = key in ('class_definition', 'instance_read', 'method_call', 'alias_trace',
                          'return_trace')
    if concepts:
        definitions = []
        notes = page['evidence'].splitlines()
        output_label, output = notes[-1].split('｜', 1)
        assert output_label == '输出' and page['code'], key
        for line in notes[:-1]:
            term, meaning = line.split('｜', 1)
            definitions.append(f'<div><dt>{escape(term)}</dt><dd>{escape(meaning)}</dd></div>')
        observation = ('<div class="concept-notes"><dl class="definitions">'+''.join(definitions)+'</dl>'
                       '<div class="demo-output"><span>运行结果</span><samp>'+escape(output)+'</samp></div></div>')
    elif walkthrough:
        observation = f'<div class="obs trace"><h2>逐句读代码</h2><ul>{lines}</ul></div>'
    review_stages = {'gamecheck3': (0,1), 'gamecheck4': (2,3)}
    if key in review_stages:
        rows = []
        for index in review_stages[key]:
            _, two, three = star_goals(index)
            rows.append(f'<tr><th>{escape(STAGES[index].title)}</th><td>{escape(two)}</td><td>{escape(three)}</td></tr>')
        challenge = ('<div class="obs"><h2>升星挑战（同一场累计）</h2><table class="star-table">'
                     '<thead><tr><th>关卡</th><th>二星条件</th><th>三星条件</th></tr></thead>'
                     '<tbody>'+''.join(rows)+'</tbody></table></div>')
        observation = '<div class="pair review">'+observation+challenge+'</div>'
    if key in ('gate','wind'):
        if key=='gate':
            label='第一回合 · 猎人的一次伤害'
            pairs=[('普攻',3,7),('瞄准射击',7,7)]
        else:
            label='战士 · 第二次受击后的生命'
            pairs=[('未佩戴',0,24),('铁徽',4,24)]
        bars=''.join(f'<div class="metric"><span>{name}</span><i><b style="width:{100*v/maxv:.1f}%"></b></i><strong>{v} 点</strong></div>' for name,v,maxv in pairs)
        observation=f'<div class="pair data"><div><h2>{label}</h2>{bars}</div>{observation}</div>'
    def code_html(text):
        return '<pre class="code">'+escape(text)+'</pre>'

    pict = {'first':'first-star','inspect':'slot-error',
            'formation':'formation-impact','gear':'iron-guard'}.get(key)
    if key == 'why_class':
        dict_part, class_part = page['code'].split('\n# ===== 类版 =====\n', 1)
        visual = ('<div class="pair compare">'
                  '<div class="cmp"><h2>字典版</h2>'+code_html(dict_part.strip())+'</div>'
                  '<div class="cmp"><h2>类版</h2>'+code_html(class_part.strip())+'</div></div>'
                  '<div class="demo-output"><span>运行结果</span><samp>两个版本各打印一行 5</samp></div>')
    elif key == 'g3map' and (SHOTS/'open-board.jpg').exists() and (SHOTS/'ally-detail.jpg').exists():
        before = b64encode((SHOTS/'open-board.jpg').read_bytes()).decode()
        after = b64encode((SHOTS/'ally-detail.jpg').read_bytes()).decode()
        visual = ('<div class="pair screenshot"><div class="operation-gallery">'
                  '<div class="shot-tabs">'
                  '<button type="button" data-shot-select="0" aria-pressed="true">加载前</button>'
                  '<button type="button" data-shot-select="1" aria-pressed="false">加载成功</button></div>'
                  f'<figure class="shot-frame" data-shot-frame="0"><img src="data:image/jpeg;base64,{before}" alt="加载队伍前的游戏界面，右侧日志等待队伍">'
                  '<figcaption>加载前：日志显示等待加载队伍。</figcaption></figure>'
                  f'<figure class="shot-frame" data-shot-frame="1" hidden><img src="data:image/jpeg;base64,{after}" alt="加载队伍成功，日志显示队伍已加载">'
                  '<figcaption>加载成功：日志显示「队伍已加载」，1 名队员已就位。</figcaption></figure>'
                  '</div>'+observation+'</div>')
    elif key == 'alias_trace' and page['code']:
        visual = ('<div class="pair code-reading"><div>'+code_html(page['code'])+
                  '<div class="ref-diagram" aria-label="两个变量分别指向两个实例">'
                  '<div class="ref-row"><span class="ref-var">a、other</span><i>→</i>'
                  '<span class="ref-obj hot">实例 1：other.increase(3) 把它的 value 从 2 改成 5</span></div>'
                  '<div class="ref-row"><span class="ref-var">b</span><i>→</i>'
                  '<span class="ref-obj">实例 2：没有被调用，value 仍是 2</span></div></div>'
                  '<p class="ref-note">other = a 让两个名字指向同一个实例；改动一次，两个名字都能读到。</p></div>'
                  +observation+'</div>')
    elif key == 'method' and page['code'] and (SHOTS/'cooldown-inspect.jpg').exists():
        data=b64encode((SHOTS/'cooldown-inspect.jpg').read_bytes()).decode()
        visual = ('<div class="pair stack-shot"><div class="stack">'+code_html(page['code'])+
                  f'<img class="shot-small" src="data:image/jpeg;base64,{data}" alt="猎人卡显示瞄准射击可用，冷却 1 回合"></div>'
                  +observation+'</div>')
    elif page['code']:
        code = code_html(page['code'])
        if key == 'class_object':
            code = ('<div>'+code+'<div class="instance-map" aria-label="两个变量分别指向两个实例">'
                    '<span>a → 第一个实例</span><span>b → 第二个实例</span></div></div>')
        layout = 'pair concept-demo' if concepts else ('pair code-reading' if walkthrough else 'pair')
        visual = f'<div class="{layout}">'+code+observation+'</div>'
    elif pict and (SHOTS/f'{pict}.jpg').exists():
        data=b64encode((SHOTS/f'{pict}.jpg').read_bytes()).decode()
        layout = 'pair screenshot heal-shot' if key == 'challenge' else 'pair screenshot'
        visual = f'<div class="{layout}"><img src="data:image/jpeg;base64,{data}" alt="雾岭小队游戏实拍">{observation}</div>'
    else:
        visual=observation
    questions = {
        'first': '木偶有 12 血。猎人每箭打 5 点，两箭后木偶还剩多少血？',
        'gate': '第一轮已用瞄准射击。第二轮和第三轮各会用什么？分别打几点？',
        'wind': '同一名战士受到两次攻击。谁能活到第三轮：没戴铁徽的，还是戴了的？',
    }
    if key in questions:
        hidden_panel = observation if key == 'gate' else visual
        code_prefix = code_html(page['code']) if key == 'gate' and page['code'] else ''
        visual = (code_prefix+
                  f'<div class="forecast"><button type="button" aria-expanded="false" aria-controls="answer-{key}">展开战报核对</button>'
                  f'<p class="prediction">{escape(questions[key])}</p>'
                  f'<div id="answer-{key}" hidden>{hidden_panel}</div></div>')
    label = '想一想' if key == 'why_class' else ('读到这里' if key == 'return_trace' else '现在动手')
    return body+visual+f'<div class="action"><strong>{label}</strong><p>'+escape(page['task'])+'</p></div>', 'classroom'


def teacher_deck():
    css = """
    .slide{background:#f9f7f0;color:#213431}header{color:#46665f}.lead{margin:12px 0 22px;line-height:1.45}
    .pair.concept-demo{grid-template-columns:1fr 1.22fr;align-items:start}.concept-demo .code{font-size:25px;line-height:1.34}
    .definitions{margin:0}
    .definitions>div{display:grid;grid-template-columns:108px 1fr;gap:10px;align-items:baseline;padding:10px 0;border-top:1px solid #bccbc0}
    .definitions dt{font-size:21px;line-height:1.25;font-weight:650;color:#255546}
    .definitions dd{margin:0;font-size:24px;line-height:1.32}
    .demo-output{display:flex;gap:18px;align-items:baseline;padding:10px 15px;background:#e5eee3}
    .demo-output span{font-size:18px;color:#345348}.demo-output samp{font-size:25px;font-weight:600}
    .instance-map{display:flex;gap:20px;margin-top:10px}
    .instance-map span{border-bottom:2px solid #98ad9e;padding:4px;font-size:20px}
    .code-reading .code{font-size:24px;line-height:1.33}.trace li{padding:7px 0}
    .pair{display:grid;grid-template-columns:1.14fr 1fr;gap:34px;align-items:center}
    .code{background:#1d3534;color:#fff2ce;padding:18px;font-size:21px;white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.4}
    .review{grid-template-columns:0.85fr 1.15fr}.star-table{width:100%;border-collapse:collapse;font-size:19px;line-height:1.4;text-align:left}.star-table th,.star-table td{padding:10px 6px;border-bottom:1px solid #c2ccc5}.star-table th:first-child{min-width:4.6em}
    .metric{display:flex;gap:14px;align-items:center;margin:24px 0;font-size:24px}.metric span{min-width:90px}
    .metric i{display:block;flex:1;height:18px;background:#dddcd2}.metric b{display:block;background:#477566;height:100%}
    .data{background:white;padding:24px}.data h2{font-size:20px;color:#34685f}.data .obs li{font-size:23px}
    .screenshot{grid-template-columns:1.6fr 1fr}.screenshot img{display:block;max-width:100%;max-height:326px;object-fit:contain}
    .heal-shot{grid-template-columns:1.48fr 1fr}.heal-shot img{margin:auto}.obs h2{color:#34685f;font-size:21px}.obs ul{list-style:none;margin:0;padding:0}
    .obs li{font-size:25px;padding:12px 0;line-height:1.45;border-bottom:1px solid #c2ccc5}
    .action{display:flex;gap:20px;align-items:flex-start;margin-top:25px;padding:16px 20px;background:#e9eee3}
    .action strong{color:#345348;font-size:18px;white-space:nowrap;line-height:1.8}.action p{font-size:24px;margin:0}
    """
    css += """
    .layout-question .lead{font-size:31px;line-height:1.4;margin:20px 0}
    .exercise-instruction{font-size:23px;margin:10px 0 20px}
    .output-label{color:#345348;font-size:19px;margin-bottom:8px}
    .expected{background:#e8eee5;padding:14px 22px;border-left:4px solid #587963;line-height:1.4;font-size:25px}
    .ref-open,.ref-header button{font:inherit;font-size:20px;padding:8px 16px;border:1px solid #668d7d;border-radius:5px;background:#fff;color:#204c43;cursor:pointer}
    .ref-open{margin-top:18px}
    dialog{width:min(900px,89vw);max-height:87vh;padding:0;border:1px solid #71847b;border-radius:9px;background:#fff;color:#213431}
    dialog::backdrop{background:rgb(17 34 28 / 65%)}
    .ref-header{display:flex;align-items:center;justify-content:space-between;padding:12px 18px;gap:12px;background:#edf2e9}
    .ref-header h2{margin:0;font-size:21px}.ref-code{margin:0;padding:16px 22px;max-height:65vh;overflow:auto;font:22px/1.35 ui-monospace,monospace;white-space:pre}
    @media print{.ref-open,dialog{display:none!important}}
    .forecast button{font:inherit;font-size:19px;padding:5px 15px;color:#204c43;background:#eef4ed;
      border:1px solid #668d7d;border-radius:4px;cursor:pointer;margin:0 0 8px}
    .prediction{margin:12px 0;padding:30px 24px;background:#e6efe8;font-size:30px;line-height:1.5}
    .forecast .screenshot img{max-height:286px}
    .borrow-output{padding:14px 18px;background:#e6efe8;color:#244238;font-size:23px;line-height:1.45}
    #g3map .screenshot img{max-height:255px}
    #g3map .operation-gallery .shot-frame img{max-height:200px}
    .pair.compare{grid-template-columns:1fr 1fr;align-items:start;gap:18px}
    .cmp h2{color:#34685f;font-size:20px;margin:0 0 8px}
    .compare .code{font-size:18px;line-height:1.3;padding:12px 14px}
    .stack{display:grid;gap:14px;align-content:start}
    .stack-shot{grid-template-columns:1.05fr 1fr}
    .stack-shot .code{font-size:20px}
    .shot-small{display:block;max-width:100%;max-height:186px;object-fit:contain;margin:0 auto}
    .ref-diagram{display:grid;gap:8px;margin-top:12px}
    #alias_trace .code{font-size:20px;line-height:1.35;padding:14px 16px}
    .ref-row{display:flex;gap:12px;align-items:center}
    .ref-var{min-width:92px;text-align:right;font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:22px;font-weight:600;color:#255546}
    .ref-row i{font-style:normal;font-size:22px;color:#46665f}
    .ref-obj{flex:1;padding:7px 12px;background:#fff;border:1px solid #bccbc0;border-radius:8px;font-size:19px;line-height:1.3}
    .ref-obj.hot{border-color:#477566;background:#e5eee3}
    .ref-note{margin:8px 0 0;font-size:18px;color:#46665f}
    @media print{.forecast button,.prediction{display:none}.forecast>[hidden]:not(.prediction){display:block!important}}
    """
    pages = lessons()
    exercises = [page for page in pages if page['id'] in ('reader_create','reader_alias','reader_books','console_choose')]
    records = list(lab_records('纯代码实训.md'))
    assert len(exercises) == len(records) == 4
    for page, (_, fields, _) in zip(exercises, records):
        page['exercise_file'] = fields['文件']
        assert page['code'] and page['evidence'] == fields['验收条件'], page['id']
    html = render(pages,'local-party-notes','第十一讲 · 类与对象',page_view=slide_view)
    shared=ROOT/'assets/courseware'
    html=html.replace('<link rel="stylesheet" href="../../assets/courseware/classroom.css">','<style>'+ (shared/'classroom.css').read_text()+css+'</style>')
    html=html.replace('<script src="../../assets/courseware/classroom.js"></script>','<script>'+ (shared/'classroom.js').read_text()+'</script>')
    forecast_js = """
document.querySelectorAll('.ref-open').forEach(button => {
  const dialog = document.getElementById(button.getAttribute('aria-controls'));
  button.addEventListener('click', () => dialog.showModal());
  dialog.addEventListener('keydown', event => event.stopPropagation());
});
document.querySelectorAll('.forecast button').forEach(button => {
  button.addEventListener('click', () => {
    const panel = document.getElementById(button.getAttribute('aria-controls'));
    panel.hidden = !panel.hidden;
    button.nextElementSibling.hidden = !panel.hidden;
    button.setAttribute('aria-expanded', String(!panel.hidden));
    button.dataset.label ||= button.textContent;
    button.textContent = panel.hidden ? button.dataset.label : '收起结果';
  });
});
"""
    DECK.write_text(html.replace('</body>', '<script>'+forecast_js+'</script></body>'))


def lab_records(filename):
    sections=re.split(r'^## (.+)\n',(SOURCES/filename).read_text(),flags=re.M)
    for title,body in zip(sections[1::2],sections[2::2]):
        fields={}
        rows=[]
        for line in body.strip().splitlines():
            if line.startswith('|'):
                row = [value.strip().replace(r"\n","\n") for value in line.strip('|').split('|')]
                if not all(re.fullmatch(r':?-{3,}:?', value) for value in row):
                    rows.append(row)
            elif '：' in line:
                name,value=line.split('：',1)
                fields[name]=value.replace(r"\n","\n")
        yield title, fields, rows


def configure(doc):
    sec=doc.sections[0]
    sec.page_width,sec.page_height=Cm(21),Cm(29.7)
    sec.left_margin=sec.right_margin=Cm(1.9)
    sec.top_margin=Cm(1.65);sec.bottom_margin=Cm(1.65)
    sec.footer_distance=Cm(.65)
    for name,size,bold in [('Normal',12,False),('Title',30,True),('Heading 1',24,True),('Heading 2',15,True),('Caption',10,False),
                           ('Code',12,False),('Lab cell',11,False)]:
        st=doc.styles[name] if name in doc.styles else doc.styles.add_style(name,WD_STYLE_TYPE.PARAGRAPH)
        st.font.name='Menlo' if name=='Code' else 'Arial'
        st.font.size=Pt(size);st.font.bold=bold;st.font.italic=False
        st.font.color.rgb=RGBColor.from_string('000000')
        st.font.underline=False
        props=st.element.get_or_add_pPr()
        border=props.find(qn('w:pBdr'))
        if border is not None:
            props.remove(border)
        fonts=st.element.get_or_add_rPr().rFonts
        for theme in ('asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme'):
            fonts.attrib.pop(qn('w:'+theme),None)
        fonts.set(qn('w:eastAsia'),'PingFang SC')
        st.paragraph_format.line_spacing=Pt({'Normal':17.3,'Title':39,'Heading 1':33,'Heading 2':21,'Caption':14,'Code':17,'Lab cell':15.4}[name])
        st.paragraph_format.space_after=Pt(5 if name!='Lab cell' else 3)
        if name.startswith('Heading'):
            st.paragraph_format.keep_with_next=True
            st.paragraph_format.space_before=Pt(8)
    footer=sec.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.RIGHT
    footer.add_run('类与对象  ·  实训指导书     ').font.size=Pt(9)
    fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');footer._p.append(fld)
    doc.core_properties.title='类与对象实训指导书'


def table(doc,rows,widths):
    t=doc.add_table(rows=0,cols=len(widths));t.alignment=WD_TABLE_ALIGNMENT.CENTER
    t.autofit=False
    for col,width in zip(t.columns,widths):col.width=Cm(width)
    borders=OxmlElement('w:tblBorders')
    for edge in ('top','bottom','left','right','insideH','insideV'):
        mark=OxmlElement('w:'+edge);mark.set(qn('w:val'),'single');mark.set(qn('w:sz'),'4');mark.set(qn('w:color'),'D9D9D9');borders.append(mark)
    t._tbl.tblPr.append(borders)
    for index,row in enumerate(rows):
        r=t.add_row();trpr=r._tr.get_or_add_trPr();trpr.append(OxmlElement('w:cantSplit'))
        if index==0:trpr.append(OxmlElement('w:tblHeader'))
        for cell,value,width in zip(r.cells,row,widths):
            cell.width=Cm(width);cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            p=cell.paragraphs[0];p.style='Lab cell';p.paragraph_format.space_before=Pt(4)
            run=p.add_run(value);run.bold=index==0
            if index==0:
                bg=OxmlElement('w:shd');bg.set(qn('w:fill'),'E5EDE6');cell._tc.get_or_add_tcPr().append(bg)
    return t


def mark_section(paragraph, name, number):
    start = OxmlElement('w:bookmarkStart')
    start.set(qn('w:id'), str(number))
    start.set(qn('w:name'), name)
    end = OxmlElement('w:bookmarkEnd')
    end.set(qn('w:id'), str(number))
    paragraph._p.insert_element_before(start, 'w:r')
    paragraph._p.append(end)


def section_link(paragraph, text, target):
    link = OxmlElement('w:hyperlink')
    link.set(qn('w:anchor'), target)
    run = paragraph.add_run(text)
    run.underline = True
    run.font.color.rgb = RGBColor.from_string('245C50')
    link.append(run._r)
    paragraph._p.append(link)


def guide():
    doc=Document();configure(doc)
    p=doc.add_paragraph
    def heading(text):doc.add_heading(text,level=2)
    def newpage(title):
        head=doc.add_heading(title,level=1)
        head.paragraph_format.page_break_before=True
        return head
    def pic(key,width,caption):
        path=SHOTS/f'{key}.jpg'
        if path.exists():
            par=p();par.alignment=WD_ALIGN_PARAGRAPH.CENTER
            par.paragraph_format.line_spacing=1.0
            shape=par.add_run().add_picture(str(path),width=Inches(width))
            shape._inline.docPr.set('descr',caption)
            par.paragraph_format.keep_with_next=True;p(caption,'Caption')
    def write_example(example):
        block = []
        for line in example.splitlines():
            if (not line.strip() or line.startswith((' ', '#', 'class ', 'def ', 'if ', 'return ', 'from ', 'for '))
                    or re.match(r'^[a-zA-Z_]\w*(?:\.\w+)*(?:\s*=|\()',line)):
                block.append(line)
                continue
            if block:
                p('\n'.join(block).rstrip(), 'Code')
                block.clear()
            p(line)
        if block:
            p('\n'.join(block).rstrip(), 'Code')

    code_labs = list(lab_records('纯代码实训.md'))
    labs = list(lab_records('关卡实训.md'))
    extras = list(lab_records('加练.md'))
    assert len(code_labs) == 4 and len(labs) == len(STAGES) and len(extras) == 4
    doc.add_heading('类与对象｜课堂实训指导书',level=0)
    heading('什么时候打开这本指导书')
    p('先跟教师课件在 counter.py 里逐页抄写并运行计数器代码，认识类、对象、属性和方法。课件出现“练习 A”时，按下表打开文件，开始独立编程。')
    heading('前置准备')
    table(doc,[
        ('在电脑上做什么','完成后看哪里'),
        ('解压资料包，打开「学生工程」。','找到练习 A、B、C、D 四个独立的 .py 文件。'),
        ('按题目只打开对应的文件，写好后右击「运行」。','将运行结果与题目核对。需要对照完整写法时，点击课件该题的「查看参考代码」。'),
    ],(9.5,7.7))
    heading('课堂顺序')
    schedule = table(doc,[('小节','动手做什么','练习入口'),
               ('1','在 counter.py 里跟着投影逐页抄写、运行计数器代码，认识类与实例。','教师课件'),
               ('2','先读返回值的代码，再完成办证、补办、登记和限借四道独立题。',''),
               ('3','项目练习一：把创建对象、读取属性的写法用到新的情境。',''),
               ('4','项目练习二：修改实例方法，观察同一个对象在两种条件下的表现。','')],(1.5,11.1,4.6))
    links = [[],[('练习 A','code1'),('练习 B','code2'),('练习 C','code3'),('练习 D','code4')],
             [('项目入门','launch'),('实验 1','lab1'),('实验 2','lab2')],[('实验 3','lab3'),('实验 4','lab4')]]
    for i, destinations in enumerate(links,1):
        line = schedule.cell(i,2).paragraphs[0]
        for label,target in destinations:
            section_link(line,label,target)
            line.add_run('  ')
    p('前两小节只需 Python。四道题都能单独运行，可以从任意一题开始。第三小节开始时，再翻到“项目入门”。')
    for n,(title,fields,_) in enumerate(code_labs,1):
        head = newpage(title) if n % 2 else doc.add_heading(title,level=1)
        mark_section(head, f'code{n}', 20+n)
        p(fields['任务描述'])
        p('打开　'+fields['文件'],'Caption')
        heading('预期输出')
        p(fields['验收条件'],'Code')
    mark_section(newpage('项目练习　让第一个角色出现在游戏里'), 'launch', 30)
    p('《雾岭小队》是一款自动战斗游戏。你负责用代码创建角色，把他们放进位置；点「出战」后，他们会自动行动。先试着让一名猎人出现在空位上。')
    table(doc,[('做什么','看哪里'),
               ('1. 在同一个学生工程里找到 heroes.py、stage01.py 和 play.py。','三个文件分别负责定义角色、安排第一关的队伍、打开游戏窗口。'),
               ('2. 在 PyCharm 底部打开项目终端，输入并执行：\npython -m pip install -r requirements.txt','看到 Successfully installed 或 Requirement already satisfied。'),
               ('3. 右击 play.py，选「运行」。','游戏窗口显示第 1 关「雾口报到」，可以看到「加载队伍」按钮。'),
               ('4. 保持游戏窗口打开，回到 PyCharm 双击 stage01.py。','在 build_team() 末尾能找到六个 None，每个代表一个空位。接下来按实验 1 定义 Hero、创建一名队员并把他放进名单。')],(9.7,7.5))
    heading('按什么顺序练')
    for start,stop,label in ((1,2,'本节必做'),(3,4,'第四小节必做'),(5,6,'进阶选做'),(7,len(STAGES),'后续挑战')):
        line=p(label+'　')
        for n in range(start,stop+1):
            section_link(line,f'第 {n} 关',f'lab{n}')
            line.add_run('　')
    p('顶部行动轴上的头像向右移动。头像到达右端时出招，动作结束后回到左端。角色倒下时，其头像退出行动轴。')
    pic('action-axis-arrive', 6.2, '出手时，角色的头像停在行动轴右端。')
    p('所有关卡可自由挑战；星级条件按同一场累计，重打只升不降。第 7、8 关是小怪战，第 9 关是 Boss 战。')
    extra_after = {2:(1,),4:(2,3),6:(4,)}
    for n,(title,fields,rows) in enumerate(labs,1):
        mark_section(newpage(title), f'lab{n}', n)
        line=p('打开文件　'+fields['文件']+'　　', 'Caption')
        section_link(line, '查看本实验的提示', f'hint{n}')
        p(fields['任务描述'])
        heading('开始前')
        p(fields['前置准备'])
        heading('详细步骤')
        table(doc,rows,(10.1,7.1))
        heading('完成后检查')
        p(fields['验收条件'])
        one, two, three = star_goals(n-1)
        p(f"一星　{one}\n二星　{two}。\n三星　{three}。")
        heading('再试一次')
        p(fields['独立复测'])
        p('提交　'+fields['提交'])
        if n in extra_after:
            line=p()
            for extra in extra_after[n]:
                section_link(line,extras[extra-1][0], f'extra{extra}')
                line.add_run('　')
        if n == 4:
            p('完成本关后，按自己的进度选做加练或继续第 5–9 关。','Caption')
    for number,(title,fields,rows) in enumerate(extras,1):
        mark_section(newpage(title), f'extra{number}', 12+number)
        p('打开文件　'+fields['文件'],'Caption')
        p(fields['任务'])
        table(doc, rows,(9.7,7.5))
        heading('完成后检查')
        p(fields['完成后'])
        heading('需要提示时再看')
        p(fields['提示'])
        if fields.get('再试一次'):
            heading('还可以试什么')
            p(fields['再试一次'])
        if number == 4:
            examples = table(doc,[('只写动作 · 命中前排','加上目标 · 命中后排')],(8.6,8.6))
            cells = examples.add_row().cells
            for cell,shot in zip(cells,('arrow-default','arrow-named')):
                paragraph = cell.paragraphs[0]
                paragraph.paragraph_format.line_spacing = 1.0
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                shape = paragraph.add_run().add_picture(str(SHOTS/f'{shot}.jpg'),width=Inches(2.7))
                shape._inline.docPr.set('descr','第六关猎人首箭的目标和敌方当前生命')
        if number == 1:
            pic('first-star',5.5,'16 血、5 攻的猎人用了 3 回合。左栏写二星要求，右栏给出这次的实际用时。')
        p('提交　'+fields['提交'])
    pictures = [('slot-error', '第一关：猎人用了 30 点，超过上限 26 点。右侧日志显示要改哪个文件和哪一行。'),
                ('formation-impact', '第二关：战士站在前排 [0]。挨了第一下后剩 12/24，猎人仍是 12/12。'),
                ('cooldown-inspect','第三关：点猎人，看技能行。CD 1 表示下次轮到猎人时，还不能再放这招。'),
                ('iron-guard','第四关：战士戴上铁徽后，石像第二次打中他时，他的生命从 14 降到 4。'),('magic','第五关：在战报中找到法师的第一击，核对实际招式和伤害。'),
                ('boss-ready','第六关：点击山巅领主，查看蓄力、雷震、普攻的循环和本次、下次行动。'),
                ('stage07-ready','第七关前排是苔甲卫，后排荧灯蛾会给受伤同伴回血。'),
                ('stage08-ready','第八关雷鼓兽蓄力后打全队，石翼鸦优先攻击后排。'),
                ('stage09-ready','第九关引雷术士从存活队员中随机选一人，铜面护卫站在前排。')]
    for n,(title,fields,_) in enumerate(labs,1):
        mark_section(newpage(f'实验 {n} 提示'), f'hint{n}', n+40)
        heading('先查哪里')
        p(fields['定位提示'])
        heading('检查这段代码')
        p(fields['思路提示'])
        heading('写法示例')
        write_example(fields['写法提示'])
        key,caption=pictures[n-1]
        pic(key,5.15 if n in (1,4) else 5.7,caption)
        line=p()
        section_link(line,'返回'+title, f'lab{n}')
    newpage('游戏规则速查')
    heading('职业、配点和技能')
    p('生命和攻击都填正整数。1 点生命占 1 点预算，1 点攻击占 2 点预算。例如猎人填 12 血、7 攻，正好用完 26 点。')
    rows=[('职业','预算','可上场','可用 equip 装备的技能')]
    for name,role in sorted(ROLES.items(),key=lambda pair:pair[1].unlock):
        skills = '、'.join(title if spec.unlock == role.unlock else f'{title}（第 {spec.unlock} 关）'
                          for title,spec in SKILLS.items() if spec.role == name)
        rows.append((name,str(role.budget),f'第 {role.unlock} 关',skills))
    table(doc,rows,(2.1,1.55,2.55,11.0))
    p('第 2 关起，猎人可以装备短弓，出手伤害加 1；每人可带一瓶治疗药水，为一名伤员最多回 6 血。第 4 关起全队可戴一件饰品。')
    heading('Boss 的行动与预告')
    p('山巅领主先蓄力，再雷震攻击全体，随后普通攻击前排。引雷术士从存活队员中随机选一人。点击敌方卡片可查行动与选目标规则。')
    heading('怎么选动作和目标')
    p('默认攻击最靠前的存活敌人，单体治疗选生命比例最低的伤员。远程可在结果字典中用“目标”填卡片上的名字。群体治疗只填“动作”。')
    table(doc,[('在代码里写','读到的内容'),
               ('state["我方"]、state["敌方"]','各有六格。空格是 None；有人时查看 .name、.row、.hp、.max_hp。倒下的角色仍在格中，生命为 0。'),
               ('state["可用技能"]、state["可用物品"]','这名英雄这次能用的招式和物品。普攻随时可用。'),
               ('state["回合"]、state["受伤人数"]','当前回合和我方存活、生命未满的人数。'),
               ('state["技能冷却"]','这名英雄各项技能还须等几次出手。')],(6.4,10.8))
    p('修改当前关的文件后，保存并点「加载队伍」。卡片有红叉时，按右侧的文件名、行号和原因修改。')
    doc.save(GUIDE)


if __name__=='__main__':
    shots()
    teacher_deck()
    guide()
    print(DECK,GUIDE,sep='\n')
