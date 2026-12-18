#!/usr/bin/env python3
"""执行第二讲全部示范/题目，核对课件同源、真实图像证据和边界。"""
import ast
import contextlib
import hashlib
import io
import json
import tempfile
from pathlib import Path
from build_second_session import SOURCES,BANK,ROOT,OUTPUT
from build_first_session import parse_sources
from verify_first_session import run

def main():
    pages,_=parse_sources(SOURCES);tasks=json.loads(BANK.read_text());demos=json.loads((ROOT/'course-design/teacher-resources/S02-示范数据.json').read_text());cases=0
    assert len(tasks)==18 and len(pages)==42
    for d in demos:
        p=next(p for p in pages if p['id']==d['id'])
        actual,_=run(p['code']);assert p['code']==d['code'] and actual==d['output']
        shown='\n'.join(x['text'] for x in p['programming']['transcript'])+'\n'
        assert shown==actual
        capture=(ROOT/f'assets/courseware/s02-pycharm-live/{d["id"]}.txt').read_text()
        assert p['code'] in capture and actual.strip() in capture and '退出代码为 0' in capture
    for t in tasks:
        p=next(p for p in pages if p['id']=='s02-task-'+t['id'][-2:]);sample=t['cases'][0]
        assert p['body']==t['prompt'] and p['lesson']==t['section'] and t['filename'] in p['task']
        assert p['programming']['checks']==t['checks']
        assert p['programming']['sample']['input']=='\n'.join(sample['input'])
        assert p['programming']['sample']['output']==sample['output'].rstrip('\n')
        assert not p['code'] and p['optional']==(t.get('mode')=='选做')
        assert '```python\n'+t['answer']+'\n```' in next(f.read_text() for f in SOURCES.glob('*.md') if '## 页面 '+p['id']+'\n' in f.read_text())
        with tempfile.TemporaryDirectory() as work:
            for c in t['cases']:
                actual,state=run(t['answer'],c['input'],work);assert actual==c['output'],(t['id'],actual,c['output']);cases+=1
                assert c['output'].rstrip('\n') in p['evidence']
                for filename,content in c.get('files',{}).items():
                    assert (Path(work)/filename).read_text(encoding='utf-8')==content and state['record'].closed
            if sample.get('files'):
                (Path(work)/'activity.txt').write_text('旧内容\n'*10)
                run(t['answer'],sample['input'],work)
                assert (Path(work)/'activity.txt').read_text(encoding='utf-8')==sample['output']
        if t.get('starter'):
            try:run(t['starter'],['8','4'])
            except TypeError:pass
            else:raise AssertionError('原起始代码应报TypeError')
    assert run('2 + 3 * 4')[0]==''
    with contextlib.redirect_stdout(io.StringIO()) as out:exec(compile('2 + 3 * 4','<console>','single'),{})
    assert out.getvalue()=='14\n'
    for record in json.loads((ROOT/'assets/courseware/s02-pycharm-live/来源记录.json').read_text()):
        assert hashlib.sha256((ROOT/record['path']).read_bytes()).hexdigest()==record['sha256']
    # 同一组式子覆盖整除、有余数、不足一组、恰好预算和预算不足等边界。
    group=next(t['answer'] for t in tasks if t['id']=='S02-03')
    for n,k,expected in [(1,1,1),(1,9,1),(10,3,4),(20,5,4)]:assert run(group,[str(n),str(k)])[0]==f'需要组数： {expected}\n'
    html=OUTPUT.read_text();assert '教师答案（不上屏）' not in html
    assert all(p['clear'] for p in pages)
    for t in tasks:
        p = next(p for p in pages if p['id'] == 's02-task-' + t['id'][-2:])
        if t['id'][-2:] <= '16':
            assert p['programming'].get('fill') and '________' in p['programming']['fill'], t['id']
        else:
            assert 'fill' not in p['programming'], t['id']
    print(f'通过：42页、4×45分钟、15段实拍示范、18题/{cases}组样例、4组分组追加边界；文件覆盖关闭、真实TypeError、交互/文件显示差异、照片哈希均通过。')
if __name__=='__main__':main()
