"""雾岭小队：在 PyCharm 编队，在这里观看自动战斗。"""
import json
import math
import os
from functools import lru_cache
from pathlib import Path
from tempfile import NamedTemporaryFile

os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT', '1')

try:
    import pygame
except ModuleNotFoundError:
    raise SystemExit('请在当前 Python 解释器的终端运行 python -m pip install -r requirements.txt')

from engine import STAGES, ROLES, SKILLS, star_goals
from class_loader import ClassIssue
from card_icons import badge_image
from team_reader import TeamRead
from battle_fx import impact_time
from card_board import draw_board, draw_action_axis, draw_portrait_card, character_at, draw_hover, draw_details

ROOT = Path(__file__).resolve().parent
SIZE = (1280, 768)
INK = '#f4f0dc'
MUTED = '#b7c6bb'
NIGHT = '#201e28'
LINE = '#655646'
PAPER = '#f2e6cc'
PEN = '#3d302b'
PENCIL = '#62574b'
GOLD = '#ffcf83'
GREEN = '#93d8ab'
RED = '#f4a491'
ATTACK_COLORS = {'物理': '#e6c985', '法术': '#ceb7ee'}
BEAT_MS = 930
CHECKPOINTS = ('定义类', '保存属性', '创建实例', '编队规则', '战斗动作')
PORTRAIT_ATLASES = (
    ('dungeon_party.jpg', 4, ('ranger', 'guard', 'medic', 'fire', 'tide', 'vine', 'dummy', 'enemy')),
    ('expedition_units.jpg', 3, ('moss_guard', 'lantern_moth', 'drum_beast',
                                 'stone_raven', 'storm_mage', 'bronze_guard',
                                 'alchemist', 'drummer', 'astrologer')),
)


def font_path(title=False):
    choices = (('/System/Library/Fonts/Supplemental/Songti.ttc', 'C:/Windows/Fonts/simsun.ttc') if title else ())
    for name in (*choices, '/System/Library/Fonts/STHeiti Medium.ttc', 'C:/Windows/Fonts/msyh.ttc',
                 'C:/Windows/Fonts/simhei.ttf', '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'):
        if Path(name).exists():
            return name
    path = pygame.font.match_font(('notosanscjksc', 'pingfangsc', 'microsoftyahei','wenquanyizenhei'))
    if not path:
        raise SystemExit('请为本机安装中文字体，例如微软雅黑或 Noto Sans CJK SC。')
    return path


def read_stars(path):
    best = [0] * len(STAGES)
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        cleared = data['cleared']
        if not isinstance(cleared, list) or len(cleared) > len(best):
            return best
        for i, level in enumerate(cleared):
            if type(level) is not int or level != i:
                break
            best[i] = 1  # A pre-stars save records a win, without the battle measurements.
        # 所有关卡可自由挑战：星级按关保存，不要求按顺序通关。
        saved = data.get('stars')
        if isinstance(saved, list):
            for i, value in enumerate(saved[:len(best)]):
                if type(value) is int and 1 <= value <= 3:
                    best[i] = value
    except (OSError, UnicodeError, KeyError, TypeError, ValueError):
        pass
    return best


def write_progress(path, best):
    # Merge under a filesystem lock so two open game windows cannot overwrite a higher record.
    with path.with_suffix('.lock').open('a+b') as lock:
        if os.name == 'nt':
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        merged = read_stars(path)
        for index, stars in enumerate(best[:len(merged)]):
            merged[index] = max(merged[index], stars)
        cleared = next((i for i, stars in enumerate(merged) if not stars), len(merged))
        temporary = None
        try:
            with NamedTemporaryFile('w', encoding='utf-8', dir=path.parent, delete=False) as file:
                temporary = Path(file.name)
                json.dump({'cleared': list(range(cleared)), 'stars': merged}, file)
            os.replace(temporary, path)
        finally:
            if temporary and temporary.exists():
                temporary.unlink()
    return merged


