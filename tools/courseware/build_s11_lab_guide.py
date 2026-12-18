from pathlib import Path
from io import BytesIO
import json
from PIL import Image
import re
from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.shared import Cm, Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[2]
FIG = ROOT / 'assets/courseware/s11-dive/实训指导书'
OUT = ROOT / 'course-design/exercise-bank/S11-深海寻宝Pygame实训指导书.docx'
DOC = Document()
SEC = DOC.sections[0]
SEC.page_width, SEC.page_height = Cm(21), Cm(29.7)
SEC.top_margin, SEC.bottom_margin = Cm(1.66), Cm(1.7)
SEC.left_margin = SEC.right_margin = Cm(1.78)
SEC.footer_distance = Cm(0.74)

BLACK = '000000'
INK = '19272E'
MUTED = '4A5860'
TEAL = '14505B'
BORDER = 'D9D9D9'
CJK = 'PingFang SC'
LATIN = 'Arial'
MONO = 'Menlo'


def rgb(value):
    return RGBColor.from_string(value)


def font(style, size, color=INK, bold=False, latin=LATIN):
    style.font.name, style.font.size = latin, Pt(size)
    style.font.color.rgb, style.font.bold = rgb(color), bold
    fonts = style.element.get_or_add_rPr().rFonts
    for themed in ('asciiTheme', 'hAnsiTheme', 'eastAsiaTheme', 'cstheme'):
        fonts.attrib.pop(qn('w:' + themed), None)
    for attribute, value in (('ascii', latin), ('hAnsi', latin), ('eastAsia', CJK), ('cs', latin)):
        fonts.set(qn('w:' + attribute), value)


def paragraph_style(name, size, *, before=0, after=5, line=16.1, color=INK, bold=False, latin=LATIN):
    styles = DOC.styles
    style = styles[name] if name in styles else styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
    style.base_style = styles['Normal'] if name != 'Normal' else None
    font(style, size, color, bold, latin)
    pf = style.paragraph_format
    pf.space_before, pf.space_after, pf.line_spacing = Pt(before), Pt(after), Pt(line)
    return style


normal = paragraph_style('Normal', 11, after=6, line=16.3)
normal.paragraph_format.widow_control = True
title = paragraph_style('Title', 31, after=8, line=41, color=BLACK, bold=True)
for n, size in ((1, 24), (2, 13.2)):
    heading = paragraph_style(f'Heading {n}', size, before=0 if n == 1 else 9,
                              after=5, line=30 if n == 1 else 18, color=BLACK, bold=True)
    heading.paragraph_format.keep_with_next = True
    heading.paragraph_format.page_break_before = n == 1
paragraph_style('Lab subtitle', 13, after=11, line=18, color=BLACK)
paragraph_style('Lab meta', 10.4, after=7, color=MUTED)
paragraph_style('Lab step', 11, after=6).paragraph_format.keep_together = True
paragraph_style('Lab check', 10.8, after=3).paragraph_format.keep_together = True
paragraph_style('Lab code', 10.0, before=1, after=7, line=13.7, latin=MONO).paragraph_format.keep_together = True
paragraph_style('Lab cell', 10.2, after=0, line=14.2)
paragraph_style('Lab caption', 9.2, before=3, after=9, line=13, color=MUTED)
figure_style = paragraph_style('Lab figure', 10, before=4, after=0).paragraph_format
figure_style.line_spacing = 1.0
figure_style.keep_with_next = True
paragraph_style('Lab footer', 9, after=0, color=MUTED)

for name in ('Title', 'Heading 1', 'Heading 2'):
    properties = DOC.styles[name].element.get_or_add_pPr()
    border = properties.find(qn('w:pBdr'))
    if border is not None:
        properties.remove(border)

