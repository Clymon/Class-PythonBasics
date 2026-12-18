#!/usr/bin/env python3
"""生成独立的三方案比较样稿，不改变现行课堂稿。"""
from pathlib import Path
import json,re
ROOT=Path(__file__).resolve().parents[2]
source=ROOT/'courseware/templates/讲解与练习展示方案_原型.md'
data=json.loads(re.search(r'```json\n(.*?)\n```',source.read_text(),re.S)[1])
text='''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>讲解与练习 · 课件展示样稿</title><link rel="stylesheet" href="../../assets/courseware/display-prototype.css"></head>
<body><header class="review"><span>展示样稿 <b>供比较，尚未替换课堂稿</b></span><span id="variant-description"></span></header>
<div id="viewport"><main id="stage" aria-live="polite"></main></div>
<nav class="switcher" aria-label="比较展示方案"><button id="previous" aria-label="上一个方案">←</button><div id="variants"></div><span class="divider"></span><div class="views"><button data-view="knowledge">知识页</button><button data-view="lesson">程序讲解</button><button data-view="practice">练习要求</button></div><button id="next" aria-label="下一个方案">→</button></nav>
<script type="application/json" id="content-data">CONTENT</script><script src="../../assets/courseware/display-prototype.js"></script></body></html>
'''.replace('CONTENT',json.dumps(data,ensure_ascii=False).replace('<','\\u003c'))
output=ROOT/'courseware/templates/讲解与练习展示方案_原型.html';output.write_text(text);print(output)
