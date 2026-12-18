#!/usr/bin/env python3
"""防止完整题干只留在MD/题库而未进入默认学生页面；检查所有运行样例。"""
import json
from html.parser import HTMLParser
from pathlib import Path
from build_first_session import parse_sources, ROOT
from clear_pages import render


class VisiblePrompt(HTMLParser):
    def __init__(self):
        super().__init__()
        self.inside = False
        self.rows = []
        self.current = None
        self.text = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'ol' and attrs.get('class') == 'exercise-requirements':
            self.inside = True
        if self.inside and tag == 'li':
            self.current = ''

    def handle_data(self, data):
        self.text.append(data)
        if self.current is not None:
            self.current += data

    def handle_endtag(self, tag):
        if self.inside and tag == 'li':
            self.rows.append(self.current)
            self.current = None
        if tag == 'ol':
            self.inside = False


def main():
    total = cases = 0
    for session, title in [('S02','数字与运算符'),('S03','分支程序控制结构'),('S04','循环程序控制结构')]:
        folder = next((ROOT/'course-design/teaching-notes').glob(session+'-*4小节'))
        pages, _ = parse_sources(folder)
        tasks = json.loads((ROOT/f'course-design/teacher-resources/{session}-练习与教师答案.json').read_text())
        html = (ROOT/f'courseware/历史工作稿/课堂展示_第{int(session[1:])}课_{title}.html').read_text()
        for t in tasks:
            p = next(p for p in pages if p['id'] == session.lower()+'-task-'+t['id'][-2:])
            assert p['clear']['figure'].get('full_prompt'), t['id']
            content, _ = render(p)
            parser = VisiblePrompt()
            parser.feed(content)
            assert parser.rows == t['prompt'].splitlines(), (t['id'],'默认题面缺失或被压缩')
            assert content in html, (t['id'],'生成HTML未采用完整题面')
            expected = [{'input':'\n'.join(c['input']),'output':c['output'].rstrip('\n'),**({'files':{k:v.rstrip('\n') for k,v in c['files'].items()}} if c.get('files') else {})} for c in t['cases']]
            assert p['programming']['samples'] == expected, (t['id'],'多组样例未同步')
            explanations=[c['explanation'] for c in t['cases'] if c.get('explanation')]
            if explanations:
                assert p['programming'].get('explanations') == explanations, t['id']
                assert all(e in ''.join(parser.text) for e in explanations), (t['id'],'示例解释未上屏')
            assert content.count('data-shot-frame=') == len(expected)+bool(t.get('starter')), t['id']
            total += 1
            cases += len(expected)
    print(f'通过：{total}题完整题干逐段出现在默认HTML，{cases}组输入/输出与题库一致。此检查不代替浏览器视觉验收。')


if __name__ == '__main__':
    main()
