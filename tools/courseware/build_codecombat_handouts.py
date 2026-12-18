from pathlib import Path
import json,html,subprocess,argparse,sys
root=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser(description='从原创关卡源码生成四小节课堂任务单')
parser.add_argument('--source-dir',type=Path,default=Path.home()/'Documents/01-Projects/codecombat-teaching')
parser.add_argument('--check',action='store_true')
args=parser.parse_args()
out=root/'course-design/pilots/CodeCombat原创训练营'
source=args.source_dir.resolve()/'teaching/map-designs.js'
data=json.loads(subprocess.check_output(['node','-e','console.log(JSON.stringify(require(process.argv[1])))',str(source)],text=True))
# Tutorials belong to their four lesson sections; only archived interaction samples are separate.
data=[d for d in data if not d.get('prototype')]
qa=json.loads(subprocess.check_output(['node','-e','console.log(JSON.stringify(require(process.argv[1])))',str(args.source_dir.resolve()/'teaching/qa-cases.js')],text=True))
qa_by_index={item['index']:item for item in qa}
contracts=json.loads((args.source_dir/'teaching/learning-contracts.json').read_text())
expected={}
def write(name,text):
 expected[name]=text
 if not args.check:(out/name).write_text(text)
order={4:1,5:2,1:3,2:4,3:5,6:6}
data.sort(key=lambda d:d.get('lessonOrder',order.get(d['index'],d['index'])))
for d in data:
 if d['index'] in [1,2,3]: d['solution']={1:'hero.moveUp()\nhero.moveRight(2)\nhero.moveDown()\n',2:'hero.moveRight(4)\n',3:'hero.moveUp(2)\nhero.moveRight(3)\nhero.moveDown(2)\nhero.moveRight()\n'}[d['index']]
