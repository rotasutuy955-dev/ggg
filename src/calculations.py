"""
Расчёт ШИП — вариант 1 (Агафонов А.П.).

Расчёты для курсового проекта «Расчет широтно-импульсного преобразователя
напряжения». Все вычисления выполняются с двойной точностью; в документ
выводятся округлённые значения (3 значащие цифры), как в исходнике.
"""
from __future__ import annotations

import math
from dataclasses import dataclass


# ---------------------------------------------------------------------------
# Исходные данные (вариант 1, Агафонов А.П.)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class InitialData:
    U_d: float = 3000.0       # В, номинальное напряжение источника питания
    U_n: float = 1500.0       # В, номинальное напряжение двигателя
    I_p: float = 450.0        # А, расчётный ток двигателя
    N: int = 4                # шт., число тяговых двигателей
    tq_group: int = 5         # группа по времени выключения тиристора
    lam: float = 0.4          # коэффициент заполнения
    T_a: float = 41.0         # °C, температура окружающей среды
    V: float = 5.0            # м/с, скорость охлаждающего воздуха


# Связь группы tq с временем выключения, мкс
TQ_MAP = {3: 16, 4: 20, 5: 25, 6: 32, 7: 40}


# ---------------------------------------------------------------------------
# Раздел 2. Параметры цепи нагрузки
# ---------------------------------------------------------------------------
def section2(d: InitialData):
    n_d = int(round(d.U_d / d.U_n))                # 2.1
    a_d = int(round(d.N / n_d))                    # 2.2
    k_pe = 1.5                                     # коэффициент эксплуатационной перегрузки
    I_n = d.I_p / k_pe                             # 2.3, А
    P_n = d.U_n * I_n / 1000.0                     # 2.4, кВт
    r_d = (0.03 + 6.0 / (P_n * 1000.0 + 100.0)) * d.U_n / I_n   # 2.5, Ом
    r_Lc = 5e-2                                    # Ом
    dU_shch = 2.0                                  # В
    dU = d.I_p * (n_d * r_d + r_Lc) + n_d * dU_shch           # 2.6, В
    return dict(n_d=n_d, a_d=a_d, k_pe=k_pe, I_n=I_n, P_n=P_n,
                r_d=r_d, r_Lc=r_Lc, dU_shch=dU_shch, dU=dU)


# ---------------------------------------------------------------------------
# Раздел 4. Параметры узла коммутации
# ---------------------------------------------------------------------------
def section4(d: InitialData, s2):
    alpha = 0.85
    k_h = 1.5
    gamma = 3.0
    U_dmin = 0.75 * d.U_d
    tq = TQ_MAP[d.tq_group] * 1e-6                              # с

    C_k = (d.I_p * tq * k_h * gamma) / (2 * alpha * U_dmin * math.acos(1.0 / k_h))   # 4.1
    C_0 = (d.I_p * tq) / (alpha * U_dmin)                                            # 4.2
    L_k = (C_0 * U_dmin ** 2) / (k_h ** 2 * d.I_p ** 2)                              # 4.3

    # Выбран тиристор ТАИ143-800: I_T(AV)=800А; (di/dt)_crit = 1200 А/мкс
    didt_crit = 1200e6                                                              # А/с
    U_cmax = 1.3 * d.U_d                                                            # 4.4*
    L_p = U_cmax / didt_crit                                                        # 4.4

    p = math.sqrt(L_k / C_k)                                                        # 4.5
    I_cmax = alpha * U_dmin / p                                                     # 4.6
    k_curr = I_cmax / d.I_p                                                         # 4.7  (отношение токов)

    dt_pp = math.pi * math.sqrt(L_p * C_k)                                          # 4.9
    omega_k = 1.0 / math.sqrt(L_k * C_k)                                            # 4.10
    # В формулах 4.11, 4.13, 4.14 фигурирует «k» вида U_d/(I_p·√(L_k/C_k))
    k_volt = d.U_d / (d.I_p * p)                                                    # 4.12
    dt_z = (1 / omega_k) * math.asin(1 / k_volt)                                    # 4.11
    dt_k = (2 / omega_k) * math.asin(1 / k_volt)                                    # 4.13
    dt_doz = (
        C_k * alpha * U_dmin * (k_volt - math.sqrt(k_volt ** 2 - 1))
    ) / (d.I_p * k_volt)                                                            # 4.14

    f_max = s2["dU"] / (U_cmax * (dt_pp + dt_z + dt_k + dt_doz))                    # 4.8
    # Принимаем f = округление до ближайшего «удобного» десятка вверх
    f = math.ceil(f_max / 10.0) * 10.0

    return dict(alpha=alpha, k_h=k_h, gamma=gamma, U_dmin=U_dmin, tq=tq,
                C_k=C_k, C_0=C_0, L_k=L_k, didt_crit=didt_crit, U_cmax=U_cmax,
                L_p=L_p, p=p, I_cmax=I_cmax, k_curr=k_curr, k_volt=k_volt,
                dt_pp=dt_pp, omega_k=omega_k, dt_z=dt_z, dt_k=dt_k,
                dt_doz=dt_doz, f_max=f_max, f=f)


