"""python3 build.py /path/to/unpacked/pyodide-0.27.7/package"""
from pathlib import Path
import sys,base64,json,gzip
here=Path(__file__).resolve().parent
root=here.parents[2]
source=root/'sources/期末自练'
runtime=Path(sys.argv[1])
def blob(x):
 return base64.b64encode(gzip.compress(x,compresslevel=5,mtime=0)).decode()
bank=[json.loads((source/f'{name}.json').read_text()) for name in ['obj','prog']]
assert list(map(len,bank))==[255,159]
assets={n:blob((runtime/n).read_bytes()) for n in ('pyodide.asm.wasm','python_stdlib.zip','pyodide-lock.json')}
js='\n'.join((runtime/n).read_text() for n in ['pyodide.js','pyodide.asm.js'])
worker=(here/'worker.js').read_text()+'\n'+js
page=(here/'game.html').read_text().replace('/*ART*/',(here/'scene.js').read_text()).replace('/*APP*/',(here/'app.js').read_text())
page=page.replace('BANK_DATA',json.dumps(bank,ensure_ascii=False).replace('</','<\\/')).replace('RUNTIME_DATA',json.dumps([blob(worker.encode()),assets]))
(root/'courseware/working/代码幸存者.html').write_text(page)