sections={1:'先走到门岗，再报口令',2:'让变量和条件决定动作',3:'用 for 重复动作',4:'用 while 检查什么时候停止'}
preamble='''CodeCombat 原创训练营｜四小节学生任务单
25软件1班 · 4×45分钟 · 2026-11-04

教学引导安排在各小节对应知识点旁边，做完就继续后面的练习。先完成老师开放的基础任务，再做选做挑战；29关是分层任务库，不要求每节45分钟刷完所有任务。

怎样操作
1. 打开老师发的课堂地址，输入自己的学号，点“进入课堂”。第一次也直接登录，无需创建账号，学习记录会自动建立。127.0.0.1 只适用于服务器这台电脑；机房地址由老师提供。
2. 进入关卡，点“开始”，先观察道路、守卫和机关。左侧“任务日志”可展开查看任务、编程要求和提示。
3. 在右侧写 Python，点“运行”，看英雄是否按预想移动。
4. 目标成功后点“提交”；验收通过后点“下一场景”或“下一关”继续。未通过写法检查时，点“返回修改”；下一关未开放时等待老师发布。
5. 需要重试其他场景时，在课堂页展开该关的“场景进度”，点击场景名称。程序会保留；题目未允许改数据时，所有场景必须用同一份代码。
6. 全部场景通过、写法符合要求，课堂页才显示“已完成”。修改代码后原场景标记会清除，需要重新验证。

每小节交什么
在课堂练习系统提交“学号_第N小节.txt”：按关卡写下最终代码；附一张课堂页的完成情况截图。
第二小节07/08附两版数据不同的代码；其他多场景关附同一份代码和全部场景通过记录。
第四小节18另写一句：哪一行改变了 remaining，初值为0时为什么不移动。
游戏内“提交”和课堂练习系统提交是两件事；课堂系统仍用于交作业。

常用写法
hero.moveRight() / moveLeft() / moveUp() / moveDown()：按方向走一格。
hero.moveRight(3)：向右走三格；标明“单格”的循环关不能这样代替循环。
print("自己人") 或 hero.say("自己人")：英雄说话。口令必须到指定门岗再说。
Python里的冒号、括号、引号用英文符号；冒号后的代码块缩进四个空格。
在 PyCharm 里 print 显示在运行窗口，hero 命令只属于游戏，不是普通Python内置命令。

遇到问题
报 SyntaxError：找提示行的冒号、引号或括号，也检查上一行。
报 NameError：对照变量名或命令名，注意大小写。
人物撞墙或被拦：先看地图和失败提示，核对是哪一步走错。
循环不停：检查条件能否变为 False、循环中是否更新变量；先点停止，再修改代码。
通关但课堂页没有“已完成”：看写法检查提示，再检查是否遗漏其他场景。
'''
student=[preamble];teacher=['CodeCombat 原创训练营｜四小节教师参考与纠错\n2026-11-04 · 仅供教师备课，不随学生任务单发放\n\n每小节45分钟，课堂节奏和时间见 CodeCombat整堂课实施与验收.md。教师端按四小节发布；教学关直接插在对应知识点旁边，不另开教学章节。共29关（22基础、7选做），是供教师挑选的任务库，不要求在180分钟全做完；新增关保留隐藏/开放设置。本包是可视化操练，不替代S01—S04完整Python课程。\n']
errors={7:'把 steps 写成字符串；变量改了但移动括号仍写死数字。',8:'将减法写成加法；remaining 算对但没有用于移动。',9:'无条件移动会闯关闭的门；什么都不写无法通过放行场景。',10:'两条移动都执行；遗漏 else 时右路场景不能通过。',11:'and 写成 or 会闯关门或尖刺；只检查开门会忽略危险。',12:'先判断 >=60 会挡住80/90分；>80 会漏掉80边界。',13:'range(2) 少走一格；moveRight(3) 绕过循环会拒绝。',14:'range(1,3) 漏3号；移动前 press 会因位置不对失败。',15:'range(2,6,2) 漏6号；每轮只走一格会按错位置。',16:'固定重复5次会越过短廊终点；硬写步数参数会拒绝。',17:'没有 -=1 会继续走向墙；在减1前print会出现3、2、1而非2、1、0。',18:'漏更新会撞墙停止；把移动放在while前会破坏0格场景。',19:'把atBeacon结果只在循环外保存一次会不停；先移动再检查会破坏起点场景。',20:'无条件移动在某起始相位会接近警戒圈；只在循环外检测会让后续判断失效。',21:'在起点喊口令无效；写固定上行两次不能应对较长路线。'}
errors.update({26:'只攻击一次，门还剩20点生命；攻击后仍须移动到出口。',27:'攻击名字写错，或打门次数不够就向前走；保留攻击顺序。',28:'站在起点发言，信号台不会点亮；先到台前。',29:'只重复发言会停在原地；把上去、点火、下来、向右移动一起放进for。',30:'把enemy加引号变成文字；attack应接收变量保存的目标。',31:'无条件攻击会在空通道场景失败；最后离开应放在if外。',32:'把暂时没有敌人当成获胜；等待后重新查找。',33:'只在while外找一次敌人；每轮重新查找，有敌人才攻击，否则等待。'})
cards=[]
for section,title in sections.items():
 student+=['\n'+'='*30+'\n',f'第{section}小节｜{title}\n']
 teacher+=[f'\n第{section}小节｜{title}\n']
 group=[]
 for d in data:
  if d['section']!=section:continue
  ident=f"local-python-{d['index']:02}"
  kind='教学引导' if d.get('tutorial') else '选做' if d.get('optional') else '基础'
  scen=d.get('scenarios',[{}])
  titles=[s.get('title','主场景') for s in scen]
  block=f"\n【{ident}｜{kind}】{d['name']}\n{d.get('quest','')}\n{d['description']}\n"
  if len(scen)>1:block+='要验证的场景：'+'；'.join(titles)+'。\n'
  if d.get('starter'):block+='打开关卡会看到的起始代码：\n'+d['starter']
  if d.get('tutorial'):
   block+='先跟着做：\n'
   for step in d['tutorial']['steps']:
    block+=step['text']+'\n'+(step.get('code','')+'\n' if step.get('code') else '')+'观察：'+step['observe']+'\n'
  contract=contracts.get(str(d['index']),{})
  if contract.get('maxStatements'):block+=f"本关最多{contract['maxStatements']}行有效代码；空行和注释不计，分号合并仍分开计数。\n"
  goal='保护营地并击败全部敌人' if d.get('adventure',{}).get('mode')=='defend' else '完成地图目标并到达终点'
  block+=f'验收：{goal}，所有场景完成、写法符合要求后，课堂页显示“已完成”。\n'
  student.append(block)
  teacher.append('\n'+ident+' '+d['name']+'\n')
  teacher.append(d.get('quest','')+'\n')
  seen=set()
  for scene in scen:
   code=scene.get('solution',d.get('solution',''))
   if code in seen:continue
   seen.add(code);teacher.append(scene.get('title','参考代码')+'\n'+code+'\n')
  teacher.append('典型错误：'+errors.get(d['index'],'提前说口令、走错方向、漏检查点或越过出口；先复现再对照地图改错。')+'\n')
  for i,bad in enumerate(qa_by_index.get(d['index'],{}).get('mistakes',[]),1):
   teacher.append(f"错误演示{i}（场景{bad['scene']+1}）：{bad['reason']}\n{bad['code']}\n预期：不能通关。让学生指出哪一步与当前场景不符，再修改重跑。\n")
  h=html.escape
  guide='<ol>'+''.join('<li>'+h(step['text'])+(f'<pre>{h(step["code"])}</pre>' if step.get('code') else '')+'<p>观察：'+h(step['observe'])+'</p></li>' for step in d.get('tutorial',{}).get('steps',[]))+'</ol>' if d.get('tutorial') else ''
  group.append(f'<article><p class="tag">{ident} · {kind}</p><h3>{h(d["name"])}</h3><p>{h(d.get("quest",""))}</p><p>{h(d["description"])}</p>'+ (f'<p><strong>需验证：</strong>{h("；".join(titles))}</p>' if len(scen)>1 else '') + (f'<pre>{h(d["starter"])}</pre>' if d.get('starter') else '')+guide+'<p class="check"><strong>完成后：</strong>点“提交”；验收通过后点“下一场景”或“下一关”继续。</p></article>')
 cards.append(f'<section id="s{section}"><h2>第{section}小节 · {html.escape(title)}</h2>'+''.join(group)+'</section>')
