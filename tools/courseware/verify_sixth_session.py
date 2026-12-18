#!/usr/bin/env python3
"""验证第六讲：分层字段、题面/样例/答案同源，及随机题的允许结果。"""
import json
import re
from verify_first_session import run
from build_sixth_session import SOURCES, BANK, OUTPUT
from build_first_session import parse_sources

def check_case(c, actual):
    ck = c.get('check', {'type': 'exact'})
    if ck['type'] == 'exact':
        assert actual == c['output'], ('exact', actual, c['output'])
    elif ck['type'] == 'allowed':
        assert actual.rstrip('\n') in ck['values'], ('allowed', actual, ck['values'])
    elif ck['type'] == 'pattern':
        assert re.fullmatch(ck['regex'], actual), ('pattern', actual, ck['regex'])
    else:
        raise AssertionError(ck['type'])

def main():
    pages, _ = parse_sources(SOURCES); tasks = json.loads(BANK.read_text()); cases = 0
    assert len(tasks) == 15 and len(pages) == 37, (len(tasks), len(pages))
    assert [sum(p['minutes'] for p in pages if p['lesson'] == i) for i in range(1, 5)] == [45, 45, 45, 45]
    for t in tasks:
        n = int(t['id'][-2:]); p = next(p for p in pages if p['id'] == f's06-task-{n:02}')
        assert p['body'] == t['prompt'] and p['lesson'] == t['section'] and t['filename'] in p['task'], t['id']
        assert p['programming']['checks'] == t['checks'], t['id']
        assert p['programming']['explanations'] == [c['explanation'] for c in t['cases']], t['id']
        assert '```python\n' + t['answer'] + '\n```' in next(f.read_text() for f in SOURCES.glob('*.md') if '## 页面 ' + p['id'] + '\n' in f.read_text()), t['id']
        assert not p['code'] and p['optional'] == (t['id'] == 'S06-12'), t['id']
        cl = p['clear']
        assert cl.get('tier') == t['tier'] and cl.get('first_step') and cl.get('extend'), ('分层字段', t['id'])
        assert p['programming'].get('fill') and p['programming']['fill'].count('________') >= 2, (t['id'], '填空少于两行')
        for c in t['cases']:
            actual, _ = run(t['answer'], c['input']); check_case(c, actual); cases += 1
    html = OUTPUT.read_text()
    assert '教师答案（不上屏）' not in html
    assert html.count('tier-badge') >= 15, '层级徽标未进入学生页'
    assert html.count('first-step') >= 12 and html.count('extend-line') >= 12, '第一步/拓展未进入学生页'
    print(f'通过：{len(pages)}页、4×45分钟、{len(tasks)}题/{cases}组样例；15题均带层级/第一步/拓展，填空至少两行。')

if __name__ == '__main__':
    main()
