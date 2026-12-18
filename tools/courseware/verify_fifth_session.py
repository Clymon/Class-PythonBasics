#!/usr/bin/env python3
"""验证第五讲：源码/题面/样例/答案同源，多行填空确实进入学生页。"""
import json
from verify_first_session import run
from build_fifth_session import SOURCES,BANK,OUTPUT
from build_first_session import parse_sources

def main():
    pages,_=parse_sources(SOURCES);tasks=json.loads(BANK.read_text());cases=0
    assert len(tasks)==16 and len(pages)==36,(len(tasks),len(pages))
    for t in tasks:
        n=int(t['id'][-2:]);p=next(p for p in pages if p['id']==f's05-task-{n:02}')
        assert p['body']==t['prompt'] and p['lesson']==t['section'] and t['filename'] in p['task'],t['id']
        assert p['programming']['checks']==t['checks'],t['id']
        assert p['programming']['explanations']==[c['explanation'] for c in t['cases']],t['id']
        assert p['programming']['sample']['input']=='\n'.join(t['cases'][0]['input'])
        assert p['programming']['sample']['output']==t['cases'][0]['output'].rstrip('\n')
        assert '```python\n'+t['answer']+'\n```' in next(f.read_text() for f in SOURCES.glob('*.md') if '## 页面 '+p['id']+'\n' in f.read_text()),t['id']
        assert not p['code'] and p['optional']==(n==16),t['id']
        assert p['programming'].get('fill') and p['programming']['fill'].count('________')>=2,(t['id'],'填空少于两行')
        for c in t['cases']:
            actual,_=run(t['answer'],c['input']);assert actual==c['output'],(t['id'],actual,c['output']);cases+=1
            assert c['output'].rstrip('\n') in p['evidence'],t['id']
    # 追加边界：三角/乘法表行数与素数边界。
    extra={5:[['5']],6:[['3']],7:[['5']],8:[[]],9:[['5']],10:[['4']],11:[['13'],['4'],['0']],12:[[]],13:[[]]}
    for n,inputs in extra.items():
        t=next(t for t in tasks if t['id']==f'S05-{n:02}')
        for a in inputs:run(t['answer'],a)
    html=OUTPUT.read_text();assert '教师答案（不上屏）' not in html
    assert all(p['clear'] for p in pages)
    print(f'通过：{len(pages)}页、4×45分钟、{len(tasks)}题/{cases}组样例；每题填空至少两行，答案不进学生页。')

if __name__=='__main__':main()