# ---------------------------------------------------------------------------
# Раздел 5. Внешние характеристики
# ---------------------------------------------------------------------------
def section5(d: InitialData, s4):
    T = 1.0 / s4["f"]                                                                # 5.1
    t_ymax = T - math.pi * math.sqrt(s4["L_k"] * s4["C_k"])                          # 5.2
    T_k = 2 * math.pi * math.sqrt(s4["L_k"] * s4["C_k"])                             # 5.3
    k_2 = T / T_k                                                                    # 5.5
    k_3 = 0.5 * math.sqrt(s4["L_p"] / s4["L_k"])                                     # 5.6

    # Расчетные значения t_y (мкс): 0, 200, 400, 600, 800, 1000 и t_y_max
    ty_us_pretty = [0, 200, 400, 600, 800, 1000, round(t_ymax * 1e6)]
    ty_seconds = [v * 1e-6 for v in ty_us_pretty]

    k_idx = list(range(1, 11))  # k = 1..10

    def lam(t_y_sec, k_value):
        k_1 = t_y_sec / T_k
        return (
            k_3
            + (1 / (2 * math.pi)) * math.asin(1.0 / k_value)
            + (1 / math.pi) * math.acos(1.0 / k_value)
            + (k_value - math.sqrt(k_value ** 2 - 1)) / (2 * math.pi * k_value)
            + k_1
        ) / k_2

    table = {}     # table[t_y_us] = list of (lam, U_out) for k=1..10
    for t_us, t_sec in zip(ty_us_pretty, ty_seconds):
        row = []
        for k_v in k_idx:
            l = lam(t_sec, k_v)
            U_out = d.U_d * l
            row.append((l, U_out))
        table[t_us] = row

    # Iдв (ток нагрузки на одну параллельную ветвь), сетка по «k»
    I_dv = [s4["I_cmax"] / kv for kv in k_idx]

    return dict(T=T, t_ymax=t_ymax, T_k=T_k, k_2=k_2, k_3=k_3,
                ty_us=ty_us_pretty, k_idx=k_idx, table=table, I_dv=I_dv)


