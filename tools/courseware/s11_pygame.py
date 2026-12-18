"""从 S11 题库生成可分发的 Pygame 工程。"""
from io import BytesIO
import json
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


STUDENT_ZIP = '深海寻宝_Pygame学生工程.zip'
TEACHER_ZIP = '深海寻宝_Pygame教师演示.zip'
CORE_FILES = ('play.py', 'training.py', 'voyage.py', 'requirements.txt', '开始前先看.txt')


def build_archives(assets, game, tasks):
    common = {
        'game_rules.json': (json.dumps(game, ensure_ascii=False, indent=2) + '\n').encode(),
        '航程海域.png': (assets / '航程海域.png').read_bytes(),
        '潜航器.png': (assets / '潜航器.png').read_bytes(),
    }
    for name in CORE_FILES:
        common[name] = (assets / 'pygame' / name).read_bytes()
    outputs = {}
    for filename, flavor in ((STUDENT_ZIP, 'template'), (TEACHER_ZIP, 'answer')):
        files = {**common, **{task['filename']: task[flavor].encode() for task in tasks}}
        for task in tasks[:4]:
            for rewrite in task['rewrites']:
                files[rewrite['filename']] = (rewrite_answer(task, rewrite) if flavor == 'answer' else task['template']).encode()
        stream = BytesIO()
        with ZipFile(stream, 'w', ZIP_DEFLATED, compresslevel=6) as archive:
            for name, content in files.items():
                entry = '深海寻宝/' + name
                # 固定生成时间，方便 --check 逐字节核对。
                info = ZipInfo(entry)
                info.compress_type = ZIP_DEFLATED
                archive.writestr(info, content)
        outputs[filename] = stream.getvalue()
    return outputs


def rewrite_answer(task, rewrite):
    source = task['answer']
    number = task['section']
    flavor = rewrite['filename'][-4]
    if number == 1:
        old = 'self.energy = energy' if flavor == 'a' else 'robot.energy -= cost'
    elif number == 2:
        old = 'self.score += points'
    elif number == 3:
        old = 'rows.append((robot.name, robot.energy, robot.score))'
        if flavor == 'b':
            old += '\n        total += robot.score'
    elif flavor == 'a':
        old = 'if robot.collect(cost, points):\n        return "寻宝成功"'
    else:
        old = 'cost, points = ZONES[zone]'
    replacement = rewrite['code'].replace('\n', '\n' + ' ' * (8 if number in (2, 3) else 4))
    if number == 4 and flavor == 'b':
        replacement += '\n    ' + old
    assert source.count(old) == 1, (task['id'], old)
    return source.replace(old, replacement, 1)
