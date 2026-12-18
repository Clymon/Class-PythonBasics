#!/usr/bin/env python3
"""执行第三讲全部示范/题目，核对课件同源、样例与排错。"""
import json
import tempfile
from pathlib import Path
from build_third_session import SOURCES,BANK,OUTPUT
from build_first_session import parse_sources
from verify_first_session import run

def main():
    pages,_=parse_sources(SOURCES);tasks=json.loads(BANK.read_text());cases=0
    assert len(tasks)==16 and len(pages)==34, (len(tasks),len(pages))
    for t in tasks:
        p=next(p for p in pages if p['id']=='s03-task-'+t['id'][-2:]);sample=t['cases'][0]
        assert p['body']==t['prompt'] and p['lesson']==t['section'] and t['filename'] in p['task']
        assert p['programming']['checks']==t['checks']
        assert p['programming']['sample']['input']=='\n'.join(sample['input'])
        assert p['programming']['sample']['output']==sample['output'].rstrip('\n')
        assert not p['code'] and p['optional']==(t.get('mode')=='选做')
        assert '```python\n'+t['answer']+'\n```' in next(f.read_text() for f in SOURCES.glob('*.md') if '## 页面 '+p['id']+'\n' in f.read_text())
        if t.get('fill'):
            assert '________' in p['programming']['fill'], t['id']
        with tempfile.TemporaryDirectory() as work:
            for c in t['cases']:
                actual,_=run(t['answer'],c['input'],work);assert actual==c['output'],(t['id'],actual,c['output']);cases+=1
                assert c['output'].rstrip('\n') in p['evidence'], t['id']
        if t.get('starter'):
            try:run(t['starter'],['70'])
            except Exception:pass
            else:raise AssertionError('起始代码应报错')
    html=OUTPUT.read_text();assert '教师答案（不上屏）' not in html
    assert all(p['clear'] for p in pages)
    # 选做页允许 0 分钟；其余四节各 45 分钟由 parse 校验
    print(f'通过：34页、4×45分钟、16题/{cases}组样例；题面/样例/标准/答案同源，起始代码确实报错。')

if __name__=='__main__':main()
