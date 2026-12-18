"""固定海图持续运行，右侧五个练习模块为同一个游戏编写规则。"""
from pathlib import Path
from math import sin, cos, pi
from voyage import Voyage

try:
    import pygame
except ModuleNotFoundError as error:
    if error.name != 'pygame':
        raise
    raise SystemExit('请先在项目解释器中运行 python -m pip install -r requirements.txt')

from training import EFFECTS, LEVELS, Training

ROOT = Path(__file__).resolve().parent
SIZE = (1360, 900)
INK, MUTED = '#e9f7fa', '#abc8d2'
DARK, PANEL, LINE = '#102b32', '#193a40', '#48666a'
PAPER, PEN, PENCIL, RULE = '#f5efde', '#203d3c', '#4c635e', '#c4c4af'
GOLD, TEAL = '#ffcb78', '#185d5b'
COLORS = ('#63e0de', '#ffc477')


def chinese_font():
    for path in (Path('/System/Library/Fonts/STHeiti Medium.ttc'),
                 Path('C:/Windows/Fonts/msyh.ttc'), Path('C:/Windows/Fonts/simhei.ttf')):
        if path.is_file():
            return str(path)
    font = pygame.font.match_font(('microsoftyahei', 'pingfangsc', 'notosanscjksc', 'wenquanyizenhei'))
    if font:
        return font
    raise SystemExit('未找到中文字体。请安装微软雅黑或 Noto Sans CJK SC 后重试。')


