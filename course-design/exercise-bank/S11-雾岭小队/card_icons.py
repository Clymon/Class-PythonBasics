"""卡片左上显示本次攻击类型，右上显示职业。"""
from functools import lru_cache

import pygame


ATTACK = {
    '物理': ('#443329', '#e9b778', '#fff1d4'),
    '法术': ('#30334e', '#a7a9f3', '#f0ecff'),
}
PROFESSION = {
    '牧师': ('#26463f', '#80d4ac', '#e6fff3'),
    '猎人': ('#473b23', '#e3b668', '#ffedb4'),
    '战士': ('#2a4151', '#8cc3d9', '#eaf8ff'),
    '法师': ('#443156', '#d7a1ef', '#fae3ff'),
    '圣骑士': ('#4b4022', '#f0cd71', '#fff4c2'),
    '盗贼': ('#542d35', '#df8c98', '#ffe2e3'),
    '炼金师': ('#354a38', '#b2d986', '#f0ffc6'),
    '鼓手': ('#563b2b', '#eeb078', '#fff0d0'),
    '占星师': ('#303255', '#a89de9', '#f2ebff'),
    '训练木偶': ('#3f3931', '#baa586', '#f0e1c8'),
}
UNKNOWN = ('#3c333c', '#ad91a4', '#f6e3ec')
MASTER = 96


def emblem(surface, name, ink, light, back):
    polygon = pygame.draw.polygon
    line = pygame.draw.line
    lines = pygame.draw.lines
    circle = pygame.draw.circle
    if name == '物理':
        # Crossed short swords, with a guard to separate each handle from its blade.
        for flip in (False, True):
            def points(coords):
                return [(96-x if flip else x,y) for x,y in coords]
            polygon(surface, light if flip else ink, points([(20,20),(32,23),(63,57),(58,62),(25,31)]))
            lines(surface, light, False, points([(53,64),(65,52)]), 5)
            lines(surface, ink, False, points([(61,61),(73,73)]), 6)
    elif name == '法术':
        polygon(surface,light,[(48,18),(55,38),(76,48),(55,56),(48,78),(40,57),(20,48),(40,39)])
        polygon(surface,ink,[(48,35),(55,48),(48,61),(41,48)])
        circle(surface,ink,(67,28),4)
        circle(surface,ink,(28,69),3)
    elif name == '战士':
        polygon(surface,light,[(48,19),(61,26),(73,29),(70,52),(61,65),(48,78),(35,65),(26,52),(23,29),(35,26)])
        polygon(surface,ink,[(48,27),(48,68),(59,56),(65,36),(58,33)])
        line(surface,back,(48,30),(48,68),4)
    elif name == '猎人':
        lines(surface,ink,False,[(21,34),(31,22),(46,22),(61,30),(73,45),(76,61),(67,75)],6)
        line(surface,light,(21,34),(67,75),3)
        line(surface,light,(26,70),(65,30),6)
        polygon(surface,light,[(69,25),(65,44),(52,33)])
        lines(surface,ink,False,[(23,62),(26,70),(35,73)],4)
    elif name == '法师':
        line(surface,light,(26,74),(56,43),8)
        polygon(surface,ink,[(45,29),(54,39),(58,46),(67,40),(74,31),(73,46),(61,55),(50,51)])
        polygon(surface,light,[(60,16),(70,27),(63,40),(54,38),(51,29)])
        circle(surface,ink,(31,31),4)
    elif name == '牧师':
        polygon(surface,light,[(40,21),(57,21),(57,39),(75,39),(75,56),(57,56),(57,75),
                               (40,75),(40,56),(22,56),(22,39),(40,39)])
    elif name == '圣骑士':
        # A broad, flat hammer head distinguishes it from the pointed mage staff.
        line(surface,ink,(29,74),(56,46),10)
        polygon(surface,light,[(40,28),(50,18),(77,45),(66,57)])
        line(surface,ink,(46,27),(69,50),4)
        line(surface,light,(23,69),(33,78),6)
    elif name == '盗贼':
        polygon(surface,light,[(71,17),(67,39),(45,59),(37,51),(57,29)])
        line(surface,ink,(36,50),(48,61),6)
        line(surface,light,(38,58),(25,72),7)
        line(surface,ink,(21,69),(29,77),5)
    elif name == '炼金师':
        line(surface,light,(39,21),(57,21),7)
        polygon(surface,light,[(41,23),(55,23),(55,39),(71,64),(65,76),(31,76),(25,64),(41,39)])
        polygon(surface,ink,[(38,53),(58,53),(65,64),(61,69),(35,69),(31,64)])
        circle(surface,back,(48,61),4)
    elif name == '鼓手':
        pygame.draw.rect(surface,ink,(22,36,52,29),border_radius=5)
        pygame.draw.ellipse(surface,light,(21,23,54,25))
        pygame.draw.ellipse(surface,light,(21,55,54,17),4)
        lanes = ((31,46),(43,65),(54,46),(66,64))
        lines(surface,back,False,lanes,4)
    elif name == '占星师':
        pygame.draw.ellipse(surface,ink,(17,31,62,35),4)
        polygon(surface,light,[(48,16),(54,39),(72,47),(54,54),(48,78),(41,54),(24,47),(41,39)])
        circle(surface,ink,(68,24),4)
    elif name == '训练木偶':
        circle(surface,light,(48,48),25,5)
        circle(surface,ink,(48,48),13,5)
        circle(surface,light,(48,48),4)
    else:
        lines(surface,light,False,[(31,37),(36,29),(47,26),(60,29),(65,38),(64,46),
                                   (57,52),(49,57),(48,63)],8)
        circle(surface,light,(48,72),5)


@lru_cache(maxsize=128)
def badge_image(family, kind, size=24):
    """返回透明角标。左侧为圆章，右侧为切角方章。"""
    surface = pygame.Surface((MASTER,MASTER),pygame.SRCALPHA)
    if family == 'attack':
        back,ink,light = ATTACK.get(kind,UNKNOWN)
        for radius,color in ((47,'#17191e'),(43,ink),(38,back)):
            pygame.draw.circle(surface,color,(48,48),radius)
    elif family == 'profession':
        back,ink,light = PROFESSION.get(kind,UNKNOWN)
        for inset,color in ((1,'#17191e'),(5,ink),(10,back)):
            far,cut = MASTER-1-inset,12
            pygame.draw.polygon(surface,color,[(inset+cut,inset),(far-cut,inset),(far,inset+cut),
                (far,far-cut),(far-cut,far),(inset+cut,far),(inset,far-cut),(inset,inset+cut)])
    else:
        raise ValueError('图标类别应为 attack 或 profession')
    emblem(surface,kind,ink,light,back)
    return pygame.transform.smoothscale(surface,(size,size))


def draw_badges(surface, rect, damage_type, role, size=24):
    rect = pygame.Rect(rect)
    surface.blit(badge_image('attack',damage_type,size),(rect.left+3,rect.top+3))
    surface.blit(badge_image('profession',role,size),(rect.right-size-3,rect.top+3))
