"""重新读取同目录的类和编队，将实际实例转换为本场战斗的只读数据。"""
import ast
from dataclasses import asdict
from contextlib import contextmanager
from difflib import get_close_matches
import inspect
from pathlib import Path
import sys
from types import ModuleType

from engine import CHARMS, ROLES, SKILLS, invalid_intent, Fighter, LEGACY_ROLES, LEGACY_SKILLS, occupied_slots, team_issues, config_value, simulate


class ClassIssue(ValueError):
    """UI 可单独呈现位置、现象和修复动作。step 为当前教学检查点。"""

    def __init__(self, file, line, step, problem, hint, preview=None, slot_errors=None, details=None):
        self.file = Path(file).name
        self.line = line
        self.step = step
        self.problem = problem
        self.hint = hint
        self.preview = preview or []
        self.slot_errors = {int(slot): messages for slot, messages in (slot_errors or {}).items()}
        self.details = details or []
        location = f' 第 {line} 行' if line else ''
        super().__init__(f'{self.file}{location} · {problem} {hint}')


def syntax_hint(error):
    message = error.msg
    if 'expected an indented block' in message:
        return '把冒号下面属于这一段的语句向右缩进一级（通常 4 个空格）。暂时留空的代码块可先写一行缩进的 pass。'
    if isinstance(error, IndentationError):
        return '把这一行与同一层的语句左端对齐，每一级用 4 个空格，统一使用空格缩进。'
    if "expected ':'" in message:
        return '在这行定义或条件的末尾加英文冒号 : ，让下一行缩进后成为它的代码块。'
    if 'was never closed' in message or 'unexpected EOF' in message:
        return '从提示行的左括号开始，找到这次调用或列表的末尾，补上配对的右括号。'
    if 'unterminated string' in message or 'EOL while scanning string' in message:
        return '找到这一行字符串开头的英文引号，在文字末尾补上同一种引号。'
    if 'forgot a comma' in message:
        return '检查相邻的两个参数或列表元素，在它们之间补英文逗号 , 。'
    return '按 Python 标出的行检查符号；跨行的调用或列表也要核对上一行的结尾。'


def raise_source_error(error, files, default, step, hint, default_line=None):
    filename = default
    number = default_line
    if isinstance(error, SyntaxError):
        filename = Path(error.filename or default).name
        number = error.lineno
        hint = syntax_hint(error)
        detail = error.msg
    else:
        detail = str(error)
        frame = None
        trace = error.__traceback__
        while trace:
            name = trace.tb_frame.f_code.co_filename
            if name in files:
                frame = trace.tb_frame
                filename, number = Path(name).name, trace.tb_lineno
                if filename == 'heroes.py':
                    function = trace.tb_frame.f_code.co_name
                    if function == '__init__':
                        step = 1
                    elif function in ('learn', 'equip'):
                        step = 3
            trace = trace.tb_next
        if isinstance(error, ImportError) and 'Hero' in detail:
            hint = '关卡文件从相邻的 heroes.py 导入你自己定义的 Hero。检查导入的模块名和类名。'
        elif isinstance(error, NameError):
            name = getattr(error, 'name', None)
            if name and (name in ROLES or name in CHARMS or name in SKILLS or name in ('短弓', '治疗药水')):
                hint = f'这里要传入文字。把 {name} 写成 "{name}"，在两侧加上英文引号。'
            elif name:
                names = set(frame.f_locals) | set(frame.f_globals) if frame is not None else set()
                matches = get_close_matches(name, names - {name}, n=1, cutoff=0.72)
                hint = f'运行到这一行时，名字 {name} 还没有值。'
                hint += (f'代码中已有 {matches[0]}，核对是否指同一个名字。' if matches else
                         f'如果 {name} 是变量，先给它赋值；如果是文字，请加英文引号。')
        elif isinstance(error, AttributeError):
            name = getattr(error, 'name', None)
            owner = type(getattr(error, 'obj', None)).__name__
            if name:
                hint = f'点号左侧是 {owner}，读取不到 {name}。'
                members = ('name','role','hp','attack','skill','charm','gear','learn','equip','choose_action')
                matches = get_close_matches(name, members, n=1, cutoff=0.72) if owner == 'Hero' else []
                hint += (f'核对 Hero 中是否定义了 {matches[0]}，并让调用处与定义的拼写一致。' if matches else
                         '先确认点号左侧是预期的对象，再核对属性或方法的名字。')
        elif isinstance(error, TypeError) and detail.startswith('Hero.__init__()') and 'argument' in detail:
            hint = '核对这次 Hero(...) 调用，依次传名字、职业、生命、攻击，例如 Hero("阿岚", "猎人", 12, 7)。'
        elif isinstance(error, TypeError) and detail.startswith(('Hero.learn()', 'Hero.equip()')) and 'argument' in detail:
            method = 'learn' if detail.startswith('Hero.learn()') else 'equip'
            value = '技能名' if method == 'learn' else '装备名'
            hint = f'类中可写 def {method}(self, 名称):，调用时写 队员.{method}("{value}")，只传一个名称。'
    raise ClassIssue(filename, number, step, f'{type(error).__name__}：{detail}', hint) from error