DOC.core_properties.title = '深海寻宝 Pygame 实训指导书'
DOC.core_properties.subject = 'Python 编程基础 第 11 讲 类与对象'
DOC.core_properties.author = 'Python 编程基础'
DOC.core_properties.keywords = '类与对象 Pygame PyCharm 实训'
footer = SEC.footer.paragraphs[0]
footer.style = 'Lab footer'
footer.paragraph_format.tab_stops.add_tab_stop(Cm(17.44), WD_TAB_ALIGNMENT.RIGHT)
footer.add_run('Python 编程基础  ·  第 11 讲')
footer.add_run('\t')
f = OxmlElement('w:fldSimple')
f.set(qn('w:instr'), 'PAGE')
footer._p.append(f)


def rich(p, content, *, bold=False):
    for i, item in enumerate(re.split(r'`([^`]+)`', content)):
        if not item:
            continue
        run = p.add_run(item)
        if bold:
            run.bold = True
        if i % 2:
            run.font.name = MONO
            run._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'), CJK)
            run.font.size = Pt(10.15)
            run.font.color.rgb = rgb(TEAL)
    return p


def para(value, style='Normal'):
    return rich(DOC.add_paragraph(style=style), value)


def heading(value):
    DOC.add_heading(value, level=2)


def lead(label, value):
    p = DOC.add_paragraph()
    rich(p, label + '  ', bold=True)
    rich(p, value)
    return p


def task(code, name, kind='必做'):
    DOC.add_heading(f'{code} {name}', level=1)
    para(f'{kind}  ·  提交 `{code.lower().replace("-", "_")}.py`', 'Lab meta')


def checks(items):
    heading('验收条件')
    for item in items:
        para('□  ' + item, 'Lab check')


def steps(items, label='操作步骤'):
    heading(label)
    for i, (verb, detail) in enumerate(items, 1):
        p = DOC.add_paragraph(style='Lab step')
        p.paragraph_format.left_indent = Cm(0.57)
        p.paragraph_format.first_line_indent = Cm(-0.57)
        p.paragraph_format.tab_stops.add_tab_stop(Cm(0.57))
        p.add_run(f'{i}.\t').bold = True
        rich(p, verb + '  ', bold=True)
        rich(p, detail)


def code(value):
    p = DOC.add_paragraph(style='Lab code')
    p.paragraph_format.left_indent = Cm(0.55)
    p.add_run(value)
    return p


def picture(name, width, caption, alt, crop=None):
    p = DOC.add_paragraph(style='Lab figure')
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    stream = BytesIO()
    with Image.open(FIG / (name + '.png')) as image:
        rendered = image.crop(crop) if crop else image
        rendered.convert('RGB').save(stream, 'JPEG', quality=96, subsampling=0)
    stream.seek(0)
    item = p.add_run().add_picture(stream, width=Inches(width))
    item._inline.docPr.set('descr', alt)
    q = para(caption, 'Lab caption')
    q.alignment = WD_ALIGN_PARAGRAPH.CENTER


def xml(parent, tag, **attrs):
    element = OxmlElement('w:' + tag)
    for key, value in attrs.items():
        element.set(qn('w:' + key), str(value))
    parent.append(element)
    return element


def table(headers, rows, widths, center=()):
    item = DOC.add_table(rows=1, cols=len(headers))
    item.alignment = WD_TABLE_ALIGNMENT.CENTER
    item.autofit = False
    for col, size in zip(item.columns, widths):
        col.width = Cm(size)
    p = item._tbl.tblPr
    borders = xml(p, 'tblBorders')
    for side in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        xml(borders, side, val='single', sz='6', color=BORDER)
    padding = xml(p, 'tblCellMar')
    for side in ('top', 'left', 'bottom', 'right'):
        xml(padding, side, w=85 if side in ('top', 'bottom') else 130, type='dxa')
    xml(item.rows[0]._tr.get_or_add_trPr(), 'tblHeader', val=1)
    for i, values in enumerate([headers, *rows]):
        row = item.rows[0] if i == 0 else item.add_row()
        xml(row._tr.get_or_add_trPr(), 'cantSplit')
        for j, (cell, value, size) in enumerate(zip(row.cells, values, widths)):
            cell.width = Cm(size)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            xml(cell._tc.get_or_add_tcPr(), 'shd', fill=TEAL if i == 0 else 'F2F7F8' if i % 2 == 0 else 'FFFFFF')
            q = cell.paragraphs[0]
            q.style = 'Lab cell'
            if j in center:
                q.alignment = WD_ALIGN_PARAGRAPH.CENTER
            lead_text, br, rest = value.partition('\n')
            rich(q, lead_text, bold=i == 0 or bool(br))
            if br:
                q.add_run().add_break()
                rich(q, rest)
            if i == 0:
                for run in q.runs:
                    run.font.color.rgb = rgb('FFFFFF')
    after = DOC.add_paragraph()
    after.paragraph_format.space_after = Pt(1)
    after.paragraph_format.line_spacing = Pt(4)
    after.paragraph_format.space_before = Pt(1)