# ---------------------------------------------------------------------------
# Раздел 6. Фильтры
# ---------------------------------------------------------------------------
def section6(d: InitialData, s2, s4, s5):
    dU_c = 50.0
    Delta2id = 0.5
    f = s4["f"]
    N_pr = s2["a_d"]

    C_f_calc = d.I_p / (8 * f * dU_c * N_pr)                                         # 6.1
    # Подбираем стандартный фильтр ФЖ-1,1 ряда (100/200/400/800/1100 мкФ)
    standard = [100e-6, 200e-6, 400e-6, 800e-6, 1100e-6]
    C_f_chosen = next(c for c in standard if c >= C_f_calc)

    L_f = d.I_p / (32 * f ** 2 * C_f_chosen * 2 * Delta2id)                           # 6.2
    # Поверочная формула 6.13 (фильтр на основной гармонике пульсации):
    C_f1 = d.I_p * math.sin(math.pi * d.lam) / (math.pi ** 2 * f * dU_c * N_pr)

    f_0 = 1.0 / (2 * math.pi * math.sqrt(L_f * C_f_chosen))                          # 6.4
    # Выходной фильтр
    p_polepairs = 2
    beta = 0.6
    n_rpm = 900.0
    omega = 2 * math.pi * n_rpm / 60.0
    # Точная формула из методички: L_a = β·U_n / (2·p·I_p·ω)
    L_a = beta * d.U_n / (2 * p_polepairs * d.I_p * omega)                          # 6.6
    dI_assumed = 0.1 * d.I_p
    lam_test = 0.5
    L_total = (d.U_d * lam_test * (1 - lam_test)) / (dI_assumed * f)                 # 6.7
    L_c = abs(L_total - L_a * s2["n_d"])                                             # 6.8

    # Таблица 6.1 для λ ∈ [0, 1]
    lam_grid = [round(x * 0.1, 1) for x in range(0, 11)]
    dI_grid = [(d.U_d * l * (1 - l)) / (L_total * f) for l in lam_grid]

    return dict(dU_c=dU_c, f=f, N_pr=N_pr, Delta2id=Delta2id,
                C_f_calc=C_f_calc, C_f_chosen=C_f_chosen, L_f=L_f, C_f1=C_f1,
                f_0=f_0, p_polepairs=p_polepairs, beta=beta, n_rpm=n_rpm,
                omega=omega, L_a=L_a, dI_assumed=dI_assumed, lam_test=lam_test,
                L_total=L_total, L_c=L_c, lam_grid=lam_grid, dI_grid=dI_grid)


# ---------------------------------------------------------------------------
# Раздел 8. Число полупроводниковых приборов
# ---------------------------------------------------------------------------
def section8(d: InitialData, s4):
    # Тиристор ТАИ143-800
    U_rrm_thy = 1300.0
    k_1 = 0.8
    U_max = d.U_d * 1.4
    m_p_thy = math.ceil(U_max / (U_rrm_thy * k_1)) + 1
    H = 1.3
    U_rsm_thy = U_rrm_thy * 1.16
    m_pa_thy = math.ceil(U_max * H / (U_rsm_thy * k_1)) + 1
    m_thy_series = max(m_p_thy, m_pa_thy)

    # Диод Д133-800
    U_rrm_d = 1200.0
    m_p_d = math.ceil(U_max / (U_rrm_d * k_1)) + 1
    U_rsm_d = U_rrm_d * 1.16
    m_pa_d = math.ceil(U_max * H / (U_rsm_d * k_1)) + 1
    m_d_series = max(m_p_d, m_pa_d)

    # Параллельное соединение тиристоров
    R_th_jc_thy = 0.028
    R_th_ch_thy = 0.01
    R_th_ha_thy = 0.17
    R_th_ja_thy = R_th_jc_thy + R_th_ch_thy + R_th_ha_thy
    T_jm_thy = 125.0
    U_T0_thy = 0.9
    r_T_thy = 0.25e-3
    k_f = 2.0

    I_lim_thy = (
        math.sqrt(U_T0_thy ** 2 + 4 * k_f ** 2 * r_T_thy * (T_jm_thy - d.T_a) / R_th_ja_thy)
        - U_T0_thy
    ) / (2 * k_f ** 2 * r_T_thy)

    k_T = 0.9
    k_v = 0.8
    a_n_thy = math.ceil(d.I_p / (I_lim_thy * k_T * k_v * k_1))

    # Параллельное соединение диодов
    R_th_jc_d = 0.036
    R_th_ch_d = 0.008
    R_th_ha_d = 0.17
    R_th_ja_d = R_th_jc_d + R_th_ch_d + R_th_ha_d
    T_jm_d = 190.0
    U_T0_d = 1.0
    r_T_d = 0.27e-3

    I_lim_d = (
        math.sqrt(U_T0_d ** 2 + 4 * k_f ** 2 * r_T_d * (T_jm_d - d.T_a) / R_th_ja_d)
        - U_T0_d
    ) / (2 * k_f ** 2 * r_T_d)
    a_n_d = math.ceil(d.I_p / (I_lim_d * k_T * k_v * k_1))

    return dict(U_rrm_thy=U_rrm_thy, k_1=k_1, U_max=U_max, m_p_thy=m_p_thy,
                H=H, U_rsm_thy=U_rsm_thy, m_pa_thy=m_pa_thy, m_thy_series=m_thy_series,
                U_rrm_d=U_rrm_d, m_p_d=m_p_d, U_rsm_d=U_rsm_d, m_pa_d=m_pa_d,
                m_d_series=m_d_series,
                R_th_ja_thy=R_th_ja_thy, T_jm_thy=T_jm_thy, U_T0_thy=U_T0_thy,
                r_T_thy=r_T_thy, k_f=k_f, K_f=k_f, I_lim_thy=I_lim_thy,
                k_T=k_T, k_v=k_v, a_n_thy=a_n_thy,
                R_th_ja_d=R_th_ja_d, T_jm_d=T_jm_d, U_T0_d=U_T0_d, r_T_d=r_T_d,
                I_lim_d=I_lim_d, a_n_d=a_n_d)