def load_module(module, path, files, step):
    try:
        source = path.read_text(encoding='utf-8-sig')
        tree = ast.parse(source, str(path))
        exec(compile(tree, str(path), 'exec'), module.__dict__)
        return tree
    except FileNotFoundError as error:
        if error.filename and Path(error.filename) == path:
            raise ClassIssue(path.name, None, step, f'找不到 {path.name}。',
                             '检查文件名，并把 heroes.py 和关卡文件放在同一目录。') from error
        raise_source_error(error, files, path.name, step, '检查代码打开的文件路径。')
    except Exception as error:
        raise_source_error(error, files, path.name, step, '先修正文件中指出的位置，再保存重试。')


@contextmanager
def local_heroes(path):
    module = ModuleType('heroes')
    module.__file__ = str(path)
    absent = object()
    previous = sys.modules.get('heroes', absent)
    original_path = list(sys.path)
    sys.modules['heroes'] = module
    sys.path.insert(0, str(path.parent))
    try:
        yield module
    finally:
        sys.path[:] = original_path
        if previous is absent:
            sys.modules.pop('heroes', None)
        else:
            sys.modules['heroes'] = previous


def definition_line(hero, class_node, method=None):
    code = getattr(getattr(hero, method, None), '__code__', None) if method else None
    if code and Path(code.co_filename).name == 'heroes.py':
        return code.co_firstlineno
    return class_node.lineno if class_node else None


def storage_line(class_node, method, field, default):
    """位置建议只用于报错。学生可以使用任意等价的赋值方式。"""
    if class_node:
        for member in class_node.body:
            if isinstance(member, ast.FunctionDef) and member.name == method:
                for node in ast.walk(member):
                    if (isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store) and node.id == field
                        or isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Store) and node.attr == field):
                        return node.lineno
    return default


def check_class(module, tree, files):
    hero = getattr(module, 'Hero', None)
    classes = [node for node in ast.walk(tree) if isinstance(node, ast.ClassDef)]
    node = next((node for node in classes if node.name == 'Hero'), None)
    if not isinstance(hero, type) or hero.__module__ != module.__name__:
        other = next((c for c in classes if c.name.lower() == 'hero'), None)
        if other is None and len(classes) == 1:
            other = classes[0]
        found = f'本文件定义的类名是 {other.name}。' if other else ''
        raise ClassIssue('heroes.py', other.lineno if other else None, 0,
                         f'heroes.py 中还没有可供关卡导入的 Hero 类。{found}',
                         '在 heroes.py 顶层定义 class Hero:，首字母 H 大写，保存后点击「加载队伍」。')
    line = definition_line(hero, node, '__init__')
    if hero.__init__ is object.__init__:
        raise ClassIssue('heroes.py', line, 1, '已找到 Hero，目前它不能接收四个角色参数。',
                         '在类内定义 __init__，它应能接收实例自身、名字、职业、生命和攻击。检查双下划线和缩进。')
    examples = [('岚', '猎人', 16, 5), ('小满', '牧师', 14, 3)]
    objects = []
    for args in examples:
        try:
            member = hero(*args)
        except Exception as error:
            # An arity mismatch occurs before Python enters __init__, so it has no traceback in heroes.py.
            if isinstance(error, TypeError):
                try:
                    inspect.signature(hero).bind(*args)
                except TypeError:
                    raise ClassIssue('heroes.py', line, 1, '构造检查传入了四项：名字、职业、生命、攻击，Hero 未能接收。',
                                     '在 Hero 类里核对 def __init__(self, name, role, hp, attack): 的参数个数和顺序。') from error
                except ValueError:
                    pass
            raise_source_error(error, files, 'heroes.py', 1, '检查 __init__ 中为实例保存四个参数的代码。')
        objects.append(member)
    if objects[0] is objects[1]:
        raise ClassIssue('heroes.py', line, 1, '构造检查创建了两次 Hero，却得到了同一个实例。',
                         '每次实例化应产生独立对象，让两名角色分别保存自己的状态。')
    missing = object()
    for member, args in zip(objects, examples):
        for field, expected in zip(('name', 'role', 'hp', 'attack'), args):
            actual = getattr(member, field, missing)
            if actual is missing or type(actual) != type(expected) or actual != expected:
                observed = '实例上没有这个属性' if actual is missing else f'实际读到 {actual!r}'
                where = storage_line(node, '__init__', field, line)
                raise ClassIssue('heroes.py', where, 1,
                                 f'检查实例「{args[0]}」的 {field} 应为 {expected!r}，{observed}。',
                                 f'检查 __init__ 是否把对应参数保存到当前实例的 {field}。分别创建两名角色，两者都应保留传入值。')
    return hero, node, objects


