"""Run the packaged project through the same milestones students follow."""
import ast
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


BORROW_TWO = ('1', '小林', '西游记', '1', '小陈', '三国演义')
MENU_LINE = '1 登记借书   2 查看记录   3 归还书籍   0 退出'

ECHO_INPUT = """\
import builtins
from runpy import run_path

read_input = builtins.input

def echo_input(prompt):
    answer = read_input(prompt)
    print(answer)
    return answer

builtins.input = echo_input
run_path('main.py', run_name='__main__')
"""


def run(cwd, script, inputs=()):
    stdin = ''.join(line + '\n' for line in inputs)
    return subprocess.check_output(
        [sys.executable, '-X', 'utf8', script], cwd=cwd, input=stdin, text=True, timeout=10)


def require(output, *lines):
    for line in lines:
        assert line in output, (line, output)


def capture_overview(teacher):
    runs = (
        ('第一次运行', '已读取 0 条记录。', (
            (BORROW_TWO[:3], ('已登记，编号 1。',)),
            (BORROW_TWO[3:], ('已登记，编号 2。',)),
            (('3', '1'), ('已归还，编号 1。',)),
            (('2',), ('1  小林  西游记  已归还', '2  小陈  三国演义  借出')),
            (('0',), ('已保存 2 条记录。', '已退出。')),
        )),
        ('第二次运行', '已读取 2 条记录。', (
            (('2',), ('1  小林  西游记  已归还', '2  小陈  三国演义  借出')),
            (('1', '小周', '水浒传'), ('已登记，编号 3。',)),
            (('0',), ('已保存 3 条记录。', '已退出。')),
        )),
    )
    captured, excerpts = [], []
    with TemporaryDirectory() as temp:
        work = Path(temp)
        for name in ('main.py', 'loans.py', 'storage.py'):
            shutil.copyfile(teacher / name, work / name)
        for session, expected_start, actions in runs:
            inputs = ''.join(value + '\n' for values, _ in actions for value in values)
            output = subprocess.check_output([sys.executable, '-X', 'utf8', '-c', ECHO_INPUT],
                                             cwd=work, input=inputs, text=True, timeout=10)
            started, *chunks = output.split(MENU_LINE + '\n')
            require(started, expected_start)
            assert len(chunks) == len(actions)
            summary = [expected_start]
            for (values, expected), chunk in zip(actions, chunks):
                require(chunk, '选择功能：' + values[0], *expected)
                summary.extend(expected)
            captured.append((started.strip(), [chunk.strip() for chunk in chunks]))
            excerpts.append((session, '\n'.join(summary)))

    (_, first_run), (reopened, second_run) = captured
    borrow, borrow_again, return_book, view, save = first_run
    restored, next_borrow, _ = second_run
    features = {
        '登记借书': [('', '\n'.join((MENU_LINE, borrow, '', borrow_again)))],
        '归还书籍': [('', '\n'.join((MENU_LINE, return_book)))],
        '查看记录': [('', '\n'.join((MENU_LINE, view)))],
        '保存与恢复': [
            ('第一次运行 · 退出并保存', save),
            ('第二次运行 · 重新打开', '\n'.join(('$ python main.py', reopened, restored, next_borrow))),
        ],
    }
    return {'features': features, 'excerpts': excerpts}


def use_reference(student, teacher, filename, *functions):
    """Fill only the functions needed during this part of the lesson."""
    target = student / filename
    guide = (teacher / filename).read_text(encoding='utf-8')
    answers = {node.name: ast.get_source_segment(guide, node)
               for node in ast.parse(guide).body if isinstance(node, ast.FunctionDef)}
    source = target.read_text(encoding='utf-8')
    lines = source.splitlines(keepends=True)
    for node in reversed(ast.parse(source).body):
        if isinstance(node, ast.FunctionDef) and node.name in functions:
            lines[node.lineno - 1:node.end_lineno] = [answers[node.name] + '\n']
    target.write_text(''.join(lines), encoding='utf-8')


