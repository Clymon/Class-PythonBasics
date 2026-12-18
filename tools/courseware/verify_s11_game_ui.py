"""在桌面运行深海寻宝的点击验收。加 --capture-guide 同步指导书配图。"""
import argparse
import json
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / 'assets/courseware/s11-dive'
PREVIEWS = ROOT / '.tmp/s11-helm'
FLEET_REPORT = (24, 615, 920, 112)
INITIAL_TARGETS = {'出航', '调整航线', '港口作业', '打开编程实验台'}


def prepare(directory):
    bank = json.loads((ROOT / 'course-design/teacher-resources/S11-练习与教师答案.json')
                      .read_text(encoding='utf-8'))
    for source in (ASSETS / 'pygame').glob('*.py'):
        shutil.copyfile(source, directory / source.name)
    for filename in ('航程海域.png', '潜航器.png'):
        shutil.copyfile(ASSETS / filename, directory / filename)
    (directory / 'game_rules.json').write_text(json.dumps(bank['game']), encoding='utf-8')
    for task in bank['tasks']:
        (directory / task['filename']).write_text(task['answer'], encoding='utf-8')
    answer = bank['tasks'][1]['answer']
    assert answer.count('self.score += points') == 1
    (directory / 's11_02_a.py').write_text(
        answer.replace('self.score += points', 'self.score += points * 2'), encoding='utf-8')


