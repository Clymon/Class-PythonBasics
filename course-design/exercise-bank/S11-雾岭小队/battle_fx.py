"""以一次战斗事件的局部时间播放动作。坐标使用角色素材未位移的中心。"""
from math import cos, pi, sin, tau
import pygame

V = pygame.Vector2
HIT = 0.58
CONTACT = {'melee', 'shield', 'slam', 'backstab'}
HEALING = frozenset({'heal', 'spores', 'rhythm'})


def impact_time(animation):
    """血量、伤害数字与弹道到达目标共用这一时刻。"""
    return HIT


def ramp(t, start, end):
    return min(1.0, max(0.0, (t-start)/(end-start)))


def smooth(t):
    return t*t*(3-2*t)


def pose(animation, progress, origin, dest):
    start, end = V(origin), V(dest)
    d = end - start
    direction = d.normalize() if d.length_squared() else V(0,-1)
    if animation in CONTACT:
        # Stop at the other sprite's near edge; prepare, approach, hit, recover.
        travel = max(0, d.length() - (98 if animation == 'slam' else 76))
        shift = direction * travel * smooth(ramp(progress, .13, HIT))
        shift *= 1 - smooth(ramp(progress, HIT+.035, .94))
        windup = sin(pi*ramp(progress, 0, .17))
        leap = sin(pi*ramp(progress, .14, HIT))
        shift -= direction*(9*windup)
        return round(shift.x), round(shift.y - (12 if animation == 'slam' else 6)*leap)
    recoil = sin(pi*ramp(progress, .11, .29))
    cast = sin(pi*ramp(progress, .02, .54))
    if animation in ('arrow', 'pierce'):
        return round(-direction.x*7*recoil), round(-direction.y*7*recoil)
    return 0, round(-5*cast)


def pt(v):
    return round(v.x), round(v.y)


def stroke(surface, points, color, width):
    pygame.draw.lines(surface, color, False, [pt(p) for p in points], width)


def poly(surface, points, color):
    pygame.draw.polygon(surface, color, [pt(p) for p in points])


def shell(surface, p, radius, outer, inner):
    pygame.draw.circle(surface, outer, pt(p), max(1, round(radius)))
    pygame.draw.circle(surface, inner, pt(p), max(1, round(radius*.66)))


def star(surface, center, radius, color):
    points = [center + V(cos(i*pi/4), sin(i*pi/4)) * radius * (.24 if i%2 else 1)
              for i in range(8)]
    poly(surface, points, color)


def sparks(surface, where, t, light, dark, count=7):
    for i in range(count):
        angle = (i+.15)*tau/count
        v = V(cos(angle), sin(angle))
        end = where + v*(12+30*t)
        line = [end-v*(10*(1-t)+3), end]
        stroke(surface, line, dark, 4)
        stroke(surface, line, light, 2)


def impact(surface, where, kind, t):
    if kind in ('melee','shield','slam'):
        sparks(surface, where, t, '#ffdf98', '#9d5033', 7 if kind != 'slam' else 11)
        if kind == 'slam':
            floor = where + V(0, 38)
            radius = round(8+44*t)
            pygame.draw.ellipse(surface, '#f2cca0', (*pt(floor-V(radius,6)), 2*radius, 12), 3)
    elif kind in ('arrow','pierce','staff'):
        sparks(surface, where, t, '#b2ffff' if kind == 'pierce' else '#ffe789', '#4a6573', 5)
    elif kind == 'fire':
        for i in range(7):
            angle = i*tau/7
            p = where + V(cos(angle), sin(angle))*(4+26*t) + V(0,-12*t)
            shell(surface, p, 3 + (1-t)*9, '#d35122', '#ffdf64')
    elif kind == 'ice':
        for i in range(6):
            ray = V(cos(i*tau/6),sin(i*tau/6))
            side = V(-ray.y,ray.x)
            center = where + ray*(7+20*t)
            poly(surface,[center+ray*9,center+side*3,center-ray*7,center-side*3],'#b4f3ff')
    elif kind == 'judgement':
        halo = round(23+18*t)
        pygame.draw.circle(surface,'#ffd066',pt(where),halo,3)
        star(surface,where,25*(1-t)+4,'#fff5bd')
    elif kind == 'backstab':
        for shift in (-9,6):
            center = where+V(shift,0)
            stroke(surface,[center+V(-12,14),center+V(14,-15)],'#8266af',5)
            stroke(surface,[center+V(-11,12),center+V(12,-12)],'#f8ddff',2)
    elif kind == 'heal':
        for i in range(3):
            p = where + V((i-1)*16, -10-22*t-9*(i%2))
            size = 4+round(3*(1-t))
            stroke(surface,[p-V(size,0),p+V(size,0)],'#1c6048',5)
            stroke(surface,[p-V(0,size),p+V(0,size)],'#1c6048',5)
            stroke(surface,[p-V(size,0),p+V(size,0)],'#c5ffc3',3)
            stroke(surface,[p-V(0,size),p+V(0,size)],'#c5ffc3',3)
    elif kind == 'lightning':
        sparks(surface, where, t, '#e6d8fe', '#61429b', 9)
        pygame.draw.circle(surface, '#d2c4f8', pt(where), round(12+24*t), 2)
    elif kind in ('potion', 'spores'):
        colors = ('#5e8127', '#d3f193') if kind == 'potion' else ('#499263', '#b9ffd0')
        for i in range(6):
            angle = i*tau/6
            dot = where + V(cos(angle),sin(angle))*(7+23*t) - V(0,10*t)
            shell(surface, dot, 3+4*(1-t), *colors)
    elif kind in ('drum', 'rhythm'):
        color = '#efba72' if kind == 'drum' else '#a9edbe'
        for offset in (0, 13):
            ring = pygame.Rect(0, 0, round(28+39*t+offset), round(15+14*t))
            ring.midtop = pt(where+V(0,11-7*t))
            pygame.draw.ellipse(surface, color, ring, 3)
    elif kind == 'stars':
        for i in range(5):
            angle = i*tau/5 + t
            star(surface,where + V(cos(angle),sin(angle))*(6+32*t),6+5*(1-t),'#eee2ff')
    elif kind == 'starlight':
        star(surface, where, 27*(1-t)+3, '#fff1cf')
        sparks(surface, where, t, '#efe2ff', '#917bb8', 5)
    elif kind == 'dive':
        sparks(surface, where, t, '#dfedf2', '#56687f', 7)


