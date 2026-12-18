#!/usr/bin/env python3
"""从教师题库生成不含答案的中文练习卡及教师讲评稿。"""
from pathlib import Path
import json
import argparse
ROOT = Path(__file__).resolve().parents[2]
BANK = ROOT/'course-design/teacher-resources/S01-中文练习与教师答案.json'
STUDENT = ROOT/'course-design/S01-首次课4小节-学生任务卡.md'
TEACHER = ROOT/'course-design/teacher-resources/S01-中文练习讲评与答案.md'
HEL = ROOT/'course-design/exercise-bank/S01-赫尔辛基首次课习题-中文适配版.txt'

def hel_output(tasks):
    text='''赫尔辛基Python教程｜首次课习题（中文适配版）
版本：S01课件配套版 v2，2026-10-21
用途：供教师复制到课堂练习系统；UTF-8纯文本，非平台专用导入格式。

一、与课件的对应关系
本版与现行53页课件、学生任务卡共用同一份题目数据，共20题：17道基础任务、3道综合选做。HEL01对应课件H01，依此类推；HEL只是题库标识，同一题不需要重复做，提交文件统一使用课件中的h01.py等名称。
按实际讲授顺序编排：第1小节HEL01—02，第2小节HEL03—08，第3小节HEL09—12及HEL17，第4小节HEL13—16；最后HEL18—20为达标后加练或课后选做。HEL17放在HEL13之前是因为文件输出在第3小节讲授，不是漏题。
本版已替代旧版“21道原题候选库”，旧题号含义不能沿用。旧题完整归档于docs/project/history/2026-10-21-HEL配套统一前/，逐题去向见course-design/S01-HEL习题与课件配套调整表.md。导入平台时使用“S01课件配套版v2”分组；旧版题目不应按相同题号直接覆盖。

二、怎样运行、检查和提交
先读每题要求，再编写对应.py文件。需要键盘输入时，每输入一行按一次回车；不需要输入的题，写好后直接运行。题面未要求时，不添加input提示文字。
屏幕应显示的内容不包含你键入的输入、运行按钮提示或Process finished。标点、空格和换行按样例；数值题使用已学的print逗号形式，平均值和金额按Python默认数值格式显示。
每题运行全部测试；有输入的题第二轮只换输入，不改源码，不把结果写死。固定变量题按题目要求计算，验收同时检查源码。除非题面另有说明，不要求异常处理、固定小数位、循环或条件判断。
通过课堂系统提交本题.py及带题号运行文本；文件题还交生成的.txt。平台不能传附件时粘贴源码、运行文本和文件内容，本地保留原文件。出错时记录“错误类型→出错行→改哪里→重跑结果”。
完整答案仅在教师材料，不在本题库或学生课件中。卡住时再读每题提示。

三、参考与改编说明
教学方法参考University of Helsinki / Agile Education Research group，Python Programming MOOC 2026 Part 1。原作者：Erkki Kaila、Antti Laaksonen、Matti Luukkainen；部分习题由Arto Hellas编写。
原课程：https://programming-26.mooc.fi/part-1/
作者及许可：https://programming-26.mooc.fi/credits/
原题源码：https://github.com/rage/programming-26/tree/main/data/part-1
原材料及本中文改编采用CC BY-NC-SA 4.0：https://creativecommons.org/licenses/by-nc-sa/4.0/
本版为本课程重新编排的配套练习，包含本地原创题与原题目标的重组；不是官方中文逐题译本，不承诺通过原站TMC测试，也不宣称涵盖原Part 1全部题目。HEL04吸收Minutes in a year，HEL19吸收Sum and mean；文件输出等为本课程增补。具体来源关系见逐题调整表。

四、习题正文
'''
    for t in sorted(tasks,key=lambda task:(task['section'],int(task['id'][1:]))):
        label='HEL'+t['id'][1:]
        text+='\n'+'='*60+f'\n题号：{label}\n课件题号：{t["id"]}\n题目：{t["title"]}\n安排：第{t["section"]}小节；{t.get("mode","必做")}\n训练：{t["goal"]}\n提交文件：{t["filename"]}及运行结果文本'+('、生成的.txt文件' if any(c.get('files') for c in t['cases']) else '')+'\n\n【要完成什么】\n'+t['prompt']+'\n'
        for n,c in enumerate(t['cases'],1):
            text+=f'\n【第{n}次运行】\n'
            if c['input']:
                text+='运行后，依次输入下面的内容，每输入一行按一次回车：\n'+'\n'.join(c['input'])+'\n'
            else:text+='写好代码后，直接点击运行，不需要键盘输入。\n'
            text+='\n屏幕上应显示：\n'+c['output']
            for filename,content in c.get('files',{}).items():
                text+=f'\n在项目中打开{filename}，里面应保存：\n'+content
        text+='\n【完成标准】\n'+''.join(f'{i}. {check}。\n' for i,check in enumerate(t['checks'],1))
        text+='\n【卡住再看提示】\n'+t['hint']+'\n'
    return text

