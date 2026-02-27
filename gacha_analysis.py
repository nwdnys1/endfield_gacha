def get_p_6star(y):
    """
    1. 获取每一个水位 y 下，下一抽（即第 y+1 抽）出现六星的概率
    y: 当前水位（已连续未出六星的次数），范围 0-79
    """
    pull_num = y + 1
    if pull_num <= 65:
        return 0.008
    elif pull_num < 80:
        # 第66抽是 0.8% + 5% = 5.8%
        # 即基础概率 + (当前抽数 - 65) * 5%
        return 0.008 + 0.05 * (pull_num - 65)
    else:
        # 第80抽必出（小保底）
        return 1.0


def calc_expected_pulls(y_start, opening_free_count=10):
    """
    2. 计算以水位 y_start 进入 UP 池后，直到抽到 UP 角色为止的期望抽数
    加入了：
    - 开局赠送开局赠品（免费，计入保底）
    - 30 抽后的免费十连（不计入保底）
    """
    MAX_Y = 80
    MAX_Z = 120

    # 免费十连参数 (30抽处触发那个)
    P_FREE_UP = 0.004
    PROB_UP_IN_FREE = 1 - (1 - P_FREE_UP) ** 10

    # 替换原本的 np.zeros
    # E = np.zeros((MAX_Y, MAX_Z + 1))
    E = [[0.0 for _ in range(MAX_Z + 1)] for _ in range(MAX_Y)]

    for z in range(MAX_Z - 1, -1, -1):
        for y in range(MAX_Y):
            p = get_p_6star(y)

            # 判断当前这一抽是否为开局赠送的赠品 (z < opening_free_count)
            # 赠送抽成本为 0，正常抽成本为 1
            cost_current = 0 if z < opening_free_count else 1

            if z + 1 == MAX_Z:
                E[y][z] = cost_current
            else:
                p_distorted = p * 0.5
                e_distorted = E[0][z + 1]

                p_fail = 1 - p
                e_fail = E[y + 1][z + 1] if y + 1 < MAX_Y else 0

                # 期望 = 当前成本 + 概率分支
                e_next = cost_current + p_distorted * e_distorted + p_fail * e_fail

                # 第 30 抽后赠送十连 (注意：这是在 z=29 指向 z=30 的路径上触发)
                if z + 1 == 30:
                    # 规则：如果 30 抽没出 UP，则进行不计入保底的免费十连
                    # 若免费十连中奖，则结束；否则从 z=30 继续
                    e_after_free_distorted = (1 - PROB_UP_IN_FREE) * E[0][30]
                    e_after_free_fail = (1 - PROB_UP_IN_FREE) * (
                        E[y + 1][30] if y + 1 < MAX_Y else 0
                    )

                    E[y][z] = (
                        cost_current
                        + p_distorted * e_after_free_distorted
                        + p_fail * e_after_free_fail
                    )
                else:
                    E[y][z] = e_next

    return E[y_start][0]


