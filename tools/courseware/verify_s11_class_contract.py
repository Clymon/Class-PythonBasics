"""用学生可能写出的类和关卡文件回归测试反馈，包括真实行号和同秒热更新。"""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import ModuleType
from unittest import TestCase, main
import os
import sys

ROOT = Path(__file__).resolve().parents[2]
GAME = ROOT/'course-design/exercise-bank/S11-雾岭小队'
sys.path.insert(0, str(GAME))
from class_loader import ClassIssue, load_party

CLASS = '''class Hero:
    def __init__(self, name, role, hp, attack):
        self.name = name
        self.role = role
        self.hp = hp
        self.attack = attack

    def learn(self, skill):
        self.skill = skill

    def equip(self, charm):
        self.charm = charm

    def choose_action(self, state):
        ready = state["可用技能"]
        if state["受伤人数"] >= 2 and "群体治疗" in ready:
            return "群体治疗"
        return next(iter(ready), "普攻")
'''
FIRST = 'from heroes import Hero\ndef build_team():\n    return [Hero("青","猎人",16,5)]\n'


class ClassContract(TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.cls = root/'heroes.py'
        self.stage = root/'stage01.py'
        self.cls.write_text(CLASS, encoding='utf-8')
        self.stage.write_text(FIRST, encoding='utf-8')

    def issue(self, filename, step, expected, index=0):
        with self.assertRaises(ClassIssue) as raised:
            load_party(self.stage, index)
        issue = raised.exception
        self.assertEqual((issue.file,issue.step),(filename,step))
        self.assertIn(expected,issue.problem)
        self.assertTrue(issue.hint)
        return issue

    def test_class_ladder(self):
        self.cls.write_text('# 我的类\n')
        self.issue('heroes.py',0,'Hero 类')
        self.cls.write_text('\nclass hero:\n    pass\n')
        misspelled = self.issue('heroes.py', 0, '类名是 hero')
        self.assertEqual(misspelled.line, 2)
        self.assertIn('首字母 H 大写', misspelled.hint)
        self.cls.write_text('class Hero:\n    pass\n')
        self.issue('heroes.py',1,'四个角色参数')
        self.cls.write_text(CLASS.replace('self.hp = hp','hp = hp'))
        self.assertEqual(self.issue('heroes.py',1,'没有这个属性').line,5)
        self.cls.write_text(CLASS.replace('self.hp = hp','self.hp = attack'))
        self.issue('heroes.py',1,'实际读到 5')
        self.cls.write_text(CLASS.replace('self.hp = hp','Hero.hp = hp'))
        self.issue('heroes.py',1,'实际读到 14')

    def test_correct_alternatives_and_class_from_sibling(self):
        self.cls.write_text('from dataclasses import dataclass\n@dataclass\nclass Hero:\n'
                            '    name: str\n    role: str\n    hp: int\n    attack: int\n')
        self.assertEqual(load_party(self.stage,0)[0].attack,5)
        self.cls.write_text(CLASS.replace('self','队员').replace('name, role, hp, attack','n, r, h, a')
                            .replace('= name','= n').replace('= role','= r').replace('= hp','= h')
                            .replace('= attack','= a'))
        self.assertEqual(load_party(self.stage,0)[0].hp,16)

    def test_correct_modules_restored_and_hot_edits(self):
        old = sys.modules.get('heroes')
        sentinel = ModuleType('heroes')
        sys.modules['heroes'] = sentinel
        try:
            self.assertEqual(load_party(self.stage,0)[0].name,'青')
            stamp = self.stage.stat()
            self.stage.write_text(FIRST.replace('青','岚'))
            os.utime(self.stage,ns=(stamp.st_atime_ns,stamp.st_mtime_ns))
            self.assertEqual(load_party(self.stage,0)[0].name,'岚')
            stamp=self.cls.stat()
            self.cls.write_text(CLASS.replace('self.hp = hp','self.hh = hp'))
            os.utime(self.cls,ns=(stamp.st_atime_ns,stamp.st_mtime_ns))
            self.issue('heroes.py',1,'没有这个属性')
            self.assertIs(sys.modules['heroes'],sentinel)
        finally:
            if old is None:
                del sys.modules['heroes']
            else:
                sys.modules['heroes']=old

    def test_real_failures_at_syntax_and_instantiation(self):
        self.cls.write_text('class Hero\n    pass\n')
        self.assertEqual(self.issue('heroes.py',0,'SyntaxError').line,1)
        self.cls.write_text(CLASS)
        self.stage.write_text(FIRST.replace('16,5','16'))
        self.assertEqual(self.issue('stage01.py',2,'TypeError').line,3)
        self.stage.write_text(FIRST.replace('return [Hero','found = [Hero'))
        self.issue('stage01.py',2,'None')
        self.stage.write_text(FIRST.replace('Hero("青","猎人",16,5)','Hero'))
        self.issue('stage01.py',2,'Hero 类本身')
        self.stage.write_text('from heroes import Hero\ndef build_team():\n'
                              '    a=Hero("青","猎人",16,5)\n    return [a,a]\n')
        self.assertEqual(self.issue('stage01.py',2,'同一个实例',1).line,4)
        self.stage.write_text(FIRST.replace('16,5','16,7'))
        self.issue('stage01.py',3,'超出 4 点')

    def test_methods_need_only_exist_at_their_stage(self):
        self.cls.write_text(CLASS.split('    def learn')[0])
        self.assertEqual(load_party(self.stage,1)[0].skill,'')
        self.issue('heroes.py',3,'equip',2)
        self.cls.write_text(CLASS.split('    def equip')[0])
        self.assertEqual(load_party(self.stage,2)[0].skill,'')
        self.issue('heroes.py',3,'equip',3)
        self.cls.write_text(CLASS.replace('self.skill = skill','return skill'))
        self.issue('heroes.py',3,'应为',2)
        self.cls.write_text(CLASS.replace('self.skill = skill','self.skill = "瞄准射击"'))
        self.issue('heroes.py',3,'治疗术',2)
        self.cls.write_text(CLASS.replace('self.charm = charm','Hero.charm = charm'))
        self.issue('heroes.py',3,'另一名角色',3)

    def test_source_hints_match_the_failed_operation(self):
        for source, line, exception, action in (
            ('class Hero\n    pass\n', 1, 'SyntaxError', '英文冒号'),
            ('class Hero:\npass\n', 2, 'IndentationError', '缩进一级'),
        ):
            with self.subTest(source=source):
                self.cls.write_text(source)
                issue = self.issue('heroes.py', 0, exception)
                self.assertEqual(issue.line, line)
                self.assertIn(action, issue.hint)
        self.cls.write_text(CLASS)
        for source, exception, action in (
            (FIRST.replace('"猎人"', '猎人'), 'NameError', '"猎人"'),
            (FIRST.replace('return [Hero', 'scout = Hero').replace('5)]', '5)\n    return [scuot]'), 'NameError', 'scout'),
            (FIRST.replace('5)]', '5).leran("瞄准射击")]'), 'AttributeError', 'learn'),
            (FIRST.replace('16,5', '16'), 'TypeError', '名字、职业、生命、攻击'),
        ):
            with self.subTest(source=source):
                self.stage.write_text(source)
                issue = self.issue('stage01.py', 2, exception)
                self.assertEqual(issue.line, len(source.splitlines()))
                self.assertIn(action, issue.hint)
        self.cls.write_text(CLASS.replace('def learn(self, skill)', 'def learn(self)'))
        issue = self.issue('heroes.py', 3, 'TypeError', 2)
        self.assertEqual(issue.line, 8)
        self.assertIn('只传一个名称', issue.hint)
        self.cls.write_text(CLASS)
        self.stage.write_text(FIRST)
        self.assertEqual(load_party(self.stage, 2)[0].role, '猎人')

    def test_skill_and_trinket_need_actual_method_calls(self):
        examples = (('skill', 'learn', '瞄准射击', 2), ('charm', 'equip', '铁徽', 3))
        for field, method, value, index in examples:
            with self.subTest(method=method):
                self.stage.write_text(f'from heroes import Hero\ndef build_team():\n'
                                      f'    a=Hero("青","猎人",16,5)\n    a.{field}={value!r}\n    return [a]\n')
                self.issue('stage01.py',3,f'没有检测到该实例的 {method} 调用',index)
                self.stage.write_text(self.stage.read_text().replace(
                    f'a.{field}={value!r}',f'action=a.{method}\n    action({value!r})'))
                self.assertEqual(getattr(load_party(self.stage,index)[0], field), value)

    def test_invalid_stats_point_to_the_real_constructor(self):
        self.stage.write_text('from heroes import Hero\ndef build_team():\n'
                              '    guard=Hero("青","战士",24,4)\n'
                              '    scout=Hero("岚","猎人","12",7)\n    return [guard, scout]\n')
        self.assertEqual(self.issue('stage01.py',3,'正整数',1).line,4)

    def test_duplicate_and_applied_calls_have_real_receivers(self):
        self.stage.write_text('from heroes import Hero\ndef build_team():\n'
                              '    a=Hero("青","猎人",16,5)\n    a.learn("瞄准射击")\n'
                              '    a.learn("瞄准射击")\n    return [a]\n')
        self.assertEqual(self.issue('stage01.py',3,'2 次 learn',2).line,5)
        self.stage.write_text(self.stage.read_text().replace('    a.learn("瞄准射击")\n','',1))
        self.assertEqual(load_party(self.stage,2)[0].skill,'瞄准射击')

    def test_preserves_all_occupied_positions_and_each_invalid_field(self):
        self.stage.write_text('from heroes import Hero\ndef build_team():\n'
                              '    a=Hero("青","战士",24,4)\n'
                              '    b=Hero("红","猎人",16,7)\n'
                              '    c=Hero("白","牧师",0,False)\n'
                              '    c.equip("不存在")\n'
                              '    return [None,a,None,b,None,c]\n')
        issue = self.issue('stage01.py',3,'超出 4 点',5)
        self.assertEqual(issue.line,4)
        self.assertEqual([x['slot'] for x in issue.preview],[1,3,5])
        self.assertEqual(set(issue.slot_errors),{3,5})
        self.assertEqual(issue.preview[0]['name'],'青')
        self.assertEqual(issue.preview[1]['attack'],7)
        self.assertIn('超出 4 点',issue.slot_errors[3][0])
        problems = ' '.join(issue.slot_errors[5])
        for field in ('hp','attack','饰品'):
            self.assertIn(field, problems)
        self.assertEqual([(d['slots'], d['line']) for d in issue.details],
                         [([3],4), ([5],5), ([5],5), ([5],6)])
        self.assertTrue(all(d['hint'] for d in issue.details))

    def test_unknown_and_invalid_types_stay_inspectable(self):
        self.stage.write_text('from heroes import Hero\ndef build_team():\n'
                              '    a=Hero("青",[],object(),5)\n'
                              '    b=Hero("红","法师",12,5)\n'
                              '    return [None,a,None,None,Hero,b]\n')
        issue = self.issue('stage01.py',2,'Hero 类本身',1)
        self.assertEqual(set(issue.slot_errors),{1,4,5})
        self.assertEqual(issue.preview[0]['role'],'〈list〉')
        self.assertIn('第 3 关开放',' '.join(issue.slot_errors[5]))
        self.assertIn('职业',' '.join(issue.slot_errors[1]))
        from json import dumps
        dumps(issue.preview,allow_nan=False)

    def test_global_errors_have_no_invented_slots(self):
        self.cls.write_text('class Hero\n    pass\n')
        issue = self.issue('heroes.py',0,'SyntaxError')
        self.assertEqual(issue.preview,[])
        self.assertEqual(issue.slot_errors,{})

    def read_battle(self, index=0):
        from team_reader import TeamRead
        import time
        reader = TeamRead(self.stage, index)
        try:
            while True:
                team = reader.poll()
                if team is not None:
                    return team, reader.battle
                time.sleep(.005)
        finally:
            reader.close()

    def test_actual_decisions_drive_cooldowns_healing_and_reloads(self):
        answers = ROOT/'course-design/teacher-resources/S11-雾岭小队'
        reference = (answers/'heroes.py').read_text()
        self.cls.write_text(reference)
        self.stage.write_text((answers/'stage03.py').read_text())
        _, battle = self.read_battle(2)
        shots = [e for e in battle.events if e.actor==1]
        self.assertEqual([e.move for e in shots], ['瞄准射击','射箭','瞄准射击'])
        self.assertEqual([e.cooldowns[1]['瞄准射击'] for e in shots],[1,0,1])
        self.assertTrue(battle.won)
        stationary = reference.split('        available =')[0] + '        return {"动作": "普攻"}\n'
        self.cls.write_text(stationary)
        self.assertFalse(self.read_battle(2)[1].won)
        self.cls.write_text(reference)
        self.stage.write_text((answers/'stage06.py').read_text())
        _, battle = self.read_battle(5)
        self.assertTrue(battle.won)
        wave = next(e for e in battle.events if e.move=='火焰波')
        group = next(e for e in battle.events if e.move=='群体治疗')
        single = next(e for e in battle.events if e.move=='治疗术')
        self.assertEqual((wave.hp,wave.targets,wave.enemy_cooldowns[1]), ((23,14,10),(0,1,2),{'火焰波':2}))
        self.assertEqual((group.hp,group.targets, group.cooldowns[2]['群体治疗']), ((24,15,14),(0,1,2),2))
        self.assertEqual(single.targets,(2,))
        self.assertEqual(single.hp[2],12)
        self.assertEqual(self.read_battle(5)[1], battle)

    def test_invalid_intents_identify_actual_return_and_reject_state_tampering(self):
        start = CLASS.split('        ready =')[0]
        for statement in ('pass', 'return False', 'return 100', 'return self.atack', 'return "不存在"', 'return "瞄准射击"'):
            with self.subTest(statement=statement):
                self.cls.write_text(start+'        '+statement+'\n')
                with self.assertRaises(ClassIssue) as fail:
                    self.read_battle()
                issue=fail.exception
                self.assertEqual((issue.file,issue.step,issue.line),('heroes.py',4,len(start.splitlines())+1))
                self.assertEqual(set(issue.slot_errors),{0})
                self.assertIn('choose_action',issue.problem)
                self.assertEqual(issue.preview[0]['name'],'青')
        self.cls.write_text(CLASS.replace('def choose_action(', 'def choose('))
        with self.assertRaisesRegex(ClassIssue,'没有可调用的 choose_action') as missing:
            self.read_battle()
        self.assertEqual(missing.exception.line,1)
        self.cls.write_text(start+'        state["技能冷却"]["瞄准射击"]=0\n        return "瞄准射击"\n')
        self.stage.write_text(FIRST.replace('return [Hero("青","猎人",16,5)]',
                            'hero=Hero("青","猎人",16,5)\n    hero.learn("瞄准射击")\n    return [hero]'))
        with self.assertRaisesRegex(ClassIssue,"冷却中") as fail:
            self.read_battle(2)
        self.assertIn('第 2 回合',fail.exception.problem)
        self.stage.write_text(FIRST)
        with self.assertRaisesRegex(ClassIssue,"未学习"):
            self.read_battle(2)
        self.stage.write_text(FIRST.replace('猎人','牧师').replace('16,5','14,3'))
        self.cls.write_text(start+'        return "群体治疗"\n')
        with self.assertRaisesRegex(ClassIssue,"没有存活伤员"):
            self.read_battle(5)

    def test_new_gear_rules_keep_the_correct_source_line(self):
        reference = (ROOT / 'course-design/teacher-resources/S11-雾岭小队/heroes.py').read_text()
        self.cls.write_text(reference)
        stage = ('from heroes import Hero\ndef build_team():\n'
                 '    a = Hero("阿岚", "猎人", 12, 7)\n'
                 '    a.equip("短弓")\n    a.equip("治疗药水")\n    return [a]\n')
        self.stage.write_text(stage)
        team, _ = self.read_battle(1)
        self.assertEqual(team[0].gear, ("短弓", "治疗药水"))
        for item, message in (("长镜头", "无法识别"), ("寒冰箭", "法师")):
            with self.subTest(item=item):
                self.stage.write_text(stage.replace("治疗药水", item))
                self.assertEqual(self.issue("stage01.py", 3, message, 5).line, 5)
        self.stage.write_text(stage.replace('a.equip("治疗药水")', 'a.gear.append("治疗药水")'))
        self.issue("stage01.py", 3, "与这名队员实际调用 equip 的记录不一致", 1)
        self.cls.write_text(reference.replace('        self.gear = []', '    gear = []'))
        self.issue("heroes.py", 3, "另一名角色", 2)

    def test_invalid_dict_targets_pinpoint_student_return(self):
        answers = ROOT / 'course-design/teacher-resources/S11-雾岭小队'
        reference = (answers / 'heroes.py').read_text().split('        available =')[0]
        self.stage.write_text((answers / 'stage06.py').read_text())
        for action, problem in (
            ({"目标": "山巅守卫"}, "动作"),
            ({"动作": "普攻", "目标": "写错的名字"}, "写错的名字"),
            ({"动作": "普攻", "目标": "火种侍卫"}, "近身"),
        ):
            with self.subTest(action=action):
                self.cls.write_text(reference + '        return ' + repr(action) + '\n')
                with self.assertRaises(ClassIssue) as caught:
                    self.read_battle(5)
                issue = caught.exception
                self.assertEqual((issue.file, issue.line, issue.step),
                                 ('heroes.py', len(reference.splitlines()) + 1, 4))
                self.assertIn(problem, issue.problem)
                self.assertIn('动作', issue.hint)

    def test_ipc_returns_a_loaded_team_and_keeps_integer_slot_keys(self):
        self.stage.write_text(FIRST.replace('return [Hero','return [None, None, Hero'))
        self.assertEqual([(h.name,h.slot) for h in self.read_battle()[0]],[('青',2)])
        self.stage.write_text(self.stage.read_text().replace('16,5','16,7'))
        with self.assertRaises(ClassIssue) as fail:
            self.read_battle()
        self.assertEqual(set(fail.exception.slot_errors),{2})
        self.assertEqual(fail.exception.preview[0]['slot'],2)

if __name__ == '__main__':
    main()
