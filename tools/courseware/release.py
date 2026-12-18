#!/usr/bin/env python3
"""复建本学期已核准的正式版。新稿用 --candidate，独立课件用 --s14。"""
import argparse
from hashlib import sha256
from importlib.util import find_spec
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[1]
WORK = ROOT / 'courseware/working'
RELEASED = ROOT / 'courseware/released/2026-2027第一学期'
DECISION = ROOT / 'course-design/审校记录/2026-2027第一学期-发布决定.json'
BUNDLE = Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies'
AUDIT = ROOT / '.agents/skills/editorial-courseware-design/scripts/audit_deck_layout.py'
MANIFEST = Path('exports/发布清单.json')


def runtime():
    if not __debug__ or os.environ.get('PYTHONOPTIMIZE'):
        raise SystemExit('请关闭 Python 优化模式，保留构建校验。')
    if sys.version_info < (3, 10) or not all(find_spec(m) for m in ('docx', 'PIL')):
        bundled = BUNDLE / 'python/bin/python3'
        if bundled.exists() and not bundled.samefile(sys.executable):
            os.execv(bundled, [str(bundled), '-B', *sys.argv])
        raise SystemExit('需要 Python 3.10+、python-docx 和 Pillow。')
    sys.dont_write_bytecode = True
    os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
    node = shutil.which('node') or str(BUNDLE / 'node/bin/node')
    modules = [os.environ.get('NODE_PATH'), str(BUNDLE / 'node/node_modules'),
               str(ROOT / '.tmp/pw/node_modules')]
    os.environ['NODE_PATH'] = os.pathsep.join(filter(None, modules))
    subprocess.run([node, '-e', 'require("playwright")'], cwd=TOOLS, check=True)
    return node


def stable_zip(data, replacements=None):
    """固定归档顺序和时间，包括 Word 内部 ZIP，避免仅因再次构建而改变校验值。"""
    result = BytesIO()
    with ZipFile(BytesIO(data)) as src, ZipFile(result, 'w') as out:
        names = src.namelist()
        assert len(names) == len(set(names))
        replacements = replacements or {}
        assert replacements.keys() <= set(names)
        for name in sorted(names):
            contents = replacements[name] if name in replacements else src.read(name)
            if name.endswith('.docx'):
                contents = stable_zip(contents)
            out.writestr(ZipInfo(name), contents, compress_type=ZIP_DEFLATED)
    return result.getvalue()


def digest(path):
    return sha256(path.read_bytes()).hexdigest() if path.exists() else None


def verify_bundle(archive, decks):
    with ZipFile(archive) as z:
        names = z.namelist()
        assert z.testzip() is None
        assert {n for n in names if n.endswith('.html')} == {p.name for p in decks}
        for page in decks:
            assert z.read(page.name) == page.read_bytes(), page
        for name in names:
            if name.endswith('.py'):
                compile(z.read(name), name, 'exec')
        counts = {}
        for n, expected in [(10, 6), (11, 25), (12, 27), (13, 3)]:
            members = [k for k in names if k.startswith(f'学生实训/第{n}课_')]
            assert len(members) == expected, (n, len(members), expected)
            counts[n] = len(members)
        assert len(names) == len(decks) + sum(counts.values()) + 1
        assert '使用说明.txt' in names
    return counts


def browser_check(node, script, folder, out):
    env = dict(os.environ, COURSE_DECK_DIR=str(folder), COURSE_AUDIT_DIR=str(out))
    subprocess.run([node, TOOLS / script], env=env, cwd=ROOT, check=True, timeout=240)


def build_s14(stage, node, audit_dir):
    import build_s14_materials as ai
    stage.mkdir(parents=True)
    path = stage / ai.DECK.name
    path.write_text(ai.build_deck(ai.manuscript()), encoding='utf-8')
    browser_check(node, 'check_s14_browser.cjs', stage, audit_dir / 's14')
    subprocess.run([sys.executable, AUDIT, path], cwd=ROOT, check=True, timeout=90)
    return [Path(path.name)]