def web_link(p, title, url):
    part = p.part
    identifier = part.relate_to(url, RT.HYPERLINK, is_external=True)
    anchor = OxmlElement('w:hyperlink')
    anchor.set(qn('r:id'), identifier)
    r = xml(anchor, 'r')
    props = xml(r, 'rPr')
    xml(props, 'color', val=TEAL)
    xml(props, 'u', val='single')
    xml(r, 't').text = title
    p._p.append(anchor)



# 1 工程准备
para('深海寻宝 Pygame 实训指导书', 'Title')
para('Python 编程基础第 11 讲  类与对象', 'Lab subtitle')
para('你将给持续运行的寻宝游戏编写五项规则。蓝鲸号与泡泡号始终在同一张海图里出航、采集、返航。完成一个练习，就把自己的代码接入这个游戏，检查船只和战报怎样变化。前四个模块必做，充电模块选做。')
steps([
    ('打开学生工程。', '解压本教学资料包，在 PyCharm 选择「文件 → 打开」，选中其中的「学生工程」文件夹。确认 play.py、requirements.txt 与 s11_01.py 在同一级。'),
    ('选择项目解释器。', '在 PyCharm 右下角选择课堂使用的 Python 3.11。若显示无解释器，在设置中搜索「Python 解释器」，添加本机 Python 或以它创建项目虚拟环境。'),
], label='前置准备')
code('学生工程/\n  play.py                  启动游戏\n  s11_01.py 至 s11_05.py     学生编写的五个模块\n  requirements.txt         Pygame 依赖\n  training.py、voyage.py、game_rules.json\n  航程海域.png、潜航器.png')
heading('安装并检查 Pygame')
para('打开 PyCharm 下方的终端，确认当前目录里有 requirements.txt。逐条运行下面的命令。第一条显示的路径应与项目解释器一致，最后一条应显示 2.6.1。')
code('python -c "import sys; print(sys.executable)"\npython -m pip install -r requirements.txt\npython -c "import pygame; print(pygame.version.ver)"')
para('macOS 终端找不到 python 时可改用 python3，再次核对解释器路径。若安装后仍提示缺少 pygame，查本书末尾的排错表。', 'Lab meta')
lead('开工检查', '在 PyCharm 右击 play.py，选择「运行 play」。启动后应看见海图、两艘船和右侧的航海日志。当前航线为蓝鲸号去珊瑚区。')

# 2 界面操作
DOC.add_heading('项目介绍与第一次出航', level=1)
para('蓝鲸号和泡泡号停靠在探索号母船。海图下方列着两船的电量和积分。看看当前航线，预测第一只宝箱会记在谁的名下。')
picture('学生工程首次启动', 6.15, '图 1  蓝鲸已备航。点「出航」，看它前往珊瑚区。', '左侧海图、船只状态和出航键，右侧为航海日志。')
steps([
 ('完成首航。', '点「出航」，看蓝鲸离港、采集、返航。归港后蓝鲸有 4 格电、10 分，泡泡仍有 4 格电、0 分。'),
 ('重整船队。', '挑战两趟拿 40 分。点「港口作业」→「新一局」→「确认重新整备」，核对蓝鲸 6 格、泡泡 4 格，全队 0 分。'),
 ('派蓝鲸去沉船区。', '打开「调整航线」，选蓝鲸和沉船区，点「确认航线」，再点「出航」。归港时蓝鲸有 1 格电、30 分。'),
 ('换泡泡去珊瑚区。', '再次调整航线，选泡泡和珊瑚区，确认后出航。归港时泡泡有 2 格电、10 分。全队战报显示 40 分。'),
], label='从一只宝箱到全队 40 分')
para('试潜、充电、刷新战报和新一局都在「港口作业」。右侧航海日志记录当前航程。要接入自己的代码时，点「打开编程实验台」。', 'Lab meta')