def verify_project(folder, teacher=None):
    teacher = Path(teacher) if teacher is not None else folder / '教师参考'
    student = folder / '学生实训'
    work = folder / '验收副本'
    shutil.copytree(student, work)
    record_file = work / '借阅记录.json'

    require(run(work, 'main.py', ('2', '0')), '暂无借阅记录。', '已退出。')

    use_reference(work, teacher, 'loans.py', 'borrow_book')
    output = run(work, 'main.py', (*BORROW_TWO, '1', '小周', '   ',
                                  '1', '   ', '水浒传', '2', '0'))
    require(output, '已登记，编号 1。', '已登记，编号 2。', '姓名和书名都要填写。',
            '1  小林  西游记  借出', '2  小陈  三国演义  借出')
    assert output.count('姓名和书名都要填写。') == 2
    assert '编号 3' not in output and not record_file.exists()
    output = run(work, 'main.py', ('1', '  小周 ', ' 水浒传 ', '2', '0'))
    require(output, '1  小周  水浒传  借出')

    use_reference(work, teacher, 'loans.py', 'return_book')
    use_reference(work, teacher, 'main.py', 'read_number')
    output = run(work, 'main.py', (*BORROW_TWO, '3', 'abc', '3', '99', '3', '1',
                                  '3', '1', '2', '3', '2', '2', '0'))
    require(output, '请输入整数编号。', '找不到编号 99。', '已归还，编号 1。',
            '编号 1 已经归还。', '1  小林  西游记  已归还', '2  小陈  三国演义  借出',
            '已归还，编号 2。', '2  小陈  三国演义  已归还')
    assert not record_file.exists()

    use_reference(work, teacher, 'storage.py', 'write_json')
    use_reference(work, teacher, 'main.py', 'save_on_exit')
    main_path = work / 'main.py'
    text = main_path.read_text(encoding='utf-8')
    marker = '# 第 3、4 小节的存档函数导入位置。'
    assert marker in text
    main_path.write_text(text.replace(marker, 'from storage import save_records'), encoding='utf-8')
    output = run(work, 'main.py', (*BORROW_TWO, '3', '1', '0'))
    require(output, '已读取 0 条记录。', '已归还，编号 1。', '已保存 2 条记录。')
    stage_three = record_file.read_bytes()
    rows = json.loads(stage_three)
    assert [(row['number'], row['title'], row['returned']) for row in rows] == [
        (1, '西游记', True), (2, '三国演义', False),
    ]
    require(run(work, 'main.py'), '发现已有存档。完成读取功能后可继续。')
    assert record_file.read_bytes() == stage_three

    use_reference(work, teacher, 'storage.py', 'load_records')
    use_reference(work, teacher, 'main.py', 'load_at_start')
    text = main_path.read_text(encoding='utf-8')
    main_path.write_text(text.replace('from storage import save_records',
                                      'from storage import load_records, save_records'), encoding='utf-8')
    output = run(work, 'main.py', ('2', '1', '小周', '水浒传', '0'))
    require(output, '已读取 2 条记录。', '1  小林  西游记  已归还',
            '2  小陈  三国演义  借出', '已登记，编号 3。', '已保存 3 条记录。')
    original = record_file.read_bytes()
    for bad in (b'[', b'{}', b'[{}]'):
        record_file.write_bytes(bad)
        output = run(work, 'main.py')
        require(output, '存档无法读取，原文件已保留。')
        assert '选择功能' not in output and record_file.read_bytes() == bad
    record_file.write_bytes(original)
    require(run(work, 'main.py', ('2', '0')), '已读取 3 条记录。',
            '1  小林  西游记  已归还', '3  小周  水浒传  借出')
    assert record_file.read_bytes() == original
    assert not record_file.with_suffix('.tmp').exists()
    print('四节代码与菜单验收通过，包括两次运行读回和损坏存档原样保留。')


def verify_examples(folder, pages):
    """Run every classroom example in a clean empty directory to guarantee 100% self-containment."""
    checked = 0
    with TemporaryDirectory() as sandbox:
        work = Path(sandbox)
        for page in pages:
            if page['fields'].get('执行校验') != '是':
                continue
            demo = work / f'{page["id"]}.py'
            demo.write_text(page['code'] + '\n', encoding='utf-8')
            output = run(work, demo.name)
            filename = page['fields'].get('结果文件')
            if filename:
                output = (work / filename).read_text(encoding='utf-8')
            assert output.strip() == page['evidence'].strip(), (page['id'], output, page['evidence'])
            checked += 1
    assert checked == 11, checked
    print(f'{checked} 组课堂示范已在空白沙箱目录独立运行，输出与投影 100% 一致。')