def build(stage, node, audit_dir):
    import build_semester as semester
    import build_lesson_packages as games
    import build_s12_materials as inheritance
    import build_s13_materials as library
    import package_s11_party as party
    import package_semester as bundle

    print('1/4  从讲稿、题库和配图生成离线课件', flush=True)
    decks = stage / semester.DEST.relative_to(WORK)
    pages = semester.build(decks)
    names = [semester.filename(i) for i in semester.ORDER]
    assert len(set(names)) == len(names)
    master = [decks / name for name in [*names, '学期目录.html']]
    print('2/4  构建实训配套并验证项目', flush=True)
    for test in ('verify_s11_party.py', 'verify_s11_modules.py'):
        subprocess.run([sys.executable, TOOLS / test], cwd=ROOT, check=True)
    packs = stage / games.PACKS.relative_to(WORK)
    projects = [games.build(10, '函数', '街机投篮', packs),
                games.build(11, '类与对象', '深海寻宝', packs),
                party.build(packs), inheritance.build_package(packs),
                library.build_package(library.pages_from_notes(), packs)]
    assert len(set(projects)) == 5
    for path in projects:
        path.write_bytes(stable_zip(path.read_bytes()))
        with ZipFile(path) as z:
            assert z.testzip() is None and not any(n.endswith('.html') for n in z.namelist())
            guides = [n for n in z.namelist() if n.endswith('.docx')]
            assert len(guides) == 1
            with ZipFile(BytesIO(z.read(guides[0]))) as doc:
                assert doc.testzip() is None and 'word/document.xml' in doc.namelist()

    print('3/4  Chrome 离线检查 1280×720、1024×768 和交互状态', flush=True)
    browser_check(node, 'check_semester.cjs', decks, audit_dir / 'semester')
    audit = json.loads((audit_dir / 'semester/audit.json').read_text())
    assert not audit['issues'] and not audit['errors']
    expected = {(semester.filename(i), w): count for i, count in pages.items() for w in (1280, 1024)}
    assert {(r['name'], r['width']): r['count'] for r in audit['reports']} == expected
    for path in master[:-1]:
        subprocess.run([sys.executable, AUDIT, path], cwd=ROOT, check=True, timeout=90)

    print('4/4  校验学生文件及离线总包', flush=True)
    archive = stage / bundle.TARGET.relative_to(WORK)
    bundle.package(decks, packs, archive)
    archive.write_bytes(stable_zip(archive.read_bytes()))
    counts = verify_bundle(archive, master)
    files = [*master, *projects, archive]
    hashes = {str(f.relative_to(stage)): digest(f) for f in files}
    report = {'版本': 'RC01', '状态': '待机房试讲', '总包课件数': len(names),
              '总包页数': sum(pages.values()), '学生实训文件数': counts,
              'SHA256': hashes}
    (stage / MANIFEST).write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return [*map(Path, hashes), MANIFEST]


