"""按真实编队顺序布置职业卡，用一条战斗事件驱动出手、命中和血条。"""
from dataclasses import dataclass
from math import sin
import pygame

from battle_fx import HEALING, draw_effect, impact_time, pose
from engine import ROLES, SKILLS, hero_skills, attack_type, action_order, enemy_intent
from card_icons import draw_badges

BOARD = pygame.Rect(24, 143, 842, 360)
BRASS = '#bc9257'
LIGHT = '#fff0c4'
DARK = '#211e24'
DAMAGE_TINT = {'物理': '#edbf91', '法术': '#c5b9f3'}
ACTION = {'melee': '近战普攻', 'shield': '重击', 'slam': '压阵攻击', 'arrow': '射箭',
          'pierce': '瞄准射击', 'fire': '火球', 'staff': '惩击', 'heal': '治疗术',
          'judgement': '审判', 'backstab': '背刺', 'lightning': '引雷',
          'potion': '药剂投掷', 'drum': '鼓震', 'stars': '星光', 'spores': '荧粉', 'dive': '俯冲'}


def caption(game, value, center, size, color=LIGHT, width=None):
    font = game.font(size)
    value = str(value)
    if width and font.size(value)[0] > width:
        while value and font.size(value + '…')[0] > width:
            value = value[:-1]
        value += '…'
    glyph = font.render(value, True, color)
    game.canvas.blit(glyph, glyph.get_rect(center=center))


def bevel(surface, rect, fill, edge, radius=7):
    r = pygame.Rect(rect)
    points = [(r.left+radius,r.top),(r.right-1-radius,r.top),(r.right-1,r.top+radius),
              (r.right-1,r.bottom-1-radius),(r.right-1-radius,r.bottom-1),
              (r.left+radius,r.bottom-1),(r.left,r.bottom-1-radius),(r.left,r.top+radius)]
    pygame.draw.polygon(surface, fill, points)
    pygame.draw.polygon(surface, edge, points, 1)