def outputs():
    tasks=json.loads(BANK.read_text())
    student='''# 第一次课中文练习卡｜从输出到输入与计算

2026-10-21。按“短示范→同能力小题→换输入复测→独立迁移”完成，每题独立新建文件，不必拼成一个大程序。题面为中文情境重新编写，教学推进参照赫尔辛基MOOC；并非原题逐句译本。

## 怎样运行与提交

每题先读要求和样例，再在PyCharm写.py并运行。需要输入的题，每输入一行就按一次回车；只要求显示固定文字或计算结果的题，写好代码后直接点击运行。示范中的输入提示用于帮助理解，本题未要求时不要增加提示文字。样例的输入不属于程序输出。

先在本机逐题核对，节末通过课堂系统集中提交本节.py及带题号的运行文本；文件题还须提交生成的.txt。平台不支持附件时粘贴源码、运行文本及文本文件内容，本地保留原文件。每题至少运行全部样例；不能仅凭截图判定完成。运行卡住时按“错误类型→出错行→改动→重跑”记录。H01—H17为课堂基础任务；H18—H20为达标后加练或课后选做，H16完成后任选一题，不要求三题全部挤入课堂。

只用虚构昵称、地点和书名练习，不填写真实敏感信息。先独立尝试，求助时说明卡在哪一步；任何外部答案须本人运行解释。

'''
    teacher='# S01中文练习｜教师讲评与答案\n\n教师材料，不随学生题卡分发。先看学生能否解释与改写，再看输出；不能仅以答案文本相同判分。\n\n'
    for t in sorted(tasks,key=lambda task:(task["section"],int(task["id"][1:]))):
        student+=f'## {t["id"]} {t["title"]}\n\n第{t["section"]}小节；{t.get("mode","必做")}；文件：`{t["filename"]}`。训练：{t["goal"]}。\n\n{t["prompt"]}\n\n'
        for n,c in enumerate(t['cases'],1):
            if c['input']:
                student+=f'第{n}次试一试：运行后，输入下面的内容。每输入一行，按一次回车。\n\n```text\n'+ '\n'.join(c['input'])+'\n```\n\n屏幕上应显示：\n\n'
            else:
                student+='写好代码后，直接点击运行。屏幕上应显示：\n\n'
            student+='```text\n'+c['output'].rstrip()+'\n```\n\n'
            for filename,content in c.get('files',{}).items():
                student+=f'打开`{filename}`，里面应保存：\n\n```text\n'+content.rstrip()+'\n```\n\n'
        student+='自查：'+'；'.join(t['checks'])+'。\n\n卡住再看提示：'+t['hint']+'\n\n'
        teacher+=f'## {t["id"]} {t["title"]}\n\n```python\n{t["answer"]}\n```\n\n观察：'+ '；'.join(t['checks'])+'。\n\n只给下一步提示：'+t['hint']+'\n\n'
    student+='''## 完成后的同难度变体

- 第1节：给班级值日写三行提示，保持一行一条。
- 第2节：把失物纸条改为图书预约，仍接收两项文字信息。
- 第3节：换座位排数、每排人数和空位，先口算再运行。
- 第4节：在副本改变每页价格，用新数据验证；不要为排版引入未讲语法。

## 节末验收

第1节能说明程序/Python/PyCharm的用途，按图运行并完成H01、H02；第2节完成H03—H08，区分文字与计算，换输入而不改源码；第3节完成H09—H12和H17，解释当前值与类型，实际打开notice.txt核对；第4节从空白完成H16并通过两轮，达标后H18—H20任选一题继续练习或课后完成。每项登记“通过/需修改”，未完成者保留相同标准补验收。教师还会现场换一个值检查，不以提交次数代替掌握。
'''
    return {STUDENT:student,TEACHER:teacher,HEL:hel_output(tasks)}

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--check',action='store_true');args=ap.parse_args()
    for p,s in outputs().items():
        if args.check:
            if not p.exists() or p.read_text()!=s:raise SystemExit(f'需重新生成：{p}')
        else:p.write_text(s)
    print('通过：20题HEL配套题库、学生题卡与教师讲评稿已同步（17必做/3选做）；学生材料不含答案。')
if __name__=='__main__':main()
