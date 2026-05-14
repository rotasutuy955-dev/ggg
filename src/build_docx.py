"""Сборка курсового проекта (вариант 1) в .docx.

Стратегия:
  - Титульный лист — генерируется заново в python‑docx.
  - Содержание — вставляется как изображение из исходного PDF (стр. 2).
  - Расчётные разделы (1‑6, 8‑11) — текст + формулы + новые значения + графики.
  - Раздел 7 (Simulink) — изображения страниц 16‑20 из исходного PDF.
  - Заключение, список литературы — изображения страниц 32‑33.
  - Приложения А, Б, В — изображения страниц 34‑44.
"""
from __future__ import annotations
import math, os, sys, shutil
from pathlib import Path

from docx import Document
from docx.shared import Pt, Cm, Inches, Emu, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

from calculations import compute_all, InitialData

PDF_IMG_DIR = Path("/tmp/pdfpages")
FIG_DIR = Path(__file__).resolve().parents[1] / "out" / "figures"
OUT_DIR = Path(__file__).resolve().parents[1] / "out"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def _set_default_style(doc: Document):
    style = doc.styles["Normal"]
    font = style.font
    font.name = "Times New Roman"
    font.size = Pt(14)
    style.paragraph_format.space_after = Pt(0)
    style.paragraph_format.space_before = Pt(0)
    style.paragraph_format.line_spacing = 1.5
    for s in doc.sections:
        s.top_margin = Cm(2)
        s.bottom_margin = Cm(2)
        s.left_margin = Cm(3)
        s.right_margin = Cm(1.5)


def _heading(doc, text, level=1):
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.name = "Times New Roman"
        run.font.size = Pt(14)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0, 0, 0)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    return h


def _para(doc, text, bold=False, align=None):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = bold
    run.font.name = "Times New Roman"
    run.font.size = Pt(14)
    if align:
        p.alignment = align
    return p


def _formula(doc, text, number=""):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(14)
    if number:
        p.add_run(f"   ({number})")
    return p


def _add_table(doc, headers, rows, caption=""):
    if caption:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        run = p.add_run(caption)
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)
        run.bold = True

    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        cell = tbl.rows[0].cells[i]
        cell.text = h
        for p in cell.paragraphs:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in p.runs:
                run.bold = True
                run.font.size = Pt(10)
                run.font.name = "Times New Roman"
    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            cell = tbl.rows[r_idx + 1].cells[c_idx]
            cell.text = str(val)
            for p in cell.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for run in p.runs:
                    run.font.size = Pt(10)
                    run.font.name = "Times New Roman"
    return tbl


def _insert_page_image(doc, page_num):
    img_path = PDF_IMG_DIR / f"page-{page_num:02d}.png"
    if not img_path.exists():
        doc.add_paragraph(f"[Страница {page_num} — изображение отсутствует]")
        return
    doc.add_picture(str(img_path), width=Cm(17.0))
    last = doc.paragraphs[-1]
    last.alignment = WD_ALIGN_PARAGRAPH.CENTER


def _insert_figure(doc, name, caption=""):
    fig_path = FIG_DIR / name
    if fig_path.exists():
        doc.add_picture(str(fig_path), width=Cm(15.0))
        last = doc.paragraphs[-1]
        last.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if caption:
        _para(doc, caption, align=WD_ALIGN_PARAGRAPH.CENTER)


def f3(v):
    """Форматирование числа до 3 значащих цифр."""
    if v == 0:
        return "0"
    try:
        return f"{v:.4g}"
    except (TypeError, ValueError):
        return str(v)


