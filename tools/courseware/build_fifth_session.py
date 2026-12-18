#!/usr/bin/env python3
"""从第五讲四节MD生成课件、单文件和同源学生/教师/填空题卡。"""
import argparse
import json
from build_first_session import parse_sources, render, ROOT
from build_standalone import build as pack

SOURCES=ROOT/'course-design/teaching-notes/S05-第五讲4小节'
BANK=ROOT/'course-design/teacher-resources/S05-练习与教师答案.json'
OUTPUT=ROOT/'courseware/历史工作稿/课堂展示_第5课_循环综合.html'
PORTABLE=OUTPUT.with_name(OUTPUT.stem+'_单文件.html')
STUDENT=ROOT/'course-design/exercise-bank/S05-第五讲配套习题.txt'
TEACHER=ROOT/'course-design/teacher-resources/S05-练习讲评与答案.txt'
FILL=ROOT/'course-design/exercise-bank/S05-第五讲配套习题-关键行填空版.txt'

def exercise_outputs(tasks,pages):
    student='''Python第五讲｜循环综合：嵌套循环、图形与素数配套习题
2026-10-28。S05-01—15必做，S05-16选做。文件名、题面、示例与课件一致。
先读题目描述，再编写指定.py。每项键盘输入后按回车，不额外添加input提示；每个示例重新运行，代码不变。
提交各题.py及每组输入/输出记录。填空题要补多行语句，注意缩进层次。课堂平台尚未自动上传题目。

'''
    teacher='Python第五讲｜教师参考答案与讲评\n2026-10-28。完整答案不进入学生题卡和HTML；数据均为虚构教学数据。\n\n'
    fill='Python第五讲｜关键行填空版\n2026-10-28。每题要补 2—4 行语句（不再只补一个条件），注意缩进层次；通过全部示例后回到空白文件独立编写。S05-16选做不提供填空。\n\n'
    for t in tasks:
        heading='='*56+f'\n{t["id"]} {t["title"]}\n第{t["section"]}小节；{t.get("mode","必做")}；文件：{t["filename"]}\n\n'
        body=t['prompt']+'\n'
        examples=''
        for n,c in enumerate(t['cases'],1):
            examples+=f'\n示例{n}：\n'
            examples+=('输入：\n'+'\n'.join(c['input'])+'\n') if c['input'] else '输入：无，直接运行。\n'
            examples+='输出：\n'+c['output']+'解释：'+c['explanation']+'\n'
        checks='\n自测要点：\n'+'\n'.join('- '+x for x in t['checks'])+'\n'
        student+=heading+body+examples+checks+'\n卡住时再看：'+t['hint']+'\n\n'
        teacher+=heading+t['answer']+'\n'+checks+'\n讲评提示：'+t['hint']+'\n\n'
        if t.get('fill'):fill+=heading+body+'\n代码提示（补 2—4 行）：\n'+t['fill']+'\n'+examples+checks+'\n'
    return {STUDENT:student,TEACHER:teacher,FILL:fill}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true');args=parser.parse_args()
    pages,digest=parse_sources(SOURCES);tasks=json.loads(BANK.read_text())
    outputs={OUTPUT:render(pages,digest,'第五讲4小节 · 循环综合'),**exercise_outputs(tasks,pages)}
    for path,content in outputs.items():
        if args.check:
            if not path.exists() or path.read_text()!=content:raise SystemExit(f'需重新生成：{path}')
        else:path.write_text(content)
    portable,count=pack(OUTPUT)
    if args.check:
        if not PORTABLE.exists() or PORTABLE.read_text()!=portable:raise SystemExit('第五讲单文件需重新生成')
    else:PORTABLE.write_text(portable)
    print(f'通过：S05四节各45分钟，{len(pages)}页、{len(tasks)}题，单文件{len(portable.encode())/1024/1024:.1f} MiB、内嵌{count}项资源。')
if __name__=='__main__':main()