def check_method(hero, node, objects, name, field, arguments, files):
    line = definition_line(hero, node, name)
    for receiver, observer, argument in zip(objects, reversed(objects), arguments):
        method = getattr(receiver, name, None)
        if not callable(method):
            raise ClassIssue('heroes.py', line, 3, f'已创建检查实例，尚未找到可调用的 {name} 方法。',
                             f'在 Hero 类内定义 {name}，接收一个参数，并将它保存到调用者的 {field}。')
        old = getattr(observer, field, '')
        try:
            method(argument)
        except Exception as error:
            raise_source_error(error, files, 'heroes.py', 3, f'核对 {name} 的参数和方法体。', line)
        observed = getattr(receiver, field, '')
        if observed != argument:
            where = storage_line(node, name, field, line)
            raise ClassIssue('heroes.py', where, 3,
                             f'检查实例调用 {name}({argument!r}) 后，{field} 是 {observed!r}，应为 {argument!r}。',
                             f'在 {name} 中把传入的参数保存到调用者的 {field}。只返回参数不会更新实例。')
        if getattr(observer, field, '') != old:
            raise ClassIssue('heroes.py', line, 3, f'一个检查实例调用 {name} 后，另一名角色的 {field} 也改变了。',
                             f'把 {field} 更新在当前实例上，不要把同一个状态保存在类上。')

def check_equipment(hero, node, objects, files):
    line = definition_line(hero, node, 'equip')
    for receiver, observer, name in zip(objects, reversed(objects), ('瞄准射击', '治疗术')):
        if not callable(getattr(receiver, 'equip', None)):
            raise ClassIssue('heroes.py', line, 3, 'Hero 还没有 equip 方法。',
                             '在 Hero 类里定义 equip(self, name)，把 name 加入这名角色的 gear 列表。')
        for member in (receiver, observer):
            if type(getattr(member, 'gear', None)) is not list:
                raise ClassIssue('heroes.py', definition_line(hero, node, '__init__'), 3,
                                 '这名角色还没有自己的 gear 列表。', '在 __init__ 中写 self.gear = []。')
        before = receiver.gear.copy()
        other = observer.gear.copy()
        try:
            receiver.equip(name)
        except Exception as error:
            raise_source_error(error, files, 'heroes.py', 3, '检查 equip 中追加装备的代码。', line)
        if observer.gear != other:
            raise ClassIssue('heroes.py', line, 3, '一名角色装备后，另一名角色的 gear 也变了。',
                             '在 __init__ 里面用 self.gear = [] 给每个实例单独创建列表。')
        if receiver.gear != before + [name]:
            raise ClassIssue('heroes.py', line, 3, f'调用 equip({name!r}) 后，gear 应比原来多出这一项。',
                             '在 equip 方法中写 self.gear.append(name)，让已有装备继续留在列表里。')


