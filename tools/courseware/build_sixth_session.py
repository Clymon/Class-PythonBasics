#!/usr/bin/env python3
"""从第六讲四节MD生成课件、单文件和同源学生/教师/填空题卡（分层试点）。"""
import argparse
import json
from build_first_session import parse_sources, render, ROOT
from build_standalone import build as pack

SOURCES=ROOT/'course-design/teaching-notes/S06-第六讲4小节'
BANK=ROOT/'course-design/teacher-resources/S06-练习与教师答案.json'
OUTPUT=ROOT/'courseware/历史工作稿/课堂展示_第6课_猜拳游戏.html'
PORTABLE=OUTPUT.with_name(OUTPUT.stem+'_单文件.html')
STUDENT=ROOT/'course-design/exercise-bank/S06-第六讲配套习题.txt'
TEACHER=ROOT/'course-design/teacher-resources/S06-练习讲评与答案.txt'
FILL=ROOT/'course-design/exercise-bank/S06-第六讲配套习题-关键行填空版.txt'

def example_text(c,i):
    line=['示例'+str(i),'输入：']
    line += (c['input'] if c['input'] else ['（无，直接运行）'])
    line.append('输出：')
    ck=c.get('check',{'type':'exact'})
    if ck['type']=='exact':line.append(c['output'].rstrip('\n'))
    elif ck['type']=='allowed':line.append('（随机，可能是：'+'、'.join(ck['values'])+'）')
    else:line.append('（随机，格式见下）')
    line.append('解释：'+c['explanation'])
    return '\n'.join(line)

def exercise_outputs(tasks,pages):
    student='''Python第六讲｜猜拳游戏（分层试点）配套习题
2026-11-05。S06-01—11必做，S06-12选做。每题标了「基础 / 进阶 / 挑战」。
按自己的层级选入口：A 点开关键行填空补 2—4 行先跑通；B 关掉填空自己重写；C 换数据独立写。走到 C 才算过。
随机题的输出每次可能不同，提交时写明“随机结果”并附运行记录。文件名、题面、示例与课件一致。

'''
    teacher='Python第六讲｜教师参考答案与讲评\n2026-11-05。完整答案不进入学生题卡和HTML；数据均为虚构教学数据。\n\n'
    fill='Python第六讲｜关键行填空版\n2026-11-05。每题补 2—4 行语句；先补空跑通，再关掉填空独立写。S06-12 选做不提供填空。\n\n'
    for t in tasks:
        heading='='*56+f'\n{t["id"]} {t["title"]}｜{t["tier"]}\n第{t["section"]}小节；{t.get("mode","必做")}；文件：{t["filename"]}\n\n'
        body=t['prompt']+'\n'
        examples=''.join('\n'+example_text(c,i)+'\n' for i,c in enumerate(t['cases'],1))
        checks='\n自测要点：\n'+'\n'.join('- '+x for x in t['checks'])+'\n'
        extras=f'\n第一步：{t["first_step"]}\n拓展：{t["extend"]}\n'
        student+=heading+body+extras+examples+checks+'\n'
        teacher+=heading+t['answer']+'\n'+checks+'\n讲评提示：'+t['extend']+'\n\n'
        if t.get('mode')!='选做' and t.get('fill'):
            fill+=heading+body+extras+'\n代码提示（补 2—4 行）：\n'+t['fill']+'\n'+examples+checks+'\n'
    return {STUDENT:student,TEACHER:teacher,FILL:fill}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true');args=parser.parse_args()
    pages,digest=parse_sources(SOURCES);tasks=json.loads(BANK.read_text())
    outputs={OUTPUT:render(pages,digest,'第六讲4小节 · 猜拳游戏'),**exercise_outputs(tasks,pages)}
    for path,content in outputs.items():
        if args.check:
            if not path.exists() or path.read_text()!=content:raise SystemExit(f'需重新生成：{path}')
        else:path.write_text(content)
    portable,count=pack(OUTPUT)
    if args.check:
        if not PORTABLE.exists() or PORTABLE.read_text()!=portable:raise SystemExit('第六讲单文件需重新生成')
    else:PORTABLE.write_text(portable)
    print(f'通过：S06四节各45分钟，{len(pages)}页、{len(tasks)}题，单文件{len(portable.encode())/1024/1024:.1f} MiB、内嵌{count}项资源。')
if __name__=='__main__':main()