class ClassroomSession:
    """用和学生相同的鼠标事件驱动窗口；时间由测试推进，取景不依赖机器帧率。"""

    def __init__(self, game, pygame, guide_directory):
        self.game = game
        self.state = game.training
        self.pygame = pygame
        self.guide_directory = guide_directory
        self.now = 1000
        self.pointer = (-1, -1)

    def screen_pos(self, logical):
        viewport = self.game.fit
        width, height = self.game.canvas.get_size()
        return (round(viewport.x + logical[0] * viewport.width / width),
                round(viewport.y + logical[1] * viewport.height / height))

    def click_point(self, logical):
        event = self.pygame.event.Event(self.pygame.MOUSEBUTTONDOWN,
                                        button=1, pos=self.screen_pos(logical))
        self.game.input(event)
        self.game.draw()

    def click(self, label):
        assert label in self.game.targets, f'寻找「{label}」时实际可点击：{tuple(self.game.targets)}'
        self.click_point(self.game.targets[label].center)

    def press(self, key):
        self.game.input(self.pygame.event.Event(self.pygame.KEYDOWN, key=key, mod=0))
        self.game.draw()

    def capture(self, name, crop=None, *, preview=False):
        self.game.draw()
        canvas = self.game.canvas
        directory = PREVIEWS if preview else self.guide_directory
        self.pygame.image.save(canvas.subsurface(crop) if crop else canvas,
                               str(directory / f'{name}.png'))

    def finish_voyage(self):
        assert self.game.motion is not None, self.state.message
        self.now = self.game.motion.began + 5000
        self.game.draw()
        assert not self.game.busy and not self.state.error, self.state.message

    def set_route(self, vessel, zone):
        self.click('调整航线')
        self.click(vessel)
        self.click(zone)
        self.click('确认航线')

    def sail(self, vessel, zone):
        self.set_route(vessel, zone)
        self.click('出航')
        self.finish_voyage()

    def port(self, action):
        self.click('港口作业')
        self.click(action)

    def reset(self):
        self.port('新一局')
        self.click('确认重新整备')
        assert self.state.states == [('蓝鲸', 6, 0), ('泡泡', 4, 0)]

    def open_module(self, module):
        if '打开编程实验台' in self.game.targets:
            self.click('打开编程实验台')
        elif '模块目录' in self.game.targets:
            self.click('模块目录')
        self.click(module)

    def connect(self, module):
        self.open_module(module)
        self.click('应用保存的代码')
        assert not self.state.error, self.state.message
        assert self.state.slot.connected_file == self.state.filename

    def check_first_voyage(self):
        game, state = self.game, self.state
        game.draw()
        assert set(game.targets) == INITIAL_TARGETS, tuple(game.targets)
        self.capture('学生工程首次启动')
        self.capture('首屏', preview=True)
        # 海图和战报只供观察。点击它们不能选船、换页或派船。
        for point in ((360, 265), (548, 663)):
            self.click_point(point)
            assert set(game.targets) == INITIAL_TARGETS
            assert not game.busy and state.robot == state.moves == 0

        launch_point = game.targets['出航'].center
        port_point = game.targets['港口作业'].center
        self.click('出航')
        motion, fleet = game.motion, tuple(state.robots)
        assert motion is not None
        assert not {'出航', '调整航线', '港口作业'}.intersection(game.targets)
        self.click_point(launch_point)
        self.click_point(port_point)
        self.open_module('全队战报')
        assert state.level == 2 and game.motion is motion
        assert tuple(state.robots) == fleet and state.moves == 1
        assert '应用保存的代码' not in game.targets
        self.click('航海日志')
        self.finish_voyage()
        assert game.display_states == [('蓝鲸', 4, 10), ('泡泡', 4, 0)]
        assert game.display_report[1] == 10
        self.capture('首航结果', preview=True)

        self.click('调整航线')
        self.click('泡泡号')
        self.click('沉船区')
        self.capture('航线选择', preview=True)
        self.click('取消')
        assert state.robot == state.zone == 0
        self.set_route('泡泡号', '沉船区')
        self.click('出航')
        assert not game.busy and not state.error
        assert '电量不足' in state.message and state.states[1] == ('泡泡', 4, 0)
        self.port('新一局')
        self.click('取消')
        assert tuple(state.robots) == fleet and state.report[1] == 10
        self.connect('船体装配')
        assert tuple(state.robots) == fleet and state.states[0] == ('蓝鲸', 4, 10)
        self.reset()
        assert all(original is not new for original, new in zip(fleet, state.robots))
        assert state.modules[0].connected_file == 's11_01.py'

    def check_labs(self):
        game, state = self.game, self.state
        self.port('试潜')
        self.finish_voyage()
        assert game.display_states[0] == ('蓝鲸', 4, 0)
        self.capture('任务01试潜结果', FLEET_REPORT)

        self.connect('宝箱采集')
        self.reset()
        self.click('出航')
        began = game.motion.began
        for name, offset in (('航程01离港', 700), ('航程02采集', 2350),
                             ('航程03返航', 3300), ('航程04归港', 4300)):
            self.now = began + offset
            self.capture(name)
        self.finish_voyage()
        self.set_route('蓝鲸号', '沉船区')
        self.click('出航')
        assert not game.busy and state.states[0] == ('蓝鲸', 4, 10)
        assert state.trace and any(step['function'] == 'collect' for step in state.trace)
        self.capture('任务02拒绝结果')
        self.click('回看上次调用')
        # 取到执行判断的那一帧，展示负责拒绝出航的实际学生源码。
        game.trace_index = next(i for i, step in enumerate(state.trace)
                                if 'if self.energy' in step['source'][step['line'] - 1])
        self.capture('真实调用过程')
        self.press(self.pygame.K_c)
        self.click('航海日志')

        self.reset()
        self.sail('蓝鲸号', '沉船区')
        self.sail('泡泡号', '珊瑚区')
        self.connect('全队战报')
        self.port('刷新全队战报')
        assert game.display_report == ([('蓝鲸', 1, 30), ('泡泡', 2, 10)], 40)
        self.capture('任务03结算返回', FLEET_REPORT)

        self.connect('出航调度')
        self.reset()
        self.sail('蓝鲸号', '沉船区')
        self.sail('泡泡号', '珊瑚区')
        assert state.moves == 2 and game.display_report[1] == 40
        self.capture('任务04两回合结算', FLEET_REPORT)

        self.connect('母船充电')
        self.reset()
        self.sail('蓝鲸号', '沉船区')
        self.port('充 3 格')
        assert state.states[0] == ('蓝鲸', 4, 30)
        self.port('充 10 格')
        assert state.states == [('蓝鲸', 6, 30), ('泡泡', 4, 0)]
        self.capture('任务05充电上限', FLEET_REPORT)
        self.sail('蓝鲸号', '珊瑚区')
        self.sail('泡泡号', '珊瑚区')
        assert state.moves == 3 and state.report[1] == 50

    def check_combined_rules(self):
        game, state = self.game, self.state
        self.reset()
        fleet = tuple(state.robots)
        self.click('出航')
        self.finish_voyage()
        self.open_module('宝箱采集')
        self.click('切换文件')
        self.click('改写 A')
        self.click('应用保存的代码')
        assert state.slot.connected_file == 's11_02_a.py'
        self.capture('实验台预览', preview=True)
        self.click('出航')
        self.finish_voyage()
        assert state.states[0] == ('蓝鲸', 2, 30)
        self.connect('全队战报')
        self.port('刷新全队战报')
        self.connect('母船充电')
        self.port('充 3 格')
        assert state.states[0] == ('蓝鲸', 5, 30)
        self.sail('蓝鲸号', '沉船区')
        assert tuple(state.robots) == fleet
        assert game.display_states[0] == ('蓝鲸', 0, 90) and game.display_report[1] == 90
        self.capture('综合验收90分')

    def check_resize_and_hover(self):
        game, pygame = self.game, self.pygame
        self.click('航海日志')
        self.pointer = self.screen_pos(game.targets['调整航线'].center)
        game.draw()
        assert game.hovered and game.cursor == pygame.SYSTEM_CURSOR_HAND
        self.pointer = self.screen_pos((350, 245))
        game.draw()
        assert not game.hovered and game.cursor == pygame.SYSTEM_CURSOR_ARROW
        self.press(pygame.K_2)
        assert self.state.level == 1 and '应用保存的代码' in game.targets
        self.press(pygame.K_r)
        assert self.state.slot.connected_file == 's11_02_a.py'
        self.click('航海日志')
        game.window = pygame.display.set_mode((1024, 768), pygame.RESIZABLE)
        game.draw()
        self.set_route('泡泡号', '珊瑚区')
        assert self.state.robot == 1 and self.state.zone == 0
        pygame.image.save(game.window, str(PREVIEWS / '1024窗口.png'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture-guide', action='store_true')
    args = parser.parse_args()
    guide = ASSETS / '实训指导书' if args.capture_guide else PREVIEWS / '实训截图'
    guide.mkdir(parents=True, exist_ok=True)
    PREVIEWS.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=PREVIEWS) as path:
        directory = Path(path)
        prepare(directory)
        sys.path.insert(0, path)
        from play import Game, pygame
        try:
            game = Game(directory)
            assert pygame.display.get_driver() not in ('dummy', 'offscreen'), '请在原生桌面运行'
            session = ClassroomSession(game, pygame, guide)
            with patch.object(pygame.time, 'get_ticks', lambda: session.now), \
                    patch.object(pygame.mouse, 'get_pos', lambda: session.pointer):
                session.check_first_voyage()
                session.check_labs()
                session.check_combined_rules()
                session.check_resize_and_hover()
        finally:
            pygame.quit()
    print('原生窗口通过：首航、只读海图、航线确认与取消、在途切模块、港口操作、'
          '代码接入与回看、90 分连续航行、悬停与小窗口。')


if __name__ == '__main__':
    main()