# ---------------------------------------------------------------------------
# Раздел 9. Защитные элементы
# ---------------------------------------------------------------------------
def section9(d: InitialData, s8):
    # Шунтирующие резисторы тиристоров
    I_rrm_thy = 0.5
    R_sh_thy = (s8["m_thy_series"] * s8["U_rrm_thy"] - s8["U_max"]) / ((s8["m_thy_series"] - 1) * I_rrm_thy)
    U_rsm_thy = 1.16 * s8["U_rrm_thy"]
    P_r_thy = U_rsm_thy ** 2 / R_sh_thy
    Q_rr_thy = 350e-6
    C_sh_thy = ((s8["m_thy_series"] - 1) * Q_rr_thy) / (s8["m_thy_series"] * s8["U_rrm_thy"] - s8["U_max"])

    # Шунтирующие резисторы диодов
    I_rrm_d = 0.04
    R_sh_d = (s8["m_d_series"] * s8["U_rrm_d"] - s8["U_max"]) / ((s8["m_d_series"] - 1) * I_rrm_d)
    U_rsm_d = 1.16 * s8["U_rrm_d"]
    P_r_d = U_rsm_d ** 2 / R_sh_d
    Q_rr_d = 1490e-6
    C_sh_d = ((s8["m_d_series"] - 1) * Q_rr_d) / (s8["m_d_series"] * s8["U_rrm_d"] - s8["U_max"])

    # Реакторы насыщения
    W = 10
    t_zad = 10e-6
    B_s = 1.0
    S = (t_zad * d.U_d) / (W * B_s)
    H_field = 18.0
    l_sr = math.sqrt(S) * 2          # упрощённое приближение средней длины линии
    # Исходник: l_ср = sqrt(S)·2 даёт для варианта 11 0.111 м — оставим аналогично
    I_zad = H_field * l_sr

    return dict(I_rrm_thy=I_rrm_thy, R_sh_thy=R_sh_thy, U_rsm_thy=U_rsm_thy,
                P_r_thy=P_r_thy, Q_rr_thy=Q_rr_thy, C_sh_thy=C_sh_thy,
                I_rrm_d=I_rrm_d, R_sh_d=R_sh_d, U_rsm_d=U_rsm_d,
                P_r_d=P_r_d, Q_rr_d=Q_rr_d, C_sh_d=C_sh_d,
                W=W, t_zad=t_zad, B_s=B_s, S=S, H_field=H_field, l_sr=l_sr, I_zad=I_zad)