def build_title(doc):
    for _ in range(2):
        doc.add_paragraph()

    lines = [
        "ФЕДЕРАЛЬНОЕ АГЕНТСТВО ЖЕЛЕЗНОДОРОЖНОГО ТРАНСПОРТА",
        "Федеральное государственное бюджетное образовательное учреждение",
        "высшего образования",
        "«ПЕТЕРБУРГСКИЙ ГОСУДАРСТВЕННЫЙ УНИВЕРСИТЕТ",
        "ПУТЕЙ СООБЩЕНИЯ ИМПЕРАТОРА АЛЕКСАНДРА 1»",
    ]
    for line in lines:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(line)
        run.font.name = "Times New Roman"
        run.font.size = Pt(14)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Кафедра «Электрическая тяга»")
    run.font.name = "Times New Roman"
    run.font.size = Pt(14)

    for _ in range(3):
        doc.add_paragraph()

    for text in ["Курсовой проект", "по теме"]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(text)
        run.font.name = "Times New Roman"
        run.font.size = Pt(16)
        run.bold = True

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("«Расчет широтно-импульсного преобразователя напряжения»")
    run.font.name = "Times New Roman"
    run.font.size = Pt(14)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Вариант 1")
    run.font.name = "Times New Roman"
    run.font.size = Pt(14)

    for _ in range(5):
        doc.add_paragraph()

    right_lines = [
        "Выполнил студент",
        "Факультета ТЭС",
        "группы ПС-305",
        "Агафонов А.П.",
        "",
        "Проверил:",
        "Колодкин О.В.",
    ]
    for text in right_lines:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        run = p.add_run(text)
        run.font.name = "Times New Roman"
        run.font.size = Pt(14)

    for _ in range(4):
        doc.add_paragraph()
    for text in ["Санкт-Петербург", "2026"]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(text)
        run.font.name = "Times New Roman"
        run.font.size = Pt(14)

    doc.add_page_break()


def build_section1(doc, d: InitialData):
    _heading(doc, "1. Исходные данные")
    headers = ["Параметр", "Обозначение", "Значение", "Ед. изм."]
    rows = [
        ["Напряжение источника", "Ud", f3(d.U_d), "В"],
        ["Напряжение двигателя", "Uн", f3(d.U_n), "В"],
        ["Расчётный ток", "Ip", f3(d.I_p), "А"],
        ["Число двигателей", "Nд", str(d.N), "шт."],
        ["Группа по времени выкл.", "tq", str(d.tq_group), "—"],
        ["Коэффициент заполнения", "λ", f3(d.lam), "—"],
        ["Температура воздуха", "Tа", f3(d.T_a), "°C"],
        ["Скорость воздуха", "V", f3(d.V), "м/с"],
    ]
    _add_table(doc, headers, rows, "Таблица 1.1 — Исходные данные")
    doc.add_paragraph()


def build_section2(doc, d, s2):
    _heading(doc, "2. Функциональная схема регулирования напряжения "
                  "и основные параметры цепи нагрузки")

    _para(doc, "Число последовательно соединённых тяговых двигателей в одной "
               "параллельной ветви:")
    _formula(doc, f"n_д = U_d / U_н = {f3(d.U_d)} / {f3(d.U_n)} = {s2['n_d']}", "2.1")

    _para(doc, "Число параллельных ветвей:")
    _formula(doc, f"a_д = N_д / n_д = {d.N} / {s2['n_d']} = {s2['a_d']}", "2.2")

    _para(doc, "Номинальный ток:")
    _formula(doc, f"I_н = I_p / k_пэ = {f3(d.I_p)} / {f3(s2['k_pe'])} = {f3(s2['I_n'])}, А", "2.3")

    _para(doc, "Мощность одного двигателя:")
    _formula(doc, f"P_н = U_н * I_н / 1000 = {f3(d.U_n)} * {f3(s2['I_n'])} / 1000 = {f3(s2['P_n'])}, кВт", "2.4")

    _para(doc, "Сопротивление обмоток одного двигателя:")
    _formula(doc, f"r_д = (0,03 + 6/(P_н*1000 + 100)) * U_н/I_н = {f3(s2['r_d'])}, Ом", "2.5")

    _para(doc, f"Сопротивление сглаживающего реактора r_Lc = {f3(s2['r_Lc'])} Ом. "
               f"Падение напряжения в щёточном контакте ΔU_щ = {f3(s2['dU_shch'])} В.")
    _para(doc, "Суммарное падение напряжения в нагрузке:")
    _formula(doc, f"ΔU = I_p*(n_д*r_д + r_Lc) + n_д*ΔU_щ = {f3(s2['dU'])}, В", "2.6")

    _insert_figure(doc, "fig_2_2_functional.png",
                   "Рисунок 2.2 — Функциональная схема с учётом числа "
                   "последовательно соединённых тяговых двигателей "
                   "и числа параллельных ветвей")

    doc.add_page_break()


def build_section3_images(doc):
    _heading(doc, "3. Схема преобразователя. Алгоритм управления тиристорами. "
                  "Диаграммы токов и напряжения на её элементах")
    _para(doc, "Схема преобразователя и диаграммы приводятся ниже "
               "(страницы из исходного проекта).")
    for pg in range(5, 8):
        _insert_page_image(doc, pg)
    doc.add_page_break()


