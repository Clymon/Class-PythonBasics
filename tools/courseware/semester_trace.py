"""Capture the state *before* each Python line in a trusted demonstration."""
import contextlib
import io
import json
import random
import sys


def capture(src, seed):
    output = io.StringIO()
    state = []
    objects = []

    def value(obj, depth=0):
        if isinstance(obj,(str,int,float,bool,list,tuple,dict,type(None))):
            return repr(obj)
        if type(obj).__module__ == '__main__' and hasattr(obj,'__dict__'):
            if not any(obj is old for old in objects):
                objects.append(obj)
            label = f'{type(obj).__name__} #{objects.index(obj)+1}'
            if depth>1:
                return label
            fields = ', '.join(f'{k}={value(v,depth+1)}' for k,v in vars(obj).items())
            return f'{label} ({fields})'
        return ''

    def observe(frame,event,arg):
        if frame.f_code.co_filename != 'demo.py':
            return None
        if event=='line' or event=='return' and frame.f_code.co_name=='<module>':
            current = {k:value(v) for k,v in frame.f_locals.items() if not k.startswith('__')}
            state.append([frame.f_lineno if event=='line' else 0,frame.f_code.co_name,
                          '\n'.join(f'{k} = {v}' for k,v in current.items() if v),output.getvalue()])
        return observe

    random.seed(seed)
    with contextlib.redirect_stdout(output):
        sys.settrace(observe)
        try:
            exec(compile(src,'demo.py','exec'),{'__name__':'__main__'})
        finally:
            sys.settrace(None)
    return state


if __name__=='__main__':
    print(json.dumps(capture(sys.argv[1],7),ensure_ascii=False))