student.append('''
四小节末的普通Python小练习（在PyCharm完成）
第1小节：用print显示两行文字：“我已到达门岗”“准备出发”。
第2小节：total=6、passed=2，输出剩余格数；再让score分别为59、60，判断是否达到60分。
第3小节：用for逐行输出1、2、3；再输出2、4、6，对照range起点和终点。
第4小节：remaining=3，用while逐行输出2、1、0，再把初值改为0，确认没有输出。
文件分别命名为“学号_第N小节_迁移.py”，连同运行截图交课堂练习系统。老师可作为课末或课后补验收。
''')
write('学生任务单.txt',''.join(student))
write('教师参考与纠错.txt',''.join(teacher))
page='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Python闯关｜四小节学生任务单</title><style>*{box-sizing:border-box}body{margin:0;background:#f3f6f8;color:#203246;font:18px/1.8 system-ui,"Microsoft YaHei",sans-serif}main{max-width:1000px;margin:auto;padding:32px 24px 70px}header{background:#19384b;color:white;padding:30px;border-radius:12px}h1{font-size:34px;line-height:1.4}h2{margin:42px 0 18px;border-left:6px solid #167d70;padding-left:16px}h3{font-size:23px;line-height:1.45;margin:0 0 16px}nav{display:flex;gap:10px;flex-wrap:wrap;padding:18px 0}a{color:#096d62}nav a{padding:8px 14px;background:white;border:1px solid #a8c6c7;border-radius:8px;text-decoration:none}article{background:white;border:1px solid #cbd9df;padding:24px;margin:18px 0;border-radius:12px}.tag{color:#146d64;font-size:15px;font-weight:bold;margin:0 0 7px}pre{background:#172b3a;color:#f2f8fb;padding:18px;white-space:pre-wrap;overflow-wrap:anywhere;font:16px/1.7 monospace}.check{background:#e9f5ef;padding:12px 16px}strong{color:#146354}header strong{color:#b8f0db}summary{cursor:pointer;font-weight:bold}details{border:1px solid #bdcbd2;padding:20px;margin-top:18px}@media print{body{background:white;font-size:12pt}header{background:white;color:black}article{break-inside:avoid}nav{display:none}pre{color:black;background:#eee}}</style><main><header><p>25软件1班 · 4×45分钟</p><h1>Python 闯关：从门岗口令到循环</h1><p>教学引导和练习按知识点穿插在四小节中。只做老师本次开放的任务，再做选做挑战。<strong>运行成功 → 提交 → 下一场景或下一关。</strong></p></header><nav>'''+''.join(f'<a href="#s{s}">第{s}小节</a>' for s in sections)+'''</nav><details open><summary>开始前：怎么操作、交什么</summary><ol><li>用自己的学号登录老师发的课堂地址；进入关卡后点“开始”。</li><li>观察地图，必要时展开“任务日志”，在右侧输入Python，点“运行”。</li><li>目标成功后点“提交”，验收通过后点“下一场景”或“下一关”。</li><li>有多个场景时先验证完本关，再进入下一关；除07/08改数据外，所有场景用同一份代码。</li><li>每小节在课堂练习系统交“学号_第N小节.txt”（最终代码）和课堂页完成情况截图。第4小节再说明哪一行让循环停止。</li></ol><p><strong>注意：</strong>代码修改后，多场景关需要重新验证。游戏里的print让英雄说话；PyCharm里的print在运行窗口输出。hero命令仅在游戏中使用。</p></details>'''+''.join(cards)+'''<details><summary>出错时按这个顺序检查</summary><p>语法报错：看提示行及上一行的冒号、英文引号、括号和缩进。人物被拦：读失败提示，对照地图找出走错的那一步。循环不停：检查条件所用的变量是否在循环内改变，或是否每轮重新检测。运行成功但未完成：查看提交后显示的写法检查说明；按“下一场景”补齐本关场景。</p></details><footer><p>本任务单为独立HTML，可离线阅读；游戏需连接老师的课堂服务。具体场景以游戏中的物体状态为准。</p></footer></main></html>'''
write('四小节学生任务单.html',page)
print(len(data),'levels',sum(len(d.get('scenarios',[{}])) for d in data),'scenes')

if args.check:
 stale=[name for name,text in expected.items() if not (out/name).exists() or (out/name).read_text()!=text]
 if stale:print("需要更新："+"、".join(stale));sys.exit(1)
 print("课件与当前关卡源码一致")
