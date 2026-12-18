#!/usr/bin/env python3
"""从 S11 讲稿和题库生成课堂 HTML、学生题卡和教师讲评。`--check` 核对生成物并运行代码。"""
import argparse
from html import escape
from textwrap import indent
import json
import subprocess
import sys

from build_first_session import ROOT, parse_sources, render
from s11_dive import MISSION_PAGE, render_missions, teaching_view
from s11_pygame import build_archives

DESIGN = ROOT / 'course-design'
SOURCES = DESIGN / 'teaching-notes/S11-第十一讲4小节'
BANK = DESIGN / 'teacher-resources/S11-练习与教师答案.json'
STUDENT = DESIGN / 'exercise-bank/S11-第十一讲配套习题.txt'
TEMPLATE = STUDENT.with_name(STUDENT.stem + '-模板版.txt')
TEACHER = BANK.with_name('S11-练习讲评与答案.txt')
DECK = ROOT / 'courseware/历史工作稿/课堂展示_第11课_类与对象.html'

MISSIONS = DECK.with_name(MISSION_PAGE)
DIVE_ASSETS = ROOT / 'assets/courseware/s11-dive'


def examples(cases):
    parts = []
    for number, case in enumerate(cases, 1):
        title = f'复测 {number}' if case.get('extra') else f'示例 {number}'
        values = '\n'.join(case['input']) or '（无键盘输入，直接运行）'
        code_change = ''
        if 'replace' in case:
            old, new = case['replace']
            code_change = f'参考程序变更\n{old}\n改为\n{new}\n'
        parts.append(f'{title}\n{code_change}输入\n{values}\n输出\n{case["output"]}说明  {case["explanation"]}')
    return '\n\n'.join(parts)


def exercise_files(tasks):
    student = ['''Python 第十一讲｜深海寻宝任务
解压学生工程，用 PyCharm 运行 play.py。每步先想谁的状态要变，再找本关文件中负责该动作的代码。点「出航」完成首航。用「调整航线」换船或海域并确认。试潜、充电、刷新战报和新一局在「港口作业」里。点「打开编程实验台」选模块，修改后保存并按 R。当前战绩保留，确认新一局才重新整备。
S11-01 至 S11-04 依次为持续运行的游戏接入船体、采集、战报与调度，S11-05 充电台为选做。
''']
    template = ['''Python 第十一讲｜深海寻宝起步代码
每关按文件名独立保存。先运行，确认看到现有输出，再修改题卡指定的位置。
''']
    teacher = ['''Python 第十一讲｜深海寻宝教师讲评
各参考程序可分别运行。游戏内开新一局，请在「港口作业」选「新一局」并确认。独立的文字复测使用临时副本。
验收留意第二回合是否用上一回合留下的状态，以及失败是否保留电量和积分。
''']
    for task in tasks:
        heading = f'{"=" * 56}\n{task["id"]} {task["title"]}｜{task["tier"]} · {task["mode"]}\n文件  {task["filename"]}'
        checks = '\n'.join(f'- {check}' for check in task['checks'])
        steps = '\n\n'.join(
            f'{i}. {row["goal"]}\n{row["think"]}\n游戏验收  {row["test"]}'
            for i, row in enumerate(task['practice'], 1))
        hints = '\n\n'.join(
            f'{i}. {row["goal"]}\n{row["where"]}\n{row["code"]}'.rstrip()
            for i, row in enumerate(task['practice'], 1))
        rewrites = '\n\n'.join(f'{r["title"]}\n另存基础文件为 {r["filename"]}，在本模块点「切换文件」选择对应改写版本，保存后应用代码。\n'
                                  f'{r["goal"]}\n{r["test"]}\n提交 {r["filename"]}'
                                  for r in task.get('rewrites', []))
        public = [case for case in task['cases'] if not case.get('extra')]
        extra = [case for case in task['cases'] if case.get('extra')]
        targets = '\n'.join(task['game_checks'])
        setup = "\n".join(task["setup"])
        student.append(f'{heading}\n\n任务描述\n{task["brief"]}\n\n前置准备\n{setup}\n\n验收条件\n{targets}\n\n'
                       f'详细步骤\n{steps}\n\n改写练习\n{rewrites}\n\n独立试一试\n{task["transfer"]}\n'
                       f'通过后在课堂练习系统提交 {task["filename"]}。\n\n'
                       f'按步号查提示\n{hints}\n\n文字复测\n{examples(public)}\n\n{examples(extra)}\n')
        template.append(f'{heading}\n\n{task["template"]}\n')
        teacher.append('改写验收\n' + rewrites + '\n')
        teacher.append(f'{heading}\n\n{task["answer"]}\n典型问题\n{task["review"]}\n\n'
                       f'验收\n{checks}\n\n{examples(public)}\n\n追加验收\n{examples(extra)}\n')
    return {STUDENT: '\n'.join(student), TEMPLATE: '\n'.join(template), TEACHER: '\n'.join(teacher)}

