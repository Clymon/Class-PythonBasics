"""用真实窗口点击每关，检查代码重读、存档与教师演示，并抓取教材配图。"""
import ast
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
GAME = ROOT/'course-design/exercise-bank/S11-雾岭小队'
TEACHER = ROOT/'course-design/teacher-resources/S11-雾岭小队'
OUT = ROOT/'.tmp/s11-party'
sys.path.insert(0,str(GAME))
from play import Game, BEAT_MS, pygame, read_stars, write_progress
from card_board import board_slots, board_units, character_at
from engine import ROLES, STAGES
from card_icons import badge_image


def verify(folder):
    for file in [GAME/'heroes.py', *GAME.glob('stage??.py')]:
        shutil.copy2(file,folder/file.name)
    g=Game(folder)
    assert pygame.display.get_driver() not in ('dummy','offscreen')
    tick=4500

    def draw():
        g.update(tick)
        deadline = time.monotonic()+7
        while g.reader is not None:
            assert time.monotonic() < deadline
            pygame.event.pump()
            g.draw()
            time.sleep(.008)
            g.update(tick)
        g.draw()

    def click(label):
        assert label in g.controls, (label, g.scene, list(g.controls))
        r=g.controls[label]
        x,y=r.center
        w,h=g.canvas.get_size()
        pos=g.fit.x+round(x*g.fit.w/w),g.fit.y+round(y*g.fit.h/h)
        g.input(pygame.event.Event(pygame.MOUSEBUTTONDOWN,pos=pos,button=1))
        draw()

    def screen_position(point):
        w,h = g.canvas.get_size()
        return g.fit.x+round(point[0]*g.fit.w/w),g.fit.y+round(point[1]*g.fit.h/h)

    def choose(side, slot):
        point = board_slots(side)[slot].center
        assert character_at(g,point)==(side,slot)
        g.input(pygame.event.Event(pygame.MOUSEBUTTONDOWN,pos=screen_position(point),button=1))
        g.input(pygame.event.Event(pygame.MOUSEMOTION,pos=screen_position((880,511))))
        draw()
        assert g.selected_slot==(side,slot)

    def hover(side,slot):
        point = board_slots(side)[slot].center
        g.input(pygame.event.Event(pygame.MOUSEMOTION,pos=screen_position(point)))
        draw()
        assert character_at(g,g.pointer)==(side,slot)

    def finish():
        nonlocal tick
        assert g.scene=='battle'
        tick += (len(g.battle.events)+2)*BEAT_MS
        draw()
        assert g.scene=='result'

    def verify_badges(rect, damage_type, profession):
        # Compare the opaque parts of the two emblems on the rendered card.
        for family,kind,x in (('attack',damage_type,rect.left+3),('profession',profession,rect.right-27)):
            emblem = badge_image(family,kind,24)
            for dx in range(24):
                for dy in range(24):
                    expected = emblem.get_at((dx,dy))
                    if expected.a==255:
                        actual = g.canvas.get_at((x+dx,rect.top+3+dy))
                        assert actual[:3]==expected[:3], (family,kind,dx,dy)

    def capture(filename):
        # The native macOS display can expose an unused alpha channel.
        rgb = pygame.image.frombytes(pygame.image.tobytes(g.canvas, 'RGB'), g.canvas.get_size(), 'RGB')
        pygame.image.save(rgb,str(OUT/(filename+'.png')))

    draw()
    ally, enemy = board_slots('ally'), board_slots('enemy')
    twelve = [*ally,*enemy]
    assert len(ally)==len(enemy)==6
    assert all(not r.colliderect(other) for i,r in enumerate(twelve) for other in twelve[i+1:])
    assert enemy[3].centery < enemy[0].centery < ally[0].centery < ally[3].centery
    for positions in (ally,enemy):
        assert positions[0].centerx < positions[1].centerx < positions[2].centerx
        assert all(positions[i].centerx==positions[i+3].centerx for i in range(3))
    assert g.scene=='unloaded' and not g.team and not g.reader and '出战' not in g.controls
    assert character_at(g,ally[0].center) is None
    choose('enemy',1)
    capture('preload-enemy')
    click('查看星级')
    assert g.selected_slot is None and g.show_goals
    click('加载队伍')
    assert g.index==0 and g.issue.file=='heroes.py' and g.issue.step==0
    capture('class-start')
    click('看一个写法')
    assert g.show_example
    click('收起提示')
    click('编队图鉴')
    capture('codex')
    click('返回当前关卡')
    click('关卡地图')
    assert len(g.controls)==len(STAGES)+1
    click('返回当前关卡')
    hero_file=folder/'heroes.py'
    stage_file=folder/'stage01.py'
    hero_file.write_text('class Hero:\n    pass\n')
    click('加载队伍')
    assert g.issue.file=='heroes.py' and g.issue.step==1
    definition = ('class Hero:\n'
                  '    def __init__(self, name, role, hp, attack):\n'
                  '        self.name = name\n        self.role = role\n'
                  '        hp = hp\n        self.attack = attack\n')
    hero_file.write_text(definition)
    click('加载队伍')
    assert g.issue.step==1 and 'hp' in g.status, g.status
    assert g.issue.line==5 and g.source_excerpt.strip()=='hp = hp'
    assert 'heroes.py  第 5 行' in g.log_entries[-1][1]
    assert '代码  hp = hp' in g.log_entries[-1][1] and '修改  ' in g.log_entries[-1][1]
    capture('class-fields')
    click('看一个写法')
    capture('class-fields-hint')
    click('收起提示')
    hero_file.write_text(definition.replace('        hp = hp','        self.hp = hp'))
    click('加载队伍')
    assert g.issue.step==2 and g.issue.file=='stage01.py', g.status

    def write_team(body):
        stage_file.write_text('from heroes import Hero\n\ndef build_team():\n    '+body+'\n')
    write_team('scout = Hero("阿岚", "猎人", 16, 5)\n    return [scout]')
    click('加载队伍')
    assert g.scene=='error' and g.issue.step==4 and 'choose_action' in g.status
    click('看一个写法')
    capture('action-hint')
    click('收起提示')
    correct_class = hero_file.read_text() + '\n    def choose_action(self, state):\n        return {"动作":"普攻"}\n'
    hero_file.write_text(correct_class.replace('return {"动作":"普攻"}','return 1'))
    click('加载队伍')
    assert g.scene=='error' and g.issue.step==4 and 'choose_action' in g.status
    hero_file.write_text(correct_class)
    click('加载队伍')
    assert g.scene=='ready' and g.team[0].hp==16 and g.team[0].attack==5
    capture('ready')
    choose('ally',0)
    capture('ally-detail')
    hover('enemy',1)
    capture('enemy-hover')
    choose('enemy',1)
    capture('enemy-detail')
    # Saving a different team has no effect on card inspection or on the next battle.
    write_team('scout = Hero("阿岚", "猎人", 12, 7)\n    return [scout]')
    choose('ally',0)
    assert g.team[0].attack==5
    click('出战')
    assert g.scene=='battle' and not g.controls
    finish()
    assert g.battle.won and g.battle.stars == 1 and g.cleared == 1
    assert g.battle.events[-1].round == 3 and g.battle.events[-1].enemy_hp == 0
    assert g.best_stars == [1] + [0]*(len(STAGES)-1) and len(g.battle.star_details)==3
    g.input(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_ESCAPE))
    draw()
    capture('first-star')
    click('完整战报')
    click('返回结算')
    write_team('scout = Hero("阿岚", "猎人", 16, 7)\n    return [scout]')
    click('加载队伍')
    assert g.issue.step==3 and '30' in g.status and '26' in g.status, g.status
    assert 0 in g.slot_errors and g.preview[0]['name']=='阿岚' and '出战' not in g.controls
    choose('ally',0)
    verify_badges(ally[0],'物理','猎人')
    capture('slot-error')
    capture('feedback')
    write_team('scout = Hero("阿岚", "法司", "7", 5)\n    return [scout]')
    click('加载队伍')
    label, report = g.log_entries[-1]
    assert '2 项问题' in label and "职业名 '法司'" in report and "hp 收到 '7'" in report
    assert report.count('stage01.py  第 4 行  阵位 [0]') == 2
    capture('multiple-config-errors')
    assert g.log_limit > 0
    g.input(pygame.event.Event(pygame.MOUSEMOTION,pos=screen_position((990,360))))
    g.input(pygame.event.Event(pygame.MOUSEWHEEL,y=-2,x=0))
    draw()
    assert g.log_offset > 0
    stage_file.write_text('def build_team(:\n')
    click('加载队伍')
    assert g.issue.file=='stage01.py' and g.issue.line==1 and not g.slot_errors and not g.preview
    for code, message in (
        ('return [Hero("火苗","法师",12,5)]', '第 3 关开放'),
        ('return [Hero("风","猎人",16,5),Hero("水","牧师",14,3)]', '最多派 1'),
        ('return [Hero]', '实例'),
        ('return [typo]', 'NameError'),
        ('raise SystemExit()', '退出'),
        ('while True: pass', '超过 4 秒'),
    ):
        write_team(code)
        click('加载队伍')
        assert g.scene=='error' and message in g.status, g.status
        if code.startswith('raise SystemExit'):
            assert g.issue.line == 4 and '代码  raise SystemExit()' in g.log_entries[-1][1]
        assert g.cleared==1 and '出战' not in g.controls
    shutil.copy2(TEACHER/'stage01.py',stage_file)
    click('加载队伍')
    assert g.scene=='ready' and g.team[0].attack==7 and not g.slot_errors
    assert any(msg == report for _, msg in g.log_entries) and g.log_offset == 0
    choose('ally',g.team[0].slot)
    capture('revised-instance')
    for i in range(6):
        assert g.index==i
        if i==2:
            click('加载队伍')
            assert g.scene=='error' and g.issue.file=='heroes.py' and 'equip' in g.status
            shutil.copy2(TEACHER/'heroes.py',hero_file)
        shutil.copy2(TEACHER/g.filename,folder/g.filename)
        click('加载队伍')
        assert g.scene=='ready'
        if i==1:
            capture('formation')
            choose('ally',4)
            capture('two-instances')
            # [0] stays available while its teammate is invalid.
            source=(folder/g.filename).read_text()
            (folder/g.filename).write_text(source.replace('"猎人", 12, 7','"猎人", 99, 7'))
            click('加载队伍')
            assert set(g.slot_errors)=={4}
            assert {row['slot'] for row in g.preview}=={0,4}
            choose('ally',0)
            choose('ally',4)
            capture('peer-error')
            (folder/g.filename).write_text(source)
            click('加载队伍')
            assert not g.issue and not g.slot_errors
        if i == 2:
            reference = (TEACHER/'heroes.py').read_text()
            decision = next(node for node in ast.walk(ast.parse(reference))
                            if isinstance(node,ast.FunctionDef) and node.name=='choose_action')
            lines = reference.splitlines()
            lines[decision.body[0].lineno-1:decision.end_lineno] = [
                '        if self.role == "猎人":',
                '            return {"动作":"瞄准射击"}',
                '        return {"动作":"普攻"}']
            hero_file.write_text('\n'.join(lines)+'\n')
            click('加载队伍')
            assert g.scene=='error' and g.issue.step==4 and '冷却' in g.status, g.status
            capture('cooldown-error')
            hero_file.write_text(reference)
            click('加载队伍')
        click('出战')
        if i==1:
            strike = next(k for k,e in enumerate(g.battle.events) if e.actor==-1)
            tick=g.began+(strike+1)*BEAT_MS+round(.70*BEAT_MS)
            draw()
            assert tuple(g.action_frame()[2].hp)==(12,12)
            capture('formation-impact')
        if i==2:
            tick=g.began+2*BEAT_MS+round(.65*BEAT_MS)
            draw()
            event = g.battle.events[g.position]
            assert event.move=='瞄准射击' and event.cooldowns[event.actor]['瞄准射击']==1
            choose('ally',g.team[event.actor].slot)
            capture('battle')
            capture('cooldown-inspect')
            skills = board_units(g,g.action_frame()[2])[event.actor].skills
            assert next(skill.label for skill in skills if skill.name=='瞄准射击') == 'CD 1'
            hunter_turns = [e for e in g.battle.events if e.actor == event.actor]
            assert hunter_turns[1].move != '瞄准射击' and hunter_turns[1].cooldowns[event.actor]['瞄准射击']==0
            assert hunter_turns[2].move == '瞄准射击'
        if i==3:
            strikes = [k for k,e in enumerate(g.battle.events) if e.actor == -1]
            tick = g.began+(strikes[1]+1)*BEAT_MS+round(.78*BEAT_MS)
            draw()
            choose('ally',0)
            assert g.action_frame()[2].hp[0] == 4
            capture('iron-guard')
        if i==4:
            frame = next(k for k,e in enumerate(g.battle.events) if e.move=='炎爆术')
            tick = g.began+(frame+1)*BEAT_MS+round(.67*BEAT_MS)
            draw()
            assert g.battle.events[g.position].damage_type=='法术' and '法抗' in g.battle.events[g.position].relation
            capture('magic')
            frost_frame = next(k for k,e in enumerate(g.battle.events) if e.move=='寒冰箭')
            tick = g.began+(frost_frame+1)*BEAT_MS+round(.75*BEAT_MS)
            draw()
            assert g.action_frame()[2].animation=='ice'
            capture('frost')
        if i==5:
            tick=g.began+3*BEAT_MS+220
            draw()
            capture('expedition')
            wave = next(k for k,e in enumerate(g.battle.events) if e.move=='火焰波')
            tick = g.began+(wave+1)*BEAT_MS+round(.78*BEAT_MS)
            draw()
            assert g.action_frame()[2].hp[0] == 23
            capture('fire-wave')
            heal_step = next(n for n,e in enumerate(g.battle.events) if e.move=='群体治疗')
            tick=g.began+(heal_step+1)*BEAT_MS+round(.75*BEAT_MS)
            draw()
            group = g.battle.events[heal_step]
            assert len(group.targets) >= 2
            previous = g.battle.events[heal_step-1]
            assert all(group.hp[t] > previous.hp[t] for t in group.targets)
            choose('ally',g.team[group.actor].slot)
            capture('hero-heal')
            priest = board_units(g,g.action_frame()[2])[group.actor]
            labels = {entry.name:entry.label for entry in priest.skills}
            assert labels['群体治疗']=='CD 2' and labels['治疗术']=='无伤员'
            single = next(e for e in g.battle.events[heal_step+1:] if e.actor==group.actor)
            assert single.move=='治疗术' and len(single.targets)==1
        finish()
        assert g.battle.won and g.cleared==i+1
        if i==0:
            assert g.battle.stars == g.best_stars[0] == 2
            capture('result')
            g.window=pygame.display.set_mode((1024,768),pygame.RESIZABLE)
            draw()
            click('关卡地图')
            assert len(g.controls)==len(STAGES)+1
            click('返回当前关卡')
            g.window=pygame.display.set_mode((1120,672),pygame.RESIZABLE)
            draw()
        if i<5:
            click('下一关')
            assert g.scene=='unloaded' and not g.team
    click('完整战报')
    last=g.scroll
    click('较早记录')
    assert g.scroll<last
    click('返回结算')
    # Revisit the final challenge with all six roles, using the same public student files.
    roles = [(name, role) for name, role in ROLES.items() if role.unlock <= 6]
    slots = ', '.join(f'Hero({name!r}, {name!r}, {role.hp}, {role.attack})' for name,role in roles)
    (folder/g.filename).write_text('from heroes import Hero\ndef build_team():\n    return ['+slots+']\n')
    click('加载队伍')
    assert g.scene=='ready' and [h.slot for h in g.team]==list(range(6))
    assert len(g.stage.enemies)>=2
    for hero in g.team:
        role = ROLES[hero.role]
        verify_badges(ally[hero.slot],role.damage_type,hero.role)
    for opponent in g.stage.enemies:
        verify_badges(board_slots('enemy')[opponent.slot],opponent.damage_type,opponent.role)
    capture('full-party')
    for h in g.team:
        choose('ally',h.slot)
    for enemy in g.stage.enemies:
        choose('enemy',enemy.slot)
    click('出战')
    second_enemy = next(k for k,e in enumerate(g.battle.events) if e.actor==-2 or e.target==-2)
    tick=g.began+(second_enemy+1)*BEAT_MS+round(.68*BEAT_MS)
    draw()
    assert len(g.battle.events[g.position].enemy_lives)==len(g.stage.enemies)
    capture('second-opponent')
    finish()
    click('完整战报')
    capture('multi-report')
    click('返回结算')
    (folder/g.filename).write_text(
        'from heroes import Hero\ndef build_team():\n'
        '    knight = Hero("银锤", "圣骑士", 15, 5)\n'
        '    rogue = Hero("夜刃", "盗贼", 17, 5)\n'
        '    knight.equip("审判")\n'
        '    rogue.equip("背刺")\n'
        '    return [knight, None, None, rogue, None, None]\n')
    click('加载队伍')
    verify_badges(ally[0],'法术','圣骑士')
    verify_badges(ally[3],'物理','盗贼')
    click('出战')
    for animation, attribute in (('judgement','法术'),('backstab','物理')):
        k,event = next((k,e) for k,e in enumerate(g.battle.events) if e.animation==animation)
        assert event.damage_type==attribute
        for phase in (.36,.65):
            tick=g.began+(k+1)*BEAT_MS+round(phase*BEAT_MS)
            draw()
            assert g.battle.events[g.position].animation==animation
    finish()
    # Compare the exact same hunter's first arrow against the two sides of the enemy formation.
    stage_text = (TEACHER/'stage06.py').read_text()
    stage_text = stage_text.replace('    return [guard', '    scout = Hero("阿岚", "猎人", 12, 7)\n    scout.equip("瞄准射击")\n    return [guard')
    (folder/g.filename).write_text(stage_text.replace('knight, None, medic]', 'knight, scout, medic]'))
    reference = (TEACHER/'heroes.py').read_text()
    decision = next(node for node in ast.walk(ast.parse(reference)) if isinstance(node, ast.FunctionDef) and node.name=='choose_action')
    for aimed in (False,True):
        lines = reference.splitlines()
        if aimed:
            lines[decision.body[0].lineno-1:decision.body[0].lineno-1] = [
                '        if self.role == "猎人" and "瞄准射击" in state["可用技能"]:',
                '            for enemy in state["敌方"]:',
                '                if enemy and enemy.hp > 0 and enemy.row == "后排":',
                '                    return {"动作":"瞄准射击","目标":enemy.name}']
        hero_file.write_text('\n'.join(lines)+'\n')
        click('加载队伍')
        assert g.scene == 'ready', g.status
        click('出战')
        k,arrow = next((k,e) for k,e in enumerate(g.battle.events) if e.move=='瞄准射击')
        assert arrow.target == (-2 if aimed else -1)
        tick=g.began+(k+1)*BEAT_MS+round(.73*BEAT_MS)
        draw()
        target_name = '火种侍卫' if aimed else '山巅领主'
        assert target_name in arrow.text
        capture('arrow-named' if aimed else 'arrow-default')
        finish()
    hero_file.write_text(hero_file.read_text().replace('"目标":enemy.name','"目标":"不存在的名字"'))
    click('加载队伍')
    assert g.scene=='error' and g.issue.file=='heroes.py' and g.issue.line and '不存在的名字' in g.status
    assert 4 in g.slot_errors and '"目标":"不存在的名字"' in g.source_excerpt
    hero_file.write_text(reference)
    click('关卡地图')
    assert len(g.controls)==len(STAGES)+1 and f"挑战 · {STAGES[6].title}" in g.controls
    click('重访 · 雾口报到')
    assert g.index==0
    for hp,attack,expect,best in ((8,6,3,3),(16,5,1,3),(20,1,0,3)):
        write_team(f'scout = Hero("阿岚", "猎人", {hp}, {attack})\n    return [scout]')
        click('加载队伍')
        assert g.scene=='ready', g.status
        click('出战')
        finish()
        assert g.battle.stars==expect and g.best_stars[0]==best
        assert read_stars(g.progress_path)[0]==best
        if expect==3:
            capture('three-stars')
    click('关卡地图')
    capture('star-map')
    reloaded=Game(folder)
    assert reloaded.cleared==6 and reloaded.best_stars==g.best_stars
    (folder/'old').mkdir()
    old = folder/'old'/'.远征进度.json'
    old.write_text('{"cleared":[0,1]}')
    migrated = Game(old.parent)
    assert migrated.cleared==2 and migrated.index==2 and migrated.best_stars==[1,1]+[0]*(len(STAGES)-2)
    merged = write_progress(old, [3,0,0,0,0,0])
    assert merged==read_stars(old)==[3,1]+[0]*(len(STAGES)-2)
    extended = [3,1,1,1,1,1,2,0,0]
    write_progress(old, extended)
    assert write_progress(old, [3,1,1,1,1,1]) == read_stars(old) == extended
    before = old.read_bytes()
    shutil.copy2(TEACHER/'heroes.py', old.parent/'heroes.py')
    (old.parent/'stage01.py').write_text(
        'from heroes import Hero\ndef build_team():\n    return [Hero("演示","猎人",8,6)]\n')
    g.close_reader()
    g=Game(old.parent,demo=True)
    draw()
    click('加载队伍')
    click('出战')
    finish()
    assert g.cleared==len(STAGES) and g.index==0 and g.best_stars[0]==3
    assert old.read_bytes()==before
    migrated.close_reader()
    reloaded.close_reader()
    g.close_reader()
    assert not (TEACHER/'.远征进度.json').exists()


if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    try:
        with TemporaryDirectory() as temp:
            verify(Path(temp))
        print('真实窗口通过六关，验证一至三星、低星重打、旧存档、小窗口点击和演示存档隔离。')
    finally:
        pygame.quit()
