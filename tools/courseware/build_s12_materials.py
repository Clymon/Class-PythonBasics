"""Build the standalone S12 classroom deck, student guide and teaching ZIP."""
from base64 import b64encode
from hashlib import sha256
from html import escape
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt

from build_first_session import ROOT, render
from build_lesson_packages import PACKS
from build_s11_party_materials import configure, table

TITLE = '继承与多态'
NOTES = ROOT / 'course-design/teaching-notes/S12-继承与多态'
STARTERS = ROOT / 'course-design/exercise-bank/S12-继承与多态'
REFERENCES = ROOT / 'course-design/teacher-resources/S12-继承与多态'
GAME = ROOT / 'course-design/exercise-bank/S11-雾岭小队'
DECK = ROOT / 'courseware/历史工作稿/课堂展示_第12课_继承与多态.html'
GUIDE = STARTERS.parent / 'S12-继承与多态实训指导书.docx'
PLAN = ROOT / 'course-design/lesson-plans/S12-第十二课-继承与多态.md'
PACKAGE = PACKS / '第12课_继承与多态_教学资料包.zip'

CSS = """
.slide{background:#faf8f2;color:#1f302e}
header{color:#46625c}
.lead{line-height:1.48;margin:8px 0 20px}
.sample{display:grid;grid-template-columns:1.25fr 1fr;gap:24px;align-items:start}
.code,.console,.answer-code{line-height:1.33;white-space:pre-wrap;overflow-wrap:break-word}
.code{background:#223936;color:#fff4d3;padding:17px;font-size:21px;border-radius:6px}
.evidence-panel{background:#e8efe7;border-left:4px solid #557e6b;padding:14px 17px}
.evidence-panel h2{font-size:18px;color:#385f4c;margin:0 0 8px}
.console{font-size:21px;color:#243a32}
.taskline{margin:19px 0 0;padding:12px 16px;background:#f1ebdb;border-left:4px solid #b88a46}
.taskline p{margin:0;font-size:22px;line-height:1.42}
.shot{width:100%;max-height:300px;object-fit:contain;object-position:top left}
.exercise .lead{max-width:1060px;font-size:29px}
.exercise .evidence-panel{max-width:950px}
.reference{display:inline-block;margin-top:15px;border:1px solid #648676;border-radius:5px;background:#edf4ed;color:#224b3e;padding:8px 14px}
dialog{padding:0;border:1px solid #648676;border-radius:8px;width:min(940px,92vw);max-height:86vh;background:#faf8f2;color:#1f302e}
dialog::backdrop{background:#162721bb}
dialog header{display:flex;justify-content:space-between;align-items:center;background:#e6eee5;padding:10px 16px;letter-spacing:0}
dialog h2{margin:0;font-size:20px}
dialog button{border:1px solid #648676;border-radius:4px;background:#fff;padding:6px 12px}
.answer-code{padding:16px 20px;overflow:auto;max-height:70vh;font-size:20px}
@media print{dialog,.reference{display:none!important}}
"""
SCRIPT = """
for (const button of document.querySelectorAll('[data-reference]')) {
  const dialog = document.getElementById(button.dataset.reference);
  button.addEventListener('click', () => dialog.showModal());
  dialog.addEventListener('keydown', event => event.stopPropagation());
}
"""


def unbox(text, language):
    return text.removeprefix(f'```{language}\n').removesuffix('\n```')


def read_pages():
    for lesson in range(1, 5):
        source = NOTES / f'第{lesson}小节.md'
        chunks = re.split(r'^## 页面 (\S+)\n', source.read_text(encoding='utf-8'), flags=re.M)
        minutes = 0
        for key, section in zip(chunks[1::2], chunks[2::2]):
            meta, *entries = re.split(r'^### (.+)\n', section, flags=re.M)
            fields = dict(re.findall(r'^- ([^：\n]+)：(.+)$', meta, re.M))
            content = {name: value.strip() for name, value in zip(entries[::2], entries[1::2])}
            code = unbox(content['代码'], 'python')
            minutes += int(fields['用时分钟'])
            yield dict(id=key, lesson=lesson, title=fields['标题'], type=fields['页型'],
                       body=content['上屏内容'], code='' if code == '无。' else code,
                       evidence=unbox(content['运行证据'], 'text'), task=content['学生任务'],
                       reference=fields.get('练习文件'), shot=fields.get('配图'))
        assert minutes == 45, (source, minutes)