def arrow(surface, p, d, kind):
    side = V(-d.y,d.x)
    tail = p-d*41
    if kind == 'pierce':
        # A tapered wake keeps a piercing arrow recognisable against light scenery.
        poly(surface,[p-d*9,tail+side*7,tail-d*32,tail-side*7],'#248e99')
        stroke(surface,[tail-d*25,p], '#a9f5ed',3)
    stroke(surface,[tail,p-d*5], '#482f20',5)
    stroke(surface,[tail,p-d*5], '#e9bf76',2)
    poly(surface,[p,p-d*12+side*5,p-d*9,p-d*12-side*5], '#dcf6ee')
    for offset in (1,-1):
        poly(surface,[tail+d*9,tail+d*2+side*(6*offset),tail-d*6+side*(6*offset),tail],'#ba6340')


def fireball(surface, p, d, progress):
    side = V(-d.y,d.x)
    for i in range(3):
        lateral = (i-1)*6
        tip = p + side*lateral
        tail = tip-d*(27+i*6+sin(progress*13+i)*4)
        poly(surface,[tip+side*8, tail+side*lateral*.8,tip-side*8], '#f37b21')
    shell(surface,p,14,'#e7561d','#ffcb49')
    pygame.draw.circle(surface,'#fff5af',pt(p+d*3),5)


def judgement(surface, point, direction):
    side = V(-direction.y,direction.x)
    stroke(surface,[point-direction*32,point+direction*5],'#a66923',7)
    stroke(surface,[point-direction*28,point+direction*6],'#ffdf8b',3)
    poly(surface,[point-direction*4-side*12,point+direction*8-side*12,
                  point+direction*8+side*12,point-direction*4+side*12],'#ffd15c')
    star(surface,point+direction*4,9,'#fff7ca')


def healing_stream(surface, a, b, u):
    # Self-healing makes a visible loop instead of a zero-length beam.
    def at(t):
        arc = V(24 if a.distance_squared_to(b)<1 else 0, -48)*sin(pi*t)
        return a.lerp(b,t) + arc
    points = [at(max(0,u-.34*(1-i/13))) for i in range(14)]
    stroke(surface,points,'#2d8268',6)
    stroke(surface,points,'#c2ffb6',2)
    star(surface,points[-1],9,'#f3ffd5')


def close_attack(surface, kind, source, contact, progress):
    axis = (contact-source).normalize() if contact!=source else V(0,-1)
    side = V(-axis.y,axis.x)
    swing = ramp(progress,.29,HIT)
    if kind == 'melee':
        for offset,color,width in [(0,'#90513a',6),(-3,'#ffe4a2',3)]:
            arc=[]
            for i in range(14):
                angle=-1.35+(i/13)*2.35*swing
                arc.append(contact+axis*(cos(angle)*31-17+offset)+side*(sin(angle)*46))
            stroke(surface,arc,color,width)
    elif kind == 'backstab':
        for sign in (-1,1):
            tip = contact + side*sign*8 - axis*(1-swing)*23
            poly(surface,[tip,tip-axis*25+side*5,tip-axis*21-side*3], '#e2d1fa')
            stroke(surface,[tip-axis*18,tip-axis*32],'#916c9c',4)
    elif kind == 'shield':
        tip = contact-axis*(31*(1-swing))
        stroke(surface,[tip-axis*12-side*21,tip+axis*2,tip-axis*12+side*21],'#ffdc7f',5)
    else:
        p = contact-axis*(34*(1-swing))
        stroke(surface,[p-axis*17-side*22,p,p+axis*13-side*11],'#dcb37d',5)