def portrait(game, rect, art, fallen):
    key = ('portrait', art, rect.size, fallen)
    if key not in game.sprites:
        source = game.art[art]
        scale = max(rect.w/source.get_width(), rect.h/source.get_height())
        width = max(rect.w, round(source.get_width()*scale))
        height = max(rect.h, round(source.get_height()*scale))
        figure = pygame.transform.smoothscale(source,(width,height))
        tile = pygame.Surface(rect.size)
        tile.blit(figure,((rect.w-width)//2,(rect.h-height)//2))
        if fallen:
            tile = pygame.transform.grayscale(tile)
            tile.fill((148,148,148),special_flags=pygame.BLEND_RGB_MULT)
        game.sprites[key] = tile
    game.canvas.blit(game.sprites[key],rect)


def draw_portrait_card(game, rect, art, damage_type, role, *, name='', life=None,
                       maximum=None, fallen=False, highlighted=False):
    """Draw a noninteractive framed unit. HP is a live snapshot when provided."""
    r = pygame.Rect(rect)
    canvas = game.canvas
    if highlighted:
        bevel(canvas,r.inflate(8,8),'#e3a648','#fff5bd')
    bevel(canvas,r,'#4a392c','#e1c48d',max(3,min(8,r.w//12)))
    bezel = r.inflate(-6,-6)
    pygame.draw.rect(canvas,'#9e825a',bezel)
    pygame.draw.rect(canvas,'#241f21',bezel,2)
    face = r.inflate(-12,-12)
    footer_h = (23 if name else 0) + (18 if life is not None else 0)
    face.height = max(1,face.height-footer_h)
    portrait(game,face,art,fallen)
    if name:
        band = pygame.Rect(face.x,face.bottom,face.w,23)
        pygame.draw.rect(canvas,'#25242a',band)
        pygame.draw.line(canvas,BRASS,band.topleft,band.topright)
        caption(game,name,band.center,16,'#fff0ca',band.w-4)
    if life is not None:
        bar = pygame.Rect(face.left, r.bottom-23, face.w,17)
        pygame.draw.rect(canvas,'#3e3335',bar)
        ratio = min(1,max(0, life/max(1,maximum or life)))
        if ratio:
            fill = bar.copy()
            fill.w = max(1,round(fill.w*ratio))
            pygame.draw.rect(canvas,'#287151' if art not in ('dummy','enemy') else '#973e34',fill)
        caption(game,f'{life}/{maximum}' if maximum is not None else life,bar.center,13,'#ffffff')
    for corner, sx, sy in ((r.topleft,1,1),((r.right-1,r.top),-1,1),
                            ((r.left,r.bottom-1),1,-1),((r.right-1,r.bottom-1),-1,-1)):
        x,y = corner
        pygame.draw.polygon(canvas,'#e9ce92',[(x+sx*3,y+sy*9),(x+sx*9,y+sy*3),(x+sx*10,y+sy*3),
                                               (x+sx*4,y+sy*10)])

    draw_badges(canvas,r,damage_type,role)


def scenery(game):
    if 'board-background' not in game.sprites:
        surface = pygame.transform.smoothscale(game.background,BOARD.size)
        shade = pygame.Surface(BOARD.size,pygame.SRCALPHA)
        for y in range(BOARD.height):
            # Keep the floor behind the labels subdued.
            alpha = round(12+22*y/BOARD.h)
            pygame.draw.line(shade,(22,26,36,alpha),(0,y),(BOARD.w,y))
        surface.blit(shade,(0,0))
        pygame.draw.rect(surface,'#947950',surface.get_rect(),2)
        game.sprites['board-background'] = surface
    game.canvas.blit(game.sprites['board-background'],BOARD)


def board_slots(side):
    """槽位 0–2 为前排，3–5 为后排；双方前排靠近战场中线。"""
    rows = {'enemy': (234, 153), 'ally': (326, 407)}[side]
    return tuple(pygame.Rect(128 + (slot % 3)*244, rows[slot//3], 231, 78)
                 for slot in range(6))


def draw_row_label(game, side, rect, front):
    enemy = side == 'enemy'
    x, y = BOARD.x+15, rect.centery
    accent = '#ffb39a' if enemy else '#9ee4c9'
    label = pygame.Rect(x-3,y-27,79,54)
    bevel(game.canvas,label,'#352c32' if enemy else '#243537','#8b6561' if enemy else '#507f78')
    caption(game,'敌方' if enemy else '我方',(label.centerx,y-10),14,accent)
    caption(game,'前排' if front else '后排',(label.centerx,y+11),19,'#fff4d6')


def slot_back(game, rect, slot, enemy, empty):
    key = ('slot-back',rect.size,enemy)
    if key not in game.sprites:
        back = pygame.Surface(rect.size,pygame.SRCALPHA)
        pygame.draw.rect(back,(31,26,34,164) if enemy else (22,33,39,164),back.get_rect(),border_radius=5)
        pygame.draw.rect(back,(162,123,112,180) if enemy else (110,155,144,180),back.get_rect(),1,border_radius=5)
        game.sprites[key] = back
    game.canvas.blit(game.sprites[key],rect)
    if empty:
        caption(game,f'[{slot}]  空位',rect.center,16,'#cabeb4' if enemy else '#b4c9c2')


def unit_card(game, rect, unit, slot, life, enemy, active, targeted,selected):
    """Portrait, slot, and remaining HP stay legible even with twelve units."""
    canvas = game.canvas
    color = '#c08276' if enemy else '#74a995'
    outline = '#ffe3a0' if active else '#ffeac3' if targeted else color
    if selected:
        pygame.draw.rect(canvas,'#81cbe3',rect.inflate(6,6),2,border_radius=5)
    if active or targeted:
        pygame.draw.rect(canvas,outline,rect.inflate(4,4),2,border_radius=5)
    bevel(canvas,rect,'#30292e' if enemy else '#263438',outline,5)
    face = pygame.Rect(rect.left+4,rect.top+4,70,70)
    face_art(game,face,unit,type(life) is int and life<=0 and not unit.errors)
    pygame.draw.rect(canvas,'#ac8756',face,1)
    x, w = face.right+8, rect.right-face.right-15
    # Keep the slot marker at a fixed location on occupied and fallen cards.
    game.text(f'[{slot}]',x,rect.y+3,14,color)
    name_x = x+25
    game.text(unit.name,name_x,rect.y+2,17,'#ffe29b' if unit.boss else '#fff4db',rect.right-name_x-29)
    draw_badges(canvas,rect,unit.damage_type,unit.role)
    if unit.errors:
        draw_cross(game,(face.right-8,face.y+9))
        game.text('配置错误',x,rect.y+26,15,'#ffb7a6',w)
        game.text(unit.errors[0],x,rect.y+51,14,'#ffd2bb',w)
        return
    fallen = type(life) is int and life<=0
    skills = [entry for entry in unit.skills if entry.known]
    if not fallen and skills:
        for i, entry in enumerate(skills[:2]):
            top = rect.y + (28 if len(skills)==1 else 20 + i*16)
            game.text(entry.name, x, top, 14, LIGHT, w-51)
            game.text(entry.label, x+w-49, top, 14, entry.color, 50)
    else:
        label = '倒下' if fallen else (unit.role if enemy else '普攻 · 无冷却')
        game.text(label,x,rect.y+29,15,'#f2c2b4' if fallen else DAMAGE_TINT.get(unit.damage_type,BRASS),w)
    bar = pygame.Rect(x,rect.bottom-24,w,18)
    pygame.draw.rect(canvas,'#403c42',bar,border_radius=3)
    ratio = max(0,min(life/unit.maximum,1)) if type(unit.maximum) is int and unit.maximum>0 and type(life) is int else 0
    if ratio:
        fill = bar.copy()
        fill.w = max(1,round(bar.w*ratio))
        pygame.draw.rect(canvas,'#904539' if enemy else '#296747',fill,border_radius=3)
    caption(game,f'{life}/{unit.maximum}',bar.center,14,'#fffdf2')


@dataclass(frozen=True)
class SkillStatus:
    name: str
    label: str
    color: str
    known: bool
    cooldown: int


def skill_status(name, cooldown, remaining, *, known=True, lock='', needs_wound=False):
    if not known:
        label, color = lock, '#b7b4af'
    elif remaining:
        label, color = f'CD {remaining}', '#ffcb86'
    elif needs_wound:
        label, color = '无伤员', '#bdc7dc'
    else:
        label, color = '可用', '#a8eac4'
    return SkillStatus(name, label, color, known, cooldown)


@dataclass(frozen=True)
class BoardUnit:
    slot: int
    name: str
    art: str
    role: str
    kind: str
    damage_type: str
    maximum: object
    life: object
    attack: object
    physical_resist: object
    spell_resist: object
    skill: str = ''
    charm: str = ''
    errors: tuple = ()
    skills: tuple = ()
    weapon: str = ''
    item: str = ''
    behavior: tuple = ()
    target_rule: str = "编号最小的存活队员"
    boss: bool = False
    healing: int = 0


def board_units(game, snapshot):
    """Match the card on each physical slot to the current combat snapshot or invalid load preview."""
    units = {}
    for i, enemy in enumerate(game.stage.enemies):
        life = snapshot.enemy_lives[i] if snapshot else enemy.hp
        skills = ()
        if enemy.group_skill:
            remaining = snapshot.enemy_cooldowns[i].get(enemy.group_skill,0) if snapshot else 0
            skills = (skill_status(enemy.group_skill, SKILLS[enemy.group_skill].cooldown, remaining),)
        if enemy.heal_amount:
            wounded = snapshot and any(
                j != i and 0 < hp < ally.hp
                for j, (hp, ally) in enumerate(zip(snapshot.enemy_lives, game.stage.enemies))
            )
            skills = (skill_status('愈合孢粉', 0, 0, needs_wound=not wounded),)
        behavior = ()
        if len(enemy.pattern) > 1:
            event, _, _ = game.action_frame()
            turn = event.round if event else 1
            if event and game.scene == 'battle':
                order = action_order(game.team, game.stage.enemies)
                if order.index(event.actor) > order.index(-1-i):
                    turn += 1
            current_move = enemy_intent(enemy, turn)
            following_move = enemy_intent(enemy, turn+1)
            skills = (SkillStatus(current_move, '本次', '#f5cc91', True, 0),
                      SkillStatus(following_move, '下次', '#bcb0e5', True, 0))
            behavior = (' → '.join(enemy.pattern), current_move, following_move)
        elif enemy.pattern:
            skills = (SkillStatus(enemy.pattern[0], '随机', '#d9c3f6', True, 0),)
        target_rule = {'后排':'后排优先，空缺时攻击前排',
                       '随机':'从存活队员中随机选择一人'}.get(enemy.target_row,'编号最小的存活队员')
        units[-1-i] = BoardUnit(enemy.slot,enemy.name,enemy.art,enemy.role,enemy.kind,enemy.damage_type,
                                enemy.hp,life,enemy.attack,enemy.physical_resist,enemy.spell_resist,
                                enemy.normal_move or ACTION.get(enemy.animation,enemy.animation),
                                skills=skills, behavior=behavior,
                                target_rule=target_rule, boss=enemy.boss, healing=enemy.heal_amount)
    if game.scene == 'error':
        for i,row in enumerate(game.preview):
            name = str(row.get('role') or '未知职业')
            role = ROLES.get(name)
            slot = row['slot']
            hp = row.get('hp')
            skill = str(row.get('skill') or '')
            units[i] = BoardUnit(slot,str(row.get('name') or '未命名'),role.art if role else '',name,
                                 role.kind if role else '未知',attack_type(name,skill) if role else '未知',
                                 hp,hp,row.get('attack'),role.physical_resist if role else None,
                                 role.spell_resist if role else None,skill,str(row.get('charm') or ''),
                                 tuple(game.slot_errors.get(slot,())))
    else:
        wounded = bool(snapshot and any(0 < life < hero.hp for life,hero in zip(snapshot.hp,game.team)))
        for i, hero in enumerate(game.team):
            role = ROLES[hero.role]
            life = snapshot.hp[i] if snapshot else hero.hp
            known = hero_skills(hero,game.index)
            remaining = snapshot.cooldowns[i] if snapshot else {}
            skills = []
            for name, spec in SKILLS.items():
                if spec.role != hero.role:
                    continue
                lock = f'第 {spec.unlock} 关开放' if game.index+1 < spec.unlock else '待装备'
                skills.append(skill_status(name, spec.cooldown, remaining.get(name,0), known=name in known,
                                           lock=lock, needs_wound=spec.healing and not wounded))
            attribute = attack_type(hero.role, hero.skill if not remaining.get(hero.skill) else '')
            if snapshot and snapshot.actor==i and snapshot.damage_type in DAMAGE_TINT:
                attribute = snapshot.damage_type
            gear = hero.gear or ()
            item = '治疗药水' if '治疗药水' in gear else ''
            if item and snapshot and not snapshot.items[i]:
                item = '药水已用'
            units[i] = BoardUnit(hero.slot,hero.name,role.art,hero.role,role.kind,attribute,
                                 hero.hp,life,hero.attack,role.physical_resist,role.spell_resist,
                                 hero.skill,hero.charm,skills=tuple(skills),
                                 weapon='短弓' if '短弓' in gear else '',item=item)
    return units

def animated_rect(key,positions,event,progress):
    rect = positions[key].copy()
    if event is None:
        return rect
    if event.actor==key:
        source, target = positions[event.actor], positions[event.target]
        origin, dest = (source.x+39,source.centery), (target.x+39,target.centery)
        dx,dy = pose(event.animation,progress,origin,dest)
        offset = pygame.Vector2(dx,dy)
        if offset.length_squared()>25**2:
            offset.scale_to_length(25)
        rect.move_ip(round(offset.x),round(offset.y))
    if key in event.targets and event.animation not in HEALING and event.animation != 'charge' and impact_time(event.animation)<=progress<.78:
        rect.x += round(sin((progress-impact_time(event.animation))*53)*3)
    return rect


def character_at(game, pos):
    if game.scene not in ('unloaded','ready','reading','error','battle','result') or not BOARD.collidepoint(pos):
        return None
    event,progress,snapshot = game.action_frame()
    if game.scene!='battle':
        event = None
    units = board_units(game,snapshot)
    formations = {side:board_slots(side) for side in ('enemy','ally')}
    positions = {i:formations['enemy' if i<0 else 'ally'][unit.slot] for i,unit in units.items()}
    # The active card is painted last and can briefly overlap a lower card.
    order = sorted(units, key=lambda i: event is not None and event.actor==i,reverse=True)
    for i in order:
        if animated_rect(i,positions,event,progress).collidepoint(pos):
            return ('enemy' if i<0 else 'ally',units[i].slot)
    return None


def selected_unit(game,key):
    if key is None:
        return None
    _,_,snapshot = game.action_frame()
    return next((unit for i,unit in board_units(game,snapshot).items()
                 if (i<0)==(key[0]=='enemy') and unit.slot==key[1]),None)


def value_text(value):
    if value is None:
        return '未提供'
    if isinstance(value,str):
        return repr(value)
    return str(value)


def face_art(game,rect,unit,fallen=False):
    if unit.art in game.art:
        portrait(game,rect,unit.art,fallen)
    else:
        bevel(game.canvas,rect,'#3d313a','#856a68',4)
        caption(game,'?',rect.center,30,'#e6a49a')


def draw_cross(game,center):
    pygame.draw.circle(game.canvas,'#6b252c',center,12)
    pygame.draw.circle(game.canvas,'#ffb3a0',center,12,1)
    cx,cy = center
    for direction in (-1,1):
        pygame.draw.line(game.canvas,'#fff0dd',(cx-5,cy-direction*5),(cx+5,cy+direction*5),3)


def draw_board(game):
    canvas = game.canvas
    old_clip = canvas.get_clip()
    canvas.set_clip(BOARD)
    scenery(game)
    event, progress, snapshot = game.action_frame()
    playing = game.scene == 'battle' and event is not None

    units = board_units(game,snapshot)
    positions = {}
    for side in ('enemy','ally'):
        enemy = side=='enemy'
        formation = board_slots(side)
        occupants = {unit.slot:key for key,unit in units.items() if (key<0)==enemy}
        for slot, r in enumerate(formation):
            if slot%3==0:
                draw_row_label(game,side,r,slot<3)
            slot_back(game,r,slot,enemy,slot not in occupants)
            if slot in occupants:
                positions[occupants[slot]] = r
    pygame.draw.line(canvas,'#a89976',(BOARD.x+15,317),(BOARD.right-13,317),1)
    order = list(units)
    if playing:
        # Effects are aimed at the painted figure and leave the card's HP and number visible.
        source_rect = positions[event.actor]
        origin = (source_rect.x+39,source_rect.centery)
        order.remove(event.actor)
        order.append(event.actor)
    for key in order:
        unit = units[key]
        r = animated_rect(key,positions,event if playing else None,progress)
        active = playing and event.actor==key
        target = playing and event.animation != 'charge' and key in event.targets and progress>=impact_time(event.animation)
        selected = getattr(game,'selected_slot',None)==('enemy' if key<0 else 'ally',unit.slot)
        unit_card(game,r,unit,unit.slot,unit.life,key<0,active,target,selected)
    if playing:
        previous = game.battle.events[game.position-1] if game.position else None
        for key in event.targets:
            target_rect = positions[key]
            draw_effect(canvas,event,progress,origin,(target_rect.x+39,target_rect.centery))
            if progress < impact_time(event.animation):
                continue
            if previous is None:
                before = units[key].maximum
            elif key<0:
                before = previous.enemy_lives[-1-key]
            else:
                before = previous.hp[key]
            delta = units[key].life-before
            if delta:
                label = f'{delta:+d}'
                tag = pygame.Rect(0,0,game.font(21).size(label)[0]+16,28)
                tag.midbottom = (target_rect.left+39,target_rect.bottom-5)
                healing = delta>0
                bevel(canvas,tag,'#22483d' if healing else '#532e2a','#b3f0c8' if healing else '#f5bb8f',4)
                caption(game,label,tag.center,21,'#bbffd1' if healing else '#ffe0a6')
    canvas.set_clip(old_clip)



@dataclass(frozen=True)
class ActionPortrait:
    actor: int
    unit: BoardUnit
    position: float


def cycle_positions(order, actor, progress):
    pivot = order.index(actor)
    cycle = order[pivot:] + order[:pivot]
    spacing = max(1, len(cycle)-1)
    return {unit: 1.0 if distance == 0 else 1-(distance-progress)/spacing
            for distance, unit in enumerate(cycle)}


def action_axis(game):
    """Use the animation clock and visible health to place each living actor."""
    event, progress, snapshot = game.action_frame()
    order = action_order(game.team, game.stage.enemies)
    units = board_units(game, snapshot)
    living = tuple(actor for actor in order if units[actor].life > 0)
    current = event if game.scene == 'battle' else None

    if current:
        positions = cycle_positions(living, current.actor, progress)
        if snapshot is current:
            previous = game.battle.events[game.position-1] if game.position else None
            before = (tuple(actor for actor in order if (
                previous.hp[actor] if actor >= 0 else previous.enemy_lives[-1-actor]
            ) > 0) if previous else order)
            if before != living:
                hit = impact_time(current.animation)
                blend = (progress-hit)/(1-hit)
                old_positions = cycle_positions(before, current.actor, progress)
                for actor in positions:
                    positions[actor] = old_positions[actor] + (positions[actor]-old_positions[actor])*blend
    else:
        idle = living
        if game.scene == 'result' and event and event.actor in living:
            pivot = living.index(event.actor)+1
            idle = living[pivot:] + living[:pivot]
        positions = {actor: 1-(rank+1)/len(idle) for rank, actor in enumerate(idle)}
        if game.scene == 'battle' and idle:
            arrival = cycle_positions(idle, idle[0], 0)
            for actor in idle:
                positions[actor] += (arrival[actor]-positions[actor])*progress

    return (event.round if event else 1), current, tuple(
        ActionPortrait(actor, units[actor], positions[actor]) for actor in living
    )


def draw_action_axis(game):
    turn, event, markers = action_axis(game)
    title = f'行动轴 · 第 {turn} 回合'
    if event:
        actor = next(marker for marker in markers if marker.actor == event.actor)
        title += f'    {actor.unit.name} · {event.move}'
    elif game.scene == 'result':
        title += '    战斗结束'
    elif not game.team:
        title += '    加载队伍后显示我方头像'
    elif game.scene == 'ready':
        title += '    头像抵达右端时出手'
    game.text(title, 26, 80, 16, '#e7dfc8', 630)
    game.text('我方', 686, 80, 15, '#9ee4c9')
    game.text('敌方', 735, 80, 15, '#ffb39a')
    game.text('出手', 790, 80, 15, '#ffe4a0')

    canvas = game.canvas
    left, right, y = 42, 842, 123
    pygame.draw.line(canvas, '#716452', (left, y), (right, y), 2)
    for fraction in (.25, .5, .75):
        x = left + round((right-left)*fraction)
        pygame.draw.line(canvas, '#716452', (x, y-4), (x, y+4))
    pygame.draw.circle(canvas, '#9e927e', (left, y), 4)
    pygame.draw.circle(canvas, '#dfb46c', (right, y), 6, 2)
    pygame.draw.polygon(canvas, '#dfb46c', [(860,y), (851,y-5), (851,y+5)])

    for marker in sorted(markers, key=lambda marker: event is not None and marker.actor == event.actor):
        active = event is not None and marker.actor == event.actor
        color = '#ffe4a0' if active else '#71c5a6' if marker.actor >= 0 else '#dc8a77'
        x = left + round((right-left)*marker.position)
        if not active:
            x = min(x, right-1)
        size = 34 if active else 28
        rect = pygame.Rect(0, 0, size, size)
        rect.center = x, y-18 if active else y+3
        if active:
            pygame.draw.line(canvas, color, (x, rect.bottom-1), (x, y), 2)
        bevel(canvas, rect, '#251f24', color, 4)
        face_art(game, rect.inflate(-6,-6), marker.unit)
        pygame.draw.rect(canvas, color, rect, 2, border_radius=4)


def draw_hover(game,key):
    unit = selected_unit(game,key)
    if not unit:
        return
    x,y = game.pointer
    rect = pygame.Rect(x+14,y+17,304,143)
    if rect.right>BOARD.right:
        rect.right = x-12
    if rect.bottom>BOARD.bottom:
        rect.bottom = y-10
    rect.clamp_ip(BOARD.inflate(-6,-6))
    bevel(game.canvas,rect,'#27232d','#cdae76',6)
    draw_badges(game.canvas,rect,unit.damage_type,unit.role)
    left,top = rect.x+13,rect.y+6
    game.text(unit.name,rect.x+38,top,19,LIGHT,rect.w-76)
    game.text(f'{unit.role}  ·  {unit.kind}  ·  {unit.damage_type}攻击',left,top+28,16,'#ddd2be',rect.w-26)
    game.text(f'生命 {value_text(unit.life)}/{value_text(unit.maximum)}     攻击 {value_text(unit.attack)}',
              left,top+54,16,'#e2ece2',rect.w-26)
    game.text(f'物抗 {value_text(unit.physical_resist)}     法抗 {value_text(unit.spell_resist)}',left,top+80,16,'#e2ece2',rect.w-26)
    if unit.errors:
        game.text(f'{len(unit.errors)} 项配置错误，点击查看原因',left,top+108,15,'#ffaea1',rect.w-26)
    else:
        game.text('点击查看技能与属性' if unit.skills else '点击查看详细属性',
                  left,top+108,15,'#bfcfc7',rect.w-26)


def wrapped(font,text,width):
    lines = []
    line = ''
    for ch in text:
        if ch=='\n' or (line and font.size(line+ch)[0]>width):
            lines.append(line)
            line = ''
        if ch!='\n':
            line += ch
    if line:
        lines.append(line)
    return lines


def draw_details(game,key):
    unit = selected_unit(game,key)
    if not unit:
        return
    rect = pygame.Rect(24,515,842,236)
    enemy = key[0]=='enemy'
    edge = '#c48378' if enemy else '#80b39f'
    bevel(game.canvas,rect,'#29272f',edge,6)
    face = pygame.Rect(39,551,114,111 if unit.errors else 132)
    fallen = type(unit.life) is int and unit.life==0 and not unit.errors
    face_art(game,face,unit,fallen)
    pygame.draw.rect(game.canvas,'#ac8a5d',face,1)
    camp = '敌方' if enemy else '我方'
    rank = '前排' if unit.slot<3 else '后排'
    draw_badges(game.canvas,rect,unit.damage_type,unit.role,size=26)
    game.text(f'{camp} {rank} [{unit.slot}]',61,522,15,edge)
    game.text(unit.name,169,531,25,'#ffe29b' if unit.boss else LIGHT,190)
    role = ROLES.get(unit.role)
    game.text(f'{unit.role} · {unit.kind} · {unit.damage_type}攻击',169,570,16,'#d5c9b8',196)
    game.text('当前 .hp / 上限 .max_hp' if not enemy else '当前生命 / 上限',169,610,14,'#adc2b7')
    game.text(f'{value_text(unit.life)} / {value_text(unit.maximum)}',169,632,21,'#d8f2de',188)
    attack_label = '攻击  ' if enemy else '攻击 .attack  '
    game.text(attack_label+value_text(unit.attack),169,662,17,LIGHT,185)
    game.text(f'物抗 {value_text(unit.physical_resist)}    法抗 {value_text(unit.spell_resist)}',169,694,16,'#d6cdc3',194)
    if unit.errors:
        draw_cross(game,(face.right-9,face.top+9))
        game.text('技能  '+(unit.skill or '未装备'),39,675,15,'#c7c5b8',123)
        game.text('饰品  '+(unit.charm or '未佩戴'),39,704,15,'#c7c5b8',123)
        if role and type(unit.maximum) is int and type(unit.attack) is int:
            game.text(f'配点 {unit.maximum}+2×{unit.attack} = {unit.maximum+2*unit.attack}/{role.budget}',169,723,14,'#f4d29d',190)
    elif fallen and enemy:
        game.text('已倒下',39,698,17,'#edb4a6')
    pygame.draw.line(game.canvas,'#585157',(368,530),(368,733))
    x = 387
    if unit.errors:
        game.text(f'配置错误  ·  {len(unit.errors)} 项',x,527,19,'#ffb4a6')
        lines = []
        for i,problem in enumerate(unit.errors,1):
            lines.extend(wrapped(game.font(16),f'{i}. {problem}',450))
        visible = 6
        scroll = min(max(0,getattr(game,'detail_scroll',0)),max(0,len(lines)-visible))
        game.detail_scroll = scroll
        for i,line in enumerate(lines[scroll:scroll+visible]):
            game.text(line,x,561+i*24,16,'#f3dfcf')
        if len(lines)>visible:
            game.text(f'滚轮翻阅   {scroll+1}–{min(len(lines),scroll+visible)} / {len(lines)} 行',x,719,14,'#c6b7a8')
        return
    if unit.behavior:
        cycle, current_move, following_move = unit.behavior
        rows = [('首领行动' if unit.boss else '行动循环', cycle),
                ('本次行动', current_move), ('下次行动', following_move)]
        if '蓄力' in cycle:
            rows.append(('蓄力', '准备群攻，本次无伤害'))
        for i, (label, value) in enumerate(rows):
            game.text(label, x, 533+i*38, 16, '#c7b3e1')
            game.text(value, x+100, 532+i*38, 17, LIGHT, 353)
        game.text('普攻目标  '+unit.target_rule,x,706,15,'#c7c5b8',451)
        return
    if enemy:
        rows = [('首领攻击' if unit.boss else '普通攻击',unit.skill+' · '+unit.damage_type),('攻击目标',unit.target_rule)]
        if unit.healing:
            rows.append(('愈合孢粉', f'为另一名存活伤员回复最多 {unit.healing} 点生命'))
            rows.append(('治疗目标', '优先治疗剩余生命比例最低的同伴'))
        elif unit.skills and unit.skills[0].name in SKILLS:
            skill = unit.skills[0]
            spec = SKILLS[skill.name]
            rows.append((skill.name, f'{skill.label}  ·  冷却 {skill.cooldown} 回合'))
            rows.append(('技能效果', spec.description))
        for i,(label,value) in enumerate(rows):
            y=533+i*38
            game.text(label,x,y,16,'#b5c8bc')
            if label == '技能效果':
                game.wrap(value,x+100,y-1,353,17,LIGHT,2)
            else:
                game.text(value,x+100,y-1,17,LIGHT,353)
        if unit.skills and unit.skills[0].name in SKILLS:
            game.text('技能不可用时改用普通攻击。',x,706,15,'#c7c5b8')
        if unit.healing:
            game.text('没有可治疗的同伴时使用孢粉弹。',x,706,15,'#c7c5b8')
        if unit.boss and unit.target_rule.startswith('从存活'):
            game.text('相同编队与行动会复现相同的落雷顺序。',x,706,15,'#c7c5b8')
        return

    game.text('饰品  '+(unit.charm or '无'),39,690,15,'#c7c5b8',123)
    game.text('武器  '+(unit.weapon or '无'),39,715,15,'#c7c5b8',123)
    if fallen:
        game.text('已倒下',288,610,14,'#edb4a6')
    if role and type(unit.maximum) is int and type(unit.attack) is int:
        game.text(f'配点 {unit.maximum}+2×{unit.attack} = {unit.maximum+2*unit.attack}/{role.budget}',
                  169,723,14,'#f4d29d',190)
    game.text('职业技能',x,530,20,LIGHT)
    game.text('普攻无冷却',x+310,535,15,'#b5c8bc')
    pitch = 51 if len(unit.skills) <= 2 else 41
    for i, entry in enumerate(unit.skills):
        y = 555+i*pitch
        game.text(entry.name,x,y,18,LIGHT,155)
        game.text(entry.label,x+152,y,16,entry.color,156)
        game.text(f'冷却 {entry.cooldown} 回合',x+310,y,15,'#d4c2ab')
        game.text(SKILLS[entry.name].description,x,y+24,14,'#bebbb0',451)
    game.rule(x,686,448,'#585157')
    game.text('随身物品  '+(unit.item or '无'),x,695,16,'#d2c4b2')
    game.text('CD 1：下次行动先用普攻或其他技能。',x,720,15,'#d2c4b2')
