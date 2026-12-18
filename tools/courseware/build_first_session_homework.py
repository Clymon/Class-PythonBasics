#!/usr/bin/env python3
"""生成首次课两道课后综合题，并核对答案、样例及文件覆盖。"""
import argparse
import json
import tempfile
from pathlib import Path
from verify_first_session import run

ROOT = Path(__file__).resolve().parents[2]
BANK = ROOT/'course-design/teacher-resources/课后作业/S01-课后综合题与答案.json'
STUDENT = ROOT/'course-design/exercise-bank/S01-课后作业-两道综合题.txt'
TEACHER = ROOT/'course-design/teacher-resources/课后作业/S01-课后综合题-教师答案与验收.txt'


def build(tasks):
    student='''Python首次课｜课后作业：两道综合题
2026-10-21

两题都完成，单独作为首次课的课后作业。HW01、HW02是新作业，不与课堂H01—H20或HEL01—HEL20重复编号。
只使用本课已学的input、int、float、变量、加减乘除、print、#注释，以及打开、写入和关闭文本文件。输入均符合题面，不要求处理错误输入；不需要判断、循环、函数定义、列表或格式化输出。
每题运行两组测试，第二组只换输入，不改源码。不要额外显示输入提示。每输入一行按一次回车；你键入的内容不算程序输出。数值用默认格式显示，不要求固定小数位；按样例保留标签、空格和换行。
提交到课堂练习系统：hw01.py、hw02.py、第二次运行生成的books.txt，以及hw01_runs.txt、hw02_runs.txt两份运行记录。运行记录分别写清每组输入和对应程序输出。平台不能传附件时粘贴源码、运行记录及books.txt内容，本地保留文件。不要只交截图。

'''
    teacher='Python首次课｜两道课后综合题：教师材料\n2026-10-21。完整答案不随学生题目分发。两题均为课后任务，不计入4×45分钟。\n\n'
    for t in tasks:
        student+='='*60+f'\n{t["id"]}　{t["title"]}\n程序文件：{t["filename"]}\n\n'+t['prompt']+'\n\n【运行后依次输入】\n'
        student+=''.join(f'{i}. {value}\n' for i,value in enumerate(t['inputs'],1))
        student+='\n【程序要完成的事情】\n'+''.join(f'{i}. {value}\n' for i,value in enumerate(t['rules'],1))
        for i,c in enumerate(t['cases'],1):
            student+=f'\n【第{i}次测试】\n运行后，依次输入，每输入一行按一次回车：\n'+'\n'.join(c['input'])+'\n\n屏幕上应显示：\n'+c['output']
            for name in c.get('files',{}):
                student+=f'\n在项目中打开{name}，里面也应是上面的4行。\n'
        student+='\n【交之前检查】\n'+''.join(f'{i}. {value}\n' for i,value in enumerate(t['checks'],1))
        student+='\n【卡住再看提示】\n'+t['hint']+'\n\n'
        teacher+=f'{t["id"]} {t["title"]}\n训练：{t["goal"]}\n参考代码（{t["filename"]}）：\n\n'+t['answer']+'\n\n验收：\n'+'\n'.join(t['checks'])+'\n\n教师追加测试（不提前发给学生）：\n'
        for c in t['extra_cases']:
            teacher+='输入：\n'+'\n'.join(c['input'])+'\n输出：\n'+c['output']
        teacher+='\n现场追问：'+('为什么交通费只加一次？剩余经费是怎么更新的？' if t['id']=='HW01' else '为什么要保存三个阶段的结果？第二次运行后books.txt会留下什么？')+'\n\n'
    return {STUDENT:student, TEACHER:teacher}


def verify(tasks):
    assert [t['id'] for t in tasks] == ['HW01','HW02']
    for t in tasks:
        with tempfile.TemporaryDirectory() as directory:
            for c in t['cases']+t['extra_cases']:
                for name in c.get('files',{}):
                    (Path(directory)/name).write_text('旧记录\n'*8,encoding='utf-8')
                actual,state=run(t['answer'],c['input'],directory)
                assert actual == c['output'], (t['id'],actual)
                for name,content in c.get('files',{}).items():
                    assert (Path(directory)/name).read_text(encoding='utf-8') == content
                    assert state['record'].closed
            # 按学生实际顺序连续运行两组公开数据，检查覆盖而非追加。
            for c in t['cases']:
                run(t['answer'],c['input'],directory)
                for name,content in c.get('files',{}).items():
                    assert (Path(directory)/name).read_text(encoding='utf-8') == content


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    tasks=json.loads(BANK.read_text())
    verify(tasks)
    for path,content in build(tasks).items():
        if args.check:
            assert path.read_text() == content, f'需重新生成：{path}'
        else:path.write_text(content)
    print('通过：2道课后综合题，4组公开样例、2组教师追加数据；UTF-8、文件关闭与连续运行覆盖正确，学生题目与答案分离。')


if __name__ == '__main__':
    main()
