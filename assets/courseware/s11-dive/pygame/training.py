"""同一组潜航器持续航行，五个练习分别接入一项规则。"""
from copy import deepcopy
from dataclasses import dataclass
import json
import runpy
import sys
import traceback
from types import MethodType


LEVELS = (
    ('船体装配', 's11_01.py', '控制两船的名字、初始电量和试潜耗电。'),
    ('宝箱采集', 's11_02.py', '控制成功扣电加分，以及电量不足时的行为。'),
    ('全队战报', 's11_03.py', '把两台船的现值变成战报行与总分。'),
    ('出航调度', 's11_04.py', '把选船、选海域和 collect 串成一次行动。'),
    ('母船充电', 's11_05.py', '给选中的船充电，限制电量不超过容量。'),
)
EFFECTS = (
    '在港口作业中开新一局，再给选中的船试潜。',
    '出航后，核对这艘船的电量和积分。',
    '在港口作业中刷新全队战报，核对行数和总分。',
    '接入后继续出航，回看函数如何调用方法。',
    '在港口作业中依次充 3 格、充 10 格，观察本船电量。',
)


@dataclass
class ModuleSlot:
    number: int
    variant: int = 0
    namespace: dict | None = None
    connected_file: str | None = None
    source: tuple = ()

    @property
    def filename(self):
        suffix = ('', '_a', '_b')[self.variant] if self.number < 4 else ''
        return f's11_{self.number + 1:02d}{suffix}.py'


class FrameworkDiver:
    """试玩规则。界面标为框架规则，学生接入后只替换对应功能。"""
    def __init__(self, name, energy):
        self.name, self.energy, self.score = name, energy, 0
        self.max_energy = energy

    def collect(self, cost, points):
        if self.energy < cost:
            return False
        self.energy -= cost
        self.score += points
        return True

    def recharge(self, amount):
        if amount > 0:
            self.energy = min(self.max_energy, self.energy + amount)


def framework_trial(robot, cost):
    robot.energy -= cost


def framework_summary(robots):
    return [(r.name, r.energy, r.score) for r in robots], sum(r.score for r in robots)