def promote(stage):
    """只转换核准版本的目录和说明，保留课件及学生工程原始字节。"""
    decision = json.loads(DECISION.read_text())
    if digest(stage / MANIFEST) != decision['候选清单SHA256']:
        raise SystemExit('源稿复建结果与已批准的版本不同。正式版未更改，请用 --candidate 生成新稿。')
    report = json.loads((stage / MANIFEST).read_text())
    assert report['版本'] == decision['候选版本']
    version = decision['版本']
    assert version == 'v1.0'
    original, = (stage / 'exports').glob('*.zip')
    paths = []
    for name, expected in report['SHA256'].items():
        path = stage / name
        assert digest(path) == expected, name
        if path.suffix == '.html':
            path = path.rename(stage / path.name)
        elif path == original:
            continue
        paths.append(path)
    index = stage / '学期目录.html'
    index.write_text(index.read_text().replace('发布候选版　 RC 01', f'正式版　 {version}'))
    guide = stage / '使用说明.txt'
    with ZipFile(original) as src:
        text = src.read(guide.name).decode('utf-8-sig')
    text = text.replace('第一学期候选版', f'第一学期正式版 {version}').replace('制作状态为 RC 01，待机房试讲。', '')
    guide.write_text(text, encoding='utf-8-sig')
    for page in (index, guide):
        content = page.read_text()
        assert version in content and not any(t in content for t in ('候选', 'RC 01', '待机房试讲'))
    archive = stage / f'exports/Python编程基础_2026-2027第一学期_{version}.zip'
    archive.write_bytes(stable_zip(original.read_bytes(), {
        index.name: index.read_bytes(), guide.name: guide.read_bytes()
    }))
    decks = [p for p in paths if p.suffix == '.html']
    counts = verify_bundle(archive, decks)
    assert {str(k): v for k, v in counts.items()} == report['学生实训文件数']
    paths.extend([guide, archive])
    report.update(decision, 状态='已发布', SHA256={str(p.relative_to(stage)): digest(p) for p in paths})
    manifest = stage / '发布清单.json'
    manifest.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return [p.relative_to(stage) for p in [*paths, manifest]]


def install(stage, target, files, previous, check):
    """仅替换本次生成的文件。保留其他文件，失败时恢复已替换的产物。"""
    changed = []
    for rel in files:
        dest = target / rel
        if target.is_symlink() or rel.is_absolute() or ".." in rel.parts or dest.resolve() != target.resolve() / rel:
            raise RuntimeError(f'目标路径含符号链接，未替换 {dest}')
        current = digest(dest)
        if current == digest(stage / rel):
            continue
        if not check and current != previous.get(rel):
            raise RuntimeError(f'构建期间文件有更新，未覆盖 {dest}')
        changed.append(rel)
    if check and changed:
        raise SystemExit('以下产物缺失或与源稿不一致\n' + '\n'.join(map(str, changed)))
    replaced = []
    with TemporaryDirectory(dir=stage.parent) as backup:
        try:
            for rel in changed:
                dest = target / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                old = Path(backup) / rel
                if dest.exists():
                    old.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(dest, old)
                (stage / rel).replace(dest)
                replaced.append(rel)
        except BaseException:
            for rel in reversed(replaced):
                old = Path(backup) / rel
                if old.exists():
                    old.replace(target / rel)
                else:
                    (target / rel).unlink()
            raise
    return len(changed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument('--s14', action='store_true', help='单独构建第 14 课')
    scope.add_argument('--candidate', action='store_true', help='在 working 中构建新候选稿，不改正式版')
    parser.add_argument('--check', action='store_true', help='全量重建并比对，不写入现有产物')
    args = parser.parse_args()
    node = runtime()
    scratch = ROOT / '.tmp'
    scratch.mkdir(exist_ok=True)
    official = not (args.candidate or args.s14)
    target = RELEASED if official else WORK
    if official and target.parent.is_symlink():
        raise SystemExit('正式版父目录不能是符号链接。')
    if official:
        patterns = ('*.html', '使用说明.txt', '发布清单.json', 'exports/*.zip', 'exports/实训配套/*.zip')
    elif args.s14:
        patterns = ('课堂展示_第14课_*.html',)
    else:
        patterns = ('学期发布候选版/*.html', 'exports/*.zip', 'exports/实训配套/*.zip', str(MANIFEST))
    previous = {p.relative_to(target): digest(p) for pattern in patterns for p in target.glob(pattern)}
    with TemporaryDirectory(prefix='course-release-', dir=scratch) as tmp:
        stage = Path(tmp) / 'working'
        builder = build_s14 if args.s14 else build
        files = builder(stage, node, Path(tmp) / 'audit')
        if official:
            files = promote(stage)
        count = install(stage, target, files, previous, args.check)
    label = '学期正式版' if official else ('第 14 课独立稿' if args.s14 else '学期候选稿')
    print(f'{label}校验完成，更新 {count} 个文件。')
    print(target / files[-1])


if __name__ == '__main__':
    main()