class Game:
    def __init__(self, root=ROOT, demo=False):
        pygame.display.init()
        pygame.font.init()
        self.root = Path(root)
        self.progress_path = self.root / '.远征进度.json'
        self.demo = demo
        self.best_stars = [0] * len(STAGES) if demo else read_stars(self.progress_path)
        self.index = 0 if demo else min(self.cleared, len(STAGES)-1)
        w, h = pygame.display.get_desktop_sizes()[0]
        scale = min(1, w/SIZE[0], (h-72)/SIZE[1])
        self.window = pygame.display.set_mode((int(SIZE[0]*scale), int(SIZE[1]*scale)), pygame.RESIZABLE)
        pygame.display.set_caption('雾岭小队 · 放置远征')
        self.canvas = pygame.Surface(SIZE).convert()
        self.fit = self.canvas.get_rect()
        self.paths = {False:font_path(), True:font_path(True)}
        self.fonts = {}
        self.art = {}
        for filename, columns, names in PORTRAIT_ATLASES:
            atlas = pygame.image.load(str(ROOT/'art'/filename)).convert()
            tile_w = atlas.get_width() // columns
            tile_h = atlas.get_height() // (len(names) // columns)
            for index, key in enumerate(names):
                rect = pygame.Rect(index % columns * tile_w, index // columns * tile_h, tile_w, tile_h)
                self.art[key] = atlas.subsurface(rect)
        self.background = pygame.image.load(str(ROOT/'art'/'vault_floor.jpg')).convert()
        self.sprites = {}
        self.controls = {}
        self.callbacks = {}
        self.focus = None
        self.hover = False
        self.cursor = None
        self.mouse_pos = pygame.mouse.get_pos()
        self.now = pygame.time.get_ticks()
        self.issue = None
        self.show_example = False
        self.team = []
        self.reader = None
        self.status = ''
        self.battle = None
        self.position = -1
        self.return_scene = 'ready'
        self.scroll = 0
        self.open_stage(self.index)

    @property
    def cleared(self):
        if self.demo:
            return len(STAGES)
        return next((i for i, stars in enumerate(self.best_stars) if not stars), len(STAGES))

    @property
    def stage(self):
        return STAGES[self.index]

    @property
    def filename(self):
        return f'stage{self.index+1:02}.py'

    def open_stage(self, index):
        if not 0 <= index < len(STAGES):
            return
        self.close_reader()
        self.index = index
        self.scene = 'unloaded'
        self.team, self.preview, self.slot_errors = [], [], {}
        self.issue = self.battle = self.selected_slot = None
        self.show_example = False
        self.detail_scroll = self.log_offset = 0
        self.position = -1
        self.status = ''
        self.log_limit = 0
        self.show_goals = False
        self.log_entries = [('关卡', '等待加载队伍。')]

    def log_message(self, label, message):
        self.log_entries.append((label,message))
        self.log_entries = self.log_entries[-160:]
        if self.log_offset:
            self.log_offset += len(self.log_rows(label, message))

    def load_squad(self):
        if self.scene not in ('unloaded','ready','result','error'):
            return
        self.close_reader()
        self.scene = 'reading'
        self.show_goals = False
        self.log_offset = 0
        self.status = ''
        self.issue = self.battle = self.selected_slot = None
        self.show_example = False
        self.position = -1
        self.team, self.preview, self.slot_errors = [], [], {}
        try:
            self.reader = TeamRead(self.root / self.filename, self.index)
        except (ValueError, OSError) as exc:
            self.report_error(exc)

    def close_reader(self):
        if self.reader is not None:
            self.reader.close()
            self.reader = None

    def report_error(self, exc):
        self.team = []
        self.issue = exc if isinstance(exc, ClassIssue) else ClassIssue(
            self.filename, None, 2, str(exc), '检查刚保存的两个文件，让 build_team() 返回队伍后再试。')
        self.preview, self.slot_errors = self.issue.preview, self.issue.slot_errors
        self.status = str(self.issue)
        issue = self.issue
        diagnostics = issue.details or [dict(file=issue.file, line=issue.line, problem=issue.problem,
                                             hint=issue.hint, slots=[])]
        message = []
        sources = {}
        self.source_excerpt = ''
        for i, detail in enumerate(diagnostics, 1):
            file, line = detail['file'], detail['line']
            location = file + (f'  第 {line} 行' if line else '')
            slots = '、'.join(f'[{slot}]' for slot in detail['slots'])
            message.append((f'{i}. ' if len(diagnostics) > 1 else '') + location + (f'  阵位 {slots}' if slots else ''))
            message.append('原因  ' + detail['problem'])
            if line and file in ('heroes.py', self.filename):
                if file not in sources:
                    try:
                        sources[file] = (self.root / file).read_text(encoding='utf-8-sig').splitlines()
                    except (OSError, UnicodeError):
                        sources[file] = []
                if 0 < line <= len(sources[file]):
                    code = sources[file][line-1].strip()
                    if i == 1:
                        self.source_excerpt = code
                    if code:
                        message.append('代码  ' + (code[:157] + '…' if len(code) > 160 else code))
            message.append('修改  ' + detail['hint'])
        self.log_message(f'加载失败 · {len(diagnostics)} 项问题', '\n'.join(message))
        self.log_offset = 0
        self.scene = 'error'

    def start(self):
        if self.scene not in ('ready','result') or self.battle is None or self.issue:
            return
        self.scene = 'battle'
        self.began = self.now
        self.position = self.last_logged = -1
        self.log_message('出战',f'使用已加载的 {len(self.team)} 名队员。')

    def update(self, now):
        self.now = now
        if self.reader is not None:
            try:
                response = self.reader.poll()
                if response is None:
                    return
                self.team = response
                self.battle = self.reader.battle
                self.scene = 'ready'
                self.log_message('队伍已加载',f'{self.filename} · {len(self.team)} 名队员已就位。')
            except (ValueError, OSError) as exc:
                self.report_error(exc)
            self.close_reader()
        if self.scene != 'battle':
            return
        count = len(self.battle.events)
        step = (now-self.began)//BEAT_MS - 1
        self.position = min(step, count-1)
        visible = self.position
        if 0<=step<count and ((now-self.began)%BEAT_MS)/BEAT_MS < impact_time(self.battle.events[step].animation):
            visible -= 1
        for i in range(self.last_logged+1,visible+1):
            event = self.battle.events[i]
            self.log_message(f'第 {event.round} 回合',event.text)
            self.last_logged = i
        if step >= count:
            self.scene = 'result'
            self.log_message('通过' if self.battle.won else '复盘', self.battle.reason)
            self.selected_slot = None
            self.show_goals = False
            self.best_stars[self.index] = max(self.best_stars[self.index], self.battle.stars)
            if self.battle.won and not self.demo:
                try:
                    self.best_stars = write_progress(self.progress_path, self.best_stars)
                except OSError:
                    self.log_message('存档提示','本窗口已记录成绩。保存失败，请在可写目录打开工程。')

    def open_map(self):
        self.return_scene = self.scene
        self.scene = 'map'

    def open_log(self):
        self.scene = 'log'
        self.scroll = max(0, len(self.battle.events)-7)

    def back(self):
        if self.scene == 'map':
            self.scene = self.return_scene
        elif self.scene == 'log':
            self.scene = 'result'
        elif self.scene == 'codex':
            self.scene = self.return_scene
        else:
            self.selected_slot = None
            self.show_example = self.show_goals = False

    def font(self, size, title=False):
        key = size,title
        if key not in self.fonts:
            self.fonts[key] = pygame.font.Font(self.paths[title], size)
        return self.fonts[key]

    def text(self, s, x, y, size=18, color=INK, width=0, title=False):
        font = self.font(size,title)
        s = str(s)
        if width and font.size(s)[0]>width:
            while s and font.size(s+'…')[0]>width:
                s=s[:-1]
            s += '…'
        self.canvas.blit(font.render(s,True,color),(x,y))

    def wrap(self, s, x, y, width, size=19, color=PEN, lines=4):
        font = self.font(size)
        row, used = '',0
        for char in str(s):
            if char=='\n' or font.size(row+char)[0]>width:
                self.text(row,x,y,size,color)
                y += size+7
                used += 1
                if used>=lines:
                    return y
                row = '' if char=='\n' else char
            else:
                row += char
        if row:
            self.text(row,x,y,size,color)
        return y+size+7

    def star_icons(self, x, y, earned):
        for number in range(3):
            cx = x + number * 26
            points = []
            for i in range(10):
                angle = -math.pi / 2 + i * math.pi / 5
                radius = 10 if i % 2 == 0 else 4.8
                points.append((round(cx + radius * math.cos(angle)), round(y + radius * math.sin(angle))))
            pygame.draw.polygon(self.canvas, GOLD if number < earned else MUTED, points,
                                width=0 if number < earned else 1)

    def rule(self,x,y,w,color=LINE):
        pygame.draw.line(self.canvas,color,(x,y),(x+w,y))

    def control(self, label, rect, callback, primary=False, paper=False):
        rect = pygame.Rect(rect)
        self.controls[label] = rect
        self.callbacks[label] = callback
        active = rect.collidepoint(self.pointer) or self.focus == label
        self.hover |= rect.collidepoint(self.pointer)
        if primary:
            pygame.draw.rect(self.canvas,'#ffe2a7' if active else GOLD,rect,border_radius=5)
        color = PEN if primary or paper else INK
        size = 22 if primary else 17
        glyph = self.font(size).render(label,True,color)
        center = rect.center if primary else (rect.left+glyph.get_width()//2+4,rect.centery)
        self.canvas.blit(glyph,glyph.get_rect(center=center))
        if not primary:
            x = rect.x+4
            pygame.draw.line(self.canvas,color,(x,rect.centery+12),(x+glyph.get_width(),rect.centery+12),2 if active else 1)
        if self.focus == label:
            pygame.draw.rect(self.canvas,'#67978a',rect,2,border_radius=4)

    def action_frame(self):
        """同一击的动画、血条、名册使用同一个命中时刻。"""
        event = self.battle.events[self.position] if self.battle and self.position >= 0 else None
        progress = ((self.now-self.began) % BEAT_MS) / BEAT_MS if self.scene == 'battle' else 1.
        snapshot = event
        if event and progress < impact_time(event.animation):
            snapshot = self.battle.events[self.position-1] if self.position else None
        return event, progress, snapshot

    def lower_panel(self):
        if self.selected_slot:
            draw_details(self,self.selected_slot)
            return
        if self.scene=='error' and not self.show_goals:
            self.checkpoint_strip()
            if self.show_example:
                self.draw_example()
            else:
                self.text(self.issue.file,28,589,21,GOLD)
                self.text(self.source_excerpt.strip() or self.issue.problem,28,628,19,INK,825)
                self.rule(24,677,842)
                guide = '点击带叉号的卡槽查看这名角色的错误。' if self.slot_errors else '在 PyCharm 修正并保存，然后点击「加载队伍」。'
                self.text(guide,28,698,17,MUTED)
            return
        result = self.battle if self.scene == 'result' else None
        title = (f'本场 {result.stars} 星' if result else '星级挑战')
        self.text(title,28,513,25,GOLD,title=True)
        best_label = '演示最高' if self.demo else '历史最高'
        self.text(f'{best_label} {self.best_stars[self.index]} 星',170,521,17,MUTED)
        self.star_icons(311,532,result.stars if result else self.best_stars[self.index])
        self.text('同一场集齐三项得三星。所有关卡可自由挑战。',475,522,17,MUTED)
        self.rule(24,551,842)
        goals = star_goals(self.index)
        for i, goal in enumerate(goals):
            y = 563 + i*48
            earned = result and i < result.stars
            color = GREEN if earned else INK
            self.text(('一星','二星','三星')[i],30,y,18,color)
            self.wrap(goal,90,y,465 if result else 768,17,color,2)
            if result:
                self.wrap(result.star_details[i],569,y,292,16,GREEN if earned else MUTED,2)
        if result and result.stars < 3:
            self.text(f'下次争取{("一星","二星","三星")[result.stars]}：{goals[result.stars]}',
                      28,722,16,GOLD,828)
        elif result:
            self.text('三项都已达成。',28,722,16,GREEN)
        else:
            self.text(f'{self.filename}   ·   {self.stage.rounds} 回合   ·   最多 {self.stage.slots} 人   ·   点击卡片查看角色。',
                      28,722,16,MUTED)

    def open_goals(self):
        self.selected_slot = None
        self.show_example = False
        self.show_goals = True

    def checkpoint_strip(self):
        self.text('代码检查',28,516,19,INK)
        for i, label in enumerate(CHECKPOINTS):
            x = 135+i*145
            active = self.issue.step == i
            if active:
                pygame.draw.rect(self.canvas, '#38565a',(x,510,139,39),border_radius=4)
            self.text(f'{i+1}  {label}',x+12,518,18,GOLD if active else MUTED)
        self.rule(24,565,842)

    def draw_example(self):
        issue = self.issue
        if issue.step == 0:
            lines = ('class Hero:', '    pass')
            note = '先让游戏认出类名。再次检查后，再为它添加初始化方法。'
        elif issue.step == 1:
            field = next((key for key in ('name','role','hp','attack')
                          if f'的 {key} 应为' in issue.problem), 'name')
            lines = ('    def __init__(self, name, role, hp, attack):', f'        self.{field} = {field}')
            note = f'右边的 {field} 是本次传入的参数，左边的 self.{field} 属于正在创建的队员。四项都要分别保存。'
        elif issue.step == 4:
            if '目标' in issue.problem and self.index >= 2:
                lines = ('# 先省略目标，让游戏选择', 'return {"动作": "普攻"}')
                note = '再试点名时，按卡面填写“目标”。攻击选存活的敌人，单人治疗选受伤的队友。右侧日志会说明本次出错的原因。'
            elif self.index < 2:
                lines = ('    def choose_action(self, state):', '        return {"动作": "普攻"}')
                note = '轮到英雄时，游戏读取返回字典中的“动作”。省略“目标”就会自动选人。'
            else:
                name = next((name for name in SKILLS if name in issue.problem), '瞄准射击')
                lines = ('    def choose_action(self, state):', f'        if "{name}" in state["可用技能"]:',
                         f'            return {{"动作": "{name}"}}', '        return {"动作": "普攻"}')
                note = '能用技能就返回技能名，冷却时选普攻。第一次试用时可以只填“动作”。'
        elif issue.file == 'heroes.py':
            lines = ('# 在 __init__ 中给每名英雄新建一份列表', 'self.gear = []',
                     'def equip(self, name):', '    self.gear.append(name)')
            note = '把 equip 和 __init__ 写在 Hero 类里，两个方法的 def 左边对齐。'
        elif issue.step == 3 and '配点' in issue.problem:
            lines = ('scout = Hero("山雀", "猎人", 16, 5)', 'used = scout.hp + 2 * scout.attack')
            note = '示例猎人用了 26 点。把公式里的两个值换成你自己的参数，再和本职业上限比较。'
        elif issue.step == 3 and ('装备' in issue.problem or 'equip' in issue.problem or '饰品' in issue.problem):
            lines = ('scout.equip("短弓")',) if self.index < 2 else ('scout.equip("瞄准射击")',)
            note = '把装备名写在括号里。点号左边的队员必须能装备它。请按右侧日志核对关卡、职业和数量。'
        elif '同一个实例' in issue.problem:
            lines = ('guard = Hero("岩青", "战士", 24, 4)', 'scout = Hero("山雀", "猎人", 16, 5)', 'return [guard, None, None, None, scout, None]')
            note = '两次 Hero(...) 创建两个不同的对象。给同一个对象再起一个变量名，两个位置仍指向它。'
        else:
            lines = ('def build_team():', '    scout = Hero("山雀", "猎人", 16, 5)', '    return [scout, None, None, None, None, None]')
            note = '从 heroes 导入 Hero。六项依次对应 0–5 号格；None 的位置留空。'
            if issue.step == 3:
                note = '这是可用的单人名单示例。对照本关图鉴，核对你选的职业、参数和返回名单。'
        self.text('写法提示',28,579,17,GOLD)
        for i, line in enumerate(lines):
            self.text(line,32,604+i*23,18,INK,813)
        self.wrap(note,28,702,816,16,MUTED,2)

    @lru_cache(maxsize=180)
    def log_rows(self, label, message):
        # Scroll by rendered line so even a report taller than the panel is readable.
        rows = [(label, True)]
        font = self.font(17)
        for paragraph in message.splitlines():
            line = ''
            for char in paragraph:
                if line and font.size(line + char)[0] > 320:
                    rows.append((line, False))
                    line = ''
                line += char
            if line:
                rows.append((line, False))
        return (*rows, ('', False))

    def sidebar_log(self, x, top, bottom):
        failed = self.scene == 'error'
        self.text('错误日志' if failed else '战斗日志',x,top,29,PEN,title=True)
        self.rule(x,top+48,321,'#aa9679')
        entries = reversed(self.log_entries) if failed else self.log_entries
        rows = [row for label, message in entries for row in self.log_rows(label, message)]
        height = 23
        capacity = (bottom-top-58)//height
        self.log_limit = max(0, len(rows)-capacity)
        self.log_offset = min(self.log_offset,self.log_limit)
        start = self.log_offset if failed else self.log_limit-self.log_offset
        if self.log_limit:
            self.text('滚轮翻阅日志',x+214,top+13,15,PENCIL)
        for i,(line,heading) in enumerate(rows[start:start+capacity]):
            if line:
                self.text(line,x,top+58+i*height,16 if heading else 17,'#873f34' if heading else PEN)

    def brief(self):
        x = 913
        if self.scene=='error':
            self.sidebar_log(x,89,631)
            self.control('收起提示' if self.show_example else '看一个写法',(x,638,157,36),
                         self.toggle_example,paper=True)
        else:
            self.sidebar_log(x,91,609)
        if self.scene in ('reading','battle'):
            self.text('正在加载…' if self.scene=='reading' else '自动战斗中',x,693,22,PENCIL)
            return
        if self.scene=='result':
            self.control('完整战报',(x,631,110,38),self.open_log,paper=True)
            if self.battle.won and self.index+1<len(STAGES):
                self.control('下一关',(x+231,631,90,38),lambda:self.open_stage(self.index+1),paper=True)
        if self.scene in ('ready','result'):
            self.control('加载队伍',(x,688,140,56),self.load_squad,paper=True)
            self.control('出战',(x+150,688,171,56),self.start,primary=True,paper=True)
        else:
            self.control('加载队伍',(x,688,321,56),self.load_squad,primary=True,paper=True)

    def toggle_example(self):
        self.show_goals = False
        self.show_example = not self.show_example
        self.selected_slot = None

    def open_codex(self):
        self.return_scene = self.scene
        self.scene = 'codex'

    def codex_page(self):
        self.text('编队图鉴',32,86,36,INK,title=True)
        available = sum(role.unlock <= self.index+1 for role in ROLES.values())
        self.text(f'第 {self.index+1} 关可用 {available} / {len(ROLES)} 个职业',255,111,18,MUTED)
        for i,(name,role) in enumerate(ROLES.items()):
            x, y = 27+(i%3)*281, 159+(i//3)*174
            unlocked = role.unlock <= self.index+1
            shade = INK if unlocked else MUTED
            self.rule(x,y,266)
            draw_portrait_card(self,pygame.Rect(x,y+12,72,86),role.art,
                               role.damage_type,name,fallen=not unlocked)
            self.text(name,x+84,y+10,23,shade,title=True)
            color = ATTACK_COLORS[role.damage_type] if unlocked else MUTED
            self.text(role.kind+' · '+role.damage_type,x+84,y+42,15,color)
            self.text(f'预算 {role.budget} · {role.hp} 血 / {role.attack} 攻',x+84,y+63,15,shade,182)
            self.text(f'物抗 {role.physical_resist} / 法抗 {role.spell_resist}',x+84,y+83,15,shade)
            skills = [(title,spec) for title,spec in SKILLS.items() if spec.role==name]
            for row,(title,spec) in enumerate(skills):
                self.text(f'{title} · CD {spec.cooldown} · 第 {spec.unlock} 关',
                          x+84,y+104+row*18,14,GOLD if spec.unlock<=self.index+1 else MUTED,182)
            if unlocked:
                self.text('本关可用',x+8,y+105,14,GREEN,70)
            else:
                self.text(f'第 {role.unlock} 关开放',x,y+105,14,MUTED,82)
        self.text('生命与攻击均为正整数。每 1 点生命占 1 点，每 1 点攻击占 2 点。',32,708,18,MUTED)
        pygame.draw.rect(self.canvas,PAPER,(888,0,392,768))
        x = 913
        self.text('卡牌图例',x,65,33,PEN,title=True)
        self.rule(x,123,321,'#9faaa0')
        self.text('左上角 · 攻击属性',x,139,19,PEN)
        for i,label in enumerate(('物理','法术')):
            bx = x+i*155
            self.canvas.blit(badge_image('attack',label,26),(bx,176))
            self.text(label+'攻击',bx+35,176,17,PEN)
        self.text('右上角 · 职业',x,224,19,PEN)
        for i,name in enumerate(ROLES):
            bx,by=x+(i%3)*105,259+(i//3)*39
            self.canvas.blit(badge_image('profession',name,25),(bx,by))
            self.text(name,bx+30,by,16,PEN)
        self.rule(x,377,321,'#bfc2b0')
        self.text('技能冷却',x,391,21,PEN)
        self.wrap('CD 1 表示施放后隔一回合再用。普通攻击每回合可用。',x,427,318,17,PENCIL,3)
        self.wrap('在编队文件里用 equip 装技能。第 2 关起，猎人可装备短弓（攻击时加 1），各职业可带一瓶治疗药水。点卡查看装备。',x,509,318,16,PENCIL,4)
        self.rule(x,603,321,'#bfc2b0')
        self.wrap('物理攻击扣物抗，法术攻击扣法抗。每次伤害至少为 1。',x,619,318,15,PENCIL,2)
        self.control('返回当前关卡',(x,687,321,56),self.back,primary=True,paper=True)

    def map_page(self):
        self.text('关卡地图',53,95,39,INK,title=True)
        self.text(f'已获 {sum(self.best_stars)} / {len(STAGES)*3} 星　·　可自由挑战，重打只升不降',235,117,20,MUTED)
        for i,stage in enumerate(STAGES):
            y = 158+(i//3)*176
            x = 58+(i%3)*407
            played = bool(self.best_stars[i])
            category = '首领关' if any(foe.boss for foe in stage.enemies) else ('教学关' if i<4 else '挑战关')
            self.rule(x,y,351,LINE)
            self.text(f'{i+1:02}   {category}',x,y+12,18,'#e1c597')
            self.star_icons(x+154,y+23,self.best_stars[i])
            self.text(f'最高 {self.best_stars[i]} 星' if played else '未挑战',x+237,y+12,17,GOLD if played else MUTED)
            self.text(stage.title,x,y+39,28,INK,title=True)
            self.text('、'.join(enemy.name for enemy in stage.enemies),x,y+74,17,MUTED,345)
            new_roles = [name for name,role in ROLES.items() if role.unlock == i+1]
            new_skills = [name for name,spec in SKILLS.items() if spec.unlock == i+1 and spec.role in ROLES]
            if new_roles:
                self.text('职业  '+'、'.join(new_roles),x,y+98,14,GOLD,348)
            if new_skills:
                self.text('技能  '+'、'.join(new_skills),x,y+117,14,GOLD,348)
            self.control(('演示' if self.demo else '重访' if played else '挑战')+' · '+stage.title,(x,y+137,277,32),
                         lambda i=i:self.open_stage(i))
        self.control('返回当前关卡',(49,704,190,40),self.back)

    def report_page(self):
        self.text('战斗记录',48,99,36,INK,title=True)
        self.text(self.battle.reason,49,160,20,MUTED,1152)
        self.rule(48,219,1182)
        self.text('回合',52,239,17,MUTED)
        self.text('行动',132,239,17,MUTED)
        for x,label,members in ((699,'我方',self.team),(976,'敌方',self.stage.enemies)):
            self.text(label+'剩余生命',x,231,16,MUTED)
            for column,h in enumerate(members):
                self.text(f'[{h.slot}]',x+column*38,255,15,GOLD)
        events = self.battle.events
        for i,e in enumerate(events[self.scroll:self.scroll+7]):
            y = 286+50*i
            self.text(str(e.round),61,y,20,INK)
            self.wrap(e.text,132,y-5,542,15,INK,2)
            for x,lives,color in ((699,e.hp,GREEN),(976,e.enemy_lives,RED)):
                for column,life in enumerate(lives):
                    self.text(life,x+column*38,y,18,color,37)
            self.rule(48,y+39,1182)
        if self.scroll>0:
            self.control('较早记录',(49,665,127,38),lambda:self.shift_log(-7))
        if self.scroll+7<len(events):
            self.control('较晚记录',(198,665,127,38),lambda:self.shift_log(7))
        self.control('返回结算',(1051,661,177,52),self.back,primary=True)

    def shift_log(self, amount):
        self.scroll = max(0,min(self.scroll+amount, len(self.battle.events)-7))

    def logical(self,p):
        return (round((p[0]-self.fit.x)*SIZE[0]/self.fit.w),round((p[1]-self.fit.y)*SIZE[1]/self.fit.h))

    def draw(self):
        self.fit = self.canvas.get_rect().fit(self.window.get_rect())
        self.pointer = self.logical(self.mouse_pos) if self.mouse_pos is not None else (-1,-1)
        self.hover = False
        self.controls.clear()
        self.callbacks.clear()
        self.canvas.fill(NIGHT)
        pygame.draw.line(self.canvas,'#887250',(24,76),(865,76),1)
        self.text('雾岭小队',24,14,42,GOLD,title=True)
        self.text(f'第 {self.index+1} 关  /  {self.stage.title}',245,37,20,MUTED)
        if self.scene=='map':
            self.map_page()
        elif self.scene=='log':
            self.report_page()
        elif self.scene=='codex':
            self.codex_page()
        else:
            draw_action_axis(self)
            draw_board(self)
            self.lower_panel()
            if self.scene not in ('battle','reading') and (self.selected_slot or (self.scene == 'error' and not self.show_goals)):
                self.control('查看星级',(745,18,113,45),self.open_goals)
            pygame.draw.rect(self.canvas,PAPER,(888,0,392,768))
            pygame.draw.line(self.canvas,'#b29564',(889,0),(889,768),3)
            self.brief()
            if self.scene not in ('battle','reading'):
                self.control('关卡地图',(908,25,111,42),self.open_map,paper=True)
                self.control('编队图鉴',(1020,25,110,42),self.open_codex,paper=True)
            if self.demo:
                mode = '教师演示'
            elif any(foe.boss for foe in self.stage.enemies):
                mode = '首领关'
            else:
                mode = '教学关' if self.index < 4 else '挑战关'
            self.text(mode,1143,40,17,PENCIL)
            key = character_at(self,self.pointer)
            if key:
                self.hover = True
                draw_hover(self,key)
        if self.focus not in self.controls:
            self.focus = None
        self.window.fill('#111c20')
        self.window.blit(pygame.transform.smoothscale(self.canvas,self.fit.size) if self.fit.size!=SIZE else self.canvas,self.fit)
        cursor = pygame.SYSTEM_CURSOR_HAND if self.hover else pygame.SYSTEM_CURSOR_ARROW
        if self.cursor!=cursor:
            pygame.mouse.set_cursor(cursor)
            self.cursor=cursor
        pygame.display.flip()

    def activate(self,label):
        callback = self.callbacks.get(label)
        if callback:
            self.focus=None
            self.callbacks.clear()
            callback()

    def input(self,event):
        if event.type==pygame.MOUSEMOTION:
            self.mouse_pos = event.pos
            self.pointer = self.logical(event.pos)
        elif event.type==pygame.WINDOWLEAVE:
            self.mouse_pos = None
        elif event.type==pygame.MOUSEBUTTONDOWN and event.button==1:
            self.mouse_pos = event.pos
            p=self.logical(event.pos)
            if self.scene not in ('map','codex','log'):
                key = character_at(self,p)
                if key:
                    self.selected_slot = key
                    self.show_goals = False
                    self.detail_scroll = 0
                    self.show_example = False
                    return
                if 24<=p[0]<866 and 89<=p[1]<503:
                    self.selected_slot = None
                    return
            for label,rect in self.controls.items():
                if rect.collidepoint(p):
                    self.activate(label)
                    break
        elif event.type==pygame.MOUSEWHEEL:
            if self.scene=='log':
                self.shift_log(-event.y)
            elif self.scene not in ('map','codex'):
                x,y = self.pointer
                if x>=888 and 88 <= y < 631:
                    shift = -event.y if self.scene == 'error' else event.y
                    self.log_offset = max(0,min(self.log_limit,self.log_offset+3*shift))
                elif self.selected_slot and y>508 and x<870:
                    self.detail_scroll = max(0,self.detail_scroll-event.y)
        elif event.type==pygame.KEYDOWN:
            if event.key==pygame.K_ESCAPE:
                self.back()
            elif event.key==pygame.K_TAB and self.controls:
                keys=list(self.controls)
                direction = -1 if event.mod & pygame.KMOD_SHIFT else 1
                cur=keys.index(self.focus) if self.focus in keys else (-1 if direction==1 else 0)
                self.focus=keys[(cur+direction)%len(keys)]
            elif event.key in (pygame.K_SPACE,pygame.K_RETURN):
                label = self.focus or next((name for name in ('下一关','出战','加载队伍','返回结算','返回当前关卡') if name in self.controls),None)
                self.activate(label)


def main(directory=ROOT, demo=False):
    game=Game(directory, demo=demo)
    clock=pygame.time.Clock()
    try:
        while True:
            game.update(pygame.time.get_ticks())
            game.draw()
            for event in pygame.event.get():
                if event.type==pygame.QUIT:
                    return
                game.input(event)
            clock.tick(40)
    finally:
        game.close_reader()
        pygame.quit()


if __name__=='__main__':
    main()
