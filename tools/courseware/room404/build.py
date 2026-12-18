from pathlib import Path
import json,sys
here=Path(__file__).resolve().parent
root=here.parents[2]
old=root/'courseware/working/代码幸存者.html'
three=Path(sys.argv[1])
runtime=next(l for l in old.open() if l.startswith('const runtime='))
source=root/'sources/期末自练'
data=[json.loads((source/name).read_text()) for name in ['obj.json','prog.json']]
data=[[q for q in data[0] if q['id'] in {'125','223','323','378','161','317','361','221'}],[q for q in data[1] if q['id']=='E49']]
assert list(map(len,data))==[8,1]
app=(here.parent/'survivors/app.js').read_text()
runner=app[app.index('async function python('):app.index('let busy=false')]
lib="/*"+(three/'LICENSE').read_text()+"*/\n"+(three/'build/three.min.js').read_text()
page=(here/'room.html').read_text()
page=page.replace('/*THREE*/',lib).replace('/*QUEST*/',(here/'quest.js').read_text()).replace('/*WORLD*/',(here/'world.js').read_text()).replace('/*ENGINE*/',runner)
page=page.replace('/*BANK*/',runtime+'const [Q,P]='+json.dumps(data,ensure_ascii=False).replace('</','<\\/'))
(root/'courseware/working/机房404.html').write_text(page)