# 3 接入模型
DOC.add_heading('五个练习怎样接入同一个游戏', level=1)
para('游戏开始时，五项功能使用框架规则。你完成哪项，就在右侧接入哪项。未接入的模块继续使用框架规则，已接入的模块继续执行你保存并应用的那一版。')
table(('模块与文件', '接入的代码', '会影响游戏的什么'), [
 ('1 船体装配\ns11_01.py', 'Diver.__init__\ntrial_dive', '新一局的名称与初始电量，以及所选船试潜耗电。'),
 ('2 宝箱采集\ns11_02.py', 'Diver.collect', '所选船能否出航、消耗多少电量、带回多少分。'),
 ('3 全队战报\ns11_03.py', 'summarize', '船卡下方战报的名单顺序、行数和总分。'),
 ('4 出航调度\ns11_04.py', 'find_robot\nplay_turn', '按驾驶员选择找到原来的船，再调用它的 collect。'),
 ('5 母船充电\ns11_05.py', 'Diver.recharge', '所选船补充的电量，以及能否守住本船容量上限。'),
], (4.5, 4.2, 8.74))
steps([
 ('选中本次练习。', '在航海日志点「打开编程实验台」，从目录选模块，按显示的文件名在 PyCharm 打开。也可在游戏内按 1 至 5 直达对应模块。'),
 ('保存并应用。', '在 PyCharm 按 Ctrl+S 保存，macOS 用 ⌘S。回到游戏，点「应用保存的代码」或按 R。核对已接入的文件名。换做 A/B 时，先点「切换文件」选择改写版本。'),
 ('用真实行动验证。', '在「调整航线」换船、换海域并确认。试潜、充电和刷新战报在「港口作业」。换练习从「模块目录」进入，归港后可应用代码。'),
], label='每次改完代码的操作顺序')
table(('操作', '会保留什么', '会改变什么'), [
 ('选择右侧模块或改写文件', '船只、电量、积分、航次、在途航程。', '当前要编辑的目标。尚未应用代码。'),
 ('应用保存的代码或 R', '现有对象及其战绩。', '本模块的规则。船体初始属性等到新一局生效。'),
 ('新一局', '已接入的五项规则。', '创建两艘新船，重置电量、积分和航次。'),
], (4.4, 6.2, 6.84))
para('每个 s11 文件中的 main 都是独立的文字测试。游戏只接入上表列出的函数或方法。例如接入采集模块时，只替换 collect，不会执行该文件的 main，也不会创建另一对船。框架接入代码无需学生修改。','Lab meta')

tasks = json.loads((ROOT / 'course-design/teacher-resources/S11-练习与教师答案.json').read_text())['tasks']
for n, t in enumerate(tasks, 1):
    DOC.add_heading(f'实验 {n}  {t["title"]}', level=1)
    para(f'{t["mode"]}  ·  游戏中按 {n} 进入模块  ·  编辑 {t["filename"]}', 'Lab meta')
    heading('任务描述')
    para(t['brief'])
    heading('前置准备')
    for s in t['setup']:
        para(s, 'Lab check')
    checks(t['game_checks'])
    heading('详细步骤')
    table(('要让游戏发生什么变化', '操作与可见的验收结果'),
          [(f'{i}. {r["goal"]}\n{r["think"]}', r['test']) for i,r in enumerate(t['practice'],1)],
          (8.35, 9.09))
    picture(t['figure'], 6.4, t['caption'], t['caption'],
            crop=(24,615,944,727) if n == 2 else None)
    heading('独立完成与提交')
    para(t['transfer'])
    para(f'向课堂练习系统 {t["id"]} 提交 {t["filename"]}。写法可按实验号与步号查后面的操作提示。', 'Lab meta')