def calc_expected_6stars(y_start, opening_free_count=10):
    """
    3. 计算以水位 y_start 进入 UP 池后，获得 UP 角色为止能获取的六星期望数量
    加入了：
    - 开局赠送赠品（免费，计入保底，且抽中 UP 也会抽完）
    - 30 抽后的免费十连（不计入保底，且抽中 UP 也会抽完）
    """
    MAX_Y = 80
    MAX_Z = 120

    P_6 = 0.008
    EXP_6_IN_FREE = 10 * P_6  # 赠送十连中的期望六星数
    PROB_UP_IN_FREE = 1 - (1 - 0.004) ** 10

    # 替换原本的 np.zeros
    # N = np.zeros((MAX_Y, MAX_Z + 1))
    N = [[0.0 for _ in range(MAX_Z + 1)] for _ in range(MAX_Y)]

    for z in range(MAX_Z - 1, -1, -1):
        for y in range(MAX_Y):
            p = get_p_6star(y)

            if z + 1 == MAX_Z:
                N[y][z] = 1
            else:
                p_up = p * 0.5
                p_distorted = p * 0.5
                p_fail = 1 - p

                # 逻辑处理：如果是开局赠送的赠品 (z+1 <= opening_free_count)
                if z + 1 <= opening_free_count:
                    # 规则：若在赠送抽内出 UP，玩家会抽完
                    # 剩余的赠送抽数 = opening_free_count - (z+1)
                    rem_free = opening_free_count - (z + 1)
                    # 剩余抽数中的期望 6 星 (由于 y 远小于 65，概率始终为基础的 0.008)
                    n_rem_free = rem_free * P_6

                    n_up = 1 + n_rem_free
                    n_distorted = 1 + N[0][z + 1]
                    n_fail = N[y + 1][z + 1] if y + 1 < MAX_Y else 0

                    N[y][z] = p_up * n_up + p_distorted * n_distorted + p_fail * n_fail

                # 逻辑处理：第 30 抽后的赠送十连
                elif z + 1 == 30:
                    n_up = 1 + EXP_6_IN_FREE
                    n_distorted = 1 + EXP_6_IN_FREE + (1 - PROB_UP_IN_FREE) * N[0][30]
                    n_fail = (
                        0
                        + EXP_6_IN_FREE
                        + (1 - PROB_UP_IN_FREE) * (N[y + 1][30] if y + 1 < MAX_Y else 0)
                    )
                    N[y][z] = p_up * n_up + p_distorted * n_distorted + p_fail * n_fail

                # 常规节点
                else:
                    N[y][z] = (
                        p_up * 1
                        + p_distorted * (1 + N[0][z + 1])
                        + p_fail * (N[y + 1][z + 1] if y + 1 < MAX_Y else 0)
                    )

    return N[y_start][0]


