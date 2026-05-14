"""Регенерация графиков курсового проекта для варианта 1.

Стиль построения максимально приближён к исходному (Excel‑подобный):
светлый фон, тонкая сетка, гладкие линии. Файлы сохраняются в каталог
``out/figures/``.
"""
from __future__ import annotations
import math
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

from calculations import compute_all

OUT_DIR = Path(__file__).resolve().parents[1] / "out" / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def _excel_grid(ax, *, minor: bool = False) -> None:
    ax.set_facecolor("white")
    ax.grid(True, which="major", color="#bdbdbd", linewidth=0.5)
    if minor:
        ax.minorticks_on()
        ax.grid(True, which="minor", color="#dcdcdc", linewidth=0.3)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.tick_params(direction="out", length=4, color="#7f7f7f", labelsize=9)


def _save(fig, name: str) -> Path:
    out = OUT_DIR / name
    fig.tight_layout()
    fig.savefig(out, dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


# ---------------------------------------------------------------------------
def fig_22_functional(s2: dict) -> Path:
    """Рисунок 2.2 — функциональная схема с учётом числа двигателей.

    Простая графика «в стиле Visio»: две параллельные ветви, в каждой —
    тиристор VS, диод VD и ``n_d`` двигателей подряд.
    """
    n_d = s2["n_d"]
    a_d = s2["a_d"]

    fig, ax = plt.subplots(figsize=(6.0, 4.2))
    ax.set_xlim(0, 8)
    ax.set_ylim(0, 6 + max(0, n_d - 2) * 1.6)
    ax.set_aspect("equal")
    ax.axis("off")

    rail_top, rail_bot = ax.get_ylim()[1] - 0.3, 0.3
    ax.hlines(rail_top, 0.5, 7.5, color="#1f77b4", linewidth=1.4)
    ax.hlines(rail_bot, 0.5, 7.5, color="#1f77b4", linewidth=1.4)
    ax.annotate("", xy=(0.5, rail_top), xytext=(0.5, rail_bot),
                arrowprops=dict(arrowstyle="<->", color="#1f77b4", lw=1.2))
    ax.text(0.1, (rail_top + rail_bot) / 2, "$U_d$", ha="right", va="center")

    branch_xs = [2.5, 5.5][: a_d]
    for idx, x in enumerate(branch_xs):
        ax.plot([x, x], [rail_top, rail_top - 0.6], color="#1f77b4", lw=1.2)
        ax.plot([x - 0.4, x + 0.4, x - 0.4, x - 0.4],
                [rail_top - 0.6, rail_top - 1.1, rail_top - 1.6, rail_top - 0.6],
                color="#1f77b4", lw=1.2)
        ax.text(x + 0.55, rail_top - 1.1, f"VS{idx+1}", fontsize=9)

        ax.plot([x - 1.0, x - 1.0], [rail_top - 0.6, rail_top - 1.6],
                color="#1f77b4", lw=1.2)
        ax.plot([x - 1.0, x - 0.6, x - 1.0, x - 1.4, x - 1.0],
                [rail_top - 1.0, rail_top - 1.6, rail_top - 1.0,
                 rail_top - 1.6, rail_top - 1.0],
                color="#1f77b4", lw=1.2)
        ax.text(x - 1.55, rail_top - 1.3, f"VD{idx+1}", fontsize=9)
        ax.plot([x - 1.0, x], [rail_top - 0.6, rail_top - 0.6],
                color="#1f77b4", lw=1.0)

        y_start = rail_top - 1.6
        gap = (y_start - rail_bot - 0.4) / n_d
        for k in range(n_d):
            cy = y_start - gap * (k + 0.5)
            circ = plt.Circle((x, cy), 0.32, fill=False, edgecolor="#1f77b4",
                              linewidth=1.2)
            ax.add_patch(circ)
        ax.plot([x, x], [rail_top - 1.6, rail_bot], color="#1f77b4", lw=1.0)

    ax.set_title("Рисунок 2.2 — Функциональная схема "
                 f"(n_д={n_d}, a_д={a_d})", fontsize=9)
    return _save(fig, "fig_2_2_functional.png")


# ---------------------------------------------------------------------------
def fig_5_1(s5: dict) -> Path:
    """Рисунок 5.1 — внешние характеристики преобразователя λ(k)."""
    fig, ax = plt.subplots(figsize=(7.0, 4.8))
    _excel_grid(ax, minor=True)

    colors = ["#1f77b4", "#ff7f0e", "#a4a4a4", "#f2c142",
              "#5b9bd5", "#7eac3a", "#43742f"]
    k_idx = s5["k_idx"]
    for color, ty in zip(colors, s5["ty_us"]):
        lam_vals = [row[0] for row in s5["table"][ty]]
        ax.plot(k_idx, lam_vals, color=color, lw=1.3,
                label=f"\u0394 ty = {ty} * 10^-6 С")

    ax.set_xlim(0, 11)
    ax.set_xlabel("k", loc="right")
    ax.set_ylabel("λ (k)")
    ax.set_xticks(list(range(0, 12)))
    ax.set_ylim(0, 1.1)
    ax.legend(loc="upper right", fontsize=7, frameon=False, ncol=1,
              bbox_to_anchor=(1.02, 0.99))
    return _save(fig, "fig_5_1_lambda_k.png")


# ---------------------------------------------------------------------------
def fig_5_2(s4: dict, s5: dict) -> Path:
    """Рисунок 5.2 — внешние характеристики Uвых(Iдв)."""
    fig, ax = plt.subplots(figsize=(7.0, 4.8))
    _excel_grid(ax, minor=True)

    colors = ["#1f77b4", "#ff7f0e", "#a4a4a4", "#f2c142",
              "#5b9bd5", "#7eac3a", "#43742f"]
    I_dv = s5["I_dv"]
    for color, ty in zip(colors, s5["ty_us"]):
        u_vals = [row[1] for row in s5["table"][ty]]
        ax.plot(I_dv, u_vals, color=color, lw=1.3,
                label=f"\u0394 ty = {ty} * 10^-6 С")

    ax.set_xlim(0, max(I_dv) * 1.05)
    ax.set_ylim(0, 3500)
    ax.set_xlabel("Iдв, А", loc="right")
    ax.set_ylabel("Uвых, В")
    ax.yaxis.set_major_locator(mticker.MultipleLocator(100))
    ax.legend(loc="upper right", fontsize=7, frameon=False,
              bbox_to_anchor=(1.02, 0.99))
    return _save(fig, "fig_5_2_uout_idv.png")


# ---------------------------------------------------------------------------
def fig_6_2(s6: dict) -> Path:
    """Рисунок 6.2 — зависимость ΔI = f(λ)."""
    fig, ax = plt.subplots(figsize=(7.0, 4.5))
    _excel_grid(ax, minor=True)

    lam = s6["lam_grid"]
    dI = s6["dI_grid"]
    ax.plot(lam, dI, color="#a8d08d", marker="D", markersize=6,
            markerfacecolor="white", markeredgecolor="#a8d08d", lw=1.3,
            label="ΔI")
    for x, y in zip(lam, dI):
        ax.annotate(f"{y:.0f}" if y > 0 else "0", (x, y), textcoords="offset points",
                    xytext=(0, 8), ha="center", fontsize=8)

    ax.set_xlim(0, 1.1)
    ax.set_ylim(0, max(dI) * 1.25)
    ax.set_xlabel("λ", loc="right")
    ax.set_ylabel("ΔI")
    ax.xaxis.set_major_locator(mticker.MultipleLocator(0.1))
    ax.legend(loc="lower center", fontsize=8, frameon=False)
    return _save(fig, "fig_6_2_di_lambda.png")


# ---------------------------------------------------------------------------
def fig_10_2(s10: dict) -> Path:
    """Рисунок 10.2 — перегрузочные характеристики тиристора."""
    fig, ax = plt.subplots(figsize=(7.0, 5.0))
    _excel_grid(ax, minor=True)
    ax.set_xscale("log")

    t_x = [row[0] for row in s10["rows_102"]]
    ratios = [0.0] + s10["ratios"]
    colors = ["#c00000", "#1f77b4", "#7eac3a", "#7030a0", "#1abc9c"]
    markers = ["s", "o", "x", "x", "x"]
    for idx, ratio in enumerate(ratios):
        ys = [row[1][idx] for row in s10["rows_102"]]
        label = f"{ratio:g} I_TAVm"
        ax.plot(t_x, ys, color=colors[idx], marker=markers[idx],
                markersize=5, lw=1.2, label=label)

    ax.set_xlim(0.01, 1000)
    ax.set_ylim(0, max(max(row[1]) for row in s10["rows_102"]) * 1.1)
    ax.set_xlabel("t.п, с", loc="right")
    ax.set_ylabel("I.T(OV), A")
    ax.legend(loc="upper right", fontsize=7, frameon=False)
    return _save(fig, "fig_10_2_overload.png")


# ---------------------------------------------------------------------------
def fig_11_1(s11: dict) -> Path:
    """Рисунок 11.1 — зависимость η = f(λ)."""
    fig, ax = plt.subplots(figsize=(7.0, 4.6))
    _excel_grid(ax, minor=True)

    lam = [r["lam"] for r in s11["rows"]]
    eta = [r["eta"] for r in s11["rows"]]
    ax.plot(lam, eta, color="#1f77b4", lw=1.6, label="КПД")

    ax.set_xlim(0, 1.05)
    ax.set_ylim(0, 1.0)
    ax.set_xlabel("Коэффициент заполнения λ", loc="right")
    ax.set_ylabel("η")
    ax.yaxis.set_major_locator(mticker.MultipleLocator(0.1))
    ax.legend(loc="lower right", fontsize=8, frameon=False)
    return _save(fig, "fig_11_1_eta.png")


def main():
    res = compute_all()
    paths = []
    paths.append(fig_22_functional(res["s2"]))
    paths.append(fig_5_1(res["s5"]))
    paths.append(fig_5_2(res["s4"], res["s5"]))
    paths.append(fig_6_2(res["s6"]))
    paths.append(fig_10_2(res["s10"]))
    paths.append(fig_11_1(res["s11"]))
    for p in paths:
        print(p)


if __name__ == "__main__":
    main()
