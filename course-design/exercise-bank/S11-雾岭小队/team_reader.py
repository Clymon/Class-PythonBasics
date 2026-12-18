"""在独立进程读取学生代码，让错误、意外退出和无限循环不影响游戏窗口。"""
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import asdict
import json
import multiprocessing
import os
from pathlib import Path
import time
import traceback

from class_loader import ClassIssue, load_party
from engine import Event, Fighter, Result


def _evaluate(sender, filename, index):
    preview_sent = False
    def report_action(file, line, slot, name, call, preview):
        nonlocal preview_sent
        progress = {'action': [file, line, slot, name, call]}
        if not preview_sent:
            progress['preview'] = preview
            preview_sent = True
        sender.send_bytes(json.dumps(progress).encode('utf-8'))

    try:
        with open(os.devnull, 'w') as quiet, redirect_stdout(quiet), redirect_stderr(quiet):
            team, battle = load_party(Path(filename), index, with_battle=True, on_action=report_action)
            payload = {'team': [asdict(h) for h in team], 'battle': asdict(battle)}
    except ClassIssue as exc:
        payload = {'issue': [exc.file, exc.line, exc.step, exc.problem[:440], exc.hint[:440],
                             exc.preview, exc.slot_errors, exc.details]}
    except SystemExit as exc:
        stage = Path(filename).resolve()
        frames = [frame for frame in traceback.extract_tb(exc.__traceback__)
                  if Path(frame.filename) in (stage, stage.with_name('heroes.py'))]
        file = Path(frames[-1].filename).name if frames else stage.name
        line = frames[-1].lineno if frames else None
        payload = {'issue': [file, line, 0 if file == 'heroes.py' else 2,
                             '执行到了退出指令，编队加载提前结束。',
                             '移除这里的 exit()、quit() 或 raise SystemExit，让编队函数正常返回名单。']}
    except BaseException as exc:
        payload = {'error': str(exc)[:550] or type(exc).__name__}
    try:
        sender.send_bytes(json.dumps(payload, ensure_ascii=False).encode('utf-8'))
    finally:
        sender.close()


class TeamRead:
    TIME_LIMIT = 4.0

    def __init__(self, filename, index):
        self.filename = Path(filename)
        self.battle = None
        self.action = None
        self.preview = []
        ctx = multiprocessing.get_context('spawn')
        self.receiver, sender = ctx.Pipe(duplex=False)
        self.process = ctx.Process(target=_evaluate, args=(sender, str(filename), index), daemon=True)
        try:
            self.process.start()
        except BaseException:
            self.receiver.close()
            raise
        finally:
            sender.close()
        self.deadline = time.monotonic() + self.TIME_LIMIT

    def poll(self):
        while self.receiver.poll():
            try:
                data = json.loads(self.receiver.recv_bytes().decode('utf-8'))
            except EOFError:
                raise ClassIssue(self.filename.name, None, 2, '加载进程提前结束，未收到编队结果。',
                                 '检查本关文件和 heroes.py 中是否有直接终止程序的语句，让 build_team() 返回名单。') from None
            if 'action' in data:
                self.action = data['action']
                if 'preview' in data:
                    self.preview = data['preview']
                continue
            if 'issue' in data:
                raise ClassIssue(*data['issue'])
            if 'error' in data:
                raise ValueError(data['error'])
            battle = data['battle']
            events = []
            for fields in battle['events']:
                fields['hp'] = tuple(fields['hp'])
                for key in ('enemy_lives','targets','cooldowns','enemy_cooldowns','items'):
                    fields[key] = tuple(fields[key])
                events.append(Event(**fields))
            self.battle = Result(battle['won'], battle['reason'], events,
                                 stars=battle['stars'], star_details=tuple(battle['star_details']))
            for fields in data['team']:
                if fields.get('gear') is not None:
                    fields['gear'] = tuple(fields['gear'])
            return [Fighter(**fields) for fields in data['team']]
        if time.monotonic() >= self.deadline:
            if self.action:
                file, line, slot, name, call = self.action
                problem = f'加载本关超过 4 秒。最后开始的动作是阵位 [{slot}] {name} 的 {call}。'
                hint = '检查该方法中的循环能否结束，移除等待输入和长时间暂停，再返回带有“动作”的字典。'
                raise ClassIssue(file, line, 4, problem, hint, self.preview, {slot: [problem]},
                                 [dict(slots=[slot], file=file, line=line, problem=problem, hint=hint)])
            raise ClassIssue(self.filename.name, None, 2, '加载本关超过 4 秒，尚未收到队伍。',
                             '检查本关文件和 heroes.py 中的循环是否能结束，以及是否在等待 input() 或 sleep()。')
        return None

    def close(self):
        self.receiver.close()
        if self.process.is_alive():
            self.process.terminate()
        self.process.join(.2)
        if self.process.is_alive():
            self.process.kill()
            self.process.join()
        self.process.close()
