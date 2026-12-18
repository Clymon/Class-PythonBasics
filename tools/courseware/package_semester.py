"""Package only the candidate classroom decks and matching student starters."""
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED
from build_semester import DEST, WORK, TITLES, ED, ORDER, filename
from build_lesson_packages import PACKS

TARGET = WORK / "exports/Python编程基础_学期发布候选版_RC01.zip"


def package(source_dir=DEST, packs=PACKS, target=TARGET):
    decks = ['学期目录.html', *(filename(i) for i in ORDER)]
    assert len(set(ORDER)) == len(ORDER) and len(set(decks)) == len(decks)
    target.parent.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as tmp:
        archive = Path(tmp) / target.name
        with ZipFile(archive,'w',compression=ZIP_DEFLATED) as out:
            for name in decks:
                out.write(source_dir/name,name)
            out.writestr('使用说明.txt',(ED/'使用说明.md').read_text().replace('## ','').replace('# ','').encode('utf-8-sig'))
            for n in range(10,14):
                (source,) = packs.glob(f'第{n}课_*{TITLES[n]}*教学资料包.zip')
                with ZipFile(source) as z:
                    for member in z.namelist():
                        folder = PurePosixPath(member)
                        if len(folder.parts)<3 or folder.parts[1] not in ('学生工程','学生实训'):
                            continue
                        assert '..' not in folder.parts and not folder.is_absolute()
                        if folder.suffix not in {'.py','.txt','.jpg','.png'}:
                            continue
                        part = '/'.join(folder.parts[2:])
                        out.writestr(f'学生实训/第{n}课_{TITLES[n]}/{part}',z.read(member))
        with ZipFile(archive) as z:
            assert z.testzip() is None
            assert len(z.namelist()) == len(set(z.namelist()))
            assert [n for n in z.namelist() if n.endswith('.html')] == decks
            for name in decks:
                assert z.read(name) == (source_dir/name).read_bytes()
            for n in range(10,14):
                files = [f for f in z.namelist() if f.startswith(f'学生实训/第{n}课_')]
                assert any(f.endswith('/main.py' if n==13 else '/play.py') for f in files)
                print(n,len(files))
        archive.replace(target)
    print(target,target.stat().st_size)
    return target


if __name__=='__main__':
    package()

