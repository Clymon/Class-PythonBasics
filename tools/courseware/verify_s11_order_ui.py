"""通过真实战斗验证行动轴、Boss 预告和教学截图。"""
from math import ceil
from dataclasses import replace
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
GAME = ROOT / 'course-design/exercise-bank/S11-雾岭小队'
REFERENCE = ROOT / 'course-design/teacher-resources/S11-雾岭小队'
OUT = ROOT / '.tmp/s11-party'
sys.path.insert(0, str(GAME))
from play import Game, BEAT_MS, pygame, read_stars
from battle_fx import impact_time
from card_board import BOARD, action_axis, board_slots, board_units, character_at
from engine import ROLES, STAGES, action_order


def verify(folder):
    OUT.mkdir(parents=True, exist_ok=True)
    for path in REFERENCE.glob('*.py'):
        shutil.copyfile(path, folder / path.name)
    game = Game(folder, demo=True)
    if pygame.display.get_driver() == 'dummy':
        game.cursor = pygame.SYSTEM_CURSOR_ARROW
    tick = 1000

    def draw():
        game.update(tick)
        deadline = time.monotonic() + 8
        while game.reader:
            assert time.monotonic() < deadline, '加载超时'
            pygame.event.pump()
            game.update(tick)
            time.sleep(.01)
        game.draw()

    def capture(*names):
        rgb = pygame.image.frombytes(pygame.image.tobytes(game.canvas, 'RGB'), game.canvas.get_size(), 'RGB')
        for name in names:
            pygame.image.save(rgb, str(OUT / (name + '.png')))

    def frame(index, phase=.72):
        nonlocal tick
        tick = game.began + (index+1)*BEAT_MS + round(phase*BEAT_MS)
        draw()
        event = game.battle.events[index]
        turn, current, markers = action_axis(game)
        assert turn == event.round
        assert current == event
        assert [item.actor for item in markers if item.position == 1] == [event.actor]
        visible = game.action_frame()[2]
        units = board_units(game, visible)
        assert {item.actor for item in markers} == {actor for actor, unit in units.items() if unit.life > 0}
        assert all(0 <= item.position <= 1 for item in markers)
        return event

    def positions_on_axis():
        return {item.actor: item.position for item in action_axis(game)[2]}

    draw()
    positions = [*board_slots('ally'), *board_slots('enemy')]
    assert all(BOARD.contains(rect) for rect in positions)
    assert all(not rect.colliderect(other) for i, rect in enumerate(positions) for other in positions[i+1:])
    assert min(rect.top for rect in positions) > 135
    capture('open-board')
    # The initial student class is still incomplete, so capture authentic loading feedback.
    original = (folder / 'heroes.py').read_bytes()
    (folder / 'heroes.py').write_bytes((GAME / 'heroes.py').read_bytes())
    game.load_squad(); draw()
    assert game.scene == 'error'
    capture('class-start')
    (folder / 'heroes.py').write_bytes(original)

    for index in range(len(STAGES)):
        game.open_stage(index)
        game.load_squad(); draw()
        assert game.scene == 'ready', game.status
        _, current, markers = action_axis(game)
        assert current is None
        assert tuple(item.actor for item in markers) == action_order(game.team, game.stage.enemies)
        assert all(markers[i].position > markers[i+1].position for i in range(len(markers)-1))
        for hero in game.team:
            assert character_at(game, board_slots('ally')[hero.slot].center) == ('ally', hero.slot)
        for enemy in game.stage.enemies:
            assert character_at(game, board_slots('enemy')[enemy.slot].center) == ('enemy', enemy.slot)
        if index == 0:
            game.selected_slot = ('ally', game.team[0].slot); draw(); capture('ally-detail')
            game.selected_slot = None
            game.mouse_pos = board_slots('enemy')[game.stage.enemies[0].slot].center
            draw(); capture('enemy-hover')
            game.mouse_pos = (880, 510)
        if index == 5:
            game.selected_slot = ('enemy', game.stage.enemies[0].slot); draw(); capture('boss-ready')
            assert board_units(game, None)[-1].behavior == ('蓄力 → 雷震 → 普攻', '蓄力', '雷震')
            game.selected_slot = None
        if index >= 6:
            for enemy in game.stage.enemies:
                assert enemy.art in game.art
            focus = next(enemy for enemy in game.stage.enemies
                         if enemy.boss or enemy.pattern or enemy.heal_amount)
            game.selected_slot = ('enemy', focus.slot)
            draw()
            capture(f'stage{index+1:02}-ready')
            game.selected_slot = None
        game.start(); draw()
        if index == 1:
            hit = next(i for i, event in enumerate(game.battle.events) if event.actor == -1)
            frame(hit); capture('formation-impact')
        if index == 2:
            capture('action-axis-ready')
            opening = game.battle.events[0].actor
            start = positions_on_axis()[opening]
            tick = game.began + BEAT_MS//2
            draw()
            assert start < positions_on_axis()[opening] < 1
            frame(0, 0)
            capture('action-axis-arrive')
            assert positions_on_axis()[opening] == 1
            following = game.battle.events[1].actor
            queued = positions_on_axis()[following]
            frame(0, .85)
            assert queued < positions_on_axis()[following] < 1
            assert positions_on_axis()[opening] == 1
            frame(1, 0)
            capture('action-axis-reset')
            assert positions_on_axis()[opening] == 0
            assert positions_on_axis()[following] == 1
            second_round = next(i for i, event in enumerate(game.battle.events) if event.round == 2)
            ending = game.battle.events[second_round-1].actor
            frame(second_round, 0)
            assert positions_on_axis()[ending] == 0
            shot = next(i for i, event in enumerate(game.battle.events) if event.move == '瞄准射击')
            frame(shot); capture('battle', 'action-order')
            game.selected_slot = ('ally', game.team[game.battle.events[shot].actor].slot)
            draw(); capture('cooldown-inspect')
            game.selected_slot = None
            first_dead = next(i for i, event in enumerate(game.battle.events) if any(hp == 0 for hp in event.enemy_lives))
            falling = game.battle.events[first_dead]
            defeated = next(-1-i for i, hp in enumerate(falling.enemy_lives) if not hp)
            hit_tick = ceil(impact_time(falling.animation)*BEAT_MS)
            frame(first_dead, (hit_tick-1)/BEAT_MS)
            assert defeated in positions_on_axis()
            frame(first_dead, hit_tick/BEAT_MS)
            assert defeated not in positions_on_axis()
            capture('order-fallen')
        if index == 3:
            hits = [i for i, event in enumerate(game.battle.events) if event.actor == -1]
            frame(hits[1]); game.selected_slot = ('ally', 0); draw(); capture('iron-guard')
            game.selected_slot = None
        if index == 4:
            for move, name in [('炎爆术', 'magic'), ('寒冰箭', 'frost')]:
                hit = next(i for i, event in enumerate(game.battle.events) if event.move == move)
                frame(hit); capture(name)
        if index == 5:
            for move, name in [('蓄力', 'boss-charge'), ('雷震', 'boss-wave'), ('火焰波', 'fire-wave'), ('群体治疗', 'hero-heal')]:
                hit = next(i for i, event in enumerate(game.battle.events) if event.move == move)
                event = frame(hit)
                if move == '蓄力':
                    previous = game.battle.events[hit-1]
                    assert event.hp == previous.hp and event.enemy_lives == previous.enemy_lives
                if move == '雷震':
                    assert len(event.targets) == len(game.team)
                if move == '群体治疗':
                    game.selected_slot = ('ally', game.team[event.actor].slot); draw()
                capture(name)
                game.selected_slot = None
        if index >= 6:
            motion = ('spores', 'drum', 'lightning')[index-6]
            hit = next((i for i, event in enumerate(game.battle.events)
                        if event.actor < 0 and event.animation == motion), None)
            if hit is not None:
                frame(hit, .52 if motion == 'lightning' else .72)
                capture(f'stage{index+1:02}-skill')
        tick = game.began + (len(game.battle.events)+2)*BEAT_MS
        draw()
        assert game.scene == 'result' and game.battle.won, game.battle.reason
        assert positions_on_axis()[game.battle.events[-1].actor] == 0
        if index == 0:
            capture('result')
            stage = folder / 'stage01.py'
            source = stage.read_text()
            stage.write_text(source.replace('12, 7', '16, 5'))
            game.load_squad(); draw(); game.start(); draw()
            tick = game.began + (len(game.battle.events)+2)*BEAT_MS
            draw()
            assert game.battle.stars == 1 and game.battle.events[-1].round == 3
            capture('first-star')
            stage.write_text(source.replace('12, 7', '16, 7'))
            game.load_squad(); draw()
            assert game.scene == 'error' and game.slot_errors
            game.selected_slot = ('ally', 0); draw(); capture('slot-error')
            stage.write_text(source)

    game.open_map()
    draw()
    assert len(game.controls) == len(STAGES)+1
    assert all(rect.bottom <= game.canvas.get_height() for rect in game.controls.values())
    capture('expedition-map')
    game.back()
    game.open_codex()
    draw()
    assert all(role.art in game.art for role in ROLES.values())
    capture('expedition-codex')
    game.back()
    # A six-stage save opens the seventh stage and preserves every earlier result.
    game.progress_path.write_text('{"cleared":[0,1,2,3,4,5],"stars":[3,2,1,3,2,1]}')
    assert read_stars(game.progress_path) == [3,2,1,3,2,1,0,0,0]

    # Full roster still fits the same strip, and fallen cards remain addressable for inspection.
    game.open_stage(5)
    calls = ','.join(f'Hero({name!r},{name!r},{role.hp},{role.attack})'
                     for name, role in ROLES.items() if role.unlock <= 6)
    (folder / 'stage06.py').write_text('from heroes import Hero\ndef build_team():\n    return ['+calls+']\n')
    game.load_squad(); draw()
    assert len(action_axis(game)[2]) == 6 + len(game.stage.enemies)
    capture('full-party')
    # Exercise the maximum six-vs-six display without changing shipped stage data.
    names = ('守卫一号', '守卫二号', '守卫三号', '守卫四号', '守卫五号', '守卫六号')
    enemies = tuple(replace(game.stage.enemies[i % 2], slot=i, name=name) for i, name in enumerate(names))
    stage = replace(game.stage, enemies=enemies)
    with patch('play.STAGES', STAGES[:5] + (stage,) + STAGES[6:]):
        game.draw()
        markers = action_axis(game)[2]
        assert len(markers) == 12 and len({item.position for item in markers}) == 12
        capture('full-order-twelve')
    # Compare a first hunter shot with and without an explicit rear target.
    for named, key in ((False, 'arrow-default'), (True, 'arrow-named')):
        target = (
            '        for enemy in state["敌方"]:\n'
            '            if enemy and enemy.hp > 0 and enemy.name == "火种侍卫":\n'
            '                return {"动作": move, "目标": enemy.name}\n'
            if named else '')
        source = (            'from heroes import Hero\n'
            'class Hunter(Hero):\n'
            '    def choose_action(self, state):\n'
            '        move = "瞄准射击" if "瞄准射击" in state["可用技能"] else "普攻"\n'
            + target + '        return {"动作": move}\n'
            'def build_team():\n'
            '    guard = Hero("岩青","战士",24,4)\n'
            '    hunter = Hunter("阿岚","猎人",12,7)\n'
            '    priest = Hero("小满","牧师",14,3)\n'
            '    guard.equip("铁徽")\n'
            '    guard.equip("重击")\n'
            '    hunter.equip("短弓")\n'
            '    hunter.equip("瞄准射击")\n'
            '    priest.equip("治疗术")\n'
            '    priest.equip("群体治疗")\n'
            '    return [guard,None,None,hunter,None,priest]\n')
        (folder / 'stage06.py').write_text(source)
        game.open_stage(5); game.load_squad(); draw()
        assert game.scene == 'ready', game.status
        game.start(); draw()
        arrow = next(i for i, event in enumerate(game.battle.events) if event.actor == 1)
        event = frame(arrow)
        assert event.target == (-2 if named else -1)
        capture(key)
    game.close_reader()
    resumed = Game(folder)
    if pygame.display.get_driver() == 'dummy':
        resumed.cursor = pygame.SYSTEM_CURSOR_ARROW
    assert resumed.index == 6 and resumed.cleared == 6
    resumed.open_map()
    resumed.draw()
    for index in range(6, len(STAGES)):
        assert f'挑战 · {STAGES[index].title}' in resumed.controls
    resumed.activate(f'挑战 · {STAGES[-1].title}')
    assert resumed.index == len(STAGES) - 1
    assert read_stars(resumed.progress_path) == [3,2,1,3,2,1,0,0,0]
    print('九关加载、地图、图鉴、旧存档、行动轴、多敌人点击和 Boss 预告通过；显示驱动',
          pygame.display.get_driver())
    pygame.quit()


if __name__ == '__main__':
    with TemporaryDirectory() as tmp:
        verify(Path(tmp))