class StageCalls:
    """记录学生实际执行的行，定位别名、过量配置和传给游戏的列表。"""

    def __init__(self, stage, hero):
        self.stage = str(stage)
        self.factory = None
        self.methods = {}
        for name in ('__init__', 'learn', 'equip'):
            code = getattr(getattr(hero, name, None), '__code__', None)
            if code:
                self.methods[code] = name
        self.calls = {}
        self.equipped = {}
        self.return_line = None

    def observe(self, frame, event, result):
        code = frame.f_code
        if event == 'return' and code is self.factory:
            self.return_line = frame.f_lineno
        if event != 'call' or code not in self.methods or not code.co_varnames:
            return
        caller = frame.f_back
        # Calls nested inside a student's method are implementation details, not a second equip command.
        while caller and caller.f_code.co_filename != self.stage:
            if caller.f_code in self.methods:
                return
            caller = caller.f_back
        if caller is None:
            return
        member = frame.f_locals.get(code.co_varnames[0])
        name = self.methods[code]
        by_method = self.calls.setdefault(id(member), {})
        by_method.setdefault(name, []).append(caller.f_lineno)
        if name == 'equip' and len(code.co_varnames) >= 2:
            self.equipped.setdefault(id(member), []).append(frame.f_locals.get(code.co_varnames[1]))


def read_stage(path, hero, files, index):
    stage = ModuleType('__party_stage__')
    stage.__file__ = str(path)
    calls = StageCalls(path, hero)
    previous = sys.getprofile()
    try:
        sys.setprofile(calls.observe)
        load_module(stage, path, files, 2)
        factory = getattr(stage, 'build_team', None)
        if not callable(factory):
            raise ClassIssue(path.name, None, 2, '没有找到 build_team() 编队函数。',
                             '在当前关卡文件定义 build_team()，并返回由角色实例组成的列表。')
        calls.factory = getattr(factory, '__code__', None)
        team = factory()
    except ClassIssue:
        raise
    except Exception as error:
        tip = '调用 Hero 时依次传入名字、职业、生命、攻击，再将实例放入返回列表。'
        raise_source_error(error, files, path.name, 2, tip)
    finally:
        sys.setprofile(previous)
    line = calls.return_line
    if not isinstance(team, list) or not team:
        if team is None:
            problem = 'build_team() 返回了 None，游戏没有收到出战名单。'
        elif isinstance(team, list):
            problem = '类的构造检查已通过，当前返回的是空名单。'
        else:
            problem = f'build_team() 返回了 {type(team).__name__}，游戏需要一份角色列表。'
        raise ClassIssue(path.name, line, 2, problem,
                         '在编队函数里创建一名 Hero 实例，把该实例放进 return 返回的列表。')
    try:
        occupied = occupied_slots(team)
    except ValueError as error:
        raise ClassIssue(path.name, line, 2, str(error), '前排在 [0–2]，后排在 [3–5]；用 None 保留空位。') from error
    return inspect_roster(path, hero, occupied, calls, index), dict(occupied)


def preview_value(value):
    """UI 只接收纯数据；无效的任意对象不会被序列化或在主进程执行。"""
    if type(value) is str:
        text = value.encode('utf-8', errors='replace').decode('utf-8')
        return ''.join(ch if ch.isprintable() else ' ' for ch in text[:100])
    if value is None or type(value) is bool:
        return value
    if type(value) is int and value.bit_length()<256:
        return value
    if type(value) is float:
        return str(value)
    return f'〈{type(value).__name__}〉'


