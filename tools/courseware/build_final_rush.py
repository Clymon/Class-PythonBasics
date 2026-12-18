"""Bundle the local revision bank and the unmodified Pyodide worker."""
import argparse
import base64
import gzip
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = Path(__file__).with_name("final_rush_src")
ART = ROOT / "assets/courseware/琉璃问道"
WORK = ROOT / "courseware/working"
OUT = WORK / "Python期末爽刷_琉璃问道.html"


def build(check):
    bank = json.loads((ROOT / "sources/期末自练/bank_enriched.json").read_text())
    old = (WORK / "Python期末自练与组卷.html").read_text()
    runtime = re.search(r"const runtime=(\[.*?\])\s*;?\n", old)[1]
    data = json.dumps(bank, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c').replace('https://', r'https:\/\/')
    js = '\n'.join((SRC / (name+'.js')).read_text() for name in ['base','cultivation','game','bestiary','matrix','sanctum','explain','study','views'])
    def artwork(match):
        content = (ART / (match[1] + '.webp')).read_bytes()
        assert content[:4] == b'RIFF' and content[8:12] == b'WEBP'
        return 'url("data:image/webp;base64,' + base64.b64encode(content).decode() + '")'

    css = '\n'.join((SRC / name).read_text() for name in ['style.css', 'sanctum.css', 'bestiary.css', 'indigo.css', 'reader.css', 'pavilion.css', 'polish.css'])
    css, count = re.subn(r'@art\s*\(([^)]+)\)', artwork, css)
    assert count == 19 and '@art' not in css
    html = ((SRC / 'page.html').read_text().replace('@CSS@', css).replace('@JS@', js)
            .replace('@RUNTIME@', runtime).replace('@BANK@', data))
    if not check:
        OUT.write_text(html)
    actual = OUT.read_text()
    if actual != html:
        raise SystemExit('输出与源码不一致，请重新构建')
    assert actual.startswith('<!DOCTYPE html>') and actual.strip().endswith('</html>')
    assert not re.search(r'<[^>]+\s(?:src|href)\s*=|@import|url\(\s*[\x22\x27]?https?:', actual, re.I)
    scripts = re.findall(r'<script[^>]*>(.*?)</script>', actual, re.S)
    assert len(scripts) == 2 and json.loads(scripts[0]) == bank
    q, p = bank['Q'], bank['P']
    assert (len(q), len(p), len({x['id'] for x in q+p})) == (1018,159,1177)
    assert [sum(bool(x.get(k)) for x in q) for k in ('highFreq','anim','wrongTips')] == [457,685,121]
    scores = {x['id']: 1 + (x['kind']=='多选') for x in q}
    for n in range(1,21):
        ids = bank['papers'][str(n)]
        assert len(ids)==85 and sum(scores[k] for k in ids)==100
    worker, assets = json.loads(re.search(r'const runtime=(.*);', scripts[1])[1])
    unpack = lambda s: gzip.decompress(base64.b64decode(s, validate=True))
    assert b'Pyodide 0.27.7' in unpack(worker)
    assert unpack(assets['pyodide.asm.wasm']).startswith(b'\0asm')
    assert unpack(assets['python_stdlib.zip']).startswith(b'PK')
    json.loads(unpack(assets['pyodide-lock.json']))
    for source in (scripts[1].encode(), unpack(worker)):
        subprocess.run(['node','--check'], input=source, check=True)
    print(OUT, OUT.stat().st_size, 'bytes · 1177 题 / 20 卷 / Pyodide 0.27.7 / JS OK')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    build(parser.parse_args().check)