for n,t in enumerate(tasks,1):
    DOC.add_heading(f'实验 {n} 操作提示', level=1)
    para(f'{t["title"]}  ·  {t["filename"]}  ·  先自主尝试，再按步骤号查看', 'Lab meta')
    for i,r in enumerate(t['practice'],1):
        heading(f'{i}  {r["goal"]}')
        para(r['where'])
        if r['code']:
            code(r['code'])
    if n == 3:
        heading('换一批战绩再核对')
        para('无需修改 main。在港口开新一局并确认，派两艘船各去一次珊瑚区，再刷新战报。应列出蓝鲸 4 格/10 分、泡泡 2 格/10 分，全队 20 分。')
    if n == 5:
        heading('在 PyCharm 补测无效充电量')
        para('右击单独运行 s11_05.py，输入 -1 后回车。蓝鲸应保持 1 格/30 分。重新运行并输入 0，结果也应相同。')

DOC.add_heading('把一次点击对应到实际执行代码', level=1)
para('完成采集基础后，派蓝鲸去珊瑚区，再尝试沉船区。第二次不应离港。点右侧「回看上次调用」或按 C，逐步检查拒绝发生在哪一行。海图与船卡始终保留。')
picture('真实调用过程', 6.4, '图 2  右侧回放真实源码，左侧保留原海图和两艘船的当前结果。', '采集被拒绝，右侧 collect 的实际执行行、self 和 cost 及不可变状态快照，左侧海图不变。')
table(('你要确认什么', '怎样找出对应证据'), [
 ('谁收到了这次调用', '回放找到 self → 蓝鲸，cost=5。换选泡泡后，这里的 self 应随选择改变。'),
 ('哪一行改变属性', '用上一步与下一步定位扣电、加分语句，比较相邻快照。即将执行表示该行尚未执行。'),
 ('为什么这次没有出航', '找到返回 False，快照仍是蓝鲸 4 格/10 分。右侧是历史快照，左侧是航程当前阶段的状态。'),
 ('函数有没有调用方法', '接入调度和采集基础后出航，回放依次经过 play_turn、find_robot 与 collect。文件名会随实际调用变化。'),
], (5.2, 12.24))
para('回放记录的是上次动作真正运行的代码。仅保存而未应用的修改不会进入游戏。先选对模块再应用，之后用一次新动作检查。','Lab meta')

for n,t in enumerate(tasks[:4],1):
    DOC.add_heading(f'第 {n} 小节 改写练习', level=1)
    para('先完成基础。每项从已完成的基础文件重新另存，选择对应改写文件后再应用。其他模块保持基础规则。完成改写后，记得把该模块切回基础文件并应用，再进入下一练习。')
    for flavor,r in zip(('A','B'),t['rewrites']):
        heading(f'改写 {flavor}  {r["title"]}')
        para(f'把 {t["filename"]} 另存为 {r["filename"]}。在游戏按 {n}，点「切换文件」选「改写 {flavor}」。','Lab meta')
        table(('要让游戏发生什么变化', '操作与可见的验收结果'),[(r['goal'],r['test'])],(8.0,9.44))
        para(f'提交 {r["filename"]}，并说明改了哪个对象的什么属性或行为。','Lab meta')
        heading('定位与写法提示')
        para(r['hint'])
        code(r['code'])

