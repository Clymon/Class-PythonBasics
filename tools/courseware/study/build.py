from pathlib import Path
import html,io,json,re,subprocess,sys,tempfile,tokenize,keyword
here=Path(__file__).resolve().parent
root=here.parents[2]
work=root/'courseware/working'
obj,prog=[json.loads((root/'sources/期末自练'/f'{x}.json').read_text()) for x in ('obj','prog')]
macros={
 'n':'n = int(input())','s':'s = input()','x':'x = float(input())','ab':'a = int(input());b = int(input())',
 'a':'a = list(map(int, input().split()))',
 'matrix':'@n;a = [list(map(int, input().split())) for _ in range(n)]',
 'sets':'a = set(map(int, input().split()));b = set(map(int, input().split()))',
 'words':'d = {};for word in input().split():; d[word] = d.get(word, 0) + 1',
 'nums':'@a;d = {};for x in a:; d[x] = d.get(x, 0) + 1',
 'pairs':'@n;d = {};for i in range(n):; k, v = input().split(); d[k] = int(v)',
 'primes':'@n;primes = [];for x in range(2, n+1):; for d in range(2, int(x**0.5)+1):;  if x % d == 0:;   break; else:;  primes.append(x)',
 'binary':'@a;x = int(input());lo, hi = 0, len(a)-1;pos = -1;while lo <= hi:; mid = (lo + hi)//2; if a[mid] == x:;  pos = mid;  break; if a[mid] < x:;  lo = mid + 1; else:;  hi = mid - 1'}
def expand(s):
 while '@' in s:s=re.sub('@([a-z]+)',lambda m:macros[m[1]],s)
 return '\n'.join(' '*(4*(len(l)-len(l.lstrip())))+l.strip() for l in s.split(';'))
def highlight(code):
 lines=code.splitlines()
 for t in reversed(list(tokenize.generate_tokens(io.StringIO(code).readline))):
  cls='kw' if keyword.iskeyword(t.string) else 'fn' if t.type==1 and t.string in dir(__import__('builtins')) else {2:'num',3:'str'}.get(t.type)
  if t.type in (0,4,5,6,62) or not t.string:continue
  i,j=t.start;i-=1
  word=html.escape(t.string)
  lines[i]=lines[i][:j]+(f'<i class="{cls}">{word}</i>' if cls else word)+lines[i][t.end[1]:]
 return '\n'.join(lines)
def scaffold(s):
 lines=s.splitlines()
 def score(i):
  l=lines[i].strip()
  if 'input(' in l and len(lines)>1:return -2
  if l.startswith(('return ','if ','while ','for ')) or '+=' in l or '*=' in l:return 5
  if l.startswith('print('):return 3
  return 0
 i=max(range(len(lines)),key=score)
 raw=lines[i];l=raw.strip();pre=raw[:len(raw)-len(l)]
 if l.startswith('print('):blank='print(____)'
 elif l.startswith('return '):blank='return ____'
 elif l.startswith(('if ','while ')):blank=l.split()[0]+' ____:'
 elif l.startswith('for '):blank=l.split(' in ')[0]+' in ____:'
 elif '= ' in l:blank=l.split('= ')[0]+'= ____'
 else:blank='____'
 lines[i]=pre+blank
 return '\n'.join(lines)
examples={}
for line in (here/'examples.txt').read_text().splitlines():
 id,rest=line.split(' ',1);hint,body=rest.split('|')
 examples[id]=hint,expand(body)
def clean(s):return '\n'.join(x.rstrip() for x in s.splitlines()).rstrip()
checks=0
assert len(obj)==255 and len(examples)==len(prog)==159
with tempfile.TemporaryDirectory() as d:
 for q in prog:
  hint,sol=examples[q['id']]
  q.update(hint=hint,solution=sol,highlight=highlight(sol),blank=scaffold(sol))
  if '--quick' in sys.argv:continue
  for given,want in q['cases']:
   r=subprocess.run([sys.executable,'-I','-c',sol],input=given+'\n',text=True,capture_output=True,timeout=3,cwd=d)
   if r.returncode or clean(r.stdout)!=clean(want):print(q['id'],r.stderr,repr(r.stdout),repr(want))
   else:checks+=1
if '--quick' not in sys.argv:assert checks==319,checks
for q in obj:
 if q['id']=='223':q['o'][0]='1 2 3 4 5'
 if q['id']=='223':q['why']='i 依次取 1、2、3、4、5。等于 3 时，continue 跳过本次 print，循环仍继续到 4 和 5。'
 if q['c']:q['highlight']=highlight(q['c'])
print('Examples checked:',checks)
if not (here/'index.html').exists():sys.exit()
runtime=next(l for l in (work/'代码幸存者.html').open() if l.startswith('const runtime='))
app=(here.parent/'survivors/app.js').read_text()
shared=app[app.index('function judge('):app.index('function check(')]+app[app.index('async function python('):app.index('let busy=false')]
page=(here/'index.html').read_text().replace('/*RUNTIME*/',runtime+shared).replace('/*APP*/',(here/'study.js').read_text()).replace('/*DATA*/',json.dumps([obj,prog],ensure_ascii=False).replace('</','<\\/'))
(work/'Python期末自练与组卷.html').write_text(page)