class Training:
    def __init__(self, directory):
        self.directory = directory
        rules = json.loads((directory / 'game_rules.json').read_text(encoding='utf-8'))
        self.starts, self.zones = rules['robots'], rules['zones']
        self.total_turns = rules['turns']
        self.modules = [ModuleSlot(i) for i in range(5)]
        self.level = self.robot = self.zone = 0
        self.robots, self.states, self.trace = [], [], []
        self.trace_limited = False
        self.report = None
        self.reset()
        self.message = '首航已备妥，点「出航」前往珊瑚区。'

    @property
    def slot(self):
        return self.modules[self.level]

    @property
    def variant(self):
        return self.slot.variant

    @variant.setter
    def variant(self, value):
        self.slot.variant = value

    @property
    def filename(self):
        return self.slot.filename

    def select(self, level):
        self.level = level

    def snapshot(self):
        return [tuple(getattr(robot, field, '?') for field in ('name', 'energy', 'score'))
                for robot in self.robots]

    def capture(self, frame, event, result):
        path = frame.f_code.co_filename
        watched = {str(self.directory / slot.connected_file) for slot in self.modules
                   if slot.connected_file}
        if path not in watched or event not in ('line', 'return', 'exception'):
            return self.capture
        if len(self.trace) >= 400:
            self.trace_limited = True
            return self.capture
        values = []
        for key, value in frame.f_locals.items():
            if key in ('self', 'robot'):
                values.append(f'{key} → {getattr(value, "name", "正在创建")}')
            elif key == 'rows' and isinstance(value, list):
                values.append(f'rows={len(value)} 行')
            elif key in ('cost', 'points', 'amount', 'name', 'zone', 'total', 'energy'):
                values.append(f'{key}={value!r}')
        if event == 'exception':
            self.failed_frames.add(id(frame))
            label = '抛出 ' + result[0].__name__
        elif event == 'line':
            self.failed_frames.discard(id(frame))
            label = '即将执行'
        elif id(frame) in self.failed_frames:
            self.failed_frames.discard(id(frame))
            label = '异常退出'
        else:
            label = '返回 ' + self.describe(result)
        self.trace.append(dict(file=path.rsplit('/', 1)[-1].rsplit('\\', 1)[-1],
                               source=tuple(self.sources.get(path, ())), line=frame.f_lineno,
                               function=frame.f_code.co_name, label=label,
                               values='  '.join(values), states=self.snapshot(),
                               receiver=tuple(getattr(frame.f_locals['self'], key, '?')
                                              for key in ('name', 'energy', 'score'))
                               if 'self' in frame.f_locals else None))
        return self.capture

    def describe(self, value):
        for i, robot in enumerate(self.robots):
            if value is robot:
                return f'潜航器 {i + 1}'
        return repr(value)

    def traced(self, operation):
        self.trace, self.failed_frames = [], set()
        self.trace_limited = False
        self.sources = {}
        for slot in self.modules:
            if slot.connected_file:
                path = self.directory / slot.connected_file
                self.sources[str(path)] = slot.source
        previous = sys.gettrace()
        try:
            sys.settrace(self.capture)
            return operation()
        finally:
            sys.settrace(previous)

    def rule(self, index, name, default):
        namespace = self.modules[index].namespace
        return namespace[name] if namespace is not None else default

    def bind_methods(self):
        collect = self.rule(1, 'Diver', FrameworkDiver).collect
        recharge = self.rule(4, 'Diver', FrameworkDiver).recharge
        for robot in self.robots:
            robot.collect = MethodType(collect, robot)
            robot.recharge = MethodType(recharge, robot)

    def apply(self):
        """只接入当前模块。读取失败时保留原规则和整局数据。"""
        try:
            path = self.directory / self.filename
            source = tuple(path.read_text(encoding='utf-8').splitlines())
            namespace = runpy.run_path(str(path))
            required = (('Diver', 'trial_dive'), ('Diver',), ('summarize',),
                        ('find_robot', 'play_turn'), ('Diver',))[self.level]
            for name in required:
                if not callable(namespace.get(name)):
                    raise TypeError(f'缺少 {name}')
            method = {1: 'collect', 4: 'recharge'}.get(self.level)
            if method and not callable(getattr(namespace['Diver'], method, None)):
                raise TypeError(f'Diver 缺少 {method}')
            self.slot.namespace = namespace
            self.slot.connected_file = self.filename
            self.slot.source = source
            self.bind_methods()
            self.error = False
            self.message = f'已接入 {self.filename}。' + (
                '试潜规则已生效，初始属性请点「新一局」验证。' if self.level == 0
                else '现有船只、电量、积分和航次已保留。')
        except Exception as error:
            self.show_error(error, self.filename)

    def reset(self):
        """只有明确点新一局才创建新对象，已接入模块继续保留。"""
        old = self.robots
        self.robots = []
        try:
            def create():
                factory = self.rule(0, 'Diver', FrameworkDiver)
                for start in self.starts:
                    robot = factory(start['name'], start['energy'])
                    robot.max_energy = robot.energy
                    self.robots.append(robot)
                self.bind_methods()
                self.read_states()
                self.read_report()
            self.traced(create)
            self.capacities = [robot.max_energy for robot in self.robots]
            self.robot = self.zone = self.moves = self.successes = 0
            self.error = False
            self.message = '新一局已开始。已接入的模块保留，电量、积分和航次重新计算。'
        except Exception as error:
            self.robots = old
            self.read_states()
            self.show_error(error, self.modules[0].connected_file or 's11_01.py')

    def show_error(self, error, filename=None):
        self.error = True
        if isinstance(error, FileNotFoundError):
            self.message = f'请在 PyCharm 把基础文件另存为 {self.filename}，保存后点「应用代码」。'
            return
        traceback.print_exc()
        frame = next((item for item in reversed(traceback.extract_tb(error.__traceback__))
                      if item.filename.startswith(str(self.directory)) and
                      item.filename.rsplit('/', 1)[-1].startswith('s11_')), None)
        filename = frame.filename.rsplit('/', 1)[-1] if frame else filename or self.filename
        line = error.lineno if isinstance(error, SyntaxError) else frame.lineno if frame else None
        location = f'第 {line} 行' if line else '检查函数和返回值'
        self.message = f'{filename} · {location} · {type(error).__name__}。修正后在右侧应用代码。'

    def read_states(self):
        states = self.snapshot()
        for name, energy, score in states:
            if not isinstance(name, str) or type(energy) is not int or type(score) is not int:
                raise TypeError('name 要用字符串，energy 和 score 要用整数')
        self.states = states

    def read_report(self):
        rows, total = self.rule(2, 'summarize', framework_summary)(self.robots)
        rows = [tuple(row) for row in rows]
        if any(len(row) != 3 for row in rows) or type(total) is not int:
            raise TypeError('summarize 应返回三列数据行与整数总分')
        if any(not isinstance(name, str) or type(energy) is not int or type(score) is not int
               for name, energy, score in rows):
            raise TypeError('战报每行应为名称字符串、电量整数、积分整数')
        self.report = rows, total

    def perform(self, action):
        saved = [{k: deepcopy(v) for k, v in r.__dict__.items() if not callable(v)}
                 for r in self.robots]
        report = self.report
        counters = self.moves, self.successes
        self.error = False
        try:
            result = self.traced(action)
            self.read_states()
            return result
        except Exception as error:
            for robot, values in zip(self.robots, saved):
                robot.__dict__.clear()
                robot.__dict__.update(values)
            self.bind_methods()
            self.read_states()
            self.report = report
            self.moves, self.successes = counters
            self.show_error(error)
            return None

    def act(self, trial=False):
        def action():
            robot, zone = self.robots[self.robot], self.zones[self.zone]
            if trial:
                if robot.energy < 2:
                    self.message = '试潜需要 2 格电，请先充电。'
                    return None
                before = robot.energy
                self.rule(0, 'trial_dive', framework_trial)(robot, 2)
                ok = robot.energy < before
                message = '试潜成功' if ok else 'trial_dive 没有扣电，船仍在母船。'
            elif self.modules[3].namespace is not None:
                message = self.modules[3].namespace['play_turn'](self.robots, robot.name, zone['name'])
                ok = message == '寻宝成功'
            else:
                enough = robot.energy >= zone['cost']
                ok = robot.collect(zone['cost'], zone['points'])
                message = '寻宝成功' if ok else 'collect 返回 False，船仍在母船。' if enough else '电量不足，船仍在母船。'
            if not trial and type(ok) is not bool:
                raise TypeError('collect 应返回 True 或 False')
            self.read_report()
            self.message = str(message)
            if not trial:
                self.moves += 1
                self.successes += int(ok)
            return (self.robot, self.zone) if ok else None
        return self.perform(action)

    def charge(self, amount):
        def action():
            robot = self.robots[self.robot]
            before = robot.energy
            robot.recharge(amount)
            self.read_report()
            self.message = f'{robot.name}充电 {amount} 格。电量 {before} → {robot.energy}，积分保留。'
        self.perform(action)

    def refresh_report(self):
        def action():
            self.read_report()
            self.message = f'战报收到 {len(self.report[0])} 行，合计 {self.report[1]} 分。'
        self.perform(action)
