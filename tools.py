import numpy as np
import matplotlib.pyplot as plt
from gacha_analysis import get_p_6star, calc_expected_6stars, calc_expected_pulls


def plot_up_distribution(y_start=0):
    """
    可视化从初始水位 y_start 进入 UP 池情况下，每一抽出现 UP 角色的概率分布
    """
    MAX_Y = 80
    MAX_Z = 120

    # Pr[y, i] 表示进行了 i 抽后，仍未获得 UP 角色，且当前 6 星水位为 y 的概率
    Pr = np.zeros((MAX_Y, MAX_Z))
    Pr[y_start, 0] = 1.0  # 初始状态：0抽，水位 y_start

    up_probs = []  # 记录每一抽获得 UP 的概率 P(X=i)

    # 免费十连参数
    P_FREE_UP = 0.004
    PROB_UP_IN_FREE = 1 - (1 - P_FREE_UP) ** 10

    for i in range(1, MAX_Z + 1):
        current_up_p = 0.0
        # 如果是第120抽，必出UP
        if i == MAX_Z:
            # 此时前 119 抽未出的总概率就是第 120 抽出的概率
            current_up_p = np.sum(Pr[:, i - 1])
            up_probs.append(current_up_p)
            break

        # 否则，计算在各水位 y 下获得 UP 的概率
        for y in range(MAX_Y):
            if Pr[y, i - 1] == 0:
                continue

            p6 = get_p_6star(y)
            # 1. 第 i 抽本体出 UP 的概率
            p_get_up_now = Pr[y, i - 1] * p6 * 0.5
            current_up_p += p_get_up_now

            # 2. 计算剩余（没出UP）的情况
            p_distorted = Pr[y, i - 1] * p6 * 0.5  # 歪了
            p_fail = Pr[y, i - 1] * (1 - p6)  # 没出 6 星

            # 修改点：在第 30 抽结算后，处理免费十连
            if i == 30:
                # 凡是第 30 抽没出 UP 的，都进入免费十连
                p_not_up_at_30 = p_distorted + p_fail

                # 免费十连中获得 UP 的概率
                p_up_in_free = p_not_up_at_30 * PROB_UP_IN_FREE
                current_up_p += p_up_in_free

                # 没在免费十连中获得 UP 的，水位于 i+1 抽结算
                # 状态转移：
                # 如果是歪了进入十连且没中UP：水位重置为 0
                Pr[0, i] += p_distorted * (1 - PROB_UP_IN_FREE)
                # 如果是没出6星进入十连且没中UP：水位+1
                if y + 1 < MAX_Y:
                    Pr[y + 1, i] += p_fail * (1 - PROB_UP_IN_FREE)
            else:
                # 正常状态转移
                Pr[0, i] += p_distorted
                if y + 1 < MAX_Y:
                    Pr[y + 1, i] += p_fail

        up_probs.append(current_up_p)

    # 绘制分布图
    plt.figure(figsize=(12, 6))
    plt.bar(
        range(1, MAX_Z + 1), up_probs, color="skyblue", label=f"P(N=i) at y={y_start}"
    )

    # 动态计算保底触发位置
    soft_pity_pos = 66 - y_start
    hard_pity_pos = 80 - y_start

    if soft_pity_pos > 0:
        plt.axvline(
            x=soft_pity_pos,
            color="red",
            linestyle="--",
            label=f"Soft Pity (Pull {soft_pity_pos})",
        )
    else:
        plt.text(
            1,
            max(up_probs) * 0.9,
            "Already in Soft Pity",
            color="red",
            fontweight="bold",
        )

    if hard_pity_pos > 0:
        plt.axvline(
            x=hard_pity_pos,
            color="orange",
            linestyle="--",
            label=f"Hard Pity (Pull {hard_pity_pos})",
        )

    plt.axvline(x=30, color="green", linestyle=":", label="Free 10-Pull (30)")
    plt.title(f"UP Character Probability Distribution (Starting at y={y_start})")
    plt.xlabel("Pull Number in UP Pool")
    plt.ylabel("Probability")
    plt.legend()
    plt.grid(axis="y", alpha=0.3)

    # 保存图片
    filename = f"up_dist_y{y_start}.png"
    plt.savefig(filename)
    print(f"概率分布图已生成并保存为 '{filename}'")

    return up_probs


