"""街机投篮固定界面。学生编辑 s10_shot_01.py 到 s10_shot_04.py。"""
from contextlib import redirect_stdout
from functools import lru_cache
from io import StringIO
from math import sin, pi
from pathlib import Path
from time import monotonic
from traceback import extract_tb

try:
    import pygame as pg
except ModuleNotFoundError as error:
    if error.name != "pygame":
        raise
    raise SystemExit("请在项目解释器中运行 python -m pip install -r requirements.txt")


SIZE = (1060, 650)
BG, PANEL, LINE = "#101821", "#1a2633", "#3c4c5a"
INK, MUTED, GOLD, MINT = "#f8eee3", "#b9c7d3", "#ffb362", "#80e2bf"
NAMES = ("开机广播", "切换投篮位", "单球计分", "三球挑战")
ZONES = ("近投", "远投")
KEYS = (pg.K_F1, pg.K_F2, pg.K_F3, pg.K_F4)


def font_path():
    paths = ("/System/Library/Fonts/STHeiti Medium.ttc",
             "C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf")
    for path in paths:
        if Path(path).is_file():
            return path
    match = pg.font.match_font(("microsoftyahei", "pingfangsc", "notosanscjksc", "wenquanyizenhei"))
    if not match:
        raise SystemExit("请安装微软雅黑或 Noto Sans CJK SC 中文字体后重试。")
    return match