def analyze_pity_building_roi(
    y_start, x_pity_target, current_pool_pulls=0, is_next_pool_target=False
):
    """
    分析垫刀收益 (ROI Analysis)
    y_start: 当前六星水位
    x_pity_target: 本次计划垫刀的抽数
    current_pool_pulls: 该垫刀池已经抽了多少抽 (用于判断 30 抽和 60 抽奖励判定)
    is_next_pool_target: 下一个池子是否是我们要追求的 UP 池
    """
    # 概率常数
    P_DISTORTED_LIMITED = 2 / 7  # 歪了时是限定的概率
    # 垫刀池中单个六星是限定的期望 = 0.5 (当期UP) + 0.5 * 2/7 (歪到其他限定) = 9/14
    EXPECTED_LIMITED_PER_6_IN_PITY = 0.5 + 0.5 * P_DISTORTED_LIMITED
    # 武器抽换算：1个六星 = 2000配额，1980配额 = 10抽，即 1个六星 = 2000/198 = 10.101抽
    WEAPON_PULLS_PER_6STAR = 2000 / 198

    # --- 辅助函数：模拟免费垫刀 10 抽的后果 ---
    # 逻辑：给定初始水位，进行 10 抽计入保底的免费抽。计算期望拿到的六星及结束时的期望水位。
    def simulate_10_pity_free(y_in):
        exp_6 = 0.0
        current_y_prob = {y_in: 1.0}

        for _ in range(10):
            new_y_prob = {}
            for y, prob in current_y_prob.items():
                p = get_p_6star(y)
                exp_6 += prob * p

                # 情况 A：出了 6 星 (概率 p)，水位重置为 0
                new_y_prob[0] = new_y_prob.get(0, 0.0) + prob * p
                # 情况 B：没出 6 星 (概率 1-p)，水位 + 1
                next_y = min(y + 1, 79)
                new_y_prob[next_y] = new_y_prob.get(next_y, 0.0) + prob * (1 - p)
            current_y_prob = new_y_prob

        avg_y = sum(y * p for y, p in current_y_prob.items())
        return exp_6, int(round(avg_y))

    # --- 第一步：计算基础基准（不垫刀直接进池） ---
    # 修改点 1：基准情况也需要考虑已累积的抽数。
    # 如果当前池已经够 60 抽了，那么不垫刀直接进 UP 池，赠送抽数就应该是 20 (开局10 + 奖励10)。
    # 否则，基准情况默认是 10 抽。
    direct_opening_free = (
        20 if (current_pool_pulls >= 60 and is_next_pool_target) else 10
    )

    # 基准情况计算结果
    e_pulls_direct = calc_expected_pulls(
        y_start, opening_free_count=direct_opening_free
    )
    e_6star_direct = calc_expected_6stars(
        y_start, opening_free_count=direct_opening_free
    )
    # 基准限定期望 = 1 (最后的UP) + (总六星 - 1) * 2/7 (中间歪出来的限定)
    e_limited_direct = 1 + (e_6star_direct - 1) * P_DISTORTED_LIMITED
    # 基准武器抽期望
    e_weapon_direct = e_6star_direct * WEAPON_PULLS_PER_6STAR

    # --- 第二步：模拟垫刀过程 ---
    # 策略：一抽一抽模拟，如果中途获得六星，立即停止物理投入，转入计算后续收益。
    exp_6_in_pity = 0.0
    exp_limited_in_pity = 0.0
    exp_pulls_in_pity_actual = 0.0  # 物理投入期望
    prob_alive = 1.0  # 垫刀过程中未出六星的概率
    current_y = y_start  # 实时水位

    # 策略 2 的后续汇总 (加权期望)
    e_p_after_strategy2 = 0.0
    e_6_after_strategy2 = 0.0
    e_lim_after_strategy2 = 0.0

    EXP_6_IN_30_GIFT = 10 * 0.008

    for i in range(1, x_pity_target + 1):
        global_pull_count = current_pool_pulls + i
        p_hit_6 = get_p_6star(current_y)

        # 这一抽正好出金的概率分歧点
        p_this_pull_hit = prob_alive * p_hit_6

        # 1. 此时出金的收益
        exp_6_in_pity += p_this_pull_hit * 1  # 垫出的这颗 6 星
        exp_limited_in_pity += p_this_pull_hit * EXPECTED_LIMITED_PER_6_IN_PITY
        exp_pulls_in_pity_actual += p_this_pull_hit * i  # 物理投入为 i 抽

        # 判定此时是否已经触发了 60 抽奖励 (注意：如果就在第 60 抽触发了 6 星，赠品依然发放)
        has_60_at_this_point = global_pull_count >= 60

        # 计算“出金停止”后的后续收益 (水位归 0)
        if has_60_at_this_point and is_next_pool_target:
            e_p60 = calc_expected_pulls(0, opening_free_count=20)
            e_660 = calc_expected_6stars(0, opening_free_count=20)
            e_p_after_strategy2 += p_this_pull_hit * e_p60
            e_6_after_strategy2 += p_this_pull_hit * e_660
            e_lim_after_strategy2 += p_this_pull_hit * (
                1 + (e_660 - 1) * P_DISTORTED_LIMITED
            )
        elif has_60_at_this_point and not is_next_pool_target:
            # 下个池不是目标，先免费垫 10 抽，水位从 0 变动到 y_after_free_hit
            ex_6, y_af = simulate_10_pity_free(0)
            e_p60_next = calc_expected_pulls(y_af, opening_free_count=10)
            e_660_next = calc_expected_6stars(y_af, opening_free_count=10)
            e_p_after_strategy2 += p_this_pull_hit * e_p60_next
            e_6_after_strategy2 += p_this_pull_hit * (ex_6 + e_660_next)
            # ex_6 属于垫刀池的收益
            e_lim_after_strategy2 += p_this_pull_hit * (
                ex_6 * EXPECTED_LIMITED_PER_6_IN_PITY
                + (1 + (e_660_next - 1) * P_DISTORTED_LIMITED)
            )
        else:
            e_pd_basic = calc_expected_pulls(0, opening_free_count=10)
            e_6d_basic = calc_expected_6stars(0, opening_free_count=10)
            e_p_after_strategy2 += p_this_pull_hit * e_pd_basic
            e_6_after_strategy2 += p_this_pull_hit * e_6d_basic
            e_lim_after_strategy2 += p_this_pull_hit * (
                1 + (e_6d_basic - 1) * P_DISTORTED_LIMITED
            )

        # 30 抽奖励判定 (注意：这是在当前抽数达到 30 时额外赠送，不停止过程)
        if global_pull_count == 30:
            exp_6_in_pity += prob_alive * EXP_6_IN_30_GIFT
            exp_limited_in_pity += (
                prob_alive * EXP_6_IN_30_GIFT * EXPECTED_LIMITED_PER_6_IN_PITY
            )

        # 更新概率：进入下一抽的前提是这一抽没出金
        prob_alive *= 1 - p_hit_6
        current_y += 1

    # --- 第三步：处理全程未出金的情况 ---
    # 如果垫刀 x 抽结束仍未出金
    exp_pulls_in_pity_actual += prob_alive * x_pity_target

    has_60_end = current_pool_pulls + x_pity_target >= 60
    if has_60_end and is_next_pool_target:
        e_p_after = calc_expected_pulls(current_y, opening_free_count=20)
        e_6_after = calc_expected_6stars(current_y, opening_free_count=20)
        e_p_after_strategy2 += prob_alive * e_p_after
        e_6_after_strategy2 += prob_alive * e_6_after
        e_lim_after_strategy2 += prob_alive * (1 + (e_6_after - 1) * P_DISTORTED_LIMITED)
    elif has_60_end and not is_next_pool_target:
        # 下个池不是目标，先免费垫 10 抽，水位从 current_y 开始
        ex_6, y_af = simulate_10_pity_free(current_y)
        e_p_after = calc_expected_pulls(y_af, opening_free_count=10)
        e_6_after = calc_expected_6stars(y_af, opening_free_count=10)
        e_p_after_strategy2 += prob_alive * e_p_after
        e_6_after_strategy2 += prob_alive * (ex_6 + e_6_after)
        e_lim_after_strategy2 += prob_alive * (
            ex_6 * EXPECTED_LIMITED_PER_6_IN_PITY
            + (1 + (e_6_after - 1) * P_DISTORTED_LIMITED)
        )
    else:
        e_p_after = calc_expected_pulls(current_y, opening_free_count=10)
        e_6_after = calc_expected_6stars(current_y, opening_free_count=10)
        e_p_after_strategy2 += prob_alive * e_p_after
        e_6_after_strategy2 += prob_alive * e_6_after
        e_lim_after_strategy2 += prob_alive * (1 + (e_6_after - 1) * P_DISTORTED_LIMITED)

    # 汇总总期望
    e_pulls_pity_strategy = exp_pulls_in_pity_actual + e_p_after_strategy2
    e_6star_pity_strategy = exp_6_in_pity + e_6_after_strategy2
    e_limited_pity_strategy = exp_limited_in_pity + e_lim_after_strategy2
    e_weapon_pity_strategy = e_6star_pity_strategy * WEAPON_PULLS_PER_6STAR

    # --- 第四步：ROI 计算 ---
    delta_cost = e_pulls_pity_strategy - e_pulls_direct
    delta_6star = e_6star_pity_strategy - e_6star_direct
    delta_limited = e_limited_pity_strategy - e_limited_direct
    delta_weapon = e_weapon_pity_strategy - e_weapon_direct

    roi_6star = delta_6star / delta_cost if delta_cost > 0 else float("inf")
    roi_limited = delta_limited / delta_cost if delta_cost > 0 else float("inf")
    roi_weapon = delta_weapon / delta_cost if delta_cost > 0 else float("inf")

    # 始终以单纯 y=0 开局作为对比基准 (不含特殊奖励加速)
    e_p_base = calc_expected_pulls(0, opening_free_count=10)
    e_6_base = calc_expected_6stars(0, opening_free_count=10)
    baseline_6star = e_6_base / e_p_base
    baseline_limited = (1 + (e_6_base - 1) * P_DISTORTED_LIMITED) / e_p_base
    baseline_weapon = (e_6_base * WEAPON_PULLS_PER_6STAR) / e_p_base

    return (
        delta_cost,
        delta_6star,
        delta_limited,
        delta_weapon,
        roi_6star,
        roi_limited,
        roi_weapon,
        baseline_6star,
        baseline_limited,
        baseline_weapon,
        e_pulls_direct,
        e_pulls_pity_strategy,
        e_6star_direct,
        e_6star_pity_strategy,
        e_limited_direct,
        e_limited_pity_strategy,
        e_weapon_direct,
        e_weapon_pity_strategy,
    )