def slide(page):
    lead = ''.join(f'<p class="lead">{escape(line)}</p>' for line in page['body'].splitlines() if line)
    output = escape(page['evidence'])
    task = f'<div class="taskline"><p>{escape(page["task"])}</p></div>'
    evidence = f'<div class="evidence-panel"><h2>结果核对</h2><pre class="console">{output}</pre></div>'
    if page['reference']:
        filename = page['reference']
        path = REFERENCES / '纯代码参考' / filename
        answer = escape(path.read_text(encoding='utf-8'))
        target = 'answer-' + page['id']
        button = f'<button type="button" class="reference" aria-haspopup="dialog" aria-controls="{target}" data-reference="{target}">查看参考代码</button>'
        dialog = (f'<dialog id="{target}" aria-labelledby="heading-{target}"><header>'
                  f'<h2 id="heading-{target}">{escape(filename)} 参考代码</h2>'
                  '<form method="dialog"><button autofocus>回到题目</button></form></header>'
                  f'<pre class="answer-code"><code>{answer}</code></pre></dialog>')
        return f'<div class="exercise">{lead}{task}{evidence}{button}{dialog}</div>', 'independent'
    if page['code']:
        evidence = f'<div class="sample"><pre class="code"><code>{escape(page["code"])}</code></pre>{evidence}</div>'
    elif page['shot']:
        picture = NOTES / '配图' / page['shot']
        data = b64encode(picture.read_bytes()).decode('ascii')
        evidence = f'<div class="sample"><img class="shot" src="data:image/jpeg;base64,{data}" alt="{escape(page["title"])}的游戏实拍">{evidence}</div>'
    return lead + evidence + task, 's12'


def build_deck():
    pages = list(read_pages())
    assert len({p['id'] for p in pages}) == len(pages)
    assert sum(bool(p['reference']) for p in pages) == 5
    sources = ''.join((NOTES / f'第{i}小节.md').read_text(encoding='utf-8') for i in range(1, 5))
    shared = ROOT / 'assets/courseware'
    html = render(pages, sha256(sources.encode()).hexdigest(), TITLE, page_view=slide)
    html = html.replace('<link rel="stylesheet" href="../../assets/courseware/classroom.css">',
                        '<style>' + (shared / 'classroom.css').read_text() + CSS + '</style>')
    html = html.replace('<script src="../../assets/courseware/classroom.js"></script>',
                        '<script>' + (shared / 'classroom.js').read_text() + SCRIPT + '</script>')
    DECK.write_text(html, encoding='utf-8')


def read_labs(path=NOTES / '实训.md'):
    source = path.read_text(encoding='utf-8')
    sections = re.split(r'^## (.+)\n', source, flags=re.M)
    for title, section in zip(sections[1::2], sections[2::2]):
        fields, rows = {}, []
        for line in section.strip().splitlines():
            if line.startswith('|'):
                row = [value.strip().replace(r'\n', '\n') for value in line.strip('|').split('|')]
                if not all(re.fullmatch(r':?-{3,}:?', value) for value in row):
                    rows.append(row)
            elif '：' in line:
                label, value = line.split('：', 1)
                fields[label] = value.strip().replace(r'\n', '\n')
        assert all(len(row) == 2 for row in rows), title
        yield title, fields, rows


