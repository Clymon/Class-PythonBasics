"""验证五个练习接入同一组对象。运行 python3 tools/courseware/verify_s11_modules.py。"""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys

from s11_pygame import rewrite_answer

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'assets/courseware/s11-dive/pygame'))
from training import Training

BANK = json.loads((ROOT / 'course-design/teacher-resources/S11-练习与教师答案.json').read_text())


def prepare(folder):
    (folder / 'game_rules.json').write_text(json.dumps(BANK['game'], ensure_ascii=False))
    for task in BANK['tasks']:
        (folder / task['filename']).write_text(task['answer'])
        for rewrite in task.get('rewrites', []):
            (folder / rewrite['filename']).write_text(rewrite_answer(task, rewrite))
    return Training(folder)


def connect(world, index, variant=0):
    world.select(index)
    world.variant = variant
    world.apply()
    assert not world.error, world.message


def dive(world, robot=0, zone=0):
    world.robot, world.zone = robot, zone
    result = world.act()
    assert not world.error, world.message
    return result


def verify(folder):
    world = prepare(folder)
    identity = [id(robot) for robot in world.robots]
    assert dive(world, 0, 1) == (0, 1)
    assert dive(world, 1, 0) == (1, 0)
    assert world.report == ([('蓝鲸', 1, 30), ('泡泡', 2, 10)], 40)
    connect(world, 2)
    before = world.states[:], world.moves, world.report
    for index in (0, 4, 1, 3, 2):
        world.select(index)
        world.variant = 1 if index < 4 else 0
    assert (world.states, world.moves, world.report) == before
    assert [id(robot) for robot in world.robots] == identity
    # 新一局保留已接入模块，前两次出航之后仍可充电和继续游戏。
    world.robot = 0
    world.charge(10)
    assert world.states[0] == ('蓝鲸', 6, 30)
    dive(world)
    assert world.states[0] == ('蓝鲸', 4, 40)
    assert world.moves == 3
    # 已保存但未应用的代码不影响旧规则，应用后也不重建船只。
    connect(world, 1)
    dive(world)
    old_trace = list(world.trace)
    first_snapshot = old_trace[0]['states'][:]
    file = folder / 's11_02.py'
    file.write_text(BANK['tasks'][1]['answer'].replace('self.score += points', 'self.score += points * 2'))
    world.robot = 0
    world.charge(10)
    assert world.trace[0]['source'] == old_trace[0]['source'] or world.trace[0]['file'] == 's11_03.py'
    before_connect = world.states[:]
    # 未应用时仍执行旧版，不把磁盘新文本误标为已运行源码。
    dive(world)
    assert world.states[0] == ('蓝鲸', 4, 60)
    assert not any('* 2' in line for step in world.trace if step['file']=='s11_02.py' for line in step['source'])
    world.charge(10)
    before_connect = world.states[:]
    connect(world, 1)
    state = before_connect
    assert [id(robot) for robot in world.robots] == identity
    assert world.states == state
    dive(world)
    assert world.states[0] == ('蓝鲸', 4, 80)
    assert any('* 2' in line for step in world.trace for line in step['source'])
    assert old_trace[0]['states'] == first_snapshot
    # 调度调用真正接入的采集方法，self 是原来的船。
    connect(world, 3)
    dive(world, 1, 0)
    assert world.states[1] == ('泡泡', 0, 30)
    assert {'play_turn', 'find_robot', 'collect', 'summarize'} <= {s['function'] for s in world.trace}
    assert any('self → 泡泡' in s['values'] for s in world.trace if s['function'] == 'collect')
    # 构造规则等到新一局生效，应用当下原有对象和现值保留。
    before = world.states[:]
    connect(world, 0, 1)
    assert world.states == before and [id(r) for r in world.robots] == identity
    world.reset()
    assert world.states == [('蓝鲸', 8, 0), ('泡泡', 6, 0)]
    assert [id(r) for r in world.robots] != identity
    # 非法源码接入失败保留旧规则；执行异常回滚原对象，不留下半次扣电。
    connect(world, 1, 1)
    slot = world.modules[1]
    namespace = slot.namespace
    (folder / slot.filename).write_text('class Diver(:')
    world.apply()
    assert world.error and slot.namespace is namespace
    (folder / slot.filename).write_text(BANK['tasks'][1]['answer'].replace('self.energy -= cost', 'self.energy -= cost\n        raise ValueError("演练报错")'))
    world.apply()
    before = world.states[:], world.report, world.moves
    identity = [id(r) for r in world.robots]
    world.act()
    assert world.error and (world.states, world.report, world.moves) == before
    assert [id(r) for r in world.robots] == identity and sys.gettrace() is None
    assert any(s['label'] == '异常退出' for s in world.trace)
    (folder / slot.filename).write_text(BANK['tasks'][1]['answer'])
    world.apply()
    assert dive(world) == (0, 0)
    # 读不存在的改写文件不会清空已接入模块或游戏数据。
    missing = folder / 's11_02_b.py'
    missing.unlink()
    before = world.states[:]
    world.variant = 2
    world.apply()
    assert world.error and world.states == before and '另存为' in world.message


def verify_rewrites(folder):
    for index in range(4):
        for variant in (1, 2):
            world = prepare(folder)
            connect(world, index, variant)
            world.reset()
            if index == 0:
                assert world.states[0][1] == (8 if variant == 1 else 6)
                world.act(trial=True)
                assert world.states[0][1] == (6 if variant == 1 else 2)
            elif index == 1:
                dive(world)
                assert world.states[0] == ('蓝鲸', 4, 20 if variant == 1 else 15)
                assert dive(world, 0, 1) is None
            elif index == 2:
                dive(world, 0, 1)
                dive(world, 1, 0)
                assert world.report == ([('泡泡', 2, 10), ('蓝鲸', 1, 30)], 40) if variant == 1 else world.report == ([('蓝鲸', 1, 30)], 30)
            elif variant == 1:
                dive(world, 0, 1)
                dive(world, 1, 0)
                assert world.report[1] == 50
            else:
                dive(world)
                assert dive(world) is None and world.report[1] == 10
    world = prepare(folder)
    connect(world, 4)
    dive(world, 0, 1)
    world.charge(3)
    assert world.states[0] == ('蓝鲸', 4, 30)
    world.charge(10)
    assert world.states[0] == ('蓝鲸', 6, 30)


if __name__ == '__main__':
    with TemporaryDirectory(prefix='s11_module_check_') as tmp:
        verify(Path(tmp))
        verify_rewrites(Path(tmp))
    print('通过持续航行、五模块接入、八项改写、真实嵌套调用、失败回滚与修复后继续游戏。')