def get_prob_at_z(y_start, z_pull):
    """
    计算在初始水位 y_start 下，进入 UP 池后第 z_pull 抽正好获得 UP 角色的概率
    """
    if z_pull < 1 or z_pull > 120:
        return 0.0

    MAX_Y = 80
    MAX_Z = 120
    P_FREE_UP = 0.004
    PROB_UP_IN_FREE = 1 - (1 - P_FREE_UP) ** 10

    # Pr[y, i] 表示进行了 i 抽后，仍未获得 UP 角色，且当前 6 星水位为 y 的概率
    # i 是已进行的抽数计数
    Pr = np.zeros((MAX_Y, MAX_Z))
    Pr[y_start, 0] = 1.0

    for i in range(1, z_pull + 1):
        current_up_p = 0.0
        # 大保底判定
        if i == MAX_Z:
            current_up_p = np.sum(Pr[:, i - 1])
            return current_up_p

        # 用于存储下一抽的状态转移
        next_Pr = np.zeros(MAX_Y)

        for y in range(MAX_Y):
            if Pr[y, i - 1] == 0:
                continue

            p6 = get_p_6star(y)
            # 1. 第 i 抽本体出 UP 的概率
            p_get_up_now = Pr[y, i - 1] * p6 * 0.5
            current_up_p += p_get_up_now

            # 2. 计算没出 UP 的状态转移
            p_distorted = Pr[y, i - 1] * p6 * 0.5
            p_fail = Pr[y, i - 1] * (1 - p6)

            if i == 30:
                # 进入 30 抽后赠送十连逻辑
                p_not_up_at_30 = p_distorted + p_fail
                current_up_p += p_not_up_at_30 * PROB_UP_IN_FREE

                # 状态转移到下一抽 (i=30 结算后，供 i=31 使用)
                next_Pr[0] += p_distorted * (1 - PROB_UP_IN_FREE)
                if y + 1 < MAX_Y:
                    next_Pr[y + 1] += p_fail * (1 - PROB_UP_IN_FREE)
            else:
                next_Pr[0] += p_distorted
                if y + 1 < MAX_Y:
                    next_Pr[y + 1] += p_fail

        if i == z_pull:
            return current_up_p

        # 更新 Pr 矩阵中下一抽对应的列
        Pr[:, i] = next_Pr

    return 0.0


def plot_6star_expectancy():
    """
    绘制不同初始水位 y_start 下在 UP 池获取六星总数的期望折线图
    """
    y_range = range(0, 80)
    expectancies = [calc_expected_6stars(y, opening_free_count=0) for y in y_range]

    plt.figure(figsize=(10, 6))
    plt.plot(
        y_range,
        expectancies,
        marker=".",
        color="purple",
        linewidth=2,
        label="Expected 6* Count",
    )

    plt.title("Expected Total 6* Harvested vs. Initial Water Level (y)")
    plt.xlabel("Initial Water Level y")
    plt.ylabel("Expected 6* Count")
    plt.grid(True, linestyle="--", alpha=0.3)
    plt.legend()

    filename = "exp_6stars_curve.png"
    plt.savefig(filename)
    print(f"六星期望数量折线图已生成并保存为 '{filename}'")


def plot_expected_pulls_curve():
    """
    绘制不同初始水位 y_start 下，在 UP 池获取 UP 角色所需的期望物理抽数折线图
    （注意：此处仅计算进入 UP 池后的真实支出，不计入之前的垫刀投入）
    """
    y_range = range(0, 80)
    # 默认假设每个 UP 池都有 10 抽开局赠送
    expectancies = [calc_expected_pulls(y, opening_free_count=0) for y in y_range]

    plt.figure(figsize=(10, 6))
    plt.plot(
        y_range,
        expectancies,
        marker=".",
        color="teal",
        linewidth=2,
        label="Expected Physical Pulls",
    )

    # 标注几个关键点
    plt.annotate(
        f"y=0: {expectancies[0]:.1f}",
        (0, expectancies[0]),
        textcoords="offset points",
        xytext=(0, 10),
        ha="center",
    )
    plt.annotate(
        f"y=65: {expectancies[65]:.1f}",
        (65, expectancies[65]),
        textcoords="offset points",
        xytext=(0, 10),
        ha="center",
    )

    plt.title("Expected Physical Pulls to get UP vs. Initial Water Level (y)")
    plt.xlabel("Initial Water Level y (Starting at UP Pool)")
    plt.ylabel("Expected Physical Pulls (Cost)")
    plt.grid(True, linestyle="--", alpha=0.3)
    plt.legend()

    filename = "exp_pulls_curve.png"
    plt.savefig(filename)
    print(f"期望抽数折线图已生成并保存为 '{filename}'")
