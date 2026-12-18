"""只打包放置队伍版 S11，不改动上一版资料。"""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from tempfile import TemporaryDirectory
from subprocess import run
import sys

from build_lesson_packages import PACKS

ROOT = Path(__file__).resolve().parents[2]
STUDENT = ROOT/'course-design/exercise-bank/S11-雾岭小队'
ANSWERS = ROOT/'course-design/teacher-resources/S11-雾岭小队'
TITLE = '第11课_类与对象_雾岭小队'
LAUNCHER = """from pathlib import Path
import sys

if __name__ == '__main__':
    here = Path(__file__).resolve().parent
    sys.path.insert(0, str(here.parent / '学生工程'))
    from play import main

    main(here / '参考编队', demo=True)
"""


def build(output_dir=PACKS):
    files = {'实训指导书.docx': (ROOT/'course-design/exercise-bank/S11-雾岭小队实训指导书.docx').read_bytes(),
             '教师参考/运行教师演示.py': LAUNCHER.encode(),
             '教师参考/运行三星演示.py': (ANSWERS/'运行三星演示.py').read_bytes()}
    exercises = sorted(STUDENT.glob('练习[A-D]_*.py'))
    assert [path.name[2] for path in exercises] == list('ABCD')
    for path in exercises:
        files['学生工程/'+path.name] = path.read_bytes()
    for filename in ('engine.py','play.py','team_reader.py','class_loader.py','heroes.py','battle_fx.py','card_board.py','card_icons.py','requirements.txt'):
        files['学生工程/'+filename]=(STUDENT/filename).read_bytes()
    for name in ('vault_floor.jpg','dungeon_party.jpg','expedition_units.jpg'):
        files['学生工程/art/'+name]=(STUDENT/'art'/name).read_bytes()
    files['教师参考/参考编队/heroes.py'] = (ANSWERS/'heroes.py').read_bytes()
    for stage in sorted(STUDENT.glob('stage[0-9][0-9].py')):
        name=stage.name
        files['学生工程/'+name]=(STUDENT/name).read_bytes()
        files['教师参考/参考编队/'+name]=(ANSWERS/name).read_bytes()
    assert len({sha256(b).digest() for b in files.values()})==len(files)
    stream = BytesIO()
    with ZipFile(stream,'w',ZIP_DEFLATED) as z:
        for name,data in files.items():
            z.writestr(TITLE+'/'+name, data)
    with TemporaryDirectory() as directory, ZipFile(stream) as z:
        assert z.testzip() is None
        assert sum(n.endswith('.docx') for n in z.namelist())==1
        assert not any(n.endswith('.html') for n in z.namelist())
        assert not any(n.endswith('.zip') for n in z.namelist())
        z.extractall(directory)
        student = Path(directory)/TITLE/'学生工程'
        for path in exercises:
            run([sys.executable, '-I', '-S', student/path.name], cwd=directory, check=True,
                capture_output=True, text=True)
        run([sys.executable,'-c',"""from pathlib import Path
from class_loader import ClassIssue, load_party
from engine import STAGES
reference = Path('../教师参考/参考编队')
def expect_step(step):
    try:
        load_party(Path('stage01.py'),0,with_battle=True)
    except ClassIssue as exc:
        assert exc.step == step, str(exc)
    else:
        raise AssertionError('初始教学代码应提示下一步')
expect_step(0)
Path('heroes.py').write_bytes((reference/'heroes.py').read_bytes())
expect_step(2)
for i in range(len(STAGES)):
    name = f'stage{i+1:02}.py'
    if 0 < i < 6:
        assert not load_party(Path(name),i,with_battle=True)[1].won
    elif i >= 6:
        assert load_party(Path(name),i,with_battle=True)[1].stars < 3
    assert load_party(reference/name,i,with_battle=True)[1].won
# Open the packaged showcase through its entry point and evaluate what it passes to the game.
import runpy
import sys
from types import ModuleType
def check_showcase(folder, demo):
    assert demo
    for i in range(len(STAGES)):
        _, battle = load_party(folder / f'stage{i+1:02}.py',i,with_battle=True)
        assert battle.stars == 3, battle.star_details
play = ModuleType('play')
play.main = check_showcase
sys.modules['play'] = play
runpy.run_path('../教师参考/运行三星演示.py',run_name='__main__')
"""],cwd=student,check=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    out=output_dir/(TITLE+'_教学资料包.zip')
    out.write_bytes(stream.getvalue())
    print(out, len(files), '个文件')
    return out


if __name__=='__main__':
    build()
