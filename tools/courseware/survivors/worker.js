// Pyodide 0.27.7, MPL-2.0 · https://github.com/pyodide/pyodide/tree/0.27.7
let py
self.onmessage=async({data:{assets,code,inputs}})=>{
 try{
 if(!py){
 self.fetch=async url=>{
 let name=String(url).split('/').pop()
 if(!assets[name])throw Error('离线运行，无法请求外部资源')
 let raw=Uint8Array.from(atob(assets[name]),c=>c.charCodeAt(0))
 return new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip')),{headers:{'Content-Type':name.endsWith('wasm')?'application/wasm':'application/octet-stream'}})
 }
 py=await loadPyodide({indexURL:'https://offline.invalid/',fullStdLib:false})
 }
 self.postMessage({ready:true})
 py.globals.set('source_text',code)
 py.globals.set('input_json',JSON.stringify(inputs))
 let result=py.runPython(`
import contextlib, io, json, sys, traceback
class Buffer(io.StringIO):
    def write(self,s):
        if len(s)+self.tell()>16000: raise ValueError("输出过长，请检查循环")
        return super().write(s)
def run_one(text):
    old=sys.stdin
    sys.stdin=io.StringIO(text+"\\n")
    buf=Buffer()
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            exec(compile(source_text,'main.py','exec'),{'__name__':'__main__'})
        return dict(out=buf.getvalue())
    except BaseException as e:
        frames=[x.lineno for x in traceback.extract_tb(e.__traceback__) if x.filename=='main.py']
        line=getattr(e,'lineno',None) or (frames[-1] if frames else '?')
        return dict(err=f'{type(e).__name__} · 第 {line} 行 · {str(e)[:240]}')
    finally:
        sys.stdin=old
json.dumps([run_one(t) for t in json.loads(input_json)])`)
 self.postMessage({results:JSON.parse(result)})
 }catch(e){postMessage({error:String(e).slice(-300)})}
}
