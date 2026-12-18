POINTS = {"近投": 2, "远投": 3}


def score_shot(zone, hit):
    # 任务 1：计算这一球的得分，并用 return 交回整数。
    # zone 是位置名称，hit 是是否命中。
    # 命中时从 POINTS 查出对应分值，投偏时得 0 分。
    pass


def round_total(shots, bonus=0):
    # 任务 2：依次计算本局的每一球，再在整局小计上加一次奖励。
    # shots 是一个列表，其中每个字典代表一球。
    # 字典的 "zone" 保存位置，"hit" 保存是否命中。
    total = 0
    for shot in shots:
        # 读取这一球的位置和命中情况，调用 score_shot 得到本球分数。
        # 将本球分数累加到 total。
        pass

    # 循环全部结束后，加上 bonus，用 return 交回整局总分。
    pass


def main():
    # 输入部分已完成。每球输入位置和命中标记，用一个空格隔开。
    # 例如：远投 1。1 表示命中，0 表示投偏。
    shots = []
    for i in range(3):
        zone, hit_text = input().split()
        shots.append({"zone": zone, "hit": hit_text == "1"})

    # 第四行输入挑战奖励，0 表示普通局，2 表示奖励 2 分。
    bonus = int(input())

    # 同一组三球结算两次。第一次使用默认奖励，第二次使用输入的奖励。
    normal = round_total(shots)
    challenge = round_total(shots, bonus)
    print("普通局", normal)
    print("挑战局", challenge)


main()
