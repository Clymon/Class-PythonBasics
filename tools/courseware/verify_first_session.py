#!/usr/bin/env python3
"""验证中文短示范、练习答案与独立迁移；不声称完成课堂系统或实教验收。"""
import builtins
import hashlib
import contextlib
import io
import json
import os
import tempfile
from pathlib import Path
from build_first_session import parse_sources, ROOT
from build_first_session_exercises import outputs

INPUTS={'s01-input':['小雨'],'s01-repeat':['朝花夕拾'],'s01-multiple-input':['小雨','东门驿站'],'s01-int':['4'],'s01-float':['3'],'s01-accumulate':['4']}
EXPECTED={'s01-file':'今天开始学Python\n','s01-order':'校园读书会\n周五下午三点\n地点：图书馆二楼\n','s01-text-expression':'6 + 4\n10\n24\n','s01-input':'你好，小雨\n','s01-repeat':'你选了《朝花夕拾》\n请保管好《朝花夕拾》\n','s01-multiple-input':'小雨，请到东门驿站取件\n','s01-reassign':'东门\n南门\n','s01-value-types':'24\n1212\n','s01-update':'剩余： 17\n','s01-int':'12\n','s01-float':'每天： 1.5 小时\n','s01-accumulate':'当前总量： 9\n'}
EXPECTED['s01-print-file']='周五下午三点\n地点：图书馆二楼\n'

def run(code,values=(),directory=None):
    if directory is None:
        with tempfile.TemporaryDirectory() as work:
            return run(code,values,work)
    iterator=iter(values);original=builtins.input;out=io.StringIO();state={}
    previous=os.getcwd();os.chdir(directory)
    builtins.input=lambda prompt='':next(iterator)
    try:
        with contextlib.redirect_stdout(out):exec(compile(code,'<s01-check>','exec'),state)
    finally:
        builtins.input=original
        os.chdir(previous)
    return out.getvalue(),state

