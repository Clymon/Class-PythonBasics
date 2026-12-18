#!/usr/bin/env python3
"""生成第四讲两道独立课后作业，并运行参考答案核对样例。"""
import argparse
import ast
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'course-design/teacher-resources/课后作业/S04-课后综合题与答案.json'
STUDENT = ROOT / 'course-design/exercise-bank/S04-课后作业-两道综合题.txt'
TEACHER = ROOT / 'course-design/teacher-resources/课后作业/S04-课后综合题-教师答案与验收.txt'


def build(check=False):
    tasks = json.loads(SOURCE.read_text())
    assert len(tasks) == 2
    student = """Python第四讲｜课后作业：两道综合题
2026-11-02简化版。两题都做：第1题练for和if，第2题练while和if。
在PyCharm中编写指定.py。每输入一行按一次回车；按示例顺序输入，不要输入解释文字。每组测试重新运行同一程序，不改源码。
提交s04_hw01.py、s04_hw02.py，以及两题的输入和实际输出记录。不要把示例结果写死。

"""
    teacher = 'Python第四讲｜课后综合题教师答案与验收\n2026-11-02简化版。完整答案仅供教师，不进入学生课件或题卡。\n\n'
    covered = set()
    tests = 0
    for task in tasks:
        tree = ast.parse(task['answer'])
        for name in task['required_syntax']:
            kind = getattr(ast, name)
            assert any(isinstance(node, kind) for node in ast.walk(tree)), task['id']
            covered.add(name)
        for node in ast.walk(tree):
            if isinstance(node, (ast.For, ast.While)):
                assert not any(isinstance(child, (ast.For, ast.While))
                               for part in node.body + node.orelse for child in ast.walk(part))
        heading = '=' * 60 + f'\n{task["id"]}　{task["title"]}\n程序文件：{task["filename"]}\n\n'
        student += heading + task['prompt'] + '\n'
        teacher += heading + task['prompt'] + '\n\n参考答案：\n' + task['answer']
        for index, case in enumerate(task['cases'] + task['extra_cases'], 1):
            data = '\n'.join(case['input']) + '\n'
            result = subprocess.run([sys.executable, '-c', task['answer']], input=data,
                                    capture_output=True, text=True, timeout=3)
            assert result.returncode == 0, (task['id'], result.stderr)
            assert result.stdout == case['output'], (task['id'], index, result.stdout)
            tests += 1
            example = f'\n示例{index}（重新运行同一程序）：\n依次输入：\n{data}\n屏幕上应显示：\n{case["output"]}'
            if index <= len(task['cases']):
                example += '\n解释：' + case['explanation'] + '\n'
                student += example
                teacher += example
            else:
                teacher += '\n追加边界测试：\n' + example
        checks = '\n交之前检查：\n' + '\n'.join(f'{i}. {line}' for i, line in enumerate(task['checks'], 1)) + '\n\n'
        student += checks
        teacher += checks + '讲评：' + task['review'] + '\n\n'
    assert covered == {'For', 'While', 'If'}
    for path, content in ((STUDENT, student), (TEACHER, teacher)):
        if check:
            assert path.read_text() == content, f'需重新生成：{path}'
        else:
            path.write_text(content)
    public = sum(len(t['cases']) for t in tasks)
    print(f'通过：2道简化题，{public}组公开样例、{tests - public}组追加边界；分别练for+if、while+if。')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    build(parser.parse_args().check)