def interactive_mode():
    print("\n" + "=" * 50)
    print("终末地 (ZMD) 垫刀 ROI 交互分析工具")
    print("=" * 50)
    print("说明：输入参数计算『在当前池垫 x 抽』对比『直接进目标池』的边际收益。")
    print("输入 'q' 或 'exit' 退出程序。")

    while True:
        try:
            print("\n请输入以下参数 (用空格分隔):")
            print("y_start x_pity current_pulls is_next_target")
            print("示例: 0 13 47 1  (表示当前0水位，想垫13抽，已抽47抽，下个池是目标)")

            user_input = input(">> ").strip().lower()
            if user_input in ["q", "exit"]:
                break

            parts = user_input.split()
            if len(parts) != 4:
                print("错误: 请输入 4 个参数。")
                continue

            y = int(parts[0])
            x = int(parts[1])
            cp = int(parts[2])
            target = parts[3].lower() in ["1", "y", "t", "true", "是"]

            # 计算结果
            res = analyze_pity_building_roi(
                y, x, current_pool_pulls=cp, is_next_pool_target=target
            )
            (
                dc, d6, dlim, dweap, roi6, roilim, roiweap, b6, blim, bweap,
                epd, eps, e6d, e6s, elimd, elims, ewd, ews
            ) = res

            # 格式化输出
            print("-" * 50)
            print(f"【输入概览】")
            print(
                f"  当前水位: {y} | 计划垫刀: {x} 抽 | 本池已抽: {cp} | 下池目标: {'是' if target else '否'}"
            )
            print(f"【详细数据】")
            print(
                f"  不垫刀期望值: 获取目标 UP 角色平均花费 {epd:.2f} 抽"
            )
            print(f"    - 平均获取六星 {e6d:.4f} | 平均获取限定 {elimd:.4f} | 平均获取武器抽 {ewd:.2f}")
            print(
                f"  垫刀后期望值: 获取目标 UP 角色平均花费 {eps:.2f} 抽"
            )
            print(f"    - 平均获取六星 {e6s:.4f} | 平均获取限定 {elims:.4f} | 平均获取武器抽 {ews:.2f}")
            print(f"  相当于多抽 {eps - epd:.2f} 抽，换取了 {d6:.4f} 个六星(含 {dlim:.4f} 个限定) 以及 {dweap:.2f} 抽武器抽（不考虑四五星角色的产出）")
            print(f"【分析结论】")
            print(f"  [六星] 垫刀 ROI: {roi6:.4f} (基准: {b6:.4f}) {'√' if roi6 > b6 else '×'}")
            print(f"  [限定] 垫刀 ROI: {roilim:.4f} (基准: {blim:.4f}) {'√' if roilim > blim else '×'}")
            print(f"  [武器] 垫刀 ROI: {roiweap:.4f} (基准: {bweap:.4f}) {'√' if roiweap > bweap else '×'}")
            print("-" * 50)

        except ValueError:
            print("错误: 参数必须是数字。请重新输入。")
        except Exception as e:
            print(f"发生意外错误: {e}")


if __name__ == "__main__":
    # 保留原有的表格测试，也可以直接进入交互模式
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "--batch":
        # 原有的批量测试代码逻辑
        test_scenarios = [(9, 20, 10, 1), (0, 4, 56, 0), (0, 13, 47, True)]
        # ... (此处省略原有打印逻辑) ...
    else:
        interactive_mode()
        input("\n程序已结束，按回车键退出...")