def main():
    pages,_=parse_sources();count=0
    assert all(p.get('clear') and set(p['clear'])=={'points','steps','figure'} for p in pages),'展示不使用统一操作页脚'
    for p in pages:
        if not p['code']:continue
        actual,_=run(p['code'],INPUTS.get(p['id'],[]));assert actual==EXPECTED[p['id']],(p['id'],actual)
        data=p['programming'];rows=data['steps'][-1]['transcript'] if data['layout']=='execution' else data['transcript']
        shown='\n'.join(row['text'] for row in rows if row['kind']=='output')+'\n'
        assert actual==shown,(p['id'],'上屏记录与运行不一致');count+=1
    tasks=json.loads((ROOT/'course-design/teacher-resources/S01-中文练习与教师答案.json').read_text());cases=0
    assert len(tasks)==20 and {t['id'] for t in tasks}=={f'H{n:02}' for n in range(1,21)}
    for t in tasks:
        page=next(p for p in pages if p['id']==('s01-final' if t['id']=='H16' else 's01-'+t['id'].lower()))
        assert page['body']==t['prompt'] and t['filename'] in page['task']
        assert page['lesson']==t['section'], '题卡与课内节次必须一致'
        assert page['optional']==(t.get('mode')=='选做')
        assert not page['code'],'练习页不应泄露完整答案'
        assert page['programming']['sample']['output'] == t['cases'][0]['output'].rstrip()
        assert page['programming']['sample']['input'] == '\n'.join(t['cases'][0]['input'])
        expected_files={name:content.removesuffix('\n') for name,content in t['cases'][0].get('files',{}).items()}
        assert page['programming']['sample'].get('files',{}) == expected_files, '课件与题库的文件目标必须一致（展示省略末尾换行）'
        assert page['programming']['checks'] == t['checks'], '课件与题库验收标准必须一致'
        with tempfile.TemporaryDirectory() as work:
            for case in t['cases']:
                actual,_=run(t['answer'],case['input'],work);assert actual==case['output'],(t['id'],actual,case);cases+=1
                assert case['output'].rstrip() in page['evidence']
                for filename,content in case.get('files',{}).items():
                    assert (Path(work)/filename).read_text(encoding='utf-8')==content, '文件内容与目标不符'
                    assert content.rstrip() in page['evidence']
            if t['cases'][0].get('files'):
                first=t['cases'][0]
                for filename in first['files']:(Path(work)/filename).write_text('旧内容\n'*4,encoding='utf-8')
                for _ in range(2):
                    run(t['answer'],first['input'],work)
                    for filename,content in first['files'].items():assert (Path(work)/filename).read_text(encoding='utf-8')==content,'w应覆盖而非追加'
    assert run('print("你好，Python")')[0]=='你好，Python\n'
    records=[]
    for p in (ROOT/'assets/courseware').glob('*/来源记录.json'):
        d=json.loads(p.read_text())
        records += d['records'] if isinstance(d,dict) and 'records' in d else d
    for record in records:
        assert hashlib.sha256((ROOT/record['path']).read_bytes()).hexdigest()==record['sha256'], '官方截图原图已改变'
    guide_pages=[p for p in pages if p['clear']['figure']['kind']=='screenshots']
    assert {'s01-program','s01-python','s01-pycharm','s01-download','s01-ide-overview','s01-project','s01-environment','s01-create-file','s01-first-run'} <= {p['id'] for p in guide_pages},'概念导入与界面操作必须使用真实图片'
    first_run=next(p for p in pages if p['id']=='s01-first-run')
    assert any(img['src'].endswith('08-demo01运行成功.jpg') for img in first_run['clear']['figure']['images'])
    for p in pages:
        if p['id'] in EXPECTED:
            capture=(ROOT/'assets/courseware/pycharm-live'/f'{p["id"]}.txt').read_text()
            assert p['code'] in capture and EXPECTED[p['id']].strip() in capture and '退出代码为 0' in capture, '本机实拍记录与源稿不符'
        if p['clear']['figure']['kind']=='result':
            assert not p['clear']['figure'].get('operation'), '练习页不重复软件操作实拍'
    demo=next(p for p in pages if p['id']=='s01-print-file')
    with tempfile.TemporaryDirectory() as work:
        for _ in range(2):
            actual,_=run(demo['code'],directory=work)
            assert (Path(work)/'result.txt').read_text(encoding='utf-8')==actual
    saved=(ROOT/'assets/courseware/pycharm-live/s01-print-file-open.txt').read_text()
    assert 'result.txt 的编辑器' in saved and EXPECTED['s01-print-file'].strip() in saved
    final=next(t['answer'] for t in tasks if t['id']=='H16')
    for name,pages_count,copies in [('乐乐',1,1),('同学甲',12,4),('测试同学',9,7)]:
        actual,_=run(final,[name,str(pages_count),str(copies)])
        assert actual==f'顾客：{name}\n应付： {pages_count*copies*0.5} 元\n'
    assert run('count=8\ncount=count+3\nprint(count)')[0]==run('count=8\ncount+=3\nprint(count)')[0]=='11\n'
    for code,error in [('int("2.5")',ValueError),('print(student_name)',NameError),('print("开始"',SyntaxError)]:
        try:run(code)
        except error:pass
        else:raise AssertionError('排错类型不符')
    for path,content in outputs().items():assert path.read_text()==content,f'{path}需生成'
    html=(ROOT/'courseware/历史工作稿/课堂展示_第1课_输入输出.html').read_text()
    assert '教师参考（不生成到HTML）' not in html
    assert 'class="clear-footer"' not in html and '<h2>知识点</h2>' not in html
    print(f'通过：{count}段短示范与上屏记录、20题/{cases}组样例、文件UTF-8/覆盖/关闭后的内容、3组额外迁移数据及错误类型；答案仅在教师材料。')
if __name__=='__main__':main()
