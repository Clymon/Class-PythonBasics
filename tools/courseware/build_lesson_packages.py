"""生成实训配套包。投影和下发共用学期目录中的课件。"""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile
import re
import json

ROOT = Path(__file__).resolve().parents[2]
PACKS = ROOT / 'courseware/working/exports/实训配套'


def patch_paragraph(paragraph, old, new):
    """跨多个 run 替换文字，保留其余文字及格式。"""
    start = paragraph.text.find(old)
    if start < 0:
        return
    stop = start + len(old)
    position = 0
    inserted = False
    for run in paragraph.runs:
        text = run.text
        end = position + len(text)
        if end > start and position < stop:
            left = text[:max(0, start - position)]
            right = text[max(0, stop - position):]
            run.text = left + (new if not inserted else '') + right
            inserted = True
        position = end


def package_guide(source, target):
    from docx import Document

    document = Document(source)
    paragraphs = list(document.paragraphs)
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                paragraphs.extend(cell.paragraphs)
    changes = {
        '解压学生工程。': '打开学生工程。',
        '解压并打开工程': '打开学生工程',
        '下载学生工程 ZIP 并解压。': '打开本资料包中的「学生工程」文件夹。',
        '选择解压后的整个「街机投篮」文件夹': '选择本资料包的「学生工程」文件夹',
        '领取《深海寻宝_Pygame学生工程.zip》，解压到自己的实训目录。打开解压出的': '解压本教学资料包，打开其中的',
        '领取《深海寻宝_Pygame学生工程.zip》': '领取本教学资料包',
        '领取《深海寻宝_Pygame学生工程.zip》，': '领取本教学资料包，',
        '深海寻宝': '学生工程',
        '街机投篮': '学生工程',
    }
    # Project titles and activity names retain their wording.
    for paragraph in paragraphs:
        text = paragraph.text
        if not any(word in text for word in ('文件夹', '目录', '深海寻宝/', 'requirements.txt')):
            continue
        for old, new in changes.items():
            patch_paragraph(paragraph, old, new)
    document.save(target)


DEMO = '''"""在临时目录中复用学生工程，载入教师参考代码。"""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import subprocess
import sys


def prepare_demo(destination):
    base = Path(__file__).resolve().parent
    student = base.parent / "学生工程"
    for source in student.iterdir():
        if source.is_file():
            shutil.copy2(source, destination / source.name)
    for source in (base / "参考代码").glob("*.py"):
        shutil.copy2(source, destination / source.name)


def main():
    with TemporaryDirectory(prefix="python_lesson_") as folder:
        destination = Path(folder)
        prepare_demo(destination)
        subprocess.run([sys.executable, str(destination / "play.py")],
                       cwd=destination, check=True)


if __name__ == "__main__":
    main()
'''


def game_archives(number):
    """Generate both variants from source, without previously exported ZIPs."""
    if number == 10:
        import build_tenth_session as hoops
        tasks = json.loads(hoops.BANK.read_text())
        pages, _ = hoops.parse_sources(hoops.NOTES, require_clear=False)
        hoops.verify(tasks, pages)
        return hoops.archive(tasks, 'starter'), hoops.archive(tasks, 'answer')
    if number == 11:
        import build_eleventh_session as dive
        from s11_pygame import STUDENT_ZIP, TEACHER_ZIP
        bank = json.loads(dive.BANK.read_text())
        data = dive.build_archives(dive.DIVE_ASSETS, bank['game'], bank['tasks'])
        return data[STUDENT_ZIP], data[TEACHER_ZIP]
    raise ValueError(number)


def build(number, subject, game, output_dir=PACKS):
    label = f'第{number}课_{subject}_{game}'
    files = {}
    guide = next((ROOT / 'course-design/exercise-bank').glob(f'S{number}-{game}Pygame实训指导书.docx'))
    guide_name = Path('实训指导书.docx')
    target = BytesIO()
    package_guide(guide, target)
    files[guide_name] = target.getvalue()

    student, teacher = game_archives(number)
    with ZipFile(BytesIO(student)) as archive:
        for member in archive.namelist():
            relative = Path(member).relative_to(game)
            if relative.name == '开始前先看.txt' or re.search(r'_[ab]\.py$', relative.name):
                continue
            data = archive.read(member)
            if relative.name == 'training.py' and number != 11:
                # Rewrite files are saved by students after completing the base exercise.
                original = "        self.error = True\n        traceback.print_exc()"
                replacement = (
                    "        self.error = True\n"
                    "        if isinstance(error, FileNotFoundError):\n"
                    "            self.message = f'请先把基础文件另存为 {self.filename}，保存后按 R。'\n"
                    "            return\n"
                    "        traceback.print_exc()"
                )
                assert original in data.decode()
                data = data.decode().replace(original, replacement).encode()
            files[Path('学生工程') / relative] = data
    with ZipFile(BytesIO(teacher)) as archive:
        for member in archive.namelist():
            name = Path(member).name
            if re.fullmatch(r's(?:10_shot|11)_\d+(?:_[ab])?\.py', name):
                files[Path('教师参考/参考代码') / name] = archive.read(member)
    files[Path('教师参考/运行教师演示.py')] = DEMO.encode()

    assert len({sha256(data).digest() for data in files.values()}) == len(files)

    content = BytesIO()
    with ZipFile(content, 'w', ZIP_DEFLATED) as archive:
        for name, data in sorted(files.items()):
            archive.writestr(f'{label}/{name.as_posix()}', data)
    with TemporaryDirectory() as folder:
        with ZipFile(BytesIO(content.getvalue())) as archive:
            assert archive.testzip() is None
            archive.extractall(folder)
        extracted = Path(folder) / label
        assert len(list(extracted.rglob('*.docx'))) == 1
        assert not list(extracted.rglob('*.html'))
        assert not list(extracted.rglob('*.zip'))
        namespace = {'__file__': str(extracted / '教师参考/运行教师演示.py')}
        exec(DEMO, namespace)
        demo = Path(folder) / 'demo'
        demo.mkdir()
        namespace['prepare_demo'](demo)
        for reference in (extracted / '教师参考/参考代码').glob('*.py'):
            assert (demo / reference.name).read_bytes() == reference.read_bytes()
        for program in demo.glob('*.py'):
            compile(program.read_text(), str(program), 'exec')
    output_dir.mkdir(parents=True, exist_ok=True)
    output = output_dir / f'{label}_教学资料包.zip'
    output.write_bytes(content.getvalue())
    print(f'{output.name}  {len(files)} 个文件，仅实训配套、单份 DOCX，无内层 ZIP，无相同文件')
    return output


if __name__ == '__main__':
    build(10, '函数', '街机投篮')
    build(11, '类与对象', '深海寻宝')
