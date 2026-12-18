#!/usr/bin/env python3
"""从第四讲四节MD生成课件、单文件和同源学生/教师/填空题卡。"""
import argparse
import json
from build_first_session import parse_sources, render, ROOT
from build_standalone import build as pack

SOURCES=ROOT/'course-design/teaching-notes/S04-第四讲4小节'
BANK=ROOT/'course-design/teacher-resources/S04-练习与教师答案.json'
OUTPUT=ROOT/'courseware/历史工作稿/课堂展示_第4课_循环程序控制结构.html'
PORTABLE=OUTPUT.with_name(OUTPUT.stem+'_单文件.html')
STUDENT=ROOT/'course-design/exercise-bank/S04-第四讲配套习题.txt'
TEACHER=ROOT/'course-design/teacher-resources/S04-练习讲评与答案.txt'
FILL=ROOT/'course-design/exercise-bank/S04-第四讲配套习题-关键行填空版.txt'

def exercise_outputs(tasks,pages):
    student='''Python第四讲｜循环程序控制结构配套习题
2026-10-29。S04-01—15、补充题S04-17必做，S04-16选做。S04-17在第一小节S04-04后完成，原题号不变。文件名、题面、示例与课件一致。
先读题目描述，再编写指定.py。每项键盘输入后按回车；首行若是记录条数，不把条数当作一条数据。不额外添加input提示。每个示例重新运行，代码不变。
提交各题.py及每组输入/输出记录。S04-12先运行原始代码，等待输入时观察，手动停止，再修复；另附停止前现象和修改说明。课堂平台尚未自动上传题目。

'''
    teacher='Python第四讲｜教师参考答案与讲评\n2026-10-28。完整答案不进入学生题卡和HTML；数据均为虚构教学数据。\n\n'
    fill='Python第四讲｜关键行填空版\n2026-10-28。先读同一道题的要求，再补空；通过全部示例后回到空白文件独立编写。S04-08、15独立任务及16选做不提供填空。\n\n'
    for t in tasks:
        p=next(p for p in pages if p['id']=='s04-task-'+t['id'][-2:])
        heading='='*56+f'\n{t["id"]} {t["title"]}\n第{t["section"]}小节；{t["mode"]}；文件：{t["filename"]}\n\n'
        body=t['prompt']+'\n'
        starter=('\n先原样运行以下错误代码，观察后点击停止，再修改：\n'+t['starter']+'\n') if t.get('starter') else ''
        examples=''
        for n,c in enumerate(t['cases'],1):
            examples+=f'\n示例{n}（'+('修复后复测' if t.get('starter') else '重新运行程序')+'）：\n'
            examples+=('依次输入，每项后按回车：\n'+'\n'.join(c['input'])+'\n') if c['input'] else '直接运行，不需要键盘输入。\n'
            examples+='屏幕上应显示：\n'+c['output']+'解释：'+c['explanation']+'\n'
        checks='\n自测要点：\n'+'\n'.join('- '+x for x in t['checks'])+'\n'
        student+=heading+body+starter+examples+checks+'\n卡住时再看：'+t['hint']+'\n\n'
        teacher+=heading+t['answer']+'\n'+checks+'\n讲评提示：'+t['hint']+'\n\n'
        if t.get('fill'):fill+=heading+body+starter+'\n代码提示（只补________）：\n'+t['fill']+'\n'+examples+checks+'\n'
    return {STUDENT:student,TEACHER:teacher,FILL:fill}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true');args=parser.parse_args()
    pages,digest=parse_sources(SOURCES);tasks=json.loads(BANK.read_text())
    outputs={OUTPUT:render(pages,digest,'第四讲4小节 · 循环程序控制结构'),**exercise_outputs(tasks,pages)}
    for path,content in outputs.items():
        if args.check:
            if not path.exists() or path.read_text()!=content:raise SystemExit(f'需重新生成：{path}')
        else:path.write_text(content)
    portable,count=pack(OUTPUT)
    if args.check:
        if not PORTABLE.exists() or PORTABLE.read_text()!=portable:raise SystemExit('第四讲单文件需重新生成')
    else:PORTABLE.write_text(portable)
    print(f'通过：S04四节各45分钟，{len(pages)}页、{len(tasks)}题，单文件{len(portable.encode())/1024/1024:.1f} MiB、内嵌{count}项资源。')
if __name__=='__main__':main()