class Arcade:
    def __init__(self, directory=None):
        pg.display.init()
        pg.font.init()
        self.directory = Path(directory or Path(__file__).resolve().parent)
        self.font = lru_cache(maxsize=12)(lambda size: pg.font.Font(font_path(), size))
        dw, dh = pg.display.get_desktop_sizes()[0]
        scale = min(1, dw / SIZE[0], (dh - 80) / SIZE[1])
        self.window = pg.display.set_mode(tuple(round(n * scale) for n in SIZE), pg.RESIZABLE)
        pg.display.set_caption("街机投篮 · Python 函数实训")
        self.canvas = pg.Surface(SIZE).convert()
        self.fit = pg.Rect(0, 0, *self.window.get_size())
        self.stage = 0
        self.buttons = []
        self.reset()

    def reset(self):
        self.mode = "实战" if self.stage == 3 else "校准"
        self.zone, self.bonus = 0, False
        self.shots = []
        self.total = None
        self.last = None
        self.animation = None
        self.message = ("按空格按钮读取开机广播。", "先点近投，再点远投。",
                        "先选位置，再模拟命中或投偏。", "每局三球，默认进入实战模式。")[self.stage]
        self.error = False

    def select_stage(self, stage):
        self.stage = stage
        self.reset()

    def run_rule(self, name=None, *args, **kwargs):
        path = self.directory / f"s10_shot_0{self.stage + 1}.py"
        namespace = {"__name__": path.stem, "__file__": str(path)}
        log = StringIO()
        with redirect_stdout(log):
            exec(compile(path.read_bytes(), str(path), "exec"), namespace)
            result = namespace[name](*args, **kwargs) if name else None
        return result, log.getvalue().strip()

    def show_error(self, error):
        path = f"s10_shot_0{self.stage + 1}.py"
        line = getattr(error, "lineno", None)
        for frame in reversed(extract_tb(error.__traceback__)):
            if Path(frame.filename).name == path:
                line = frame.lineno
                break
        position = f" · 第 {line} 行" if line else ""
        self.message = f"{path}{position} · {type(error).__name__}\n{error}"
        self.error = True

    def start(self):
        try:
            _, broadcast = self.run_rule()
            self.error = False
            self.message = broadcast or "没有收到广播。检查函数定义下方有没有调用。"
        except Exception as error:
            self.show_error(error)

    def choose(self, zone):
        self.zone = zone
        if self.stage != 1:
            return
        try:
            _, broadcast = self.run_rule("show_zone", ZONES[zone])
            self.error = False
            self.message = broadcast or "没有收到提示。检查函数有没有打印。"
        except Exception as error:
            self.show_error(error)

    def aim(self, now):
        return 0.5 + 0.5 * sin(now * (3.0 if self.zone == 0 else 5.0))

    def toggle_mode(self):
        self.mode = "校准" if self.mode == "实战" else "实战"
        if len(self.shots) < 3 and not self.error:
            self.message = "H 模拟命中，M 模拟投偏。" if self.mode == "校准" else "指针进入亮区时按空格。"

    def toggle_bonus(self):
        self.bonus = not self.bonus
        if not self.error:
            self.message = "挑战奖励已开启，结算额外加 2 分。" if self.bonus else "已切换为正常局。"

    def shoot(self, hit):
        if self.stage == 3 and len(self.shots) == 3:
            return
        try:
            score, _ = self.run_rule("score_shot", ZONES[self.zone], hit)
            if type(score) is not int:
                raise TypeError(f"本球收到 {score!r}。检查两个分支是否都交回整数。")
            next_shots = [*self.shots, score]
            total = sum(next_shots)
            if self.stage == 3 and len(next_shots) == 3:
                options = {"bonus": 2} if self.bonus else {}
                total, _ = self.run_rule("round_total", next_shots.copy(), **options)
                if type(total) is not int:
                    raise TypeError(f"结算收到 {total!r}。检查 round_total 的返回值。")
            self.shots, self.last, self.total = next_shots, score, total
            self.animation = (self.zone, hit, monotonic())
            self.error = False
            action = "命中" if hit else "投偏"
            ending = " · 本局结束，按 R 重开" if self.stage == 3 and len(self.shots) == 3 else ""
            self.message = f"{ZONES[self.zone]}{action} · 本球 {score} 分{ending}"
        except Exception as error:
            self.show_error(error)

    def live_shot(self):
        band = 0.15 if self.zone == 0 else 0.09
        self.shoot(abs(self.aim(monotonic()) - 0.5) <= band)

    def box(self, rect, color=PANEL, radius=12):
        pg.draw.rect(self.canvas, color, rect, border_radius=radius)

    def text(self, value, x, y, size=20, color=INK):
        self.canvas.blit(self.font(size).render(str(value), True, color), (x, y))

    def button(self, rect, label, action, active=False):
        area = pg.Rect(rect)
        self.box(area, GOLD if active else PANEL)
        if not active:
            pg.draw.rect(self.canvas, LINE, area, 1, border_radius=12)
        surface = self.font(19).render(label, True, BG if active else INK)
        self.canvas.blit(surface, surface.get_rect(center=area.center))
        self.buttons.append((area, action))

    def draw_court(self, now):
        self.box((32, 150, 610, 337), "#3c282a")
        self.box((44, 162, 586, 313), "#573a33")
        for x in range(58, 620, 32):
            pg.draw.line(self.canvas, "#644239", (x, 165), (x, 471))
        pg.draw.rect(self.canvas, "#f1bc91", (514, 240, 113, 158), 2)
        pg.draw.arc(self.canvas, "#f1bc91", (313, 175, 440, 286), pi / 2, 3 * pi / 2, 2)
        pg.draw.arc(self.canvas, "#f1bc91", (458, 255, 112, 130), pi / 2, 3 * pi / 2, 2)
        self.box((593, 262, 12, 74), "#f8e4cc", 4)
        pg.draw.ellipse(self.canvas, GOLD, (552, 290, 52, 21), 4)
        pg.draw.lines(self.canvas, INK, False, [(554, 302), (564, 330), (587, 330), (602, 302)], 2)
        for zone, x in enumerate((338, 154)):
            pg.draw.ellipse(self.canvas, GOLD if self.zone == zone else LINE, (x - 40, 382, 80, 26), 3)
            self.text(ZONES[zone], x - 19, 413, 19)
        x, y = (338, 154)[self.zone], 363
        if self.animation:
            zone, hit, started = self.animation
            t = (now - started) / 0.68
            if t < 1:
                start_x = (338, 154)[zone]
                x = round(start_x + ((577 if hit else 548) - start_x) * t)
                y = round(363 + ((299 if hit else 350) - 363) * t - 145 * sin(pi * t))
        pg.draw.circle(self.canvas, "#fb904d", (x, y), 15)
        pg.draw.circle(self.canvas, "#602c24", (x, y), 15, 2)
        pg.draw.line(self.canvas, "#602c24", (x - 15, y), (x + 15, y), 2)
        pg.draw.line(self.canvas, "#602c24", (x, y - 14), (x, y + 14), 2)

    def draw(self):
        now = monotonic()
        self.buttons.clear()
        self.canvas.fill(BG)
        self.text("街机投篮挑战", 32, 22, 42)
        self.text("PYTHON 函数实训", 748, 39, 21, MINT)
        for i, name in enumerate(NAMES):
            self.button((32 + i * 254, 89, 234, 42), f"F{i + 1}  {name}",
                        lambda i=i: self.select_stage(i), i == self.stage)
        self.draw_court(now)
        self.box((668, 150, 360, 337))
        self.text(f"第 {self.stage + 1} 关 · {NAMES[self.stage]}", 689, 176, 25, MINT)
        if self.stage >= 2:
            self.text("本球", 690, 235, 19, MUTED)
            self.text("累计 / 结算", 847, 235, 19, MUTED)
            self.text("—" if self.last is None else self.last, 690, 266, 47, GOLD)
            self.text("—" if self.total is None else self.total, 847, 266, 47, GOLD)
            if self.stage == 3:
                self.text(f"已投 {len(self.shots)} / 3   ·   {'挑战 +2' if self.bonus else '正常局'}",
                          690, 345, 21)
        else:
            self.text("选择操作后查看底部反馈。", 690, 253, 22)
        if self.stage == 3 and self.mode == "实战":
            self.text("指针进亮区时投篮", 690, 389, 18, MUTED)
            self.box((690, 427, 306, 15), LINE, 6)
            band = 46 if self.zone == 0 else 28
            self.box((843 - band, 427, 2 * band, 15), MINT, 6)
            self.box((687 + int(306 * self.aim(now)), 422, 6, 25), INK, 3)
        self.controls()
        self.box((32, 556, 996, 72), "#37232b" if self.error else "#233747")
        for i, line in enumerate(self.message.splitlines()[:2]):
            self.text(line[:65], 50, 563 + 25 * i, 19, "#ffc2bf" if self.error else INK)
        self.text("R  重载本关并重开", 811, 600, 16, MUTED)
        sw, sh = self.window.get_size()
        scale = min(sw / SIZE[0], sh / SIZE[1])
        w, h = max(1, round(SIZE[0] * scale)), max(1, round(SIZE[1] * scale))
        self.fit = pg.Rect((sw - w) // 2, (sh - h) // 2, w, h)
        self.window.fill(BG)
        self.window.blit(pg.transform.smoothscale(self.canvas, (w, h)), self.fit)
        pg.display.flip()

    def controls(self):
        if self.stage == 0:
            self.button((32, 501, 250, 40), "空格  启动投篮机", self.start, True)
            return
        self.button((32, 501, 125, 40), "1  近投", lambda: self.choose(0), self.zone == 0)
        self.button((168, 501, 125, 40), "2  远投", lambda: self.choose(1), self.zone == 1)
        if self.stage >= 2 and self.mode == "校准":
            self.button((306, 501, 151, 40), "H  模拟命中", lambda: self.shoot(True))
            self.button((469, 501, 151, 40), "M  模拟投偏", lambda: self.shoot(False))
        if self.stage == 3:
            if self.mode == "实战":
                self.button((306, 501, 151, 40), "空格  投篮", self.live_shot, True)
            self.button((668, 501, 164, 40), f"T  {self.mode}", self.toggle_mode)
            if not self.shots:
                self.button((845, 501, 183, 40), "B  奖励开关", self.toggle_bonus, self.bonus)

    def input(self, event):
        if event.type == pg.MOUSEBUTTONDOWN and event.button == 1 and self.fit.collidepoint(event.pos):
            x, y = event.pos
            point = ((x - self.fit.x) * SIZE[0] / self.fit.width,
                     (y - self.fit.y) * SIZE[1] / self.fit.height)
            for rect, action in self.buttons:
                if rect.collidepoint(point):
                    action()
                    break
        if event.type != pg.KEYDOWN:
            return
        key = event.key
        if key in KEYS:
            self.select_stage(KEYS.index(key))
        elif key == pg.K_r:
            self.reset()
        elif key in (pg.K_1, pg.K_2) and self.stage:
            self.choose(key == pg.K_2)
        elif key == pg.K_SPACE and self.stage == 0:
            self.start()
        elif self.stage >= 2 and self.mode == "校准" and key in (pg.K_h, pg.K_m):
            self.shoot(key == pg.K_h)
        elif self.stage == 3:
            if key == pg.K_t:
                self.toggle_mode()
            elif key == pg.K_b and not self.shots:
                self.toggle_bonus()
            elif key == pg.K_SPACE and self.mode == "实战":
                self.live_shot()


def main():
    game = Arcade()
    clock = pg.time.Clock()
    try:
        while True:
            for event in pg.event.get():
                if event.type == pg.QUIT or (event.type == pg.KEYDOWN and event.key == pg.K_ESCAPE):
                    return
                game.input(event)
            game.draw()
            clock.tick(60)
    finally:
        pg.quit()


if __name__ == "__main__":
    main()
