"""运行本文件，在关卡地图选择任意一关查看三星编队。学生文件和原进度均不受影响。"""
import inspect
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def stage01(Hero):
    # 8 + 2 × 6 = 20 点。第二箭刚好打完木偶的 12 血。
    scout = Hero("阿岚", "猎人", 8, 6)
    return [scout, None, None, None, None, None]


def stage02(Hero):
    # 战士扛两下共掉 24 血。把后排用不到的生命点留出来。
    guard = Hero("岩青", "战士", 25, 3)
    scout = Hero("阿岚", "猎人", 2, 7)
    return [guard, None, None, None, scout, None]


def stage03(Hero):
    # 法师在前排出手，法术绕过物抗；身后的猎人继续打穿甲箭。
    mage = Hero("丹霞", "法师", 15, 3)
    scout = Hero("阿岚", "猎人", 12, 7)
    mage.equip("炎爆术")
    scout.equip("瞄准射击")
    return [mage, None, None, None, scout, None]


def stage04(Hero):
    # 战士用铁徽扛两轮，给后排高攻击法师留下三次出手机会。
    guard = Hero("岩青", "战士", 22, 5)
    mage = Hero("丹霞", "法师", 8, 7)
    guard.equip("铁徽")
    guard.equip("重击")
    guard.equip("破甲斩")
    mage.equip("炎爆术")
    return [guard, None, None, None, mage, None]


def stage05(Hero):
    # 守卫法抗为 0。给法师调高攻击，把唯一的磨刀石也交给他。
    guard = Hero("岩青", "战士", 24, 4)
    mage = Hero("丹霞", "法师", 6, 8)
    guard.equip("破甲斩")
    mage.equip("炎爆术")
    mage.equip("寒冰箭")
    mage.equip("磨刀石")
    return [guard, None, None, None, mage, None]


def stage06(Hero):
    # 课堂上把下面的选人循环放进 Hero.choose_action 的猎人分支即可。
    # 演示文件单独定义猎人的出手方式，方便和前五关的编队做比较。
    class Hunter(Hero):
        def choose_action(self, state):
            # 两回合集中射后排。如果侍卫已倒下，沿用参考 Hero 的选招规则。
            for enemy in state["敌方"]:
                if enemy and enemy.hp > 0 and enemy.row == "后排":
                    move = "瞄准射击" if "瞄准射击" in state["可用技能"] else "普攻"
                    return {"动作": move, "目标": enemy.name}
            return super().choose_action(state)

    guard = Hero("岩青", "战士", 24, 4)
    scout = Hunter("阿岚", "猎人", 12, 7)
    medic = Hero("小满", "牧师", 14, 3)
    guard.equip("铁徽")
    guard.equip("重击")
    guard.equip("破甲斩")
    scout.equip("短弓")
    scout.equip("瞄准射击")
    medic.equip("治疗术")
    medic.equip("群体治疗")
    return [guard, None, None, scout, None, medic]


def write_reference(folder, heroes_file):
    shutil.copyfile(heroes_file, folder / "heroes.py")
    for build in (stage01, stage02, stage03, stage04, stage05, stage06):
        source = inspect.getsource(build).replace(f"def {build.__name__}(Hero):", "def build_team():", 1)
        (folder / f"{build.__name__}.py").write_text("from heroes import Hero\n\n\n" + source, encoding="utf-8")
    # 第七关三星要求提速，猎人与炼金师先合力打掉治疗小怪。
    camp = (heroes_file.parent / "stage07.py").read_text(encoding="utf-8")
    camp = camp.replace('if self.role == "炼金师":', 'if self.role in ("猎人", "炼金师"):')
    (folder / "stage07.py").write_text(camp, encoding="utf-8")
    for filename in ("stage08.py", "stage09.py"):
        shutil.copyfile(heroes_file.parent / filename, folder / filename)


def main():
    here = Path(__file__).resolve().parent
    if (here / "参考编队").is_dir():  # 解压后的教学资料包
        game = here.parent / "学生工程"
        heroes = here / "参考编队" / "heroes.py"
    else:  # 教材源目录
        game = here.parents[2] / "courseware" / "working" / "雾岭小队"
        heroes = here / "heroes.py"
    sys.path.insert(0, str(game))
    from play import main as play
    with TemporaryDirectory() as directory:
        folder = Path(directory)
        write_reference(folder, heroes)
        play(folder, demo=True)


if __name__ == "__main__":
    main()