def build_guide():
    document = Document()
    configure(document)
    document.core_properties.title = '继承与多态实训指导书'
    document.sections[0].footer.paragraphs[0].runs[0].text = '继承与多态实训指导书     '
    document.add_heading('继承与多态实训指导书', 0)
    document.add_paragraph('本课有五道 Python 短题和两项战斗实训。按小节领取任务，在课堂系统提交个人代码和运行证据。')
    table(document, [
        ('小节', '练习位置', '提交'),
        ('1', '学生实训/纯代码 · A、B', '两个 .py 文件及输出'),
        ('2', '学生实训/纯代码 · C、D、E', '三个 .py 文件及输出'),
        ('3', '学生实训/游戏工程 · 第 5 关', 'heroes.py、stage05.py 和战报核对结果'),
        ('4', '学生实训/游戏工程 · 第 6 关', 'heroes.py、stage06.py 和装备变化前后战报'),
    ], (1.4, 7.1, 8.7))
    document.add_heading('开始前', level=2)
    document.add_paragraph('先解压教学包。前两节在 PyCharm 打开「纯代码」，右击当前练习文件运行。在课件对应练习页可以展开参考代码。')
    document.add_paragraph('第三节打开「游戏工程」，用 Python 3.11 项目解释器。如尚未安装 Pygame，在该目录的终端跑下面一行。然后运行 play.py，从「关卡地图」直接选第 5 或第 6 关。')
    document.add_paragraph('python -m pip install -r requirements.txt', style='Code')
    document.add_paragraph('终端运行验收命令前，确认当前目录能找到「验收战报.py」。每次修改代码后先保存，回到窗口点「加载队伍」，随后点「出战」。')
    labs = list(read_labs())
    assert len(labs) == 7
    game_figures = {
        '实验 5': ('s12-05-heal.jpg', '战士在第 2 回合接受单疗，生命从 17 回到 23。'),
        '实验 6': ('s12-06-heal.jpg', '第 2 回合，三张卡分别显示 +1、+1、+4。'),
    }
    for title, fields, rows in labs:
        first_paragraph = len(document.paragraphs)
        first_table = len(document.tables)
        heading = document.add_heading(title, level=1)
        heading.paragraph_format.page_break_before = True
        document.add_heading('任务描述', level=2)
        document.add_paragraph(fields['任务'])
        document.add_paragraph('打开 ' + fields['文件'], style='Caption')
        document.add_heading('前置准备', level=2)
        document.add_paragraph(fields['准备'])
        document.add_heading('详细步骤', level=2)
        table(document, rows, (9.1, 8.1))
        document.add_heading('验收条件与提交', level=2)
        document.add_paragraph(fields['验收'])
        document.add_paragraph(fields['提交'])
        document.add_heading('检查提示', level=2)
        document.add_paragraph(fields['提示'])
        if '代码提示' in fields:
            document.add_paragraph(fields['代码提示'], style='Code')
        for prefix, (name, caption) in game_figures.items():
            if title.startswith(prefix):
                document.add_picture(str(NOTES / '配图' / name), width=Inches(4.5))
                picture = document.paragraphs[-1]
                picture.paragraph_format.line_spacing = 1.0
                picture.paragraph_format.keep_with_next = True
                picture.alignment = WD_ALIGN_PARAGRAPH.CENTER
                document.add_paragraph(caption, style='Caption').alignment = WD_ALIGN_PARAGRAPH.CENTER
        if title.startswith('实验 6'):
            for paragraph in document.paragraphs[first_paragraph:]:
                if paragraph.style.name == 'Heading 2':
                    paragraph.paragraph_format.space_before = Pt(3)
                    paragraph.paragraph_format.space_after = Pt(2)
                elif paragraph.style.name in ('Normal', 'Code'):
                    paragraph.paragraph_format.space_after = Pt(2)
            for row in document.tables[first_table].rows:
                for cell in row.cells:
                    for paragraph in cell.paragraphs:
                        paragraph.paragraph_format.space_before = Pt(1)
                        paragraph.paragraph_format.space_after = Pt(1)
    document.save(GUIDE)


def build_package(output_dir=PACKS):
    files = {'实训指导书.docx': GUIDE}
    for i in range(1, 5):
        name = f'第{i}小节.md'
        files[f'教师讲稿/{name}'] = NOTES / name
    for folder, label in ((STARTERS, '学生实训'), (REFERENCES, '教师参考')):
        for file in sorted(folder.rglob('*.py')):
            if '__pycache__' not in file.parts:
                files[f'{label}/{file.relative_to(folder).as_posix()}'] = file
    game_path = '学生实训/游戏工程'
    for name in ('engine.py', 'play.py', 'team_reader.py', 'class_loader.py', 'battle_fx.py',
                 'card_board.py', 'card_icons.py', 'requirements.txt', 'art/vault_floor.jpg',
                 'art/dungeon_party.jpg', 'art/expedition_units.jpg'):
        files[f'{game_path}/{name}'] = GAME / name
    for stagefile in GAME.glob('stage[0-9][0-9].py'):
        files.setdefault(f'{game_path}/{stagefile.name}', stagefile)
    plan = PLAN.read_text(encoding='utf-8').split('\n## 材料\n', 1)[0]
    plan = re.sub(r'\[([^\]]+)\]\(\.\./[^)]+\)', r'\1', plan)
    plan += ('\n## 材料\n\n- 投影和下发共用学期目录中第 12 课《继承与多态》。\n'
             '- [实训指导书](../实训指导书.docx)\n'
             '- [教师参考](../教师参考/)\n')
    plan += ''.join(f'- [第 {i} 小节讲稿](第{i}小节.md)\n' for i in range(1, 5))
    with TemporaryDirectory() as tmp:
        candidate = Path(tmp) / PACKAGE.name
        with ZipFile(candidate, 'w', ZIP_DEFLATED) as archive:
            for path, source in files.items():
                archive.write(source, f'第12课_继承与多态/{path}')
            archive.writestr('第12课_继承与多态/教师讲稿/教学安排.md', plan)
        with ZipFile(candidate) as archive:
            assert not any(n.endswith('.html') for n in archive.namelist())
            assert archive.testzip() is None
            archive.extractall(tmp)
        folder = Path(tmp) / '第12课_继承与多态'
        subprocess.run([sys.executable, str(Path(__file__).with_name('verify_s12_materials.py')), str(folder)], check=True)
        output_dir.mkdir(parents=True, exist_ok=True)
        target = output_dir / PACKAGE.name
        target.write_bytes(candidate.read_bytes())
    print(f'{target} · {len(files)+1} 个文件')
    return target


if __name__ == '__main__':
    build_deck()
    build_guide()
    build_package()