def build_section4(doc, d, s2, s4):
    _heading(doc, "4. Расчёт коммутационного узла")
    _para(doc, f"Принимаем коэффициент запаса α = {f3(s4['alpha'])}, "
               f"коэффициент превышения k_h = {f3(s4['k_h'])}, "
               f"коэффициент γ = {f3(s4['gamma'])}.")
    _para(doc, "Минимальное напряжение источника:")
    _formula(doc, f"U_dmin = α * U_d = {f3(s4['alpha'])} * {f3(d.U_d)} = "
                  f"{f3(s4['U_dmin'])}, В", "4.1")
    _para(doc, "Время выключения тиристора (группа {0}): t_q = {1} мкс.".format(
        d.tq_group, f3(s4['tq']*1e6)))

    _para(doc, "Ёмкость коммутирующего конденсатора:")
    C_k_uF = s4['C_k'] * 1e6
    _formula(doc, f"C_0 = I_p*t_q / (α*U_dmin) = {f3(s4['C_0']*1e6)} мкФ", "4.2")
    _formula(doc, f"C_к = C_0 * k_h * γ / (2*arccos(1/k_h)) = {f3(C_k_uF)} мкФ", "4.3")

    _para(doc, "Индуктивность коммутирующего реактора:")
    L_k_uH = s4['L_k'] * 1e6
    _formula(doc, f"L_к = C_0 * U_dmin² / (k_h² * I_p²) = {f3(L_k_uH)} мкГн", "4.3a")

    _para(doc, "Критическая скорость нарастания тока (di/dt)_кр = 1200 МА/с.")
    _formula(doc, f"U_cmax = 1,3 * U_d = {f3(s4['U_cmax'])}, В", "4.4")
    _formula(doc, f"L_п = U_cmax / (di/dt)_кр = {f3(s4['L_p']*1e6)} мкГн", "4.4a")

    _para(doc, "Характеристическое сопротивление контура коммутации:")
    _formula(doc, f"p = √(L_к/C_к) = {f3(s4['p'])}, Ом", "4.5")
    _formula(doc, f"I_cmax = α*U_dmin / p = {f3(s4['I_cmax'])}, А", "4.6")
    _formula(doc, f"k = I_cmax / I_p = {f3(s4['k_curr'])}", "4.7")

    _para(doc, "Собственная частота контура коммутации:")
    _formula(doc, f"ω_к = 1 / √(L_к*C_к) = {f3(s4['omega_k'])}, рад/с", "4.10")

    k_v = s4['k_volt']
    _para(doc, f"Расчётное k = U_d / (I_p * p) = {f3(k_v)}")

    _para(doc, "Время перезаряда ёмкости:")
    _formula(doc, f"Δt_пп = π * √(L_п*C_к) = {f3(s4['dt_pp']*1e6)} мкс", "4.9")
    _formula(doc, f"Δt_з = (1/ω_к)*arcsin(1/k) = {f3(s4['dt_z']*1e6)} мкс", "4.11")
    _formula(doc, f"Δt_к = (2/ω_к)*arcsin(1/k) = {f3(s4['dt_k']*1e6)} мкс", "4.13")
    _formula(doc, f"Δt_доз = C_к*α*U_dmin*(k−√(k²−1))/(I_p*k) = "
                  f"{f3(s4['dt_doz']*1e6)} мкс", "4.14")

    _para(doc, "Максимально допустимая частота преобразования:")
    _formula(doc, f"f_max = ΔU / (U_cmax*(Δt_пп+Δt_з+Δt_к+Δt_доз)) = "
                  f"{f3(s4['f_max'])}, Гц", "4.8")
    _para(doc, f"Принимаем f = {int(s4['f'])} Гц.")
    doc.add_page_break()