# ---------------------------------------------------------------------------
# Раздел 10. Перегрузочные характеристики тиристора
# ---------------------------------------------------------------------------
def section10(d: InitialData, s4, s8):
    R_th_ja = s8["R_th_ja_thy"]
    T_jm = s8["T_jm_thy"]
    U_T0 = s8["U_T0_thy"]
    r_T = s8["r_T_thy"]
    K_f = s8["K_f"]
    I_TAVm = s8["I_lim_thy"]

    # Таблица 10.1: токи и температура при разных I_T/I_TAVm
    ratios_101 = [0.2, 0.4, 0.6, 0.8]
    rows_101 = []
    for r in ratios_101:
        I_T = I_TAVm * r
        P_T = U_T0 * I_T + K_f ** 2 * r_T * I_T ** 2 / 2     # средняя мощность за период
        # Original: P_T = U_T0·I_p + K_f^2·r_T·I_p^2; используем эквивалентное среднее
        P_T = U_T0 * I_T + K_f ** 2 * r_T * I_T ** 2
        T_j = d.T_a + R_th_ja * P_T
        rows_101.append((r, I_T, P_T, T_j))

    # Таблица 10.2: перегрузка по длительности
    # Z_x_pr — тепловые сопротивления прибора (мс/с)
    Z_xh_map = [
        (0.01, 0.00390),
        (0.1, 0.00770),
        (1.0, 0.01500),
        (10.0, 0.02000),
        (100.0, 0.09000),
    ]
    Z_xpr = 0.02
    R_ch = 0.01
    Z_t = 0.0038
    Z_tau1 = 0.0048
    Z_tau2 = 0.005
    K_s = 3.5

    rows_102 = []
    for tau_x, Z_xh in Z_xh_map:
        Z_x = Z_xh + Z_xpr + R_ch
        row = []
        for r in [0.0] + ratios_101:
            I_T_avg = I_TAVm * r
            P_T_avg = U_T0 * I_T_avg + K_f ** 2 * r_T * I_T_avg ** 2
            # Допустимая амплитуда тока при длительной перегрузке
            num = (T_jm - d.T_a - P_T_avg * (Z_tau2 - Z_t))
            # Формула 10.2 из методички (упрощённый вид):
            disc = U_T0 ** 2 + 4 * r_T * num / (Z_x * K_s + (1 - K_s) * Z_t + (Z_tau1 - Z_tau2) - Z_t)
            disc = max(disc, 0.0)
            I_pov = (-U_T0 + math.sqrt(disc)) / (2 * r_T)
            row.append(int(round(I_pov)))
        rows_102.append((tau_x, row, Z_x))

    return dict(I_TAVm=I_TAVm, ratios=ratios_101, rows_101=rows_101,
                rows_102=rows_102, K_s=K_s, Z_xpr=Z_xpr, R_ch=R_ch)