def run(code, values=()):
    return subprocess.run(
        [sys.executable, '-X', 'utf8', '-c', code],
        input=''.join(f'{value}\n' for value in values),
        text=True, capture_output=True, timeout=5, check=False,
    )


def verify_tasks(tasks, pages, deck):
    count = 0
    assert '教师备注（不上屏）' not in deck
    for task in tasks:
        target = next(page for page in pages if page['id'] == (
            's11-challenge' if task['mode'] == '选做' else f's11-task-{task["id"][-2:]}'
        ))
        assert target['lesson'] == task['section'] and task['filename'] in target['task']
        assert target['optional'] == (task['mode'] == '选做') and not target['code']
        assert escape(task['answer']) not in deck, f'{task["id"]} 完整答案进入课堂页'
        starter = run(task['template'], task['starter_input'])
        assert starter.returncode == 0, (task['id'], starter.stderr)
        public_sample = task['cases'][0]['output'].splitlines()
        shown = target['evidence'].splitlines()
        if task['id'] == 'S11-02':
            assert [line for line in public_sample if line in shown] == shown[1:]
        else:
            assert shown[-len(public_sample):] == public_sample
        for case in task['cases']:
            code = task['answer']
            if 'replace' in case:
                original, variant = case['replace']
                assert code.count(original) == 1, (task['id'], original)
                code = code.replace(original, variant, 1)
            result = run(code, case['input'])
            assert case['check']['type'] == 'exact' and result.returncode == 0
            assert result.stdout == case['output'], (task['id'], case['input'], result.stdout, case['output'])
            count += 1
    return count


def verify_demos(pages):
    by_id = {page['id'].removeprefix('s11-'): page for page in pages}
    model, _, initialization = by_id['create']['code'].partition('\n\n')
    robots = initialization.split('\nprint(', 1)[0]
    base = f'{model}\n\n{robots}\n'
    list_setup = base + 'robots = [blue, bubble]\n'
    total_setup = list_setup + 'blue.score = 30\nbubble.score = 10\n'
    setup = {'list': base, 'references': base, 'total': total_setup, 'find': list_setup}
    count = 0
    for key, page in by_id.items():
        program = page.get('programming', {})
        if program.get('layout') not in {'code-output', 'execution', 'debug'}:
            continue
        if program['layout'] == 'debug':
            error = run(program['steps'][0]['code'])
            expected = program['steps'][0]['transcript'][0]['text']
            assert error.returncode and error.stderr.strip().splitlines()[-1] == expected
            assert 'line 6, in <module>' in error.stderr
            code = program['steps'][-1]['code']
            rows = program['steps'][-1]['transcript']
            count += 1
        elif program['layout'] == 'execution':
            code = page['code']
            assert all(step['code'] == code for step in program['steps'])
            rows = program['steps'][-1]['transcript']
        else:
            code = page['code']
            rows = program['transcript']
            if key == 'spend':
                calls = 'print(blue.collect(2, 10), blue.energy)\nprint(blue.collect(5, 30), blue.energy)'
                code = '\n\n'.join((model + '\n\n' + indent(code, '    '), robots, calls))
            else:
                code = setup.get(key, '') + code
        expected = '\n'.join(row['text'] for row in rows if row['kind'] == 'output') + '\n'
        result = run(code)
        assert result.returncode == 0 and result.stdout == expected, (key, result.stdout, result.stderr)
        count += 1
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    pages, fingerprint = parse_sources(SOURCES, require_clear=False)
    bank = json.loads(BANK.read_text())
    game, tasks = bank['game'], bank['tasks']
    task_by_id = {task['id']: task for task in tasks}
    deck = render(pages, fingerprint, '第十一讲 · 类与对象｜深海寻宝',
                  layout_stylesheet='s11-classroom.css',
                  page_view=lambda page: teaching_view(page, game, task_by_id))
    missions = render_missions(tasks, pages, game, (DIVE_ASSETS / 'missions.css').read_text(),
                               (DIVE_ASSETS / 'dive.js').read_text())
    assert all(escape(t['answer']) not in missions for t in tasks)
    outputs = {DECK: deck, MISSIONS: missions, **exercise_files(tasks)}
    outputs.update({DECK.with_name(name): data for name, data in build_archives(DIVE_ASSETS, game, tasks).items()})
    case_count = verify_tasks(tasks, pages, deck)
    demo_count = verify_demos(pages)
    for output, content in outputs.items():
        payload = content if isinstance(content, bytes) else content.encode()
        if args.check:
            if not output.is_file() or output.read_bytes() != payload:
                raise SystemExit(f'需重新生成：{output}')
        else:
            output.write_bytes(payload)
    print(f'S11：4×45 分钟，{len(pages)} 页，{len(tasks)} 个基础/选做任务、8 个改写，{case_count} 组基础用例，{demo_count} 项示范执行检查。')


if __name__ == '__main__':
    main()