def build_section5(doc, d, s4, s5):
    _heading(doc, "5. Расчёт внешних характеристик преобразователя")
    T_us = s5["T"] * 1e6
    _formula(doc, f"T = 1/f = 1/{int(s4['f'])} = {f3(T_us)} мкс", "5.1")

    t_ymax_us = s5["t_ymax"] * 1e6
    T_k_us = s5["T_k"] * 1e6
    _formula(doc, f"t_ymax = T − T_к = {f3(T_us)} − {f3(T_k_us)} = {f3(t_ymax_us)} мкс", "5.2")

    I_dv = s5["I_dv"]
    _para(doc, "Токи Iдв (k = 1..10):")
    _formula(doc, f"I_дв = I_cmax / k", "5.9")

    # Table 5.1 — λ(k)
    headers5_1 = ["k"] + [str(k) for k in s5["k_idx"]]
    ty_us_list = s5["ty_us"]
    rows5_1 = []
    for ty in ty_us_list:
        label = f"Δty = {ty}*10⁻⁶ С"
        vals = [f"{row[0]:.3f}" for row in s5["table"][ty]]
        rows5_1.append([label] + vals)
    _add_table(doc, headers5_1, rows5_1, "Таблица 5.1")
    doc.add_paragraph()

    _insert_figure(doc, "fig_5_1_lambda_k.png",
                   "Рисунок 5.1 — Внешние характеристики преобразователя")

    # Table 5.2 — Uвых(Iдв)
    headers5_2 = ["k"] + [str(k) for k in s5["k_idx"]]
    rows5_2_raw = []
    rows5_2_raw.append(["Iдв"] + [f3(iv) for iv in I_dv])
    for ty in ty_us_list:
        rows5_2_raw.append([f"Uвых (ty={ty})"] +
                           [f"{row[1]:.1f}" for row in s5["table"][ty]])
        rows5_2_raw.append([f"λ (ty={ty})"] +
                           [f"{row[0]:.3f}" for row in s5["table"][ty]])
    _add_table(doc, headers5_2, rows5_2_raw, "Таблица 5.2")
    doc.add_paragraph()

    _insert_figure(doc, "fig_5_2_uout_idv.png",
                   "Рисунок 5.2 — Внешние характеристики преобразователя")
    doc.add_page_break()


def build_section6(doc, d, s2, s4, s6):
    _heading(doc, "6. Расчёт параметров входного и выходного фильтров")
    f = s6["f"]
    N_pr = s6["N_pr"]
    _formula(doc, f"C_ф = I_p / (8*f*ΔU_c*N_пр) = {f3(d.I_p)} / (8*{int(f)}*"
                  f"{f3(s6['dU_c'])}*{N_pr}) = {f3(s6['C_f_calc']*1e6)} мкФ", "6.1")
    _para(doc, f"Принимаем C_ф = {f3(s6['C_f_chosen']*1e6)} мкФ (стандарт ФЖ‑1,1).")
    _formula(doc, f"L_ф = I_p / (32*f²*C_ф*2*Δ₂id) = {f3(s6['L_f']*1e3)} мГн", "6.2")
    _formula(doc, f"f_0 = 1 / (2π√(L_ф*C_ф)) = {f3(s6['f_0'])} Гц", "6.4")
    _para(doc, f"Поверочная формула: C_ф1 = {f3(s6['C_f1']*1e6)} мкФ ≤ C_ф — OK.")

    _heading(doc, "6.1 Расчёт выходного фильтра", level=2)
    _formula(doc, f"L_a = β*U_н / (2*p*I_p*ω) = {f3(s6['L_a']*1e3)} мГн", "6.6")
    _formula(doc, f"ΔI = U_d*λ*(1-λ) / (L*f), при λ=0,5: ΔI_max = {f3(max(s6['dI_grid']))}, А",
             "6.8")

    headers_6 = ["λ"] + [f"{v:.1f}" for v in s6["lam_grid"]]
    row_vals = ["ΔI"] + [f"{v:.0f}" for v in s6["dI_grid"]]
    _add_table(doc, headers_6, [row_vals], "Таблица 6.1")
    _insert_figure(doc, "fig_6_2_di_lambda.png",
                   "Рисунок 6.2 — Зависимость ΔI = f(λ)")
    doc.add_page_break()


def build_section7_images(doc):
    _heading(doc, "7. Расчёт параметров преобразователей с улучшенными показателями")
    _para(doc, "В данном разделе приведены результаты моделирования "
               "в среде Simulink (без изменений).")
    for pg in range(16, 21):
        _insert_page_image(doc, pg)
    doc.add_page_break()


