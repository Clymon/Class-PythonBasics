#!/usr/bin/env python3
"""将课堂HTML及本地资源打包为单文件；保留原始可维护版本。"""
from pathlib import Path
import argparse
import base64
import hashlib
import html
import json
import mimetypes
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'courseware/历史工作稿/课堂展示_第1课_输入输出.html'
OUTPUT = SOURCE.with_name(SOURCE.stem + '_单文件.html')


def build(source=SOURCE):
    original = source.read_text()
    text = original
    assets = {}
    dependencies = {source: source.read_bytes()}

    def resolve(ref):
        path = (source.parent / unquote(urlsplit(html.unescape(ref)).path)).resolve()
        if not path.is_relative_to(ROOT) or not path.is_file():
            raise ValueError(f'本地资源缺失或超出项目范围：{ref}')
        dependencies[path] = path.read_bytes()
        return path

    def style(match):
        path = resolve(match[1])
        return '<style>\n' + path.read_text() + '\n</style>'

    def script(match):
        path = resolve(match[1])
        return '<script>\n' + path.read_text().replace('</script', '<\\/script') + '\n</script>'

    text = re.sub(r'<link rel="stylesheet" href="([^"]+)">', style, text)
    text = re.sub(r'<script src="([^"]+)"></script>', script, text)

    def attribute(match):
        attr, ref = match.groups()
        if urlsplit(html.unescape(ref)).scheme or ref.startswith('#'):
            return match[0]
        path = resolve(ref)
        key = hashlib.sha256(str(path.relative_to(ROOT)).encode()).hexdigest()[:16]
        if key not in assets:
            content = path.read_bytes()
            mime = mimetypes.guess_type(path.name)[0] or 'application/octet-stream'
            if path.suffix == '.md':
                content = ('<!doctype html><meta charset="utf-8"><title>图片来源记录</title>'
                           '<pre style="white-space:pre-wrap;font:18px/1.7 sans-serif;padding:24px">'
                           + html.escape(path.read_text()) + '</pre>').encode()
                mime = 'text/html;charset=utf-8'
            assets[key] = {'mime': mime, 'data': base64.b64encode(content).decode()}
        return f'data-embedded-{attr}="{key}"'

    text = re.sub(r'\b(href|src)="([^"]+)"', attribute, text)
    digest = hashlib.sha256(b''.join(str(p.relative_to(ROOT)).encode()+b'\0'+b for p,b in sorted(dependencies.items()))).hexdigest()
    bundle = '<script type="application/json" id="embedded-assets">'+json.dumps(assets,separators=(',',':'))+'</script>'
    loader = '''<script>
(function(){
 const assets=JSON.parse(document.getElementById('embedded-assets').textContent), urls={};
 for(const [key,value] of Object.entries(assets)){
  const bytes=Uint8Array.from(atob(value.data),c=>c.charCodeAt(0));
  urls[key]=URL.createObjectURL(new Blob([bytes],{type:value.mime}));
 }
 for(const attr of ['src','href']) for(const node of document.querySelectorAll('[data-embedded-'+attr+']')){
  node.setAttribute(attr,urls[node.getAttribute('data-embedded-'+attr)]);
 }
})();
</script>'''
    # 先恢复嵌入资源，再运行原翻页脚本。
    text = text.replace('<body ', '<body data-standalone="true" ', 1)
    text = text.replace('</head>', f'<meta name="bundle-sha256" content="{digest}"></head>', 1)
    index = text.rfind('<script>')
    text = text[:index]+bundle+loader+text[index:]
    return text, len(assets)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    text,count=build()
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_text()!=text:
            raise SystemExit('单文件版需更新：运行本脚本不加--check')
    else:
        OUTPUT.write_text(text)
    print(f'{"通过" if args.check else "已生成"}：单文件HTML，内嵌{count}项独立资源，{len(text.encode())/1024/1024:.1f} MiB；{OUTPUT}')


if __name__=='__main__':
    main()
