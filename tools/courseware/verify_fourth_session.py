#!/usr/bin/env python3
"""验证第四讲课堂范围、代码结果、输入边界、停止反例及真实截图证据。"""
import ast
import contextlib
import hashlib
import io
import json
from pathlib import Path
from build_fourth_session import SOURCES,BANK,OUTPUT,ROOT
from build_first_session import parse_sources
from verify_first_session import run

def reference(n,a):
    if n==17:return '\n'.join(a[0])+'\n欢迎 小周\n欢迎 小吴\n'
    vals=list(map(int,a)) if n not in {10,12,13} else a
    if n==1:return '欢迎参加活动\n'*vals[0]
    if n==2:return ''.join(f'{x}\n' for x in range(1,vals[0]+1))
    if n==3:return ''.join(f'{x}\n' for x in range(2,vals[0]+1,2))
    if n==4:return ''.join(f'{x}\n' for x in range(vals[0],0,-1))+'出发\n'
    if n==5:return f'积分合计： {sum(range(1,vals[0]+1))}\n'
    if n==6:return f'采购合计： {sum(vals[1:])} 元\n'
    if n==7:return f'及格人数： {sum(x>=60 for x in vals[1:])}\n'
    if n==8:return f'偶数积分： {sum(range(2,vals[0]+1,2))}\n'
    if n==9:return ''.join(f'待打包： {x}\n' for x in range(vals[0],0,-1))+'打包完成\n'
    if n==10:return '继续登记\n'*(len(a)-1)+'登记完成\n'
    if n==11:return f'支出合计： {sum(vals[:-1])} 元\n'
    if n==12:return '还剩： 2\n还剩： 1\n还剩： 0\n发放完成\n'
    if n==13:return ''.join('已登记：'+v+'\n' for v in a[:-1])+'登记结束\n'
    if n==14:return f'有效总分： {sum(x for x in vals[1:] if x>=0)}\n'
    if n==15:
        records=vals[1:]
        if -1 in records:records=records[:records.index(-1)]
        good=[x for x in records if 0<=x<=100]
        return f'有效次数： {len(good)}\n积分合计： {sum(good)}\n'
    if n==16:return f'找到编号： {vals[0]}\n' if 1<=vals[0]<=3 else '未找到编号\n'
    raise AssertionError(n)

def main():
    pages,_=parse_sources(SOURCES);tasks=json.loads(BANK.read_text());demos=json.loads((ROOT/'course-design/teacher-resources/S04-示范数据.json').read_text())
    assert len(pages)==46 and len(tasks)==17
    assert [sum(p['minutes'] for p in pages if p['lesson']==i and p['type']=='practice') for i in range(1,5)]==[30,33,30,32]
    cases=0
    for t in tasks:
        n=int(t['id'][-2:]);p=next(p for p in pages if p['id']==f's04-task-{n:02}')
        assert p['body']==t['prompt'] and p['lesson']==t['section'] and t['filename'] in p['task']
        assert p['programming']['checks']==t['checks']
        assert p['programming']['explanations']==[c['explanation'] for c in t['cases']]
        assert '```python\n'+t['answer']+'\n```' in next(f.read_text() for f in SOURCES.glob('*.md') if '## 页面 '+p['id']+'\n' in f.read_text())
        assert not p['code'] and p['optional']==(n==16)
        for node in ast.walk(ast.parse(t['answer'])):
            assert not isinstance(node,(ast.Import,ast.ImportFrom,ast.FunctionDef,ast.ListComp)),t['id']
            if isinstance(node,ast.List):
                assert n==17 and all(isinstance(x,ast.Constant) and isinstance(x.value,str) for x in node.elts),t['id']
            if n==17:assert not isinstance(node,(ast.Subscript,ast.Attribute)),t['id']
            if isinstance(node,ast.Call) and isinstance(node.func,ast.Name):assert node.func.id not in {'sum','max','min','eval'},t['id']
        assert any(isinstance(x,(ast.For,ast.While)) for x in ast.walk(ast.parse(t['answer'])))
        for c in t['cases']:
            expected=reference(n,c['input']);actual,_=run(t['answer'],c['input'])
            assert actual==expected==c['output'],(t['id'],actual,expected)
            assert c['output'].rstrip() in p['evidence'];cases+=1
    # 追加输入边界，独立于发布的样例，特别检查少执行/多执行一轮。
    extra={1:[['2']],2:[['5']],3:[['8'],['7']],4:[['5']],5:[['10']],6:[['4','0','1','2','3']],7:[['4','60','100','59','0']],8:[['10']],9:[['1'],['4']],10:[['一','二','三','完成']],11:[['1','2','3','4','0']],13:[['一','二','三','结束']],14:[['4','-10','0','100','-1']],15:[['5','-2','101','0','100','60'],['5','-1']],16:[['4']]}
    edges=0
    extra[17]=[['营'],['ABC']]
    for n,inputs in extra.items():
        t=next(t for t in tasks if t['id']==f'S04-{n:02}')
        for a in inputs:assert run(t['answer'],a)[0]==reference(n,a),(n,a);edges+=1
    for d in demos:
        p=next(p for p in pages if p['id']==d['id']);assert p['code']==d['code']
        record=(ROOT/f'assets/courseware/s04-pycharm-live/{d["id"]}.txt').read_text()
        assert d['code'] in record,d['id']
        console=record.split('Description: 编辑器, Value: ',1)[1]
        pos=0
        for line in d['output'].strip().splitlines():
            hit=console.find('\n'+line,pos);assert hit>=0,(d['id'],line);pos=hit+len(line)+1
        if d.get('stopped'):
            out=io.StringIO();it=iter(d['inputs'])
            try:
                with contextlib.redirect_stdout(out):exec(d['code'],{'input':lambda:next(it)})
            except StopIteration:pass
            else:raise AssertionError('错误版本应继续等待下一次输入')
            assert out.getvalue()==d['output']
            stopped=(ROOT/'assets/courseware/s04-pycharm-live/s04-stopped.txt').read_text()
            assert 'KeyboardInterrupt' in stopped and '退出代码为 130' in stopped
        else:assert run(d['code'],d['inputs'])[0]==d['output'] and '退出代码为 0' in console
    for r in json.loads((ROOT/'assets/courseware/s04-pycharm-live/来源记录.json').read_text())['records']:
        assert hashlib.sha256((ROOT/r['path']).read_bytes()).hexdigest()==r['sha256']
    html=OUTPUT.read_text();assert '教师答案（不上屏）' not in html
    assert run('for number in range(1,4):\n    pass\nprint(number)')[0]=='3\n'
    print(f'通过：{len(pages)}页、4×45分钟；{len(tasks)}题/{cases}组公开样例与{edges}组追加边界；{len(demos)}段真实示范、停止反例、16张原图哈希、答案分离。视觉另验。')
if __name__=='__main__':main()