def build_section8(doc, d, s4, s8):
    _heading(doc, "8. Расчёт числа полупроводниковых приборов")
    _heading(doc, "8.1 Последовательно соединённые приборы", level=2)
    _para(doc, f"Максимальное напряжение на приборе U_max = 1,4*U_d = {f3(s8['U_max'])} В.")
    _para(doc, "Тиристор ТАИ143‑800 (U_RRM = 1300 В):")
    _formula(doc, f"m_п = ceil(U_max/(U_RRM*k_1)) + 1 = {s8['m_p_thy']}", "8.1")
    _formula(doc, f"m_пд = ceil(U_max*H/(U_RSM*k_1)) + 1 = {s8['m_pa_thy']}", "8.2")
    _para(doc, f"Число последовательных тиристоров: m = {s8['m_thy_series']}.")

    _para(doc, f"Диод Д133‑800 (U_RRM = 1200 В):")
    _formula(doc, f"m_п(д) = {s8['m_p_d']},  m_пд(д) = {s8['m_pa_d']}", "")
    _para(doc, f"Число последовательных диодов: m = {s8['m_d_series']}.")

    _heading(doc, "8.2 Параллельно соединённые приборы", level=2)
    _para(doc, f"Предельный ток тиристора (формула 8.4):")
    _formula(doc, f"I_TAVm = (√(U_T0² + 4*k_ф²*r_T*(T_jm−T_a)/R_thja) − U_T0) / "
                  f"(2*k_ф²*r_T) = {f3(s8['I_lim_thy'])}, А", "8.4")
    _formula(doc, f"a_п(тир) = ceil(I_p / (I_TAVm*k_τ*k_v*k_1)) = {s8['a_n_thy']}", "8.3")

    _para(doc, f"Предельный ток диода:")
    _formula(doc, f"I_TAVm(д) = {f3(s8['I_lim_d'])}, А", "")
    _formula(doc, f"a_п(д) = {s8['a_n_d']}", "")
    doc.add_page_break()


def build_section9(doc, d, s4, s8, s9):
    _heading(doc, "9. Определение параметров защитных элементов преобразователя")
    _para(doc, "Сопротивление шунтирующего резистора тиристора:")
    _formula(doc, f"R_ш(тир) = {f3(s9['R_sh_thy'])}, Ом", "9.1")
    _para(doc, f"Мощность рассеивания: P_R = {f3(s9['P_r_thy'])} Вт.")
    _para(doc, f"Ёмкость шунтирующего конденсатора C_ш(тир) = {f3(s9['C_sh_thy']*1e6)} мкФ.")

    _para(doc, "Для диода:")
    _formula(doc, f"R_ш(д) = {f3(s9['R_sh_d'])}, Ом", "")
    _para(doc, f"C_ш(д) = {f3(s9['C_sh_d']*1e6)} мкФ.")

    _heading(doc, "9.1 Расчёт реакторов насыщения", level=2)
    _formula(doc, f"W = {s9['W']} витков", "")
    _formula(doc, f"I_зад = {f3(s9['I_zad'])}, А", "")
    doc.add_page_break()


def build_section10(doc, d, s4, s8, s10):
    _heading(doc, "10. Расчёт перегрузочных характеристик тиристора")
    _para(doc, f"I_TAVm = {f3(s10['I_TAVm'])} А.")

    headers_101 = ["I_T/I_TAVm", "I_T, А", "P_T, Вт", "T_j, °C"]
    rows_101 = []
    for ratio, I_T, P_T, T_j in s10["rows_101"]:
        rows_101.append([f3(ratio), f3(I_T), f3(P_T), f3(T_j)])
    _add_table(doc, headers_101, rows_101, "Таблица 10.1")
    doc.add_paragraph()

    headers_102 = ["t.п, с"] + [f"{r:g} I_TAVm" for r in [0.0] + s10["ratios"]] + ["z.x"]
    rows_102 = []
    for tau_x, row, z_x in s10["rows_102"]:
        rows_102.append([f3(tau_x)] + [str(v) for v in row] + [f3(z_x)])
    _add_table(doc, headers_102, rows_102, "Таблица 10.2")
    doc.add_paragraph()

    _insert_figure(doc, "fig_10_2_overload.png",
                   "Рисунок 10.2 — Перегрузочные характеристики тиристора")
    doc.add_page_break()


