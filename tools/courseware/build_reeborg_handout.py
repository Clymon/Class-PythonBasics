#!/usr/bin/env python3
"""从RB01讲稿生成图片与地图内嵌的学生讲义/投屏单文件。"""
from pathlib import Path
import argparse
import base64
import hashlib
import html
import io
import json
import re
import zipfile

ROOT = Path(__file__).resolve().parents[2]
PILOT = ROOT / 'course-design/pilots/Reeborg-45分钟'
SOURCE = ROOT / 'course-design/teaching-notes/RB01-Reeborg45分钟试点/RB01-学生讲义课件.md'
OUTPUT = PILOT / '学生材料/Reeborg机器人试点_学生讲义_单文件.html'
ESC = html.escape


def inline(s):
    s = ESC(s)
    s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'`(.+?)`', r'<code>\1</code>', s)
    return s


def markdown(s):
    lines = s.splitlines()
    out = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith('```'):
            i += 1
            code = []
            while i < len(lines) and not lines[i].startswith('```'):
                code.append(lines[i]); i += 1
            out.append('<pre><code>'+ESC('\n'.join(code))+'</code></pre>')
        elif line.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].startswith('|'):
                row = [x.strip() for x in lines[i].strip('|').split('|')]
                if not all(re.fullmatch(r':?-+:?', x) for x in row): rows.append(row)
                i += 1
            assert all(len(r) == len(rows[0]) for r in rows)
            out.append('<table><thead><tr>'+''.join('<th>'+inline(c)+'</th>' for c in rows[0])+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+inline(c)+'</td>' for c in r)+'</tr>' for r in rows[1:])+'</tbody></table>')
            continue
        elif re.match(r'^\d+\. ', line):
            items = []
            while i < len(lines) and re.match(r'^\d+\. ', lines[i]):
                items.append(re.sub(r'^\d+\. ', '', lines[i])); i += 1
            out.append('<ol>'+''.join('<li>'+inline(x)+'</li>' for x in items)+'</ol>')
            continue
        elif line.strip(): out.append('<p>'+inline(line)+'</p>')
        i += 1
    return ''.join(out)


def png(name):
    return 'data:image/png;base64,'+base64.b64encode((PILOT/'操作实拍'/name).read_bytes()).decode()


def map_figure(name):
    w = json.loads((PILOT/'学生材料/地图'/name).read_text())
    size = 48
    cols = w['cols']
    width = max(350, cols*size+90)
    parts = [f'<svg role="img" aria-label="{ESC(name)}初始地图" viewBox="0 0 {width} 130">']
    parts.append(f'<text x="12" y="20" font-size="16" fill="#35566a">{ESC(name)}</text>')
    for x in range(1, cols+1):
        xx = 12+(x-1)*size
        parts.append(f'<rect x="{xx}" y="32" width="{size}" height="{size}" fill="'+('#e2f1db' if x == cols else '#fff')+'" stroke="#879699"/>')
        parts.append(f'<text x="{xx+22}" y="104" text-anchor="middle" font-size="17">{x}</text>')
        if f'{x},1' in w.get('objects', {}): parts.append(f'<circle cx="{xx+32}" cy="62" r="8" fill="#cf7324" stroke="#5b3a1e"/>')
        if x == 1: parts.append(f'<text x="{xx+8}" y="60" font-size="19" fill="#25618c">→</text>')
    parts.append(f'<path d="M 12 30 H {12+cols*size} V 83 H 12 Z" fill="none" stroke="#8b3b36" stroke-width="3"/>')
    parts.append('<text x="12" y="126" font-size="15" fill="#596264">→ 机器人朝向　● token　浅绿格为目标</text></svg>')
    return ''.join(parts)


def figure(data):
    kind = data['kind']
    if kind == 'screenshots':
        pics = []
        for item in data['items']:
            x,y,w,h = item['crop']
            # SVG viewport crops only the displayed view, preserving the original screenshot.
            pics.append(f'<figure><svg viewBox="{x} {y} {w} {h}" role="img" aria-label="{ESC(item["caption"])}"><image href="{png(item["file"])}" x="0" y="0" width="1728" height="817"/></svg><figcaption>{inline(item["caption"])}</figcaption></figure>')
        return '<aside class="photos">'+''.join(pics)+'</aside>'
    if kind == 'map':
        return '<aside class="maps">'+''.join(map_figure(n) for n in data['files'])+'<p class="caption">'+inline(data['caption'])+'</p></aside>'
    return '<aside class="note">'+inline(data['text'])+'</aside>'