def draw_effect(surface, event, progress, origin, dest):
    """Draw the deterministic visual for an event. The snapshot becomes current at impact_time()."""
    kind = event.animation
    if kind == 'stars' and event.move != '星落':
        kind = 'starlight'
    if kind == 'charge':
        center = V(origin)
        radius = round(20+9*sin(progress*pi))
        pygame.draw.circle(surface, '#c3a4f3', pt(center), radius, 3)
        for i in range(4):
            angle = i*tau/4 + progress*tau
            star(surface, center+V(cos(angle), sin(angle))*radius, 5, '#fff0a9')
        return
    a,b = V(origin),V(dest)
    direction = (b-a).normalize() if a!=b else V(1,0)
    if kind in HEALING:
        start, end = a-V(0,18), b-V(0,10)
    else:
        start, end = a+direction*29, b-direction*30
    hit = impact_time(kind)
    if hit<=progress<.95:
        impact(surface,end,kind,ramp(progress,hit,.95))
        return
    if not .11<=progress<hit:
        return
    travel = ramp(progress,.11,hit)
    p = start.lerp(end,travel)
    if kind in CONTACT:
        if progress >= .29:
            close_attack(surface,kind,start,end,progress)
    elif kind in ('arrow','pierce'):
        arrow(surface,p,direction,kind)
    elif kind=='fire':
        fireball(surface,p,direction,travel)
    elif kind=='ice':
        side = V(-direction.y,direction.x)
        for i in (2,1,0):
            crystal = p - direction*(i*11) + side*(3*i)
            poly(surface,[crystal+direction*16,crystal+side*5,crystal-direction*12,crystal-side*5],
                 '#55b4d8' if i else '#c7faff')
        stroke(surface,[p-direction*9,p+direction*9],'#efffff',2)
    elif kind=='judgement':
        judgement(surface,p,direction)
    elif kind=='heal':
        healing_stream(surface,start,end,travel)
    elif kind=='staff':
        p.y -= sin(travel*pi)*24
        shell(surface,p,8,'#68619b','#e5d7ff')
        star(surface,p,10,'#fff7ea')
    elif kind == 'spores':
        side = V(-direction.y,direction.x)
        for i in range(5):
            mote = start.lerp(end, max(0,travel-i*.08)) + side*sin(travel*8+i)*10
            shell(surface,mote,4+(i%2),'#4b976b','#d7ffab')
    elif kind == 'potion':
        p.y -= sin(travel*pi)*38
        pygame.draw.circle(surface,'#558337',pt(p),11)
        pygame.draw.circle(surface,'#edf9bd',pt(p),8)
        stroke(surface,[p+V(-4,-10),p+V(4,-10)],'#fdcc90',5)
    elif kind == 'lightning':
        top = end + V(-22,-74)
        points = [top,top+V(20,23),top+V(4,39),top+V(27,53),end]
        visible = points[:2+round(travel*3)]
        stroke(surface,visible,'#805bb8',8)
        stroke(surface,visible,'#f2e6ff',3)
    elif kind == 'dive':
        side = V(-direction.y,direction.x)
        p.y -= sin(travel*pi)*40
        span = 14+8*sin(travel*3*pi)
        for sign in (-1,1):
            tip = p - direction*15 + side*span*sign
            poly(surface,[p+direction*7,tip,p-direction*24], '#73889b')
            stroke(surface,[tip,p,p+direction*6],'#d9e7ed',2)
    elif kind == 'stars':
        for i in range(3):
            falling = end + V((i-1)*20,-70*(1-travel)-i*6)
            stroke(surface,[falling+V(3,-18),falling],'#9073c0',3)
            star(surface,falling,8,'#f2e1ff')
    elif kind == 'starlight':
        stroke(surface,[p-direction*34,p], '#987bc2',5)
        star(surface,p,11,'#fff1d9')
    elif kind in ('drum', 'rhythm'):
        radius = round(12+41*travel)
        ring = pygame.Rect(0,0,radius*2,radius).move(round(p.x-radius), round(p.y-radius/2))
        pygame.draw.ellipse(surface,'#e7ae64' if kind=='drum' else '#8edea4',ring,3)
