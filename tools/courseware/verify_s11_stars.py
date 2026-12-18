"""用真实编队文件验证每关能分别停在零、一、二、三星，并核对教师演示。"""
import importlib.util
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main

ROOT = Path(__file__).resolve().parents[2]
GAME = ROOT / 'course-design/exercise-bank/S11-雾岭小队'
TEACHER = ROOT / 'course-design/teacher-resources/S11-雾岭小队'
sys.path.insert(0, str(GAME))
from class_loader import load_party


def teacher_showcase(folder):
    spec = importlib.util.spec_from_file_location('star_demo', TEACHER / '运行三星演示.py')
    demo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(demo)
    demo.write_reference(folder, TEACHER / 'heroes.py')


def formation(*members):
    """生成能直接由正式加载器执行的学生文件，每行数据是槽位、职业、配点和装备。"""
    lines = ['from heroes import Hero', '', 'def build_team():', '    team = [None] * 6']
    for slot, role, hp, attack, *gear in members:
        lines.append(f'    hero = Hero({role!r}, {role!r}, {hp}, {attack})')
        for item in gear:
            lines.append(f'    hero.equip({item!r})')
        lines.append(f'    team[{slot}] = hero')
    return '\n'.join([*lines, '    return team', ''])


class BalanceTests(TestCase):
    def test_every_star_band_from_student_files(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            showcase = root / '三星教师演示'
            showcase.mkdir()
            teacher_showcase(showcase)
            shutil.copyfile(TEACHER / 'heroes.py', root / 'heroes.py')

            trio = (showcase / 'stage06.py').read_text().replace('def build_team():', 'def make_trio():', 1)
            quartet = trio + '''
def build_team():
    team = make_trio()
    knight = Hero("汐月", "圣骑士", 15, 5)
    knight.equip("审判")
    team[4] = knight
    return team
'''
            silver = {
                1: formation((0, '猎人', 12, 7)),
                2: formation((0, '战士', 25, 3), (4, '猎人', 12, 7)),
                3: formation((0, '战士', 14, 2), (4, '猎人', 6, 9, '短弓', '瞄准射击')),
                4: formation((0, '战士', 24, 4, '铁徽', '破甲斩'), (4, '猎人', 10, 8, '短弓', '瞄准射击')),
                5: formation((0, '战士', 24, 4, '破甲斩'), (3, '法师', 6, 8, '炎爆术', '寒冰箭', '磨刀石'), (4, '圣骑士', 15, 5, '审判')),
                6: quartet,
            }
            for level in range(1, 7):
                filename = f'stage{level:02}.py'
                novice = (GAME / filename).read_text() if level > 1 else formation((0, '猎人', 16, 2))
                # 第一关的 8/5 用了 18 点。第三回合虽通关，因没拿到二星，只能获得一星。
                bronze = (TEACHER / filename).read_text() if level > 1 else formation((0, '猎人', 8, 5))
                if level == 4:
                    bronze = formation((0, '战士', 14, 2, '铁徽', '破甲斩'), (4, '猎人', 8, 8, '短弓', '瞄准射击'))
                gold = (showcase / filename).read_text()
                for stars, source in enumerate((novice, bronze, silver[level], gold)):
                    with self.subTest(level=level, stars=stars):
                        path = root / filename
                        path.write_text(source, encoding='utf-8')
                        _, battle = load_party(path, level - 1, with_battle=True)
                        self.assertEqual((battle.won, battle.stars), (stars > 0, stars), battle.star_details)
                        self.assertEqual(len(battle.star_details), 3)

    def test_clock_tower_four_members_can_earn_speed_star(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            teacher_showcase(root)
            path = root / 'stage05.py'
            source = path.read_text().replace(
                '    return [guard', '    hunter = Hero("阿岚", "猎人", 12, 7)\n'
                '    knight = Hero("汐月", "圣骑士", 15, 5)\n'
                '    knight.equip("审判")\n    return [guard')
            path.write_text(source.replace('None, mage, None]', 'hunter, mage, knight]'))
            _, battle = load_party(path, 4, with_battle=True)
            self.assertTrue(battle.won)
            self.assertLessEqual(battle.events[-1].round, 3)
            self.assertEqual(battle.stars, 2)

    def test_challenge_star_bands_from_student_files(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            showcase = root / '三星教师演示'
            showcase.mkdir()
            teacher_showcase(showcase)
            shutil.copyfile(TEACHER / 'heroes.py', root / 'heroes.py')
            novice = formation((0, '猎人', 16, 2))

            camp, ridge, tower = ((TEACHER / f'stage{level:02}.py').read_text() for level in (7, 8, 9))
            bronze = (camp, ridge.replace('    drummer.equip("战鼓齐鸣")\n', ''),
                      tower.replace('    drummer.equip("振奋鼓")\n', ''))
            silver = (
                camp.replace('    return [guard', '    mage = CampHero("丹霞", "法师", 12, 5)\n    return [guard')
                    .replace('alchemist, None]', 'alchemist, mage]'),
                ridge.replace('    return [guard', '    mage = RidgeHero("丹霞", "法师", 12, 5)\n    return [guard')
                     .replace('alchemist, None]', 'alchemist, mage]'),
                tower.replace('    return [guard', '    scout = TowerHero("阿岚", "猎人", 12, 7)\n    return [guard')
                     .replace('astrologer, None]', 'astrologer, scout]'),
            )
            for level, one_star, two_stars in zip((7, 8, 9), bronze, silver):
                filename = f'stage{level:02}.py'
                gold = (showcase / filename).read_text()
                for stars, source in enumerate((novice, one_star, two_stars, gold)):
                    with self.subTest(level=level, stars=stars):
                        path = root / filename
                        path.write_text(source, encoding='utf-8')
                        _, battle = load_party(path, level - 1, with_battle=True)
                        self.assertEqual((battle.won, battle.stars), (stars > 0, stars), battle.star_details)

    def test_wind_gate_no_hunter_wins_on_fourth_round(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            hero_code = (TEACHER/'heroes.py').read_text().replace(
                '        available = state["可用技能"]',
                '        if "治疗药水" in state["可用物品"]:\n'
                '            return {"动作": "治疗药水"}\n'
                '        available = state["可用技能"]')
            (root/'heroes.py').write_text(hero_code)
            path = root/'stage04.py'
            path.write_text(formation((0,'战士',26,3,'铁徽','重击','破甲斩'), (4,'法师',10,6,'炎爆术','治疗药水')))
            _, battle = load_party(path,3,with_battle=True)
            self.assertEqual((battle.events[-1].round,battle.events[-1].hp,battle.stars),(4,(2,4),3))

    def test_budget_boundaries(self):
        # 一点配点之差，通关回合和存活人数都不变。
        with TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copyfile(TEACHER / 'heroes.py', root / 'heroes.py')
            for level, team, plus_one in (
                (1, [(0, '猎人', 8, 6)], [(0, '猎人', 9, 6)]),
                (2, [(0, '战士', 25, 3), (4, '猎人', 2, 7)], [(0, '战士', 25, 3), (4, '猎人', 3, 7)]),
            ):
                path = root / f'stage{level:02}.py'
                for expected, lineup in ((3, team), (2, plus_one)):
                    with self.subTest(level=level, stars=expected):
                        path.write_text(formation(*lineup), encoding='utf-8')
                        _, battle = load_party(path, level - 1, with_battle=True)
                        self.assertEqual(battle.stars, expected, battle.star_details)


if __name__ == '__main__':
    main()