def inspect_roster(path, hero, occupied, calls, index):
    preview = []
    fighters = []
    violations = []
    slots_by_id = {}
    histories = {}
    for slot, member in occupied:
        slots_by_id.setdefault(id(member), []).append(slot)
        history = histories[slot] = calls.calls.get(id(member), {})
        view = dict(slot=slot, name='未识别角色', role='', hp=None, attack=None, skill='', charm='')
        preview.append(view)
        if not isinstance(member, hero):
            what = 'Hero 类本身' if member is hero else type(member).__name__
            problem = f'阵位 [{slot}] 放入了 {what}，缺少 Hero 实例。'
            issue = ClassIssue(path.name,calls.return_line,2,problem,'调用 Hero 创建实例，把实例放进这个槽位。')
            violations.append(((slot,),issue,problem))
            continue
        fields = {}
        for field in ('name','role','hp','attack','skill','charm'):
            try:
                value = getattr(member, field)
            except AttributeError:
                if field in ('skill','charm'):
                    value = ''
                else:
                    problem = f'阵位 [{slot}] 的出战实例缺少属性 {field}。'
                    issue = ClassIssue(path.name,calls.return_line,2,problem,'核对这个实例是否在 __init__ 中保存了该属性。')
                    violations.append(((slot,),issue,problem))
                    value = None
            except Exception as error:
                problem = f'读取阵位 [{slot}] 的 {field} 时发生 {type(error).__name__}。'
                issue = ClassIssue(path.name,calls.return_line,2,problem,'检查该属性的计算，并保存代码。')
                violations.append(((slot,),issue,problem))
                value = None
            fields[field] = value
            view[field] = preview_value(value)
        for key, aliases in (('role',LEGACY_ROLES),('skill',LEGACY_SKILLS)):
            value = fields[key]
            if type(value) is str and value in aliases:
                fields[key] = view[key] = aliases[value]
        legacy = callable(getattr(hero, 'learn', None)) and not hasattr(member, 'gear')
        if not legacy:
            raw = getattr(member, 'gear', [])
            equipped = calls.equipped.get(id(member), [])
            lines = history.get('equip', [])
            if type(raw) is not list or any(type(name) is not str for name in raw):
                problem = f'阵位 [{slot}] 的 gear 应是装有装备名称的列表。'
                bad = next((i for i, value in enumerate(raw) if type(value) is not str), 0) if type(raw) is list else 0
                line = lines[bad] if bad < len(lines) else calls.return_line
                violations.append(((slot,), ClassIssue(path.name, line, 3, problem, '初始化时写 self.gear = []，调用 equip 时传入装备名字。'), problem))
                raw = []
            elif raw != equipped:
                problem = f'阵位 [{slot}] 的 gear 与这名队员实际调用 equip 的记录不一致。'
                violations.append(((slot,), ClassIssue(path.name, calls.return_line, 3, problem, '创建队员后调用 队员.equip("装备名")，每次只加一项。'), problem))
            fields['gear'] = tuple(raw)
            view['gear'] = list(raw)
            fields['skill'] = view['skill'] = next((name for name in raw if name in SKILLS and not SKILLS[name].automatic), '')
            fields['charm'] = view['charm'] = next((name for name in raw if name in CHARMS), '')
        fighters.append(Fighter(**fields, slot=slot))
        if not legacy:
            continue
        for method,field in (('learn','skill'),('equip','charm')):
            invoked = history.get(method,[])
            if len(invoked)>1:
                problem = f'阵位 [{slot}] 在一次编队中调用了 {len(invoked)} 次 {method}。'
                issue = ClassIssue(path.name,invoked[1],3,problem,f'每名角色只有一个对应位置，保留一次 {method} 调用。')
                violations.append(((slot,),issue,problem))
            elif type(fields[field]) is str and fields[field] and getattr(getattr(hero,method,None),'__code__',None) and not invoked:
                problem = f'阵位 [{slot}] 的实例的 {field} 有值，编队中没有检测到该实例的 {method} 调用。'
                issue = ClassIssue(path.name,calls.return_line,3,problem,f'在 build_team() 中让该角色调用 {method}。')
                violations.append(((slot,),issue,problem))

    for slots in slots_by_id.values():
        if len(slots)>1:
            problem = '返回名单的多个位置指向同一个实例。'
            issue = ClassIssue(path.name,calls.return_line,2,problem,'分别实例化队员，再把不同的实例放入列表。')
            violations.append((slots,issue,problem))

    for rule in team_issues(fighters, index):
        method = {'skill':'learn','charm':'equip','gear':'equip'}.get(rule.field,'__init__')
        location = calls.return_line
        if rule.field:
            lines = histories[rule.slots[0]].get(method, [])
            gear_index = getattr(rule, 'gear_index', None)
            if lines:
                location = lines[gear_index] if gear_index is not None and gear_index < len(lines) else lines[0]
        hint = {'name': '改 Hero(...) 的名字参数。', 'role':'改 Hero(...) 的职业参数。',
                'hp':'在 Hero(...) 里调整生命和攻击，生命是第 3 项，攻击是第 4 项。',
                'attack':'在 Hero(...) 中把第 4 项攻击填成正整数。',
                'gear':'检查这名队员的 equip 调用，按错误说明修改装备名称或移到符合条件的队员身上。',
                'skill':'核对这名队员的 learn(...) 调用和传入的技能名。',
                'charm':'核对这名队员的 equip(...) 调用和传入的饰品名。'
                }.get(rule.field, '核对 build_team() 返回的编队和标记的槽位。')
        issue = ClassIssue(path.name,location,3,rule.message,hint)
        violations.append((rule.slots,issue,rule.short or rule.message))
    if violations:
        issue = violations[0][1]
        issue.preview = preview
        for slots, item, detail in violations:
            issue.details.append(dict(slots=list(slots), file=item.file, line=item.line,
                                      problem=item.problem, hint=item.hint))
            for slot in slots:
                messages = issue.slot_errors.setdefault(slot,[])
                if detail not in messages:
                    messages.append(detail)
        raise issue
    return fighters