def build():
    source = SOURCE.read_text()
    parts = list(re.finditer(r'^## 页面 ([a-z0-9-]+)\n(.*?)(?=^## 页面 |\Z)', source, re.M|re.S))
    pages = []
    toc = []
    minutes = 0
    for n, match in enumerate(parts, 1):
        ident, body = match.groups()
        title = re.search(r'^- 标题：(.+)$', body, re.M)[1]
        mins = int(re.search(r'^- 用时分钟：(\d+)$', body, re.M)[1]); minutes += mins
        chunks = re.split(r'^### (.+)\n', body, flags=re.M)
        content = dict(zip(chunks[1::2], (x.strip() for x in chunks[2::2])))
        data = json.loads(content['配图'])
        downloads = ''
        if '地图' in content:
            downloads = '<div class="downloads">'+''.join(f'<button data-map="{ESC(x)}">下载 {ESC(x)}</button>' for x in content['地图'].split(','))+'</div>'
        cls = 'with-photo' if data['kind']=='screenshots' else 'with-map'
        pages.append(f'<section class="page {cls}" id="{ident}" data-page="{n}" aria-label="第{n}页 {ESC(title)}"><header><span class="eyebrow">Reeborg · 学生讲义　{n:02}/{len(parts)}</span><h1>{ESC(title)}</h1></header><div class="content"><article>{markdown(content["上屏内容"])}</article>{figure(data)}</div>{downloads}<p class="next-action">{inline(content["学生任务"])}</p></section>')
        toc.append(f'<a href="#{ident}" data-go="{n}"><span>{n:02}</span>{ESC(title)}</a>')
    assert minutes == 45, minutes
    maps = {p.name:json.loads(p.read_text()) for p in (PILOT/'学生材料/地图').glob('*.json')}
    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf,'w',zipfile.ZIP_DEFLATED) as z:
        for name,w in sorted(maps.items()):
            entry = zipfile.ZipInfo('地图/'+name, date_time=(2026,10,30,0,0,0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(entry, json.dumps(w,ensure_ascii=False,indent=2)+'\n')
    payload = dict(maps=maps, mapsZip=base64.b64encode(zbuf.getvalue()).decode(), record=(PILOT/'学生材料/运行记录模板.txt').read_text())
    datajson = json.dumps(payload,ensure_ascii=False).replace('</','<\\/')
    css = r'''
*{box-sizing:border-box} :root{--ink:#172932;--blue:#155c87;--paper:#fffefa;--line:#dce2e1;--muted:#52636a}body{margin:0;background:#edf0ee;color:var(--ink);font:18px/1.55 -apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif}a{color:var(--blue)}button,.site-link{font:inherit;font-size:15px;border:1px solid #bdcbce;border-radius:6px;background:white;padding:7px 12px;color:var(--blue);cursor:pointer;text-decoration:none}button:hover,a:hover{background:#e8f0f4}button:focus-visible,a:focus-visible{outline:3px solid #b76523;outline-offset:2px}.toolbar{position:sticky;top:0;z-index:10;background:#173440;color:white;padding:12px 22px;display:flex;align-items:center;gap:9px;flex-wrap:wrap}.toolbar b{margin-right:auto}.toolbar .status{min-width:65px}.toc{position:fixed;top:76px;bottom:0;left:0;width:244px;padding:16px 12px;overflow:auto;background:#f4f6f4;border-right:1px solid var(--line)}.toc a{display:flex;gap:8px;text-decoration:none;color:#354b55;padding:9px 7px;font-size:14px;line-height:1.45;border-radius:5px}.toc span{font-variant-numeric:tabular-nums;color:#8a5c32}.toc a[aria-current=page]{background:#dcebf1;color:#123d53;font-weight:bold}main{margin-left:244px;padding:26px}.page{background:var(--paper);max-width:1120px;margin:0 auto 28px;padding:36px 42px;border:1px solid var(--line);border-radius:8px;scroll-margin-top:86px;box-shadow:0 2px 5px #19313c0c}.eyebrow{font-size:14px;color:var(--muted)}h1{font-size:32px;line-height:1.25;margin:7px 0 22px}p{margin:0 0 13px}ol{padding-left:1.4em;margin:0 0 16px}li{margin-bottom:9px}strong{color:#99521c;font-weight:750}table{border-collapse:collapse;width:100%;margin:15px 0 20px;text-align:left}th,td{padding:10px 12px;border-bottom:1px solid #dce2e1;vertical-align:top}th{background:#e9eff0;color:#254c60}code{font:0.95em/1.5 ui-monospace,SFMono-Regular,Consolas,monospace}pre{padding:16px 22px;background:#182b39;color:#f3f7f8;overflow:auto;border-radius:5px;font-size:22px}figure{margin:0 0 14px}figure svg{display:block;width:100%;height:auto;border:1px solid #d7dddd;border-radius:5px;background:white}.photos{background:#f1f4f3;padding:14px;border-radius:6px}.photos figure+figure{margin-top:14px}figcaption,.caption{font-size:15px;color:#506068;margin:7px 0 0}.maps{display:flex;flex-wrap:wrap;gap:12px;padding-top:8px}.maps>svg{width:46%;max-height:155px;flex:1;min-width:240px}.maps .caption{flex-basis:100%}.note{border-left:4px solid #38809a;padding:16px;background:#eaf2f4}.next-action{border-top:1px solid var(--line);padding-top:14px;margin:18px 0 0;color:#234c61;font-weight:600;font-size:18px}.downloads{display:flex;gap:8px;flex-wrap:wrap;margin:13px 0}.bottom-nav{display:flex;align-items:center;gap:12px;justify-content:center;margin:15px}.print-note{font-size:13px;color:#6e777b;text-align:center}.deck .toc{display:none}.deck main{margin:0;padding:16px;display:flex;justify-content:center;align-items:flex-start}.deck .page{display:none;width:1280px;height:720px;max-width:none;flex:none;padding:30px 46px;margin:0;overflow:hidden;font-size:24px;line-height:1.36;border-radius:0;transform-origin:top center}.deck .page.active{display:flex;flex-direction:column}.deck h1{font-size:44px;margin:5px 0 16px}.deck .eyebrow{font-size:16px}.deck .content{flex:1;min-height:0}.deck .with-photo .content{display:grid;grid-template-columns:1.2fr 1fr;gap:24px;align-items:start}.deck .with-photo .photos{align-self:center}.deck p{margin-bottom:10px}.deck li{margin-bottom:8px}.deck th,.deck td{padding:7px 11px;font-size:23px}.deck .next-action{font-size:21px;margin-top:10px;padding-top:10px;flex-shrink:0}.deck .maps{gap:6px;padding-top:3px}.deck .maps>svg{max-height:128px}.deck .caption,.deck figcaption{font-size:16px}.deck .downloads{margin:5px 0}.deck .downloads button{font-size:14px;padding:4px 7px}.deck pre{margin:12px 0;font-size:25px}.deck .print-note{display:none}@media(max-width:900px){.toc{display:none}main{margin-left:0;padding:12px}.page{padding:25px 22px}h1{font-size:28px}.toolbar b{flex-basis:100%}.toolbar{position:relative}table{font-size:16px}th,td{padding:8px}.maps>svg{width:100%}.next-action{font-size:17px}}@media print{@page{size:A4;margin:12mm}.toolbar,.toc,.bottom-nav,.downloads,.print-note{display:none!important}body{background:white;font-size:12pt}main,.deck main{display:block;margin:0;padding:0}.page,.deck .page,.deck .page.active{display:block;width:auto;height:auto;max-width:none;transform:none!important;overflow:visible;border:0;box-shadow:none;border-radius:0;margin:0;padding:0;break-after:page;font-size:12pt;line-height:1.5}.deck .with-photo .content{display:block}h1,.deck h1{font-size:24pt}.photos{max-width:150mm;margin:10mm auto}.maps>svg{max-height:38mm}.caption,figcaption,.deck .caption,.deck figcaption{font-size:10pt}.next-action,.deck .next-action{font-size:12pt}th,td,.deck th,.deck td{font-size:11pt}.eyebrow{font-size:10pt}strong{color:#000;text-decoration:underline}pre{font-size:13pt;white-space:pre-wrap}.page:last-child{break-after:auto}}
'''
    js = r'''
const data=JSON.parse(document.getElementById('package').textContent), pages=[...document.querySelectorAll('.page')];let current=1,deck=false;
function download(bytes,name,type){const url=URL.createObjectURL(new Blob([bytes],{type}));const a=document.createElement('a');a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000)}
function setPage(n,scroll=true){current=Math.max(1,Math.min(pages.length,n));pages.forEach((p,i)=>p.classList.toggle('active',i===current-1));document.querySelectorAll('[data-go]').forEach(a=>a.setAttribute('aria-current',Number(a.dataset.go)===current?'page':'false'));document.querySelector('.status').textContent=current+' / '+pages.length;if(deck){const u=new URL(location.href);u.searchParams.set('slide',current);history.replaceState(null,'',u)}else if(scroll)pages[current-1].scrollIntoView({behavior:'smooth',block:'start'});fit()}
function fit(){if(!deck)return;const scale=Math.min(1,(innerWidth-24)/1280,(innerHeight-document.querySelector('.toolbar').offsetHeight-75)/720);pages[current-1].style.transform='scale('+Math.max(.2,scale)+')';document.querySelector('main').style.height=(720*Math.max(.2,scale)+25)+'px'}
function mode(next){deck=next;document.body.classList.toggle('deck',deck);pages.forEach(p=>p.style.transform='');document.querySelector('main').style.height='';document.getElementById('mode').textContent=deck?'切换为连续讲义':'切换为逐页投屏';setPage(current,false);if(!deck)pages[current-1].scrollIntoView({block:'start'})}
document.getElementById('mode').onclick=()=>mode(!deck);document.getElementById('maps').onclick=()=>download(Uint8Array.from(atob(data.mapsZip),c=>c.charCodeAt(0)),'Reeborg试点地图.zip','application/zip');document.getElementById('record').onclick=()=>download(data.record,'运行记录.txt','text/plain;charset=utf-8');document.getElementById('print').onclick=()=>window.print();document.querySelectorAll('[data-map]').forEach(b=>b.onclick=()=>download(JSON.stringify(data.maps[b.dataset.map],null,2)+'\n',b.dataset.map,'application/json'));document.querySelectorAll('[data-go]').forEach(a=>a.onclick=e=>{e.preventDefault();setPage(Number(a.dataset.go))});document.getElementById('prev').onclick=()=>setPage(current-1);document.getElementById('next').onclick=()=>setPage(current+1);document.addEventListener('keydown',e=>{if(!deck||['INPUT','TEXTAREA','SELECT'].includes(e.target.tagName))return;if(['ArrowRight','ArrowDown',' '].includes(e.key)){e.preventDefault();setPage(current+1)}if(['ArrowLeft','ArrowUp'].includes(e.key)){e.preventDefault();setPage(current-1)}if(e.key==='Home'){e.preventDefault();setPage(1)}if(e.key==='End'){e.preventDefault();setPage(pages.length)}});window.addEventListener('resize',fit);const requested=Number(new URL(location.href).searchParams.get('slide'));if(requested){current=requested;mode(true)}else setPage(1,false);
'''
    output='<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Reeborg机器人试点｜学生讲义与课件</title><style>'+css+'</style></head><body><nav class="toolbar" aria-label="讲义工具"><b>Reeborg · 学生讲义</b><a class="site-link" href="https://reeborg.ca/reeborg.html?lang=cn-en&amp;mode=python" target="_blank" rel="noopener">打开Reeborg ↗</a><button id="maps">下载地图包</button><button id="record">下载运行记录</button><button id="mode">切换为逐页投屏</button><button id="print">打印 / 存为PDF</button></nav><nav class="toc" aria-label="讲义目录">'+''.join(toc)+'</nav><main>'+''.join(pages)+'</main><div class="bottom-nav"><button id="prev">上一页</button><span class="status" aria-live="polite"></span><button id="next">下一页</button></div><p class="print-note">讲义、截图与地图已内嵌，可离线阅读；机器人运行需要打开Reeborg网站。macOS Chrome实拍 · 2026-10-30 · 工作稿待机房试教</p><script id="package" type="application/json">'+datajson+'</script><script>'+js+'</script></body></html>'
    # Catch accidental inclusion of full collection solutions in student-facing source.
    assert 'while front_is_clear():\n    if object_here():' not in source
    return output, len(parts)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--check',action='store_true');args=ap.parse_args()
    content,count=build()
    if args.check:
        assert OUTPUT.read_text() == content, f'需重新生成：{OUTPUT}'
    else:
        OUTPUT.write_text(content)
    print(f'通过：{count}页、45分钟，普通阅读/投屏/打印同源；6张地图与运行模板内嵌，{len(content.encode())/1024/1024:.1f} MiB。浏览器视觉与交互另验。')