# ---------------------------------------------------------------------------
# Раздел 11. КПД
# ---------------------------------------------------------------------------
def section11(d: InitialData, s2, s4, s5, s6, s8):
    U_T0 = s8["U_T0_thy"]
    r_T = s8["r_T_thy"]
    T_k_sec = s5["T_k"]
    T_period = s5["T"]
    I_cmax = s4["I_cmax"]
    C_k = s4["C_k"]
    L_k = s4["L_k"]
    L_p = s4["L_p"]
    f = s4["f"]
    L_f = s6["L_f"]
    L_c = s6["L_c"]

    tg_delta = 5e-4
    omega_k = s4["omega_k"]

    # Сопротивления реакторов (40·sqrt(L)/I_p)
    r_Lc_total = 40 * math.sqrt(L_c) / d.I_p
    r_Lk = 40 * math.sqrt(L_k) / d.I_p
    r_Lf = 40 * math.sqrt(L_f) / d.I_p
    r_Lc_arm = 40 * math.sqrt(L_c) / d.I_p

    lam_grid = [0.01, 0.05, 0.1, 0.2, 0.4, 0.6, 0.8, 1.0]

    # Потери в коммутирующем конденсаторе (формула 11.8):
    P_1CK = 0.5 * d.U_d ** 2 * omega_k * C_k * tg_delta              # одна перезарядка
    # Среднее значение за период (формула 11.9):
    P_CK_avg = (T_k_sec / T_period) * P_1CK

    P_Lk_const = (T_k_sec / (2 * T_period)) * r_Lk * I_cmax ** 2     # 11.10
    P_Lc_const = d.I_p ** 2 * r_Lc_total                              # 11.12 (сглаж. реактор)

    # P_TT (включение тиристора, формула 11.6)
    t_gd = 2e-6
    t_gt = 3.2e-6
    P_TT = (d.U_d * d.I_p / 6.0) * (t_gt - t_gd) / T_period

    # P_RQ (выключение тиристора, формула 11.7)
    U_R = 1400.0
    Q_rr = 350e-6
    P_RQ = Q_rr * U_R * f

    # Постоянные коэффициенты потерь прямого тока
    K_F = U_T0 * d.I_p + r_T * d.I_p ** 2     # (U_T0·I_p + r_T·I_p²)

    rows = []
    for l in lam_grid:
        P_FAV = (1 - l) * K_F                                          # 11.3 — VD0
        P_TAV = l * K_F                                                # 11.4 — VS1
        P_KSAV = I_cmax * (T_k_sec / (2 * T_period)) * (
            U_T0 * 2.0 / math.pi + 0.5 * r_T * I_cmax
        )                                                              # 11.5 — VS2
        P_K = P_CK_avg
        P_Lk = P_Lk_const
        P_Lf = l ** 2 * d.I_p ** 2 * r_Lf                              # 11.11
        P_Lc = P_Lc_const

        total_loss = (P_FAV + P_TAV + P_KSAV + P_TT + P_RQ
                      + P_K + P_Lk + P_Lf + P_Lc)
        P_in = d.U_d * d.I_p * l                                       # 11.2
        eta_p = (P_in - total_loss) / P_in if P_in > 0 else 0.0
        # Итоговый КПД с учётом тягового двигателя η = η'·0,98
        eta = eta_p * 0.98
        rows.append({
            "lam": l, "P_FAV": P_FAV, "P_TAV": P_TAV, "P_KSAV": P_KSAV,
            "P_TT": P_TT, "P_RQ": P_RQ, "P_K": P_K, "P_Lk": P_Lk,
            "P_Lf": P_Lf, "P_Lc": P_Lc, "P_total": total_loss, "P_in": P_in,
            "eta_p": eta_p, "eta": eta,
        })

    return dict(rows=rows, tg_delta=tg_delta, U_R=U_R, Q_rr=Q_rr, t_gd=t_gd,
                t_gt=t_gt, P_TT=P_TT, P_RQ=P_RQ, P_CK_avg=P_CK_avg, P_1CK=P_1CK,
                P_Lk_const=P_Lk_const, P_Lc_const=P_Lc_const,
                r_Lc_total=r_Lc_total, r_Lk=r_Lk, r_Lf=r_Lf, K_F=K_F)


def compute_all():
    d = InitialData()
    s2 = section2(d)
    s4 = section4(d, s2)
    s5 = section5(d, s4)
    s6 = section6(d, s2, s4, s5)
    s8 = section8(d, s4)
    s9 = section9(d, s8)
    s10 = section10(d, s4, s8)
    s11 = section11(d, s2, s4, s5, s6, s8)
    return dict(d=d, s2=s2, s4=s4, s5=s5, s6=s6, s8=s8, s9=s9, s10=s10, s11=s11)


if __name__ == "__main__":
    res = compute_all()
    for k, v in res.items():
        print("===", k, "===")
        print(v)
        print()