DOC.add_heading('完成寻宝后继续改造同一局', level=1)
para('出航、采集、返航和归港是一段连续过程。一次方法调用先算出结果，游戏再用约 5 秒播放这段过程。选择右侧练习时，船只继续航行。')
gallery = DOC.add_table(rows=2, cols=2)
gallery.autofit = False
for row,names in zip(gallery.rows, (
    (('航程01离港','离港  蓝鲸离开母船，泡泡停在原处。'),('航程02采集','采集  机械臂打开宝箱，按当前规则计分。')),
    (('航程03返航','返航  蓝鲸携宝返回，右侧可选择练习。'),('航程04归港','归港  完成卸货，继续下一次行动。')),
)):
    for cell,(name,caption) in zip(row.cells,names):
        cell.width=Cm(8.65)
        stream=BytesIO()
        with Image.open(FIG/(name+'.png')) as image:
            image.crop((24,86,944,607)).convert('RGB').save(stream,'JPEG',quality=96)
        stream.seek(0)
        cell.paragraphs[0].style='Lab figure'
        cell.paragraphs[0].add_run().add_picture(stream,width=Inches(3.16))
        rich(cell.add_paragraph(style='Lab caption'),caption)
heading('综合验收  在原战绩上接入新规则')
table(('让游戏继续发生什么', '自主操作与验收结果'), [
 ('先留下第一只宝箱', '其他模块用基础规则，在港口开新一局并确认。蓝鲸去珊瑚区并归港后，为 4 格/10 分。'),
 ('让蓝鲸的下一只宝箱得双倍分', '按 2，点「切换文件」选改写 A 并应用，保留当前局。再次去珊瑚区并归港，蓝鲸应为 2 格/30 分，原来的 10 分保留。'),
 ('让战报读取变化后的原对象', '按 3 接入全队战报基础，在港口刷新战报。蓝鲸应为 2 格/30 分，泡泡为 4 格/0 分，全队 30 分。'),
 ('充电后继续出发', '按 5 接入母船充电基础，在港口给蓝鲸充 3 格，应变为 5 格/30 分。带着当前双倍采集规则去沉船区并归港，应为 0 格/90 分。'),
], (6.1,11.34))
para('提交这次实际使用的 s11_02_a.py、s11_03.py、s11_05.py，以及最终 90 分截图。用一句话解释，为什么应用新规则后仍保留了第一只宝箱。','Lab meta')

DOC.add_heading('排错与提交前复测', level=1)
table(('现象', '先定位到哪里', '具体处理与复测'), [
 ('提示缺少 pygame', '项目解释器与终端的 Python 路径。', '按前置准备核对解释器，再在对应解释器安装 requirements.txt。'),
 ('提示找不到 requirements.txt', 'PyCharm 打开的项目目录。', '重新打开资料包里的学生工程文件夹，再开终端执行。'),
 ('修改后仍按旧规则运行', '右侧所选文件名与已接入状态。', '保存文件，选对模块和基础或改写版本，再应用。无需重开当前局。'),
 ('修改初始电量后卡片没有变化', '本次改的是 __init__ 还是普通方法。', '先应用船体模块，再在港口开新一局并确认，创建新对象验证。'),
 ('游戏提示文件名和异常行号', '对应的 s11 文件与 PyCharm 运行窗口。', '按异常类型找到出错行，修复、保存、重新应用。失败接入保留旧规则，动作异常保留动作前状态。'),
 ('改写文件还不存在', '右侧选中的 _a 或 _b 文件名。', '在 PyCharm 将已完成的基础文件另存为提示的名称，再修改并应用。'),
 ('航行时找不到港口操作', '海图上的航程阶段。', '等船归港，再打开「港口作业」或「调整航线」。航行中仍可打开编程实验台。'),
], (4.0,5.4,8.04))
heading('在 PyCharm 复测错误输入')
para('右击运行 s11_04.py。它是独立的文字测试，需要输入两行，不影响游戏窗口里的当前局。依次输入下面两行并按回车。')
code('海星 珊瑚区\n蓝鲸 火山区')
para('预期输出', 'Lab meta')
code('第 1 回合 未找到机器人\n第 2 回合 未知海域\n蓝鲸 6 0\n泡泡 4 0\n全队 0 分')
heading('提交检查')
for item in ('按目标条件用游戏验证，并换船或换海域复测一次。',
             '将对应的 s11 文件提交到课堂练习系统，核对任务号与文件名。',
             '未通过时记下第一处不符，修改后重跑该例与另一组，再提交。'):
    para('□  '+item, 'Lab check')

DOC.save(OUT)
print(OUT)