def student_actions(members, fighters, node, files, on_action, index, legacy_intro=False):
    preview = [asdict(fighter) for fighter in fighters]

    def perform(fighter, state):
        member = members[fighter.slot]
        file = 'heroes.py'
        line = node.lineno if node else None
        name = "choose_action"
        ready = "、".join(state["可用技能"]) or "无"
        hint = f'在 Hero 类内定义 choose_action(self, state)。本次可用技能：{ready}。可写 return {{"动作": "普攻"}}；点名时加上 "目标": "角色名"。'
        call = f"第 {state['回合']} 回合 choose_action(state)"
        who = f'阵位 [{fighter.slot}] 的{fighter.name}'
        def issue(problem):
            return ClassIssue(file, line, 4, problem, hint, preview, {fighter.slot: [problem]},
                              [dict(slots=[fighter.slot], file=file, line=line, problem=problem, hint=hint)])

        try:
            method = getattr(member, name, None)
            if not callable(method):
                raise issue(f'{who}准备执行 {call}，这个实例上没有可调用的 {name} 方法。')
            code = getattr(method, '__code__', None)
            if code and code.co_filename in files:
                file, line = Path(code.co_filename).name, code.co_firstlineno
            if on_action:
                on_action(file, line, fighter.slot, fighter.name, call, preview)
            # Locate the return that was actually reached, including an implicit return after pass.
            def returned(frame, event, value):
                nonlocal line
                if event == 'return' and frame.f_code is code:
                    line = frame.f_lineno
            previous = sys.getprofile()
            try:
                sys.setprofile(returned)
                result = method({**state, "技能冷却": state["技能冷却"].copy()})
            finally:
                sys.setprofile(previous)
        except ClassIssue:
            raise
        except (Exception, SystemExit) as error:
            trace = error.__traceback__
            while trace:
                if trace.tb_frame.f_code.co_filename in files:
                    file, line = Path(trace.tb_frame.f_code.co_filename).name, trace.tb_lineno
                trace = trace.tb_next
            raise issue(f'{who}执行 {call} 时发生 {type(error).__name__}：{str(error)[:160]}。') from error

        if legacy_intro and type(result) is str:
            result = {"动作": result}
        problem = invalid_intent(fighter, result, state, index)
        if problem:
            raise issue(f'{who}执行 {call}：{problem}')
        return result
    return perform


def load_party(path, index=None, *, with_battle=False, on_action=None):
    """从磁盘重新执行实际学生类和编队，测试实例只用于检查，不加入战斗。"""
    path = Path(path).resolve()
    class_path = path.with_name('heroes.py')
    files = {str(path), str(class_path)}
    with local_heroes(class_path) as module:
        tree = load_module(module, class_path, files, 0)
        hero, node, objects = check_class(module, tree, files)
        if index is not None and index >= 2:
            if callable(getattr(hero, 'learn', None)) and not hasattr(objects[0], 'gear'):
                check_method(hero, node, objects, 'learn', 'skill', ('瞄准射击','治疗术'), files)
                if index >= 3:
                    check_method(hero, node, objects, 'equip', 'charm', ('铁徽','磨刀石'), files)
            else:
                check_equipment(hero, node, objects, files)
        fighters, members = read_stage(path, hero, files, index)
        if not with_battle:
            return fighters
        # Before equipment was introduced, saved first-lesson classes had no version or loadout.
        legacy_intro = (index in (0, 1) and not hasattr(module, "ACTION_FORMAT")
                        and not hasattr(objects[0], "gear") and not hasattr(hero, "equip"))
        actions = student_actions(members, fighters, node, files, on_action, index, legacy_intro)
        return fighters, simulate(index, fighters, actions)