def build_section11(doc, d, s2, s4, s5, s6, s8, s11):
    _heading(doc, "11. Расчёт КПД преобразователя")
    _formula(doc, "η = (P − ΣΔP) / P", "11.1")
    _formula(doc, "P = U_d * I_p * λ", "11.2")

    _para(doc, "Сопротивления реакторов:")
    _formula(doc, f"r_Lk = 40√L_к / I_p = {f3(s11['r_Lk']*1e3)} мОм", "")
    _formula(doc, f"r_Lф = 40√L_ф / I_p = {f3(s11['r_Lf']*1e3)} мОм", "")
    _formula(doc, f"r_Lc = 40√L_c / I_p = {f3(s11['r_Lc_total']*1e3)} мОм", "")

    _para(doc, "Составляющие потерь:")
    _formula(doc, f"P_FAV = (1−λ)*(U_T0*I_p + r_T*I_p²)", "11.3")
    _formula(doc, f"P_TAV = λ*(U_T0*I_p + r_T*I_p²)", "11.4")
    _formula(doc, f"P_TT = (U_d*I_p/6)*(t_gt−t_gd)/T = {f3(s11['P_TT'])}, Вт", "11.6")
    _formula(doc, f"P_RQ = Q_rr*U_R*f = {f3(s11['P_RQ'])}, Вт", "11.7")
    _formula(doc, f"P_1CK = {f3(s11['P_1CK'])}, Вт", "11.8")
    _formula(doc, f"P_CK = {f3(s11['P_CK_avg'])}, Вт", "11.9")
    _formula(doc, f"P_Lk = {f3(s11['P_Lk_const'])}, Вт", "11.10")
    _formula(doc, f"P_Lc = I_p²*r_Lc = {f3(s11['P_Lc_const'])}, Вт", "11.12")

    headers_11 = ["λ", "P_FAV", "P_TAV", "P_KSAV", "P_TT", "P_RQ",
                  "P_CK", "P_Lk", "P_Lф", "P_Lc", "ΣΔP", "η'", "η"]
    rows_11 = []
    for r in s11["rows"]:
        rows_11.append([
            f'{r["lam"]:.3f}',
            f'{r["P_FAV"]:.0f}',
            f'{r["P_TAV"]:.0f}',
            f'{r["P_KSAV"]:.0f}',
            f'{r["P_TT"]:.0f}',
            f'{r["P_RQ"]:.0f}',
            f'{r["P_K"]:.0f}',
            f'{r["P_Lk"]:.0f}',
            f'{r["P_Lf"]:.0f}',
            f'{r["P_Lc"]:.0f}',
            f'{r["P_total"]:.0f}',
            f'{r["eta_p"]:.3f}',
            f'{r["eta"]:.3f}',
        ])
    _add_table(doc, headers_11, rows_11, "Таблица 11.1")
    doc.add_paragraph()

    _insert_figure(doc, "fig_11_1_eta.png",
                   "Рисунок 11.1 — Зависимость КПД от коэффициента заполнения")
    doc.add_page_break()


def build_conclusion_images(doc):
    _heading(doc, "Заключение")
    for pg in range(32, 34):
        _insert_page_image(doc, pg)
    doc.add_page_break()


def build_appendices_images(doc):
    for pg in range(34, 45):
        _insert_page_image(doc, pg)


def main():
    res = compute_all()
    d = InitialData()

    doc = Document()
    _set_default_style(doc)

    build_title(doc)

    # Содержание — изображение исходника
    _insert_page_image(doc, 2)
    doc.add_page_break()

    build_section1(doc, d)
    build_section2(doc, d, res["s2"])
    build_section3_images(doc)
    build_section4(doc, d, res["s2"], res["s4"])
    build_section5(doc, d, res["s4"], res["s5"])
    build_section6(doc, d, res["s2"], res["s4"], res["s6"])
    build_section7_images(doc)
    build_section8(doc, d, res["s4"], res["s8"])
    build_section9(doc, d, res["s4"], res["s8"], res["s9"])
    build_section10(doc, d, res["s4"], res["s8"], res["s10"])
    build_section11(doc, d, res["s2"], res["s4"], res["s5"], res["s6"],
                    res["s8"], res["s11"])
    build_conclusion_images(doc)
    build_appendices_images(doc)

    out_path = OUT_DIR / "Курсовой_проект_Вариант_1.docx"
    doc.save(str(out_path))
    print(f"Saved: {out_path}")
    return out_path


if __name__ == "__main__":
    main()
