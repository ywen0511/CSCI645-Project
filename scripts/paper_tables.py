#!/usr/bin/env python3
"""Appendix tables for the final report (report/paper/tables/*.tex).

Every number is read from the audited result files; nothing is typed in by hand.

    python scripts/paper_tables.py
"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "report/paper/tables"


def load(v: str) -> dict:
    d = json.loads((ROOT / f"results/{v}/report_values.json").read_text())
    return d.get("values", d)


V3, V4, V5 = load("v3"), load("v4"), load("v5")


def txt(d: dict, key: str) -> str:
    v = d[key]
    return v["text"] if isinstance(v, dict) else str(v)


def f1(x: float) -> str:
    return f"{x:.1f}"


def md_rows(text: str) -> list[list[str]]:
    return [[c.strip() for c in line.strip().strip("|").split("|")] for line in text.splitlines()[2:]]


def tabular(cols: str, header: list[str], rows: list[list[str]], groups: tuple[int, ...] = ()) -> str:
    out = [f"\\begin{{tabular}}{{@{{}}{cols}@{{}}}}", "\\toprule", " & ".join(header) + " \\\\", "\\midrule"]
    for i, r in enumerate(rows):
        if i in groups:
            out.append("\\midrule")
        out.append(" & ".join(r) + " \\\\")
    out += ["\\bottomrule", "\\end{tabular}"]
    return "\n".join(out) + "\n"


# ------------------------------------------------------------------ E1 by perturbation type
def e1() -> str:
    ent = {(r["entry"], r["condition_or_group"]): r
           for r in csv.DictReader(open(ROOT / "results/v2/summary/metrics_per_entry.csv"))}
    meth = {(r["method"], r["role"], r["condition_or_group"]): r
            for r in csv.DictReader(open(ROOT / "results/v2/summary/metrics_per_method.csv"))}

    def base(e):
        return lambda c: 100 * int(ent[(e, c)]["n_success"]) / int(ent[(e, c)]["scheduled"])

    def learned(m):
        return lambda c: 100 * float(meth[(m, "selected", c)]["success_mean"])

    rows = [("Nominal", base("nominal")), ("Nominal + residual", learned("residual")),
            ("Geometry", base("geometry_1p5cm")), ("Geometry + residual", learned("combined")),
            ("Geometry + residual, no phase", learned("combined_no_phase")),
            ("Geometry + constant", base("const_geometry_1p5cm"))]
    cols = [("clean", ["clean"]), ("1", ["position_1cm"]), ("2", ["position_2cm"]), ("3", ["position_3cm"]),
            ("early", ["timing_early_015"]), ("late", ["timing_late_015"]),
            ("1", ["joint_early_1cm_015", "joint_late_1cm_015"]), ("2", ["joint_early_2cm_030", "joint_late_2cm_030"]),
            ("3", ["joint_early_3cm_045", "joint_late_3cm_045"]), ("all", ["all"])]
    body = []
    for name, fn in rows:
        body.append([name] + [f1(sum(fn(c) for c in cs) / len(cs)) for _, cs in cols])
    head = ("\\begin{tabular}{@{}lrrrrrrrrrr@{}}\n\\toprule\n"
            " & & \\multicolumn{3}{c}{position only (cm)} & \\multicolumn{2}{c}{timing only} & "
            "\\multicolumn{3}{c}{joint (cm)} & \\\\\n"
            "\\cmidrule(lr){3-5}\\cmidrule(lr){6-7}\\cmidrule(lr){8-10}\n"
            "Controller & " + " & ".join(c for c, _ in cols) + " \\\\\n\\midrule\n")
    return head + "\n".join(" & ".join(r) + " \\\\" for r in body) + "\n\\bottomrule\n\\end{tabular}\n"


# ------------------------------------------------------------------ E2 sensing
E2C = [("clean", "clean"), ("physical_only", "phys."), ("bias_2mm", "2"), ("bias_5mm", "5"), ("bias_10mm", "10"),
       ("noise_1mm", "1"), ("noise_2mm", "2"), ("noise_4mm", "4"), ("delay_1step", "1"), ("delay_2step", "2"),
       ("delay_4step", "4"), ("mixed_id", "ID"), ("mixed_ood", "OOD")]


def e2() -> str:
    rows = [("Nominal", "succ.nominal.baseline"), ("Geometry, raw measurement", "succ.geometry_raw.baseline"),
            ("Geometry, EMA filter", "succ.geometry_filtered.baseline"),
            ("Geometry, giver kinematics", "succ.geometry_giver.baseline"),
            ("\\quad + feed-forward PPO", "succ.combined_robust_ff.selected"),
            ("\\quad + history PPO", "succ.combined_robust_history.selected"),
            ("\\quad + repeated-frame PPO", "succ.combined_robust_repeat.selected"),
            ("Residual-only history PPO", "succ.residual_robust_history.selected")]
    body = [[n] + [txt(V3, f"{k}.{c}") for c, _ in E2C] for n, k in rows]
    head = ("\\begin{tabular}{@{}l" + "r" * len(E2C) + "@{}}\n\\toprule\n"
            " & & & \\multicolumn{3}{c}{bias (mm)} & \\multicolumn{3}{c}{noise (mm)} & "
            "\\multicolumn{3}{c}{delay (steps)} & \\multicolumn{2}{c}{mixed} \\\\\n"
            "\\cmidrule(lr){4-6}\\cmidrule(lr){7-9}\\cmidrule(lr){10-12}\\cmidrule(lr){13-14}\n"
            "Controller & " + " & ".join(h for _, h in E2C) + " \\\\\n\\midrule\n")
    return head + "\n".join(" & ".join(r) + " \\\\" for r in body) + "\n\\bottomrule\n\\end{tabular}\n"


# ------------------------------------------------------------------ E3 unknown offset
E3C = [("clean", "clean"), ("grasp_2mm", "2"), ("grasp_5mm", "5"), ("grasp_10mm", "10"), ("grasp_15mm", "15"),
       ("bias_5mm", "bias"), ("noise_2mm", "noise"), ("delay_2step", "delay"), ("mixed_id", "ID"),
       ("mixed_ood", "OOD"), ("boundary_x_minus_7", "$x{-}7$"), ("boundary_z_15", "$z15$")]


def e3() -> str:
    rows = [("Nominal", "succ.nominal.baseline"), ("Fixed transform", "succ.geometry_fixed.baseline"),
            ("EMA, no giver reference", "succ.geometry_ema.baseline"),
            ("Calibrated (= best constant)", "succ.geometry_calibrated.baseline"),
            ("\\quad + feed-forward PPO, clean-trained", "succ.combined_clean_ff.selected"),
            ("\\quad + feed-forward PPO", "succ.combined_robust_ff.selected"),
            ("\\quad + history PPO", "succ.combined_robust_history.selected"),
            ("\\quad + repeated-frame PPO", "succ.combined_robust_repeat.selected"),
            ("\\quad + history PPO, final", "succ.combined_robust_history.final"),
            ("Residual-only history PPO", "succ.residual_robust_history.selected")]
    body = [[n] + [txt(V4, f"{k}.{c}") for c, _ in E3C] for n, k in rows]
    head = ("\\begin{tabular}{@{}l" + "r" * len(E3C) + "@{}}\n\\toprule\n"
            " & & \\multicolumn{4}{c}{in-grasp offset (mm)} & \\multicolumn{3}{c}{sensing} & "
            "\\multicolumn{2}{c}{mixed} & \\multicolumn{2}{c}{boundary} \\\\\n"
            "\\cmidrule(lr){3-6}\\cmidrule(lr){7-9}\\cmidrule(lr){10-11}\\cmidrule(lr){12-13}\n"
            "Controller & " + " & ".join(h for _, h in E3C) + " \\\\\n\\midrule\n")
    return head + "\n".join(" & ".join(r) + " \\\\" for r in body) + "\n\\bottomrule\n\\end{tabular}\n"


# ------------------------------------------------------------------ E4 slip
NAMES = {"nominal": "Nominal", "fixed-transform geometry": "Fixed transform", "EMA geometry": "EMA, no giver reference",
         "one-shot calibrated geometry (parent)": "One-shot calibration", "calibrated + constant": "Calibrated + 4\\,mm constant",
         "tracking geometry (= geometry_best)": "Tracking",
         "learned feed-forward (selected)": "\\quad + feed-forward PPO", "learned 4-frame history (selected)": "\\quad + history PPO",
         "learned repeated current frame (selected)": "\\quad + repeated-frame PPO",
         "learned feed-forward (final)": "\\quad + feed-forward PPO, final",
         "learned 4-frame history (final)": "\\quad + history PPO, final",
         "learned repeated current frame (final)": "\\quad + repeated-frame PPO, final",
         "learned feed-forward": "\\quad + feed-forward PPO", "learned 4-frame history": "\\quad + history PPO",
         "learned repeated current frame": "\\quad + repeated-frame PPO"}


def e4() -> str:
    rows = md_rows(txt(V5, "table.b.cells"))
    order = [0, 1, 2, 3, 5, 4, 6, 7, 8, 9, 10, 11]
    body = [[NAMES[rows[i][0]]] + rows[i][1:] for i in order]
    return tabular("lrrrrrrr", ["Controller", "clean", "static mixed", "$+5$\\,mm", "$+8$\\,mm", "after offset",
                                "slip ID", "slip OOD"], body, groups=(6,))


def e4_fail() -> str:
    rows = md_rows(txt(V5, "table.b.taxonomy"))
    order = [0, 1, 2, 3, 5, 4, 6, 7, 8]
    body = [[NAMES[rows[i][0]]] + [rows[i][k] for k in (1, 2, 3, 4, 6, 7)] for i in order]
    return tabular("lrrrrrr", ["Controller", "success", "collision", "drop", "timeout", "invalid slip",
                               "misaligned"], body, groups=(6,))


# ------------------------------------------------------------------ E3 matched calibration ablation
def study_a() -> str:
    body = []
    for key, name in [("reference", "Giver reference (fixed $\\to$ calibrated)"), ("bound", "Alignment bound (15 $\\to$ 25\\,mm)"),
                      ("ema", "Measurement filter ($\\alpha$ 1.0 $\\to$ 0.2)")]:
        body.append([name] + [txt(V5, f"a.main.{c}.{key}").replace(" pp", "") for c in ("mixed_id", "grasp_15mm", "mixed_ood")])
    return tabular("lrrr", ["Factor (main effect)", "mixed ID", "15\\,mm", "mixed OOD"], body)


# ------------------------------------------------------------------ preregistered primary contrasts, all regimes
def primaries() -> str:
    e1 = {}
    for r in csv.DictReader(open(ROOT / "results/v2/summary/comparisons.csv")):
        if r["analysis"] == "primary" and r["cases"] == "all" and r["metric"] == "success" and r["role"] == "selected":
            e1[r["comparison"]] = tuple(100 * float(r[k]) for k in ("diff", "ci_low", "ci_high"))

    def fmt(d, lo, hi):
        return f"{d:+.1f} [{lo:+.1f}, {hi:+.1f}]".replace("+0.0", "0.0").replace("-0.0", "0.0")

    def eff(dic, key, fw=None):
        t = txt(dic, key).replace("\u2212", "-")
        d = float(t.split()[0])
        ci = txt(dic, fw) if fw else t[t.index("["):]
        lo, hi = (float(x) for x in ci.replace("\u2212", "-").strip("[]").split(", "))
        return fmt(d, lo, hi)

    def v5(key):
        d = float(txt(V5, key).replace("\u2212", "-").split()[0])
        lo, hi = (float(x) for x in txt(V5, key + ".ci975").replace("\u2212", "-").strip("[]").split(", "))
        return fmt(d, lo, hi)

    h3 = "eff.combined_robust_history-"
    rows = [
        ["E1", "residual $-$ nominal", fmt(*e1["residual - nominal"]), "R3"],
        ["E1", "residual $-$ constant, nominal parent", fmt(*e1["residual - const_nominal"]), "R3"],
        ["E1", "residual $-$ geometry", fmt(*e1["combined - geometry_1p5cm"]), "R3"],
        ["E1", "residual $-$ constant, geometry parent", fmt(*e1["combined - const_geometry_1p5cm"]), "R3"],
        ["E1", "contact phase $-$ no phase", fmt(*e1["combined - combined_no_phase"]), "R3"],
        ["E2", "history $-$ feed-forward", eff(V3, h3 + "combined_robust_ff.selected.mixed_id",
                                               h3 + "combined_robust_ff.selected.mixed_id.fw"), "R4"],
        ["E2", "history $-$ best training-free", eff(V3, h3 + "geometry_best_constant.selected.mixed_id",
                                                     h3 + "geometry_best_constant.selected.mixed_id.fw"), "R4"],
        ["E3", "calibrated $-$ fixed, mixed", v5("a.A1"), "R2"],
        ["E3", "calibrated $-$ fixed, 15\\,mm", v5("a.A2"), "R2"],
        ["E3", "history $-$ feed-forward", eff(V4, h3 + "combined_robust_ff.selected.mixed_id",
                                               h3 + "combined_robust_ff.selected.mixed_id.fw"), "R4"],
        ["E3", "history $-$ best constant", eff(V4, h3 + "best_constant_geometry.selected.mixed_id",
                                                h3 + "best_constant_geometry.selected.mixed_id.fw"), "R4"],
        ["E4", "history $-$ feed-forward", v5("b.B1"), "R4"],
        ["E4", "history $-$ tracking", v5("b.B2"), "R4"],
    ]
    return tabular("llrc", ["", "Primary contrast", "$\\Delta$ success (pp)", "Claim"], rows, groups=(5, 7, 11))


def fix_minus(s: str) -> str:
    s = s.replace("\u2212", "$-$")
    s = re.sub(r"(?<![\w$-])-(?=\d)", "$-$", s)
    return re.sub(r"(?<![\w$])\+(?=\d)", "$+$", s)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in [("e1", e1), ("e2", e2), ("e3", e3), ("e4", e4), ("e4_fail", e4_fail), ("study_a", study_a), ("primaries", primaries)]:
        (OUT / f"{name}.tex").write_text(fix_minus(fn()))
        print("wrote", name)


if __name__ == "__main__":
    main()