class Game:
    def __init__(self, directory=ROOT):
        pygame.display.init()
        pygame.font.init()
        self.font_path, self.fonts = chinese_font(), {}
        self.training = Training(directory)
        desktop_width, desktop_height = pygame.display.get_desktop_sizes()[0]
        scale = min(1, desktop_width / SIZE[0], (desktop_height - 70) / SIZE[1])
        self.window = pygame.display.set_mode((int(SIZE[0] * scale), int(SIZE[1] * scale)), pygame.RESIZABLE)
        pygame.display.set_caption('深海寻宝 · 母船指挥台与编程实验台')
        self.canvas = pygame.Surface(SIZE).convert()
        self.scene = pygame.Surface((674, 351), pygame.SRCALPHA).convert_alpha()
        self.map = pygame.transform.smoothscale(pygame.image.load(str(directory / '航程海域.png')).convert(), (920, 479))
        atlas = pygame.image.load(str(directory / '潜航器.png')).convert_alpha()
        half = atlas.get_width() // 2
        self.ships = []
        for index in range(2):
            sprite = atlas.subsurface((index * half, 0, half, atlas.get_height()))
            sprite = sprite.subsurface(sprite.get_bounding_rect())
            size = (118, max(1, round(sprite.get_height() * 118 / sprite.get_width())))
            self.ships.append(pygame.transform.smoothscale(sprite, size))
        self.display_states = list(self.training.states)
        self.display_report = self.training.report
        self.motion = self.last_voyage = None
        self.fit = pygame.Rect(0, 0, *SIZE)
        self.buttons = []
        self.show_trace, self.trace_index = False, 0
        self.mouse = (-1, -1)
        self.hovered = False
        self.cursor = None
        self.targets = {}
        self.sidebar = 'log'
        self.sheet = None
        self.draft_route = (0, 0)
        self.keyboard_target = None
        self.log_entries = []
        self.display_font = next((str(p) for p in (
            Path('/System/Library/Fonts/Supplemental/Songti.ttc'),
            Path('C:/Windows/Fonts/simsun.ttc')) if p.exists()), self.font_path)
        self.title_fonts = {}

    def text(self, value, x, y, size=20, color=INK, limit=0):
        value = str(value)
        if size not in self.fonts:
            self.fonts[size] = pygame.font.Font(self.font_path, size)
        font = self.fonts[size]
        if limit and font.size(value)[0] > limit:
            while value and font.size(value + '…')[0] > limit:
                value = value[:-1]
            value += '…'
        self.canvas.blit(font.render(value, True, color), (x, y))

    def wrap(self, value, x, y, width, size=18, color=MUTED, lines=3):
        row, offset = '', 0
        for char in str(value):
            if char == '\n' or self.font(size).size(row + char)[0] > width:
                self.text(row, x, y + offset * (size + 7), size, color, width)
                row, offset = '' if char == '\n' else char, offset + 1
                if offset >= lines:
                    return
            else:
                row += char
        self.text(row, x, y + offset * (size + 7), size, color, width)

    def font(self, size):
        if size not in self.fonts:
            self.fonts[size] = pygame.font.Font(self.font_path, size)
        return self.fonts[size]

    def box(self, rect, color, radius=10):
        pygame.draw.rect(self.canvas, color, rect, border_radius=radius)

    def heading(self, label, x, y, size, color=INK, width=None):
        if size not in self.title_fonts:
            self.title_fonts[size] = pygame.font.Font(self.display_font, size)
        font = self.title_fonts[size]
        if width and font.size(label)[0] > width:
            self.text(label, x, y, size, color, width)
        else:
            self.canvas.blit(font.render(label, True, color), (x, y))

    def line(self, a, b, color=LINE, weight=1):
        pygame.draw.line(self.canvas, color, a, b, weight)

    def control(self, rect, label, callback, style='link', selected=False, paper=False):
        area = pygame.Rect(rect)
        self.buttons.append((area, callback))
        self.targets[label] = area
        hover = area.collidepoint(self.mouse)
        self.hovered |= hover
        active = hover or self.keyboard_target == label
        fg = PEN if paper else INK
        if style in ('launch', 'apply', 'confirm'):
            fill = GOLD if style == 'launch' else TEAL if paper else '#aed5cc'
            if active:
                fill = '#ffe0a7' if style == 'launch' else '#32716d' if paper else '#c7e4dd'
            self.box(area, fill, 6)
            fg = PAPER if paper else DARK
            size = 26 if style == 'launch' else 21
            x = area.centerx - self.font(size).size(label)[0] // 2
        elif style == 'row':
            if active or selected:
                self.box(area, '#dde6d6' if paper else '#2a5559', 4)
            self.line(area.bottomleft, (area.right,area.bottom), RULE if paper else LINE)
            x, size = area.x + 10, 21
            if selected:
                pygame.draw.circle(self.canvas, TEAL if paper else GOLD, (area.right-18,area.centery), 5)
        else:
            x, size = area.x+4, 18
            fg = TEAL if paper else '#b1ddd5'
            self.line((x, area.centery+13), (x+self.font(size).size(label)[0], area.centery+13), fg, 2 if active else 1)
        if self.keyboard_target == label:
            pygame.draw.rect(self.canvas, TEAL if paper else INK, area, 2, border_radius=4)
        self.text(label, x, area.centery-size//2-2, size, fg, area.width-12)

    @property
    def busy(self):
        return self.motion is not None

    def enter(self, stage):
        self.sidebar = 'editor'
        self.training.select(stage)
        self.show_trace = False

    def switch_variant(self):
        if self.training.level < 4:
            self.training.variant = (self.training.variant + 1) % 3

    def set_variant(self, value):
        self.training.variant = value
        self.sidebar = 'editor'

    def apply(self):
        if self.busy:
            self.training.message = '请等潜航器归港后应用代码，当前航程会继续完成。'
            return
        self.training.apply()
        self.sync()

    def new_game(self):
        if self.busy:
            return
        self.training.reset()
        self.sheet = None
        if not self.training.error:
            self.log_entries.clear()
        self.motion = self.last_voyage = None
        self.sync()

    def sync(self):
        self.display_states = list(self.training.states)
        self.display_report = self.training.report
        self.trace_index = max(0, len(self.training.trace) - 1)

    def update_voyage(self, now=None):
        now = pygame.time.get_ticks() if now is None else now
        if self.motion is not None:
            self.display_states = self.motion.states(now)
            if self.motion.finished(now):
                self.last_voyage, self.motion = self.motion, None
                v = self.last_voyage
                name, energy, score = v.after[v.robot]
                site = '试潜' if v.trial else self.training.zones[v.zone]['name']
                self.log_entries.insert(0, (f'{name}号 · {site}', f'电量 {v.before[v.robot][1]} → {energy} 格     积分 {v.before[v.robot][2]} → {score} 分'))
                del self.log_entries[3:]
                self.sync()

    def launch(self, trial=False):
        if self.busy:
            return
        self.sheet = None
        before = list(self.training.states)
        move = self.training.act(trial)
        self.trace_index = max(0, len(self.training.trace) - 1)
        if move is not None and not self.training.error:
            self.motion = Voyage(*move, pygame.time.get_ticks(), before, list(self.training.states), trial)
            self.display_states = self.motion.states(self.motion.began)
        else:
            if not self.training.error and '电量不足' in self.training.message:
                self.training.message += ' 请调整航线，或到港口作业充电。'
            self.sync()

    def charge(self, amount):
        if not self.busy:
            self.sheet = None
            self.training.charge(amount)
            self.sync()

    def refresh_report(self):
        if not self.busy:
            self.sheet = None
            self.training.refresh_report()
            self.sync()

    def choose_robot(self, index):
        if not self.busy:
            self.training.robot = index

    def choose_zone(self, index):
        if not self.busy:
            self.training.zone = index

    def step_trace(self, amount):
        self.trace_index = max(0, min(len(self.training.trace) - 1, self.trace_index + amount))

    def toggle_trace(self):
        if self.training.trace:
            self.show_trace = not self.show_trace
            self.sidebar = 'trace' if self.show_trace else 'editor'

    def logical_pos(self, pos):
        return ((pos[0] - self.fit.x) * SIZE[0] / self.fit.width,
                (pos[1] - self.fit.y) * SIZE[1] / self.fit.height)

    def side(self, page):
        self.sidebar = page
        self.show_trace = page == 'trace'

    def open_route(self):
        self.draft_route = self.training.robot, self.training.zone
        self.sheet = 'route'

    def confirm_route(self):
        self.choose_robot(self.draft_route[0])
        self.choose_zone(self.draft_route[1])
        name = self.display_states[self.training.robot][0]
        zone = self.training.zones[self.training.zone]['name']
        self.training.message = f'航线已确认，{name}号准备前往{zone}。'
        self.sheet = None

    def close_panel(self):
        if self.sheet:
            self.sheet = None
        else:
            parent = {'files': 'editor', 'trace': 'editor', 'editor': 'modules'}
            self.side(parent.get(self.sidebar, 'log'))

    def input(self, event):
        if event.type == pygame.KEYDOWN:
            key = event.key
            if key == pygame.K_TAB:
                labels = list(self.targets)
                if labels:
                    direction = -1 if getattr(event, 'mod', 0) & pygame.KMOD_SHIFT else 1
                    index = labels.index(self.keyboard_target) if self.keyboard_target in labels else (-1 if direction == 1 else 0)
                    self.keyboard_target = labels[(index+direction) % len(labels)]
                return
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                if self.keyboard_target in self.targets:
                    self.activate(self.targets[self.keyboard_target].center)
                elif self.sheet is None and self.sidebar == 'log':
                    self.launch()
                return
            self.keyboard_target = None
            if key == pygame.K_ESCAPE:
                self.close_panel()
            elif pygame.K_1 <= key <= pygame.K_5:
                self.enter(key - pygame.K_1)
            elif key == pygame.K_c:
                self.toggle_trace()
            elif key == pygame.K_v and self.sidebar in ('editor', 'files'):
                self.switch_variant()
            elif key == pygame.K_LEFT and self.show_trace:
                self.step_trace(-1)
            elif key == pygame.K_RIGHT and self.show_trace:
                self.step_trace(1)
            elif key == pygame.K_r and self.sidebar in ('editor', 'files', 'trace'):
                self.apply()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.fit.collidepoint(event.pos):
            self.activate(self.logical_pos(event.pos))

    def activate(self, point):
        for area, callback in self.buttons:
            if area.collidepoint(point):
                self.keyboard_target = None
                callback()
                self.buttons.clear()
                self.targets.clear()
                break

    def ship(self, index, position, returning=False, scale=1):
        sprite = self.ships[index]
        if returning:
            sprite = pygame.transform.flip(sprite, True, False)
        if scale != 1:
            sprite = pygame.transform.smoothscale(sprite, (round(sprite.get_width() * scale), round(sprite.get_height() * scale)))
        self.canvas.blit(sprite, sprite.get_rect(center=position))

    def chest(self, position, opened=False):
        x, y = map(round, position)
        self.box((x - 17, y - 11, 34, 24), '#a9652a', 4)
        self.box((x - 18, y - 14 - (8 if opened else 0), 36, 12), '#e7b963', 4)
        pygame.draw.rect(self.canvas, '#ffe19a', (x - 3, y - 11, 6, 24))
        if opened:
            for i in range(5):
                angle = i * 2 * pi / 5
                pygame.draw.circle(self.canvas, '#ffe9a8', (round(x + cos(angle) * 26), round(y - 10 + sin(angle) * 24)), 3)

    def phase_name(self, phase):
        if self.motion and self.motion.trial:
            return ('离港试潜', '水下检查', '返回母船', '试潜完成')[phase]
        return ('驶向海域', '采集宝箱', '携宝返航', '归港卸货')[phase]

    def station(self):
        main = self.canvas
        self.canvas = self.scene
        main.blit(self.map, (24, 86))
        self.scene.fill((0, 0, 0, 0))
        state, now = self.training, pygame.time.get_ticks()
        docks, destinations = ((278, 128), (397, 128)), ((119, 261), (576, 261))

        for index, (point, zone) in enumerate(zip(destinations, state.zones)):
            pygame.draw.ellipse(self.canvas, '#63d7d2', (point[0]-48, point[1]-14, 96, 25), 2)
            collecting = self.motion and self.motion.zone == index and not self.motion.trial and self.motion.phase(now)[0] >= 1
            if not collecting:
                self.chest((point[0] + (-60 if index == 0 else 60), point[1] + 3))
            x = 15 if index == 0 else 438
            self.box((x, 300, 222, 38), '#092b3d')
            self.text(f'{zone["name"]} · 耗 {zone["cost"]} 格 / {zone["points"]} 分', x+8, 309, 16)
        for index, point in enumerate(docks):
            if self.motion and index == self.motion.robot:
                continue
            if state.robot == index:
                pygame.draw.ellipse(self.canvas, COLORS[index], (point[0]-57, point[1]-22, 114, 44), 2)
            self.ship(index, point, scale=.86)
            badge = pygame.Rect(point[0]-38,point[1]+31,76,23)
            self.box(badge, '#173c48', 4)
            self.text(f'{self.display_states[index][0]}号', badge.x+7,badge.y+2,16,COLORS[index],67)
        if self.motion:
            voyage = self.motion
            phase, progress = voyage.phase(now)
            start, end = docks[voyage.robot], destinations[voyage.zone]
            amount = progress * progress * (3 - 2 * progress)
            if phase == 0:
                x, y = (start[i] + (end[i]-start[i]) * amount for i in (0, 1))
            elif phase == 1:
                x, y = end
            elif phase == 2:
                x, y = (end[i] + (start[i]-end[i]) * amount for i in (0, 1))
            else:
                x, y = start
            pygame.draw.line(self.canvas, '#3e7f92', start, end, 2)
            face_left = end[0] < start[0] if phase < 2 else start[0] < end[0]
            self.ship(voyage.robot, (round(x), round(y)), face_left)
            self.box((round(x)-68, round(y)-50, 136, 24), '#102e40', 5)
            self.text(voyage.after[voyage.robot][0] + ' · ' + self.phase_name(phase), round(x)-60, round(y)-47, 15, COLORS[voyage.robot], 125)
            if phase == 1 and not voyage.trial:
                target = (end[0]+(-60 if face_left else 60), end[1]+3)
                self.chest((target[0], target[1]-8), progress >= .65)
                pygame.draw.line(self.canvas, '#f7d68b', (round(x)+(-32 if face_left else 32),round(y)+14), target, 4)
                if progress >= .65:
                    self.text(f'宝箱入舱  {voyage.cargo():+d} 分', end[0]-65, end[1]-73, 18, '#ffe4a3', 190)
            if phase == 2 and voyage.cargo() > 0:
                self.chest((x+12, y+25))
            for i in range(4):
                pygame.draw.circle(self.canvas, '#88d7e4', (round(x+(45+i*9)*(1 if face_left else -1)), round(y-5-sin(now/150+i)*5)), max(1, 4-i))
        self.canvas = main
        main.blit(pygame.transform.smoothscale(self.scene, (920, 479)), (24, 86))

    def phases(self):
        current = self.motion or self.last_voyage
        labels = ('离港试潜', '水下检查', '空舱返回', '试潜归港') if current and current.trial else ('离港', '采集', '返航', '归港')
        active = self.motion.phase(pygame.time.get_ticks())[0] if self.busy else 3 if current else -1
        for i, label in enumerate(labels):
            x = 46+i*230
            color = '#a5e3d1' if i <= active else MUTED
            pygame.draw.circle(self.canvas, color, (x,589), 5, 0 if i <= active else 1)
            self.text(label, x+14, 578, 19, color)
            if i < 3:
                self.line((x+108,589),(x+212,589),LINE)

    def fleet(self):
        self.line((24,615),(944,615))
        for i, (name, energy, score) in enumerate(self.display_states):
            x = 30 + i*460
            self.ship(i, (x+51,654), scale=.73)
            self.text(name+'号', x+109,628,23,INK,160)
            self.text(f'电量 {energy} 格     积分 {score} 分',x+109,661,19,MUTED,335)
        self.line((488,630),(488,682))
        rows, total = self.display_report
        row_text = '    /    '.join(f'{n} {e}格 {s}分' for n,e,s in rows[:2]) or '尚无数据行'
        self.text(f'全队战报   {total} 分', 34,700,18,'#e8d8ae',260)
        self.text(row_text, 270,700,17,MUTED,670)

    def command(self):
        state = self.training
        name = self.display_states[state.robot][0]
        zone = state.zones[state.zone]
        self.line((24,737),(944,737))
        self.text('本次航线',32,754,17,MUTED)
        self.heading(f'{name}号  →  {zone["name"]}',30,777,32,width=610)
        if self.busy:
            phase = self.motion.phase(pygame.time.get_ticks())[0]
            self.text(self.phase_name(phase),730,778,27,'#b5e7da')
            self.text('归港后可以再次出航',730,817,17,MUTED)
        else:
            self.control((710,769,234,63),'出航',self.launch,'launch')
            self.control((30,826,103,46),'调整航线',self.open_route)
            self.control((153,826,110,46),'港口作业',lambda: setattr(self,'sheet','port'))
        if state.message and not self.busy:
            self.wrap(state.message,296,842,645,16,'#ffd49a' if state.error else MUTED,2)

    def port_sheet(self):
        state = self.training
        self.box((24,615,920,265),PANEL,6)
        x = 50
        if self.sheet == 'route':
            robot, zone = self.draft_route
            self.heading('调整航线',x,628,31)
            self.text('潜航器',x,681,18,MUTED)
            self.text('目的海域',x+402,681,18,MUTED)
            for i,(name, energy, _) in enumerate(self.display_states):
                y = 711+i*53
                self.control((x,y,358,47),name+'号',lambda i=i: setattr(self,'draft_route',(i,self.draft_route[1])),
                             'row',robot==i)
                self.text(f'{energy} 格电', x+211,y+12,17,MUTED)
            for i,site in enumerate(state.zones):
                y = 711+i*53
                self.control((x+402,y,408,47),site['name'],lambda i=i: setattr(self,'draft_route',(self.draft_route[0],i)),
                             'row',zone==i)
                self.text(f'耗 {site["cost"]} 格 / {site["points"]} 分', x+590,y+12,17,MUTED)
            self.control((671,823,235,44),'确认航线',self.confirm_route,'confirm')
            self.control((x,825,93,42),'取消',self.close_panel)
        elif self.sheet == 'port':
            name = self.display_states[state.robot][0]
            self.heading('港口作业',x,630,32)
            self.text('当前潜航器  '+name+'号',x+200,649,18,MUTED,450)
            self.control((805,633,90,45),'返回',self.close_panel)
            items = [('试潜',lambda: self.launch(True)),('充 3 格',lambda: self.charge(3)),
                     ('充 10 格',lambda: self.charge(10)),('刷新全队战报',self.refresh_report),
                     ('新一局',lambda: setattr(self,'sheet','reset'))]
            for i,(label, action) in enumerate(items):
                self.control((x+(i//3)*454,690+(i%3)*54,402,47),label,action,'row')
        else:
            self.heading('开始新一局？',x,646,32)
            self.text('两艘船将恢复初始电量，积分和航次将归零。',x,715,20,INK,840)
            self.text('已接入的练习代码会继续生效。',x,755,19,MUTED)
            self.control((x,811,100,46),'取消',self.close_panel)
            self.control((665,808,234,53),'确认重新整备',self.new_game,'confirm')

    def route_chart(self):
        # Schematic of the two courses; its highlighted arm follows the selected destination.
        ox, oy = 1168,261
        self.line((1019,oy),(1315,oy),RULE)
        self.line((ox,218),(ox,338),RULE)
        for i,ex in enumerate((1040,1294)):
            color = TEAL if self.training.zone == i else '#a6ada0'
            pygame.draw.lines(self.canvas,color,False,[(ox,oy),(ox+(ex-ox)//2,oy+13),(ex,oy+50)],3 if self.training.zone == i else 1)
            pygame.draw.circle(self.canvas,color,(ex,oy+50),5)
            self.text(self.training.zones[i]['name'],ex-28,324,17,PENCIL)
        pygame.draw.circle(self.canvas,TEAL,(ox,oy),7)
        self.box((ox-25,222,51,25),PAPER,0)
        self.text('母船',ox-18,222,18,PEN)

    def log_page(self):
        state = self.training
        x = 1003
        self.heading('航海日志',x,73,39,PEN)
        self.line((x,143),(1327,143),PENCIL,2)
        self.text('海域图',x,162,17,PENCIL)
        site = state.zones[state.zone]
        self.text(f'{site["name"]}  ·  基础耗电 {site["cost"]} 格 / 宝箱 {site["points"]} 分',x,196,18,PEN,325)
        self.route_chart()
        self.line((x,370),(1327,370),RULE)
        self.text('本次航行' if self.busy else '归港记录' if self.log_entries else '首次出航',x,394,20,TEAL)
        if self.busy:
            phase = self.motion.phase(pygame.time.get_ticks())[0]
            self.heading(self.phase_name(phase),x,435,29,PEN)
            note = ('观察出航船的电量。', '看潜航器在海底作业。' if self.motion.trial else '看宝箱入舱时谁的积分增加。',
                    '跟随潜航器返回母船。','卸货完成后，核对两艘船的状态。')[phase]
            self.wrap(note,x,489,322,20,PENCIL,3)
        elif self.log_entries:
            for i,(title,numbers) in enumerate(self.log_entries):
                y = 440+i*83
                self.text(title,x,y,20,PEN,320)
                self.text(numbers,x,y+31,17,PENCIL,320)
                self.line((x,y+65),(1327,y+65),RULE)
        else:
            self.wrap('点「出航」，看潜航器如何离港、作业并返回母船。',x,441,320,23,PEN,3)
            self.wrap('归港后，在这里核对这艘船的电量和积分变化。',x,553,316,18,PENCIL,3)
        self.line((x,723),(1327,723),PENCIL)
        self.text('编程练习',x,748,22,PEN)
        self.text('接入自己的代码，改变这支船队。',x,792,17,PENCIL,323)
        self.control((x,824,290,47),'打开编程实验台',lambda: self.side('modules'),paper=True)

    def module_list(self):
        self.heading('编程实验台',1003,82,35,PEN)
        self.wrap('选择这次要改变的游戏行为。',1004,157,316,19,PENCIL)
        for i,(title,_,_) in enumerate(LEVELS):
            y = 236+i*100
            self.control((999,y,333,80),title,lambda i=i:self.enter(i),'row',paper=True)
            slot = self.training.modules[i]
            status = '已接入' if slot.connected_file else '框架规则'
            self.text(status,1241,y+29,16,PENCIL)
        self.control((1000,817,134,45),'航海日志',lambda:self.side('log'),paper=True)

    def editor(self):
        s = self.training
        slot = s.slot
        self.control((999,57,143,41),'模块目录',lambda:self.side('modules'),paper=True)
        self.heading(LEVELS[s.level][0],1003,125,36,PEN)
        self.wrap(LEVELS[s.level][2],1004,192,318,19,PENCIL,3)
        self.line((1004,293),(1328,293),RULE)
        self.text('在 PyCharm 编辑',1004,319,18,PENCIL)
        self.text(s.filename,1004,358,29,PEN,321)
        if s.level < 4:
            self.control((1001,402,132,41),'切换文件',lambda:self.side('files'),paper=True)
        self.text('当前规则',1004,475,17,PENCIL)
        self.text(slot.connected_file or '框架规则',1004,504,20,PEN,321)
        if self.busy:
            self.text('归港后可以应用代码',1004,573,19,PENCIL)
        else:
            self.control((1004,551,323,50),'应用保存的代码',self.apply,'apply',paper=True)
        if s.error:
            self.wrap(s.message,1004,623,322,17,'#983e2b',4)
        else:
            self.wrap(EFFECTS[s.level],1004,624,322,18,PENCIL,4)
        if s.trace:
            self.control((1001,745,207,43),'回看上次调用',self.toggle_trace,paper=True)
        self.control((1001,817,144,45),'航海日志',lambda:self.side('log'),paper=True)

    def file_list(self):
        self.heading('选择练习文件',1002,90,32,PEN)
        self.wrap('选择已在 PyCharm 保存的版本，再应用代码。',1004,166,318,19,PENCIL)
        for i,label in enumerate(('基础文件','改写 A','改写 B')):
            self.control((1000,281+i*84,330,60),label,lambda i=i:self.set_variant(i),'row',self.training.variant==i,True)
        self.control((1000,814,135,44),'返回练习',lambda:self.side('editor'),paper=True)

    def trace_page(self):
        state = self.training
        self.control((1000,55,167,43),'返回练习',lambda:self.side('editor'),paper=True)
        self.heading('调用回看',1003,125,34,PEN)
        if not state.trace:
            self.wrap('接入代码并执行一次游戏操作后，这里会记录执行过程。',1003,235,317,19,PENCIL)
            return
        self.trace_index = min(self.trace_index,len(state.trace)-1)
        step = state.trace[self.trace_index]
        self.text(step['file'],1004,191,21,TEAL,325)
        self.text(step['function'],1004,232,24,PEN,325)
        source, line = step['source'], step['line']
        start = max(1,line-1)
        y = 302
        for number in range(start,min(start+3,len(source)+1)):
            color = TEAL if number == line else PENCIL
            if number == line:
                self.box((994,y-6,344,84),'#dee5d4',4)
            self.text(str(number),1001,y,16,color)
            self.wrap(source[number-1].strip(),1037,y,291,16,color,3)
            y += 88
        self.wrap(step['label']+'  '+step['values'],1004,581,320,17,PEN,3)
        snapshots = [step['receiver']] if step['function']=='__init__' and step['receiver'] else step['states']
        self.wrap('当时状态  '+' / '.join(f'{n} {e}格 {s}分' for n,e,s in snapshots[:2]),1004,678,320,17,PENCIL,3)
        if self.trace_index:
            self.control((1000,783,112,44),'上一步',lambda:self.step_trace(-1),paper=True)
        if self.trace_index+1<len(state.trace):
            self.control((1110,783,113,44),'下一步',lambda:self.step_trace(1),paper=True)
        self.text(f'{self.trace_index+1} / {len(state.trace)}',1240,798,16,PENCIL)

    def draw(self):
        self.update_voyage()
        self.mouse = self.logical_pos(pygame.mouse.get_pos())
        self.hovered = False
        self.buttons.clear()
        self.targets.clear()
        self.canvas.fill(DARK)
        self.heading('深海寻宝',24,14,43)
        self.text('探索号母船',238,40,19,MUTED)
        self.text(f'出航指令 {self.training.moves} 次',618,39,17,MUTED)
        self.text('航行中' if self.busy else '船队停泊',817,39,18,'#b8dfcf')
        pygame.draw.circle(self.canvas,'#85cdb4',(799,50),5)
        self.station()
        self.phases()
        if self.sheet:
            self.port_sheet()
        else:
            self.fleet()
            self.command()
        self.box((974,0,386,900),PAPER,0)
        self.line((984,0),(984,900),'#d9d4bf')
        pages = {'log':self.log_page,'modules':self.module_list,'editor':self.editor,
                 'files':self.file_list,'trace':self.trace_page}
        pages[self.sidebar]()
        width, height = self.window.get_size()
        scale = min(width/SIZE[0], height/SIZE[1])
        self.fit = pygame.Rect(0, 0, max(1,int(SIZE[0]*scale)), max(1,int(SIZE[1]*scale)))
        self.fit.center = self.window.get_rect().center
        self.window.fill(DARK)
        self.window.blit(self.canvas if self.fit.size == SIZE else pygame.transform.smoothscale(self.canvas,self.fit.size), self.fit)
        cursor = pygame.SYSTEM_CURSOR_HAND if self.hovered else pygame.SYSTEM_CURSOR_ARROW
        if cursor != self.cursor:
            pygame.mouse.set_cursor(cursor)
            self.cursor = cursor
        pygame.display.flip()


def main():
    game, clock = Game(), pygame.time.Clock()
    try:
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return
                game.input(event)
            game.draw()
            clock.tick(45)
    finally:
        pygame.quit()


if __name__ == '__main__':
    main()
