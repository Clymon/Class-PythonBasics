#!/usr/bin/env python3
"""从第三讲四份MD生成课堂HTML、单文件、学生题库与教师讲评。"""
import argparse
import json
from pathlib import Path
from build_first_session import parse_sources, render, ROOT
from build_standalone import build as pack

SOURCES=ROOT/'course-design/teaching-notes/S03-第三讲4小节'
OUTPUT=ROOT/'courseware/历史工作稿/课堂展示_第3课_分支程序控制结构.html'
PORTABLE=OUTPUT.with_name(OUTPUT.stem+'_单文件.html')
BANK=ROOT/'course-design/teacher-resources/S03-练习与教师答案.json'
STUDENT=ROOT/'course-design/exercise-bank/S03-第三讲配套习题.txt'
TEACHER=ROOT/'course-design/teacher-resources/S03-练习讲评与答案.txt'

def exercise_outputs(tasks):
    student='''Python第三讲｜分支程序控制结构配套习题
2026-10-22。与当前课件S03题号逐题一致，共16题，S03-01—15必做，S03-16选做。
先读要求，再编写对应.py。每输入一行按一次回车；不添加input提示。输入文字不属于程序输出。不需要输入的题直接运行。只使用已讲语法，分支用 if/elif/else。
每题跑题目中全部数据；第二组只换输入不改源码。课堂系统提交本节.py及逐组输入/输出文本；源码写法也要符合每题要求。排错题附原报错、出错行、具体修改和复测结果。完整答案另存教师材料。
S03-12先运行给出的错误起始代码。

'''
    teacher='Python第三讲｜教师参考答案与讲评\n2026-10-22。答案不进入学生HTML/TXT；所有数据均为虚构教学数据。\n\n'
    for t in tasks:
        student+='='*60+f'\n{t["id"]} {t["title"]}\n第{t["section"]}小节；{t.get("mode","必做")}；文件：{t["filename"]}\n\n'+t['prompt']+'\n'
        if t.get('starter'):student+='\n先输入这段代码并运行，记录原报错，再修改：\n'+t['starter']+'\n'
        for n,c in enumerate(t['cases'],1):
            student+=f'\n第{n}次运行：\n'
            student+=('依次输入，每行后按一次回车：\n'+'\n'.join(c['input'])+'\n' if c['input'] else '写好后直接运行，不需要键盘输入。\n')
            student+='屏幕上应显示：\n'+c['output']
            if c.get('explanation'):student+='解释：'+c['explanation']+'\n'
            for filename,content in c.get('files',{}).items():student+=f'打开{filename}，里面应保存：\n'+content
        student+=('\n自测要点：\n' if t.get('statement_style')=='problem' else '\n完成标准：\n')+'\n'.join('- '+x for x in t['checks'])+'\n\n卡住再看提示：'+t['hint']+'\n\n'
        teacher+=f'{t["id"]} {t["title"]}\n\n'+t['answer']+'\n\n讲评：'+'；'.join(t['checks'])+'。\n\n'
    return {STUDENT:student,TEACHER:teacher}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true');args=parser.parse_args()
    pages,digest=parse_sources(SOURCES)
    tasks=json.loads(BANK.read_text())
    outputs={OUTPUT:render(pages,digest,'第三讲4小节 · 分支程序控制结构'),**exercise_outputs(tasks)}
    for path,content in outputs.items():
        if args.check:
            if not path.exists() or path.read_text()!=content:raise SystemExit(f'需重新生成：{path}')
        else:path.write_text(content)
    portable,count=pack(OUTPUT)
    if args.check:
        if not PORTABLE.exists() or PORTABLE.read_text()!=portable:raise SystemExit('单文件需重新生成')
    else:PORTABLE.write_text(portable)
    print(f'通过：S03四节各45分钟，{len(pages)}页、{len(tasks)}题；单文件{len(portable.encode())/1024/1024:.1f} MiB，内嵌{count}项资源。')

if __name__=='__main__':main()
