"""从真实学生和教师工程加载编队，验证配点、教学目标与战斗结果。"""
from dataclasses import replace
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
STUDENT = ROOT / "course-design/exercise-bank/S11-雾岭小队"
ANSWERS = ROOT / "course-design/teacher-resources/S11-雾岭小队"
sys.path.insert(0, str(STUDENT))
from engine import ROLES, STAGES, SKILLS, hero_skills, Fighter, Opponent, attack_type, load_team, simulate, validate_team, action_order, enemy_intent


def configured(role, *, trained=False, charm=""):
    spec = ROLES[role]
    return Fighter(role, role, spec.hp, spec.attack, spec.skill if trained else "", charm)


def from_file(folder, index):
    return load_team(folder / f"stage{index + 1:02}.py", index)


class PartyGameTests(TestCase):
    def test_multiple_enemies_and_boss_cycle_follow_live_action_order(self):
        self.assertEqual([len(stage.enemies) for stage in STAGES], [1, 1, 2, 2, 2, 2, 2, 2, 2])
        self.assertEqual([i for i, stage in enumerate(STAGES, 1) if any(foe.boss for foe in stage.enemies)], [6, 9])
        team = from_file(ANSWERS, 5)
        stage = STAGES[5]
        self.assertEqual(action_order(team, stage.enemies), (0, 1, 2, -1, -2))
        self.assertEqual([enemy_intent(stage.enemies[0], n) for n in range(1, 7)],
                         ["蓄力", "雷震", "普攻", "蓄力", "雷震", "普攻"])
        result = simulate(5, team)
        charge = next(i for i, event in enumerate(result.events) if event.move == "蓄力")
        event = result.events[charge]
        self.assertEqual(event.hp, result.events[charge-1].hp)
        self.assertEqual(event.enemy_lives, result.events[charge-1].enemy_lives)
        self.assertEqual(event.targets, (-1,))
        self.assertIn("下回合", event.text)
        quake = next(event for event in result.events if event.move == "雷震")
        self.assertEqual((quake.round, quake.targets, quake.damage_type), (2, (0, 1, 2), "法术"))
        defeated = set()
        for event in result.events:
            self.assertNotIn(event.actor, defeated)
            defeated.update(-1-index for index, hp in enumerate(event.enemy_lives) if hp == 0)
            defeated.update(index for index, hp in enumerate(event.hp) if hp == 0)
        third = simulate(2, from_file(ANSWERS, 2))
        first_dead = next(event.round for event in third.events if event.enemy_lives[0] == 0)
        self.assertTrue(any(event.actor == -2 and event.round == first_dead for event in third.events))
        self.assertFalse(any(event.actor == -1 and event.round >= first_dead for event in third.events))

    def test_challenge_enemy_heals_living_wounded_ally_and_drums_telegraph(self):
        hunter = Fighter("阿岚", "猎人", 12, 7)
        camp = simulate(6, [hunter])
        heal = next(i for i, event in enumerate(camp.events) if event.move == "愈合孢粉")
        previous, event = camp.events[heal-1:heal+1]
        self.assertEqual((event.actor, event.targets, event.damage_type), (-2, (-1,), "治疗"))
        self.assertEqual(event.hp, previous.hp)
        self.assertEqual(event.enemy_lives[0], STAGES[6].enemies[0].hp)
        self.assertGreater(event.enemy_lives[0], previous.enemy_lives[0])

        guard = Fighter("岩青", "战士", 24, 4, gear=("重击", "铁徽"))
        scout = replace(hunter, gear=("短弓", "瞄准射击"))
        mage = Fighter("丹霞", "法师", 10, 6, gear=("炎爆术",))
        alchemist = Fighter("青釉", "炼金师", 16, 6, gear=("腐蚀瓶",))
        camp = simulate(6, [guard, scout, mage, alchemist])
        after_guard_falls = next(event for event in camp.events if event.actor == -2 and event.enemy_lives[0] == 0)
        self.assertEqual(after_guard_falls.move, "孢粉弹")

        ridge = simulate(7, from_file(ANSWERS, 7))
        charge = next(i for i, event in enumerate(ridge.events) if event.move == "蓄力")
        previous, event = ridge.events[charge-1:charge+1]
        self.assertIn("下回合将施放震鼓", event.text)
        self.assertEqual((event.hp, event.enemy_lives), (previous.hp, previous.enemy_lives))
        drum = next(event for event in ridge.events if event.move == "震鼓")
        self.assertEqual((drum.round, drum.targets, drum.damage_type), (2, (0, 1, 2), "物理"))
        dive = next(event for event in ridge.events if event.move == "俯冲")
        self.assertEqual(dive.targets, (1,))

    def test_lightning_replays_and_targets_only_living_members(self):
        members = [Fighter("战士", "战士", 24, 4, gear=("铁徽",)),
                   Fighter("猎人", "猎人", 2, 7),
                   Fighter("牧师", "牧师", 4, 8)]
        battle = simulate(8, members)
        self.assertEqual(battle, simulate(8, members))
        previous_hp = tuple(member.hp for member in members)
        chosen = []
        for event in battle.events:
            if event.move == "引雷":
                self.assertGreater(previous_hp[event.target], 0)
                chosen.append(event.target)
            previous_hp = event.hp
        self.assertGreater(len(set(chosen)), 1)

    def test_starter_requires_a_student_class_then_an_actual_instance(self):
        with TemporaryDirectory() as directory:
            work = Path(directory)
            shutil.copyfile(STUDENT / "heroes.py", work / "heroes.py")
            shutil.copyfile(STUDENT / "stage01.py", work / "stage01.py")
            with self.assertRaises(ValueError) as missing:
                from_file(work, 0)
            self.assertEqual(missing.exception.file, "heroes.py")
            shutil.copyfile(ANSWERS / "heroes.py", work / "heroes.py")
            with self.assertRaises(ValueError) as empty:
                from_file(work, 0)
            self.assertEqual(empty.exception.file, "stage01.py")
            (work / "stage01.py").write_text(
                'from heroes import Hero\ndef build_team():\n    return [Hero("阿岚", "猎人", 16, 5)]\n')
            first = simulate(0, from_file(work, 0))
            self.assertTrue(first.won)
            self.assertEqual(first.stars, 1)
            self.assertEqual([e.enemy_hp for e in first.events if e.actor == 0], [7, 2, 0])
            shutil.copyfile(ANSWERS / "stage01.py", work / "stage01.py")
            second = simulate(0, from_file(work, 0))
            self.assertTrue(second.won)
            self.assertEqual(second.events[-1].round, 2)

    def test_six_reference_builds_win_and_later_starters_need_a_change(self):
        # 已完成的共享类代表学生继续闯关时的状态。
        with TemporaryDirectory() as directory:
            work = Path(directory)
            shutil.copyfile(ANSWERS / "heroes.py", work / "heroes.py")
            for stage in STUDENT.glob("stage??.py"):
                shutil.copyfile(stage, work / stage.name)
            for i, turn in enumerate((2, 3, 4, 4, 4, 6)):
                with self.subTest(stage=i+1):
                    result = simulate(i, from_file(ANSWERS, i))
                    self.assertTrue(result.won, result.reason)
                    self.assertEqual(result.events[-1].round, turn)
                    if i:
                        starter = simulate(i, from_file(work, i))
                        self.assertFalse(starter.won)
                        self.assertEqual(starter.events[-1].enemy_hp, (10, 6, 7, 29, 22)[i-1])

    def test_spending_feedback_positive_integers_ceilings_and_unused_points(self):
        self.assertEqual(ROLES["猎人"].budget, 26)
        scout = configured("猎人")
        for invalid in (True, False, 0, -1, "8", 2.5):
            for stat in ("hp", "attack"):
                with self.subTest(invalid=invalid, stat=stat):
                    with self.assertRaisesRegex(ValueError, stat):
                        simulate(0, [replace(scout, **{stat: invalid})])
        with self.assertRaisesRegex(ValueError, "16.*2.*7.*30.*26.*4.*攻击减少 2"):
            simulate(0, [replace(scout, hp=16)])
        weak = simulate(0, [replace(scout, hp=10, attack=3)])
        self.assertFalse(weak.won)

    def test_old_formation_repeats_and_one_change_affects_one_receiver(self):
        team = from_file(ANSWERS, 1)
        result = simulate(1, team)
        self.assertEqual(result.events[-1].hp, (0, 12))
        self.assertTrue(result.won)
        self.assertFalse(simulate(1, [replace(team[0], slot=4), replace(team[1], slot=0)]).won)
        self.assertEqual([hero.hp for hero in team], [24, 12])
        self.assertEqual(simulate(1, team), result)
        pierce = from_file(ANSWERS, 2)
        plain = [pierce[0], replace(pierce[1], skill="", gear=())]
        self.assertEqual(simulate(2, plain).events[1].enemy_hp, 18)
        self.assertEqual(simulate(2, pierce).events[1].enemy_hp, 14)
        armored = from_file(ANSWERS, 3)
        plain = [replace(armored[0], charm="", gear=tuple(n for n in armored[0].gear if n != "铁徽")), armored[1]]
        self.assertEqual(simulate(3, armored).events[2].hp, (14, 12))
        self.assertEqual(simulate(3, plain).events[2].hp, (11, 12))

    def test_redistributing_points_cannot_skip_the_second_period_objectives(self):
        medic = Fighter("小满", "牧师", 10, 5)
        scout = Fighter("阿岚", "猎人", 4, 11)
        result = simulate(2, [medic, scout])
        self.assertEqual(result.events[-1].enemy_hp, 0)
        self.assertFalse(result.won)
        self.assertIn("攻击技能", result.reason)
        result = simulate(3, [Fighter("岩青","战士",14,5), scout])
        self.assertEqual(result.events[-1].enemy_hp, 0)
        self.assertFalse(result.won)
        self.assertIn("佩戴者", result.reason)

    def test_open_challenges_have_distinct_paths(self):
        for stage, roles in ((4, ("牧师", "猎人", "法师")),
                             (5, ("战士", "圣骑士", "牧师")),
                             (5, ("战士", "猎人", "牧师"))):
            with self.subTest(stage=stage, roles=roles):
                party = [configured(role, trained=True) for role in roles]
                party[0] = replace(party[0], charm="铁徽")
                result = simulate(stage, party)
                self.assertTrue(result.won, result.reason)

    def test_physical_and_spell_resistance_and_knight_attack(self):
        hunter = replace(configured("猎人"), attack=5)
        mage = configured("法师")
        for hero, expected_loss, expected_type in ((hunter,1,"物理"),(mage,5,"法术")):
            event = simulate(4,[hero],lambda hero,state: "普攻").events[0]
            self.assertEqual(event.enemy_hp, STAGES[4].hp-expected_loss)
            self.assertEqual(event.damage_type,expected_type)
        knight = configured("圣骑士")
        self.assertEqual(attack_type("圣骑士"), "物理")
        self.assertEqual(attack_type("圣骑士","审判"), "法术")
        self.assertEqual(simulate(4,[knight]).events[0].enemy_hp,32)
        self.assertEqual(simulate(4,[replace(knight,skill="审判")]).events[0].enemy_hp,26)
        spell = simulate(4,from_file(ANSWERS,4)).events[1]
        self.assertEqual((spell.damage_type,spell.relation,spell.enemy_hp),("法术","法抗 0",19))
        for role, expected in (("战士",(4,8)),("圣骑士",(1,5))):
            hero = replace(configured(role),hp=21,attack=1)
            attacks = [e for e in simulate(5,[hero]).events if e.actor<0 and e.move != "蓄力"][:2]
            self.assertEqual((21-attacks[0].hp[0],attacks[0].hp[0]-attacks[1].hp[0]),expected)
        result = simulate(5,from_file(ANSWERS,5))
        first_heal = next(i for i,e in enumerate(result.events) if e.move=="治疗术")
        event = result.events[first_heal]
        self.assertEqual(event.hp[event.target]-result.events[first_heal-1].hp[event.target],6)
        self.assertEqual((event.damage_type,event.relation),("治疗",""))

    def test_previous_class_and_skill_names_are_upgraded_at_load(self):
        with TemporaryDirectory() as directory:
            work=Path(directory)
            (work/"heroes.py").write_text(
                "class Hero:\n    def __init__(self,name,role,hp,attack):\n"
                "        self.name,self.role,self.hp,self.attack=name,role,hp,attack\n"
                "    def learn(self,skill):\n        self.skill=skill\n"
                "    def equip(self,charm):\n        self.charm=charm\n"
                "    def choose_action(self,state):\n        return '普攻'\n")
            for old, old_skill, role in (("盾卫","盾击","战士"),("游侠","穿甲箭","猎人"),
                                        ("医师","包扎","牧师"),("焰术师","炎爆","法师"),
                                        ("潮术师","潮涌","圣骑士"),("藤术师","缠藤","盗贼")):
                code = f'from heroes import Hero\ndef build_team():\n    h=Hero("伙伴",{old!r},10,3)\n    h.learn({old_skill!r})\n    return [h]\n'
                (work/"stage06.py").write_text(code)
                hero=load_team(work/"stage06.py",5)[0]
                self.assertEqual((hero.role,hero.skill),(role,ROLES[role].skill))

    def test_sparse_and_legacy_formations(self):
        guard, scout = configured("战士"), configured("猎人")
        explicit = [None, guard, None, None, None, scout]
        self.assertEqual([f.slot for f in validate_team(explicit, 1)], [1, 5])
        self.assertEqual([f.slot for f in validate_team([guard, scout], 1)], [0, 3])
        self.assertTrue(simulate(1, explicit).won)
        for same_row in ([guard, scout, None, None, None, None],
                         [None, None, None, guard, scout, None]):
            self.assertFalse(simulate(1, same_row).won)
        for invalid in ([None]*6, [guard] + [None]*6, [guard, None, guard],
                        [replace(guard, slot=5), replace(scout, slot=5)]):
            with self.assertRaises(ValueError):
                simulate(1, invalid)
        with TemporaryDirectory() as directory:
            work = Path(directory)
            shutil.copyfile(ANSWERS/"heroes.py", work/"heroes.py")
            path = work/"stage02.py"
            prefix = ('from heroes import Hero\ndef build_team():\n'
                      '    guard=Hero("岩青","战士",24,4)\n    scout=Hero("阿岚","猎人",12,7)\n')
            for order, slots in (('[None,guard,None,None,None,scout]', [1,5]),
                                 ('[None,guard,None,scout]', [1,3]),
                                 ('[guard,scout]', [0,3])):
                path.write_text(prefix+'    return '+order)
                self.assertEqual([member.slot for member in load_team(path,1)], slots)
            for order in ('[None]*6','[None]*7','[None,guard,None,guard]'):
                path.write_text(prefix+'    return '+order)
                with self.assertRaises(ValueError) as caught:
                    load_team(path,1)
                self.assertEqual(caught.exception.file, 'stage02.py')
                self.assertEqual(caught.exception.line, 5)

    def test_six_per_side_and_actual_targets(self):
        full = [configured(name, trained=True) for name, role in ROLES.items() if role.unlock <= 6]
        self.assertEqual([hero.slot for hero in validate_team(full,5)], list(range(6)))
        enemies = tuple(Opponent(slot,f"守卫{slot}",30,2,0) for slot in reversed(range(6)))
        challenge = replace(STAGES[5], enemies=enemies)
        self.assertEqual([e.slot for e in challenge.enemies], list(range(6)))
        with patch('engine.STAGES', (*STAGES[:5], challenge)):
            result = simulate(5, full)
        enemy_hp = tuple(enemy.hp for enemy in challenge.enemies)
        ally_hp = tuple(hero.hp for hero in full)
        for event in result.events:
            if event.actor < 0:
                self.assertGreater(enemy_hp[-1-event.actor],0)
                self.assertEqual(event.target,next(i for i, life in enumerate(ally_hp) if life))
            elif event.target < 0:
                self.assertEqual(-1-event.target,next(i for i, life in enumerate(enemy_hp) if life))
            else:
                self.assertEqual(event.animation,'heal')
                self.assertGreater(ally_hp[event.target],0)
            self.assertEqual(len(event.enemy_lives),6)
            self.assertEqual(sum(event.enemy_lives), event.enemy_hp)
            enemy_hp,ally_hp=event.enemy_lives,event.hp
        self.assertIn(-6, [e.actor for e in result.events])
        self.assertIn(-2, [e.target for e in result.events])
        self.assertTrue(any(e.animation=='heal' for e in result.events))

    def test_skill_unlocks_and_actor_turns_use_independent_snapshots(self):
        group = configured("牧师",trained=True)
        self.assertEqual(hero_skills(group,4),("治疗术",))
        self.assertEqual(hero_skills(group,5),("治疗术","群体治疗"))
        self.assertNotIn("群体治疗",hero_skills(configured("猎人"),5))
        self.assertTrue(all(skill.cooldown > 0 for skill in SKILLS.values()))
        received = []

        def decide(hero, state):
            received.append((hero.slot,state["回合"]))
            return hero.choose_action(state)

        battle=simulate(5,from_file(ANSWERS,5),decide)
        team=from_file(ANSWERS,5)
        self.assertEqual(received,[(team[e.actor].slot,e.round) for e in battle.events if e.actor>=0])
        waves=[e for e in battle.events if e.move=="火焰波"]
        self.assertEqual([e.round for e in waves],[1,4])
        self.assertTrue(all(len(e.targets)>=2 for e in waves))
        enemy_actions=[e for e in battle.events if e.actor==-2]
        self.assertEqual([e.enemy_cooldowns[1]["火焰波"] for e in enemy_actions[:4]],[2,1,0,2])
        self.assertEqual([e.move for e in enemy_actions[:4]],["火焰波","火球","火球","火焰波"])

    def test_named_and_default_targets_use_the_same_enemy_board(self):
        hunter = Fighter("阿岚","猎人",12,7,gear=("瞄准射击",))
        def shoot_back(hero, state):
            self.assertEqual(len(state["敌方"]), 6)
            self.assertEqual(len(state["我方"]), 6)
            self.assertIsNone(state["敌方"][0])
            self.assertEqual(state["我方"][0].name, hero.name)
            rear = state["敌方"][4]
            self.assertEqual(rear.row, "后排")
            if rear.hp > 0 and "瞄准射击" in state["可用技能"]:
                return {"动作": "瞄准射击", "目标": rear.name}
            return {"动作": "普攻"}
        aimed = simulate(5,[hunter],shoot_back).events[0]
        auto = simulate(5,[hunter],lambda _,s: {"动作":"瞄准射击"} if "瞄准射击" in s["可用技能"] else {"动作":"普攻"}).events[0]
        self.assertEqual((aimed.target,auto.target),(-2,-1))
        self.assertIn("火种侍卫",aimed.text)
        guard = Fighter("岩青","战士",24,4,gear=())
        for target in ("路人甲","火种侍卫","岩青"):
            with self.subTest(target=target), self.assertRaises(ValueError):
                simulate(5,[guard],lambda h,s: {"动作":"普攻","目标":target})

    def test_heals_and_consumables_follow_the_named_or_default_target(self):
        team = from_file(ANSWERS,5)
        def play(named):
            def decide(hero,state):
                if hero.role == "牧师" and "治疗术" in state["可用技能"]:
                    if named:
                        wounded = [ally for ally in state["我方"] if ally and 0 < ally.hp < ally.max_hp]
                        target = max(wounded, key=lambda ally: ally.max_hp - ally.hp)
                        return {"动作":"治疗术","目标":target.name}
                    return {"动作":"治疗术"}
                return {"动作":"普攻"}
            return next(e for e in simulate(5,team,decide).events if e.move=="治疗术")
        self.assertEqual((play(True).target,play(False).target),(2,2))
        hunter = Fighter("猎人","猎人",12,7,gear=("短弓","治疗药水"))
        party = [Fighter("战士","战士",24,4,gear=()),hunter]
        def drink(hero,state):
            if "治疗药水" in state["可用物品"]:
                return {"动作":"治疗药水","目标":"战士"}
            return {"动作":"普攻"}
        battle = simulate(1,party,drink)
        drinks = [e for e in battle.events if e.move=="治疗药水"]
        self.assertEqual(len(drinks),1)
        self.assertEqual(drinks[0].target,0)
        self.assertEqual(drinks[0].items[1],"")
        self.assertEqual(simulate(1,party,drink),battle)

    def test_unlocks_animation_types_and_config_limits(self):
        self.assertEqual([sum(role.unlock <= i+1 for role in ROLES.values()) for i in range(len(STAGES))],
                         [2, 3, 4, 5, 6, 6, 7, 8, 9])
        animations = set()
        for name, spec in ROLES.items():
            simulate(spec.unlock-1, [configured(name)])
            if spec.unlock > 1:
                with self.assertRaisesRegex(ValueError, f"第 {spec.unlock} 关开放"):
                    simulate(spec.unlock-2, [configured(name)])
            for trained in (False, True):
                animations.update(e.animation for e in simulate(max(5, spec.unlock-1), [configured(name, trained=trained)]).events)
        animations.update(e.animation for e in simulate(5,from_file(ANSWERS,5)).events)
        self.assertEqual(animations, {"melee", "shield", "arrow", "pierce", "staff", "heal",
                                      "fire", "ice", "judgement", "backstab", "slam", "charge",
                                      "spores", "potion", "drum", "dive", "rhythm", "stars", "lightning"})
        guard, scout = configured("战士"), configured("猎人")
        with self.assertRaisesRegex(ValueError, "同一对象"):
            simulate(1, [guard, guard])
        with self.assertRaisesRegex(ValueError, "最多派 1"):
            simulate(0, [guard, scout])
        with self.assertRaisesRegex(ValueError, "一个饰品"):
            simulate(5, [replace(guard, charm="铁徽"), replace(scout, charm="磨刀石")])


if __name__ == "__main__":
    main()
