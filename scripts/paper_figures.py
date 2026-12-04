#!/usr/bin/env python3
"""Figures for the conference-style final report (report/paper) and the final talk (report/talk).

Every plotted number is read from the audited result files (results/v2 summaries and
results/v3, v4, v5 report_values.json); nothing is typed in by hand.

    python scripts/paper_figures.py                       # paper plots -> report/paper/figures
    python scripts/paper_figures.py --talk                # also the talk figures -> report/talk/figures
    python scripts/paper_figures.py --videos <dir>        # also crops the Fig. 1 frames from the v5.0.0 videos
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "report/paper/figures"
V5 = json.loads((ROOT / "results/v5/report_values.json").read_text())
V4 = json.loads((ROOT / "results/v4/report_values.json").read_text())
V4 = V4.get("values", V4)
V3 = json.loads((ROOT / "results/v3/report_values.json").read_text())
V3 = V3.get("values", V3)
V5 = V5.get("values", V5)

BLUE, ORANGE, AQUA, GRAY = "#2a78d6", "#eb6834", "#1baf7a", "#8a8984"
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"


def val(d: dict, key: str):
    return d[key]["value"]


def style(fs: float = 8.0, sans: bool = False):
    plt.rcParams.update({
        "font.family": "sans-serif" if sans else "serif",
        "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"], "font.serif": ["Times New Roman", "Times", "STIXGeneral", "DejaVu Serif"],
        "mathtext.fontset": "stix", "font.size": fs, "axes.labelsize": fs, "xtick.labelsize": fs - 0.5,
        "ytick.labelsize": fs - 0.5, "legend.fontsize": fs - 0.5, "axes.edgecolor": INK2, "axes.labelcolor": INK,
        "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
        "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6, "pdf.fonttype": 42,
        "savefig.bbox": "tight", "savefig.pad_inches": 0.02})


# ---------------------------------------------------------------- E3 ablation offset sweep (talk)
def study_a(path: Path, width=3.45, height=1.75, fs=8.0):
    style(fs)
    conds = ["clean", "grasp_2mm", "grasp_5mm", "grasp_10mm", "grasp_15mm"]
    xs = [0, 2, 5, 10, 15]
    series = [("ema0p2_cal050_a25", "calibrated, 25 mm", BLUE, "-", "o"),
              ("ema0p2_cal050_a15", "calibrated, 15 mm", BLUE, "--", "s"),
              ("ema0p2_fixed_a15", "fixed, 15 mm", ORANGE, "--", "s"),
              ("ema0p2_fixed_a25", "fixed, 25 mm", ORANGE, "-", "o")]
    fig, ax = plt.subplots(figsize=(width, height))
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    for cfg, label, c, ls, mk in series:
        ys = [val(V5, f"a.succ.{cfg}.{k}") for k in conds]
        ax.plot(xs, ys, ls=ls, color=c, lw=1.6, marker=mk, ms=4.2, mec="white", mew=0.8, label=label, zorder=3)
    ax.set_xticks(xs)
    ax.set_xticklabels(["0", "2", "5", "10", "15"])
    ax.set_xlabel("in-grasp offset condition (mm)")
    ax.set_ylabel("success (%)")
    ax.set_ylim(-4, 104)
    ax.set_xlim(-0.6, 15.6)
    ax.legend(loc="lower left", frameon=False, handlelength=2.2, borderaxespad=0.2)
    fig.savefig(path)
    plt.close(fig)


# ---------------------------------------------------------------- E4 paired differences (talk)
def b_ci(key: str, level: str):
    return val(V5, key), val(V5, f"{key}.{level}")


def parse_pp(text: str):
    """'+3.9 pp [+0.9, +7.3]' -> (3.9, (0.9, 7.3))"""
    t = text.replace("−", "-").replace(" pp", "")
    d, rest = t.split(" [")
    lo, hi = rest.rstrip("]").split(", ")
    return float(d), (float(lo), float(hi))


def contrasts(path: Path, width=3.45, height=2.35, fs=8.0, keep=None, xlim=(-4.5, 9.5)):
    style(fs)
    rows = []  # (label, diff, (lo, hi), kind)
    d, ci = b_ci("b.B1", "ci975")
    rows.append(("B1  history $-$ feed-forward", d, ci, "primary"))
    d, ci = b_ci("b.B2", "ci975")
    rows.append(("B2  history $-$ tracking geometry", d, ci, "primary"))
    d, ci = b_ci("b.sens.slip_mixed_id.B1", "ci975")
    rows.append(("B1 without invalid slips", d, ci, "posthoc"))
    d, ci = b_ci("b.sens.slip_mixed_id.B2", "ci975")
    rows.append(("B2 without invalid slips", d, ci, "posthoc"))
    for key, label in [("b.c.repeat_minus_ff.slip_mixed_id", "repeated frame $-$ feed-forward"),
                       ("b.c.tracking_minus_calibrated.slip_mixed_id", "tracking $-$ one-shot parent"),
                       ("b.c.history_minus_calibrated_parent.slip_mixed_id", "history $-$ one-shot parent"),
                       ("b.c.ff_minus_calibrated_parent.slip_mixed_id", "feed-forward $-$ one-shot parent")]:
        d, ci = parse_pp(V5[key]["text"])
        rows.append((label, d, ci, "explore"))
    n_primary = sum(r[3] != "explore" for r in rows)
    if keep is not None:
        rows = [rows[i] for i in keep]
        n_primary = sum(r[3] != "explore" for r in rows)
    fig, ax = plt.subplots(figsize=(width, height))
    n = len(rows)
    for i, (label, d, (lo, hi), kind) in enumerate(rows):
        y = n - 1 - i
        c = {"primary": BLUE, "posthoc": BLUE, "explore": GRAY}[kind]
        face = "white" if kind == "posthoc" else c
        ax.plot([lo, hi], [y, y], color=c, lw=1.6, solid_capstyle="round", zorder=2)
        ax.plot([d], [y], marker="o", ms=5, mfc=face, mec=c, mew=1.3, zorder=3, ls="none")
        ax.text(hi + 0.35, y, f"{d:+.1f}".replace("-", "\u2212"), va="center", ha="left", fontsize=fs - 0.5, color=INK2)
    ax.axvline(0, color=INK2, lw=0.7, zorder=1)
    ax.axhline(n - n_primary - 0.5, color=GRID, lw=0.8)
    ax.set_yticks(range(n))
    ax.set_yticklabels([r[0] for r in rows][::-1])
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.set_xlim(*xlim)
    ax.set_xticks(range(-4, 10, 2))
    ax.set_xlabel("paired difference on slip_mixed_id (pp)")
    ax.grid(axis="x", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    fig.savefig(path)
    plt.close(fig)


# ---------------------------------------------------------------- late-training collapse per seed (talk)
def seeds(path: Path, width=3.45, height=1.45, fs=8.0):
    style(fs)
    sel = [float(x) for x in V5["b.seeds.slip_robust_history.selected.slip_mixed_id"]["text"].split(" / ")]
    fin = [float(x) for x in V5["b.seeds.slip_robust_history.final.slip_mixed_id"]["text"].split(" / ")]
    ff = [float(x) for x in V5["b.seeds.slip_robust_ff.final.slip_mixed_id"]["text"].split(" / ")]
    names = ["111", "222", "333", "444", "555"]
    fig, ax = plt.subplots(figsize=(width, height))
    ax.grid(axis="x", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    for i, (s, f, g) in enumerate(zip(sel, fin, ff)):
        y = 4 - i
        ax.plot([f, s], [y, y], color=GRID, lw=2.2, zorder=1, solid_capstyle="round")
        ax.plot([g], [y], marker="|", ms=8, mew=1.4, color=GRAY, zorder=2, ls="none")
        ax.plot([s], [y], marker="o", ms=5, color=BLUE, zorder=3, ls="none", mec="white", mew=0.6)
        ax.plot([f], [y], marker="o", ms=5, color=ORANGE, zorder=3, ls="none", mec="white", mew=0.6)
    ax.set_yticks(range(5))
    ax.set_yticklabels([f"seed {n}" for n in names][::-1])
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.set_xlim(0, 100)
    ax.set_xlabel("history policy success on slip_mixed_id (%)")
    h = [plt.Line2D([], [], marker="o", color=BLUE, ls="none", ms=5, label="selected"),
         plt.Line2D([], [], marker="o", color=ORANGE, ls="none", ms=5, label="final (10M)"),
         plt.Line2D([], [], marker="|", color=GRAY, ls="none", ms=8, mew=1.4, label="feed-forward final")]
    ax.legend(handles=h, loc="lower center", bbox_to_anchor=(0.45, 1.0), frameon=False, ncol=3, borderaxespad=0.1,
              handletextpad=0.2, columnspacing=0.9)
    fig.savefig(path)
    plt.close(fig)


# ---------------------------------------------------------------- Fig. 1 frames (from the v5.0.0 videos)
FRAMES = {"a": 20, "b": 40, "c": 58, "d": 96}  # 20 fps: 1.0 s, 2.0 s, 2.9 s, 4.8 s
VIDEO = "study_a_matched_calibration__ema0p2_cal050_a25__v5cal-heldout-grasp_15mm-0000.mp4"
CROP = (280, 118, 780, 308)


def frames(videos: Path):
    import imageio
    from PIL import Image

    reader = imageio.get_reader(str(videos / VIDEO), "ffmpeg")
    want = {i: k for k, i in FRAMES.items()}
    for i, f in enumerate(reader):
        if i in want:
            Image.fromarray(f).crop(CROP).save(OUT / f"frame_{want[i]}.png", optimize=True)


# ---------------------------------------------------------------- appendix: one held-out case, fixed vs calibrated
SCENE_VIDEOS = {
    "fixed": "study_a_matched_calibration__ema0p2_fixed_a25__v5cal-heldout-grasp_15mm-0000.mp4",
    "calibrated": "study_a_matched_calibration__ema0p2_cal050_a25__v5cal-heldout-grasp_15mm-0000.mp4"}
SCENE_CROP = (290, 128, 730, 318)   # 440 x 190 px of the 960 x 544 video: both grippers and the bar
SCENE_ZOOM = (453, 193, 603, 258)   # same aspect, 2.9x: bar end and receiver fingers
SCENE_HIT = (522, 226)              # where the receiver finger meets the bar end in the fixed run (video px)
SCENE_OPEN_S = 3.8                  # first frame where the giver fingers visibly clear the bar (command at 3.0 s)


def scene(videos: Path, path: Path, width=7.16, fs=8.0):
    """Frames of one held-out 15 mm case (Study A / E3); both runs replay their evaluation outcome."""
    import imageio
    import numpy as np
    from matplotlib.patches import Circle, FancyBboxPatch

    style(fs)
    clips = {}
    for k, name in SCENE_VIDEOS.items():
        side = json.loads((videos / name.replace(".mp4", ".json")).read_text())
        assert side["replay_matches_evaluation"], name
        reader = imageio.get_reader(str(videos / name), "ffmpeg")
        clips[k] = ([np.asarray(f) for f in reader], side["replay_outcome"])
        reader.close()
    fx, fo = clips["fixed"]
    cx, co = clips["calibrated"]
    assert fo["terminal_reason"] == "prohibited_collision" and co["success"]
    t_hit = (len(fx) - 1) / 20.0                        # 20 fps; the fixed run ends at the collision
    t_rel, t_end = co["release_command_time_s"], co["completion_time_s"]

    x0, y0, x1, y1 = SCENE_CROP
    pw, ph = x1 - x0, y1 - y0
    cols = [("approach", 1.0), ("close (zoomed)", t_hit), ("giver releases", SCENE_OPEN_S), ("receiver holds alone", 5.0)]
    lab_w, gap = 0.62, 0.05
    panel_w = (width - lab_w - 3 * gap) / 4
    panel_h = panel_w * ph / pw
    head, vgap = 0.17, 0.06
    height = head + 2 * panel_h + vgap
    fig = plt.figure(figsize=(width, height))

    def axes(r, c, span=1):
        left = lab_w + c * (panel_w + gap)
        bottom = height - head - (r + 1) * panel_h - r * vgap
        return fig.add_axes([left / width, bottom / height, (span * panel_w + (span - 1) * gap) / width,
                             panel_h / height])

    def frame(ax, img, t, zoom=False, tag=None, colour=None, ring=None):
        cx0, cy0, cx1, cy1 = SCENE_ZOOM if zoom else SCENE_CROP
        ax.imshow(img[cy0:cy1, cx0:cx1], interpolation="lanczos")
        ax.set_xticks([]), ax.set_yticks([])
        for s in ax.spines.values():
            s.set_visible(True), s.set_color(GRID), s.set_linewidth(0.6)
        k = (cx1 - cx0) / pw                             # keep labels the same size in zoomed panels
        ax.text(6 * k, 8 * k, f"{t:.2f}".rstrip("0").rstrip(".") + (".0 s" if t == int(t) else " s"), va="top", fontsize=fs - 0.5, color=INK,
                bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.85))
        if tag:
            ax.text((cx1 - cx0) - 6 * k, 8 * k, tag, ha="right", va="top", fontsize=fs - 0.5, color="white",
                    bbox=dict(boxstyle="round,pad=0.2", fc=colour, ec="none"))
        if ring is not None:
            ax.add_patch(Circle((ring[0] - cx0, ring[1] - cy0), 8, fill=False, ec=colour, lw=1.2))

    for c, (name, _) in enumerate(cols):
        fig.text((lab_w + c * (panel_w + gap) + panel_w / 2) / width, 1 - 0.02 / height, name, ha="center",
                 va="top", fontsize=fs, color=INK2)
    rows = [("Fixed grasp\nmodel", ORANGE), ("0.5 s\ncalibration", BLUE)]
    for r, (name, colour) in enumerate(rows):
        yc = (height - head - r * (panel_h + vgap) - panel_h / 2) / height
        fig.text(0.02 / width, yc, name, ha="left", va="center", fontsize=fs, color=colour, fontweight="bold",
                 linespacing=1.15)

    frame(axes(0, 0), fx[20], 1.0)
    frame(axes(0, 1), fx[-1], t_hit, zoom=True, tag="collision", colour=COLLIDE_C, ring=SCENE_HIT)
    ax = axes(0, 2, span=2)
    ax.set_xlim(0, 1), ax.set_ylim(0, 1), ax.axis("off")
    ax.add_patch(FancyBboxPatch((0.01, 0.06), 0.98, 0.88, boxstyle="round,pad=0,rounding_size=0.06",
                                fc="#fbeceb", ec=COLLIDE_C, lw=0.7, mutation_aspect=panel_w * 2 / panel_h))
    ax.plot([0.09], [0.5], marker="X", ms=11, color=COLLIDE_C, mec="white", mew=0.8)
    ax.text(0.15, 0.5, f"The receiver finger hits the bar end at {t_hit:.2f} s.\n"
            "The episode ends as a collision.", va="center", fontsize=fs, color=INK, linespacing=1.3)

    frame(axes(1, 0), cx[20], 1.0)
    frame(axes(1, 1), cx[round(t_hit * 20)], t_hit, zoom=True, tag="aligned", colour=SUCCESS_C)
    assert SCENE_OPEN_S > t_rel
    frame(axes(1, 2), cx[round(SCENE_OPEN_S * 20)], SCENE_OPEN_S)
    ax = axes(1, 3)
    frame(ax, cx[100], 5.0, tag=f"success at {t_end:.2f} s", colour=SUCCESS_C)
    fig.savefig(path, dpi=300, bbox_inches=None, pad_inches=0)
    plt.close(fig)
    return {"t_hit": t_hit, "t_release": t_rel, "t_success": t_end}


# ---------------------------------------------------------------- slip mechanism (development probe)
def slip_mechanism(traces: dict, path: Path, width=3.45, height=1.55, fs=8.0):
    """Same case selection as scripts/v5_figures.py:slip_mechanism, paper styling."""
    import numpy as np

    style(fs)
    fig, axes = plt.subplots(1, 2, figsize=(width, height), sharex=True)
    colors = [BLUE, ORANGE, AQUA]
    shown = 0
    for cid, rows in sorted(traces.items()):
        sc = [r for r in rows if r.get("mode_scored")]
        if not sc or not any(r.get("slip_phase", 0) for r in sc):
            continue
        sc = [r for r in sc if r["t"] <= 2.0 + 1e-9]
        t = np.array([r["t"] for r in sc])
        d = np.array([r["in_grasp_displacement"] for r in sc]) * 1000
        k0 = next(i for i, r in enumerate(sc) if r.get("slip_phase", 0) >= 1)
        tgt = sc[k0]["slip_target"][0] * 1000
        c = colors[shown % 3]
        ls = "-" if 0 < tgt <= 8 else "--"
        axes[0].plot(t, d[:, 0] - d[max(0, k0 - 1), 0], lw=1.4, color=c, ls=ls, label=f"{tgt:+.0f} mm")
        axes[1].plot(t, d[:, 2] - d[max(0, k0 - 1), 2], lw=1.4, color=c, ls=ls)
        shown += 1
    axes[0].set_ylabel("along bar (mm)")
    axes[1].set_ylabel("vertical (mm)")
    for ax in axes:
        ax.set_xlabel("time (s)")
        ax.set_xlim(0, 2.1)
        ax.axvline(2.0, color=GRAY, lw=0.8, ls=":")
        ax.grid(axis="y", color=GRID, lw=0.6)
        ax.set_axisbelow(True)
    axes[1].axhspan(-1.5, 1.5, color=GRID, alpha=0.8, lw=0)
    axes[0].set_ylim(-10, 18)
    axes[1].set_ylim(-12, 4)
    axes[0].legend(loc="upper left", frameon=False, handlelength=1.6, borderaxespad=0.1, title="target",
                   title_fontsize=fs - 0.5)
    fig.tight_layout(w_pad=0.8)
    fig.savefig(path)
    plt.close(fig)
    return shown


# ================================================================ claim-ordered paper figures (R1-R4)
DROP_C, OTHER_C = "#3d3c3a", "#d6d4ce"
SUCCESS_C, COLLIDE_C = "#3a9a5b", "#d9493a"  # outcome states, distinct from the method colours


def txt(d: dict, key: str) -> str:
    v = d[key]
    return v["text"] if isinstance(v, dict) else str(v)


def num(d: dict, key: str) -> float:
    return float(txt(d, key).replace("−", "-").split()[0].replace("pp", ""))


def v2_entries():
    import csv
    return {(r["entry"], r["condition_or_group"]): r
            for r in csv.DictReader(open(ROOT / "results/v2/summary/metrics_per_entry.csv"))}


def v2_methods():
    import csv
    return {(r["method"], r["role"], r["condition_or_group"]): r
            for r in csv.DictReader(open(ROOT / "results/v2/summary/metrics_per_method.csv"))}


def v2_outcome(entry: str, group: str = "all"):
    """Exclusive terminal reasons (% of scheduled): success, collision, drop, other."""
    r = v2_entries()[(entry, group)]
    n = int(r["scheduled"])
    t = json.loads(r["terminal_reasons"])
    s, c, d = (100 * t.get(k, 0) / n for k in ("success", "prohibited_collision", "drop"))
    return s, c, d, 100 - s - c - d


def v5_taxonomy():
    """Rows of the audited E4 terminal-outcome table (slip_mixed_id)."""
    rows = {}
    for line in txt(V5, "table.b.taxonomy").splitlines()[2:]:
        cells = [c.strip() for c in line.strip("|").split("|")]
        rows[cells[0]] = [float(x) for x in cells[1:7]]  # success, collision, drop, timeout, invalid reset, invalid slip
    return rows


def outcomes(path: Path, width=3.45, height=2.75, fs=8.0):
    """Fig. 2: terminal outcomes. (a) E1 factorial (gate x alignment, 1.5 cm bound); (b) E4 slip mixture."""
    style(fs)
    tax = v5_taxonomy()
    e1 = [("no module", v2_outcome("ablation_1p5cm_none")),
          ("release gate only", v2_outcome("ablation_1p5cm_G")),
          ("alignment only", v2_outcome("ablation_1p5cm_A")),
          ("gate + alignment", v2_outcome("ablation_1p5cm_AG"))]
    def e4(name):
        s, c, d, t, ir, isl = tax[name]
        return s, c, d, t + ir + isl
    e4rows = [("nominal", e4("nominal")), ("fixed transform", e4("fixed-transform geometry")),
              ("one-shot calibration", e4("one-shot calibrated geometry (parent)")),
              ("tracking", e4("tracking geometry (= geometry_best)"))]
    fig, axes = plt.subplots(2, 1, figsize=(width, height), sharex=True,
                             gridspec_kw={"hspace": 0.62})
    cats = [("success", SUCCESS_C), ("collision", COLLIDE_C), ("drop", DROP_C), ("other", OTHER_C)]
    for ax, rows, title in [(axes[0], e1, "(a) E1 pose and timing: module ablation"),
                            (axes[1], e4rows, "(b) E4 in-grasp slip: grasp-frame estimate")]:
        for i, (lab, vals) in enumerate(rows):
            y = len(rows) - 1 - i
            left = 0
            for (cname, col), v in zip(cats, vals):
                ax.barh(y, v, left=left, height=0.66, color=col, edgecolor="white", lw=0.8, zorder=2)
                if cname in ("collision", "drop") and v >= 3:
                    ax.text(left + v / 2, y, f"{v:.0f}", ha="center", va="center", fontsize=fs - 1.5,
                            color="white", zorder=3)
                left += v
            ax.text(-1.5, y, lab, ha="right", va="center", fontsize=fs - 0.5)
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        ax.set_xlim(0, 100)
        ax.set_title(title, fontsize=fs, loc="left", x=-0.42, pad=3)
        ax.grid(axis="x", color=GRID, lw=0.6)
        ax.set_axisbelow(True)
    axes[1].set_xlabel("held-out episodes (%)")
    h = [plt.Rectangle((0, 0), 1, 1, color=c) for _, c in cats]
    axes[0].legend(h, [c for c, _ in cats], loc="lower center", bbox_to_anchor=(0.32, 1.2), ncol=4, frameon=False,
                   handlelength=1.0, handletextpad=0.35, columnspacing=0.9, fontsize=fs - 0.5)
    fig.savefig(path)
    plt.close(fig)
    return e1, e4rows


def residual_rows():
    m = v2_methods()
    e1 = v2_entries()
    rate = lambda e: 100 * int(e1[(e, "all")]["n_success"]) / int(e1[(e, "all")]["scheduled"])  # noqa: E731
    sel = lambda meth: 100 * float(m[(meth, "selected", "all")]["success_mean"])  # noqa: E731
    v4 = lambda k: float(txt(V4, k))  # noqa: E731
    b = lambda k: float(txt(V5, k))  # noqa: E731
    return [
        ("E1, nominal parent", rate("nominal"), sel("residual"), rate("const_nominal")),
        ("E1, geometry parent", rate("geometry_1p5cm"), sel("combined"), rate("const_geometry_1p5cm")),
        ("E3, calibrated (mixed)", v4("succ.geometry_calibrated.baseline.mixed_id"),
         v4("succ.combined_robust_ff.selected.mixed_id"), v4("succ.best_constant_geometry.baseline.mixed_id")),
        ("E4, one-shot (slip ID)", b("b.succ.geometry_calibrated.baseline.slip_mixed_id"),
         b("b.succ.slip_robust_ff.selected.slip_mixed_id"), b("b.succ.best_constant_geometry.baseline.slip_mixed_id")),
        ("E4, one-shot (slip OOD)", b("b.succ.geometry_calibrated.baseline.slip_mixed_ood"),
         b("b.succ.slip_robust_ff.selected.slip_mixed_ood"), b("b.succ.best_constant_geometry.baseline.slip_mixed_ood")),
    ]


def residual_vs_constant(path: Path, width=3.45, height=3.35, fs=8.0):
    """Fig. 5: (a) parent vs learned residual vs tuned constant; (b, c) E1 success versus start-pose error."""
    style(fs)
    rows = residual_rows()
    fig = plt.figure(figsize=(width, height))
    # separate grids: (a) needs room for long row labels, (b, c) should use the full width
    gs_top = fig.add_gridspec(1, 1, left=0.37, right=0.985, top=0.9, bottom=0.5)
    gs_bot = fig.add_gridspec(1, 2, left=0.115, right=0.985, top=0.335, bottom=0.075, wspace=0.22)
    ax = fig.add_subplot(gs_top[0, 0])
    for i, (lab, p, r, c) in enumerate(rows):
        y = len(rows) - 1 - i
        lo, hi = min(p, r, c), max(p, r, c)
        ax.plot([lo, hi], [y, y], color=GRID, lw=3.0, solid_capstyle="round", zorder=1)
        ax.plot([p], [y], "o", ms=5.5, mfc="white", mec=GRAY, mew=1.3, zorder=3)
        ax.plot([c], [y], "D", ms=5.0, color=BLUE, mec="white", mew=0.6, zorder=4)
        ax.plot([r], [y], "o", ms=5.5, color=ORANGE, mec="white", mew=0.6, zorder=5)
        if hi - lo < 2.0:  # markers overlap: spell out the values
            ax.text(lo - 1.3, y, f"parent {p:.1f}, residual {r:.1f}, constant {c:.1f}", ha="right", va="center",
                    fontsize=fs - 1.5, color=INK2)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows][::-1])
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.set_xlim(60, 101)
    ax.set_xlabel("held-out success (%)")
    ax.grid(axis="x", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.set_title("(a) all regimes", loc="left", fontsize=fs, x=-0.6, pad=5)
    h = [plt.Line2D([], [], marker="o", ls="none", mfc="white", mec=GRAY, mew=1.3, ms=5.5, label="parent"),
         plt.Line2D([], [], marker="o", ls="none", color=ORANGE, ms=5.5, label="+ learned residual"),
         plt.Line2D([], [], marker="D", ls="none", color=BLUE, ms=5.0, label="+ tuned constant")]
    ax.legend(handles=h, loc="lower center", bbox_to_anchor=(0.56, 1.0), ncol=3, frameon=False,
              handletextpad=0.2, columnspacing=0.8)
    # (b, c) E1 position-only perturbations
    ent = v2_entries()
    meth = v2_methods()
    e = lambda k, c: 100 * int(ent[(k, c)]["n_success"]) / int(ent[(k, c)]["scheduled"])  # noqa: E731
    lm = lambda k, c: 100 * float(meth[(k, "selected", c)]["success_mean"])  # noqa: E731
    conds = ["clean", "position_1cm", "position_2cm", "position_3cm"]
    kw = dict(lw=1.4, ms=3.8, mec="white", mew=0.6)
    for j, (parent, learned, const, title) in enumerate([("nominal", "residual", "const_nominal", "(b) E1, nominal parent"),
                                                         ("geometry_1p5cm", "combined", "const_geometry_1p5cm",
                                                          "(c) E1, geometry parent")]):
        ax = fig.add_subplot(gs_bot[0, j])
        ax.plot(range(4), [e(parent, c) for c in conds], "-o", color=GRAY, **kw)
        ax.plot(range(4), [e(const, c) for c in conds], "-D", color=BLUE, **kw)
        ax.plot(range(4), [lm(learned, c) for c in conds], "-o", color=ORANGE, **kw)
        ax.set_xticks(range(4))
        ax.set_xlabel("start-pose error (cm)")
        ax.set_ylim(20, 104)
        ax.grid(axis="y", color=GRID, lw=0.6)
        ax.set_axisbelow(True)
        ax.set_title(title, loc="left", fontsize=fs)
        if j == 0:
            ax.set_ylabel("success (%)")
    fig.savefig(path)
    plt.close(fig)
    return rows


def memory_rows():
    e3_ff = parse_pp(txt(V4, "eff.combined_robust_history-combined_robust_ff.selected.mixed_id").split(" [")[0]
                     + " pp [" + txt(V4, "eff.combined_robust_history-combined_robust_ff.selected.mixed_id.fw").strip("[]") + "]")
    e3_c = parse_pp(txt(V4, "eff.combined_robust_history-best_constant_geometry.selected.mixed_id").split(" [")[0]
                    + " pp [" + txt(V4, "eff.combined_robust_history-best_constant_geometry.selected.mixed_id.fw").strip("[]") + "]")
    b1 = (num(V5, "b.B1"), tuple(float(x) for x in txt(V5, "b.B1.ci975").replace("−", "-").strip("[]").split(", ")))
    b2 = (num(V5, "b.B2"), tuple(float(x) for x in txt(V5, "b.B2.ci975").replace("−", "-").strip("[]").split(", ")))
    bnd = parse_pp(txt(V4, "eff.combined_robust_history-best_constant_geometry.selected.boundary_x_minus_7").replace(" [", " pp [", 1))
    return [("E3  history $-$ feed-forward", *e3_ff), ("E3  history $-$ best constant", *e3_c),
            ("E4  history $-$ feed-forward", *b1), ("E4  history $-$ tracking", *b2),
            ("E3  history $-$ parent, $x{=}{-}7$ mm", *bnd)]


def learning_curves(path: Path, width=7.0, height=1.9, fs=8.0):
    """Appendix: E1 training success; E3 and E4 validation success of every candidate checkpoint."""
    import csv
    from collections import defaultdict

    import numpy as np

    style(fs)
    fig, axes = plt.subplots(1, 3, figsize=(width, height), gridspec_kw={"wspace": 0.28})
    # (a) E1 training-episode success, mean of three seeds, 10-iteration moving average
    rows = list(csv.DictReader(open(ROOT / "results/v2/summary/learning_curves.csv")))
    by = defaultdict(lambda: defaultdict(list))
    for r in rows:
        if int(r["episodes"]) > 0:
            by[r["method"]][int(r["transitions"])].append(int(r["train_success"]) / int(r["episodes"]))
    for meth, lab, col in [("residual", "nominal + residual", ORANGE), ("combined", "geometry + residual", BLUE),
                           ("combined_no_phase", "geometry + residual, no phase", AQUA)]:
        xs = sorted(by[meth])
        ys = np.array([np.mean(by[meth][x]) for x in xs])
        k = 10
        ys = np.convolve(ys, np.ones(k) / k, mode="valid")
        axes[0].plot(np.array(xs[k - 1:]) / 1e6, 100 * ys, color=col, lw=1.3, label=lab)
    axes[0].set_title("(a) E1 training episodes", fontsize=fs, loc="left")
    axes[0].set_ylabel("success (%)")
    # (b) E3 and (c) E4 validation success per candidate, seed mean with per-seed range
    for ax, d, profiles, title in [
        (axes[1], "results/v4/selection", [("combined_robust_ff", "feed-forward", BLUE),
                                           ("combined_robust_history", "history", ORANGE),
                                           ("combined_robust_repeat", "repeated frame", AQUA)], "(b) E3 validation"),
        (axes[2], "results/v5/slip/selection", [("slip_robust_ff", "feed-forward", BLUE),
                                                ("slip_robust_history", "history", ORANGE),
                                                ("slip_robust_repeat", "repeated frame", AQUA)], "(c) E4 validation")]:
        for prof, lab, col in profiles:
            curves = []
            for f in sorted((ROOT / d).glob(f"{prof}_s*.json")):
                j = json.loads(f.read_text())
                curves.append([(c["transitions"], 100 * c["success_rate"]) for c in j["candidates"]])
            xs = np.array([t for t, _ in curves[0]]) / 1e6
            ys = np.array([[v for _, v in c] for c in curves])
            ax.fill_between(xs, ys.min(0), ys.max(0), color=col, alpha=0.15, lw=0)
            ax.plot(xs, ys.mean(0), color=col, lw=1.3, marker="o", ms=2.5, label=lab)
        ax.set_title(title, fontsize=fs, loc="left")
    for ax in axes:
        ax.set_xlabel("transitions (M)")
        ax.grid(axis="y", color=GRID, lw=0.6)
        ax.set_axisbelow(True)
        ax.set_xlim(0, 10.3)
    axes[0].set_ylim(0, 102)
    axes[1].set_ylim(60, 101)
    axes[2].set_ylim(60, 101)
    axes[0].legend(loc="lower right", frameon=False, fontsize=fs - 1.5, handlelength=1.4)
    axes[2].legend(loc="lower right", frameon=False, fontsize=fs - 1.5, handlelength=1.4)
    fig.savefig(path)
    plt.close(fig)


def regime_panels(path: Path, width=7.16, height=2.25, fs=8.0):
    """Fig. 3: success versus the size of the uncertainty, one panel per regime, same color code."""
    style(fs)
    ent = v2_entries()
    e1 = lambda e, c: 100 * int(ent[(e, c)]["n_success"]) / int(ent[(e, c)]["scheduled"])  # noqa: E731
    fig, axes = plt.subplots(1, 4, figsize=(width, height), gridspec_kw={"wspace": 0.32})
    kw = dict(lw=1.5, ms=4.0, mec="white", mew=0.7, zorder=3)
    # (a) E1: position-only and joint perturbations, gate only vs gate + alignment
    xs = [0, 1, 2, 3]
    for ent_name, col, lab in [("ablation_1p5cm_G", GRAY, "gate only"), ("ablation_1p5cm_AG", BLUE, "+ alignment")]:
        pos = [e1(ent_name, "clean")] + [e1(ent_name, f"position_{k}cm") for k in (1, 2, 3)]
        jt = [e1(ent_name, "clean")] + [(e1(ent_name, f"joint_early_{k}cm_{t}") + e1(ent_name, f"joint_late_{k}cm_{t}")) / 2
                                        for k, t in ((1, "015"), (2, "030"), (3, "045"))]
        axes[0].plot(xs, pos, "-o", color=col, label=lab, **kw)
        axes[0].plot(xs, jt, "--s", color=col, **kw)
    axes[0].set_xticks(xs)
    axes[0].set_xlabel("start-pose error (cm)")
    axes[0].set_title("(a) E1 pose, timing", loc="left", fontsize=fs)
    axes[0].text(3.05, 14, "solid: pose only\ndashed: pose + timing", ha="right", va="bottom", fontsize=fs - 1.5, color=INK2)
    # (b) E2: noise and bias, raw vs filtered vs giver kinematics
    for key, col, lab in [("geometry_raw", GRAY, "raw measurement"), ("geometry_filtered", AQUA, "EMA filter"),
                          ("geometry_giver", BLUE, "giver kinematics")]:
        g = lambda c: float(txt(V3, f"succ.{key}.baseline.{c}"))  # noqa: E731
        axes[1].plot([0, 1, 2, 4], [g("clean")] + [g(f"noise_{k}mm") for k in (1, 2, 4)], "-o", color=col, label=lab, **kw)
        axes[1].plot([0, 2, 5, 10], [g("clean")] + [g(f"bias_{k}mm") for k in (2, 5, 10)], "--s", color=col, **kw)
    axes[1].set_xlabel("sensor error (mm)")
    axes[1].set_title("(b) E2 sensing", loc="left", fontsize=fs)
    axes[1].text(10.2, 14, "solid: noise\ndashed: bias", ha="right", va="bottom", fontsize=fs - 1.5, color=INK2)
    # (c) E3: in-grasp offset, fixed vs calibrated (matched ablation, 25 mm bound)
    xs3 = [0, 2, 5, 10, 15]
    conds = ["clean", "grasp_2mm", "grasp_5mm", "grasp_10mm", "grasp_15mm"]
    for cfg, col, lab in [("ema0p2_fixed_a25", GRAY, "fixed transform"), ("ema0p2_cal050_a25", BLUE, "0.5 s calibration")]:
        axes[2].plot(xs3, [float(txt(V5, f"a.succ.{cfg}.{c}")) for c in conds], "-o", color=col, label=lab, **kw)
    axes[2].set_xticks(xs3)
    axes[2].set_xlabel("in-grasp offset (mm)")
    axes[2].set_title("(c) E3 unknown offset", loc="left", fontsize=fs)
    # (d) E4: slip, fixed vs one-shot vs tracking
    c4 = ["static_mixed_id", "slip_mixed_id", "slip_mixed_ood"]
    for key, col, lab in [("geometry_fixed", GRAY, "fixed transform"), ("geometry_calibrated", AQUA, "one-shot calibration"),
                          ("geometry_tracking", BLUE, "tracking")]:
        ys = [float(txt(V5, f"b.succ.{key}.baseline.{c}")) for c in c4]
        dx = {"geometry_fixed": -0.2, "geometry_calibrated": 0.0, "geometry_tracking": 0.2}[key]
        axes[3].plot([k + dx for k in range(3)], ys, "o", color=col, label=lab, ms=5.5, mec="white", mew=0.7, zorder=3)
    axes[3].set_xticks([0, 1, 2])
    axes[3].set_xticklabels(["no slip", "slip ID", "slip OOD"])
    axes[3].set_xlim(-0.45, 2.45)
    axes[3].set_xlabel("offset + sensing mixture")
    axes[3].set_title("(d) E4 in-grasp slip", loc="left", fontsize=fs)
    for ax in axes:
        ax.set_ylim(-4, 104)
        ax.set_yticks([0, 25, 50, 75, 100])
        ax.grid(axis="y", color=GRID, lw=0.6)
        ax.set_axisbelow(True)
        ax.legend(loc="lower left", frameon=False, fontsize=fs - 1.5, handlelength=1.6, borderaxespad=0.1,
                  labelspacing=0.25)
    axes[0].set_ylabel("held-out success (%)")
    axes[1].legend(loc="center left", bbox_to_anchor=(0.0, 0.42), frameon=False, fontsize=fs - 1.5, handlelength=1.6,
                   labelspacing=0.25)
    fig.savefig(path)
    plt.close(fig)


def memory_wide(path: Path, width=7.16, height=2.0, fs=8.0):
    """Fig. 5 (full width): (a) history contrasts, (b) per-seed collapse, (c) E4 validation curves."""
    import numpy as np

    style(fs)
    fig = plt.figure(figsize=(width, height))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.35, 1.0, 1.0], wspace=0.55)
    ax = fig.add_subplot(gs[0])
    rows = memory_rows()
    xmin, xmax = -6.0, 6.5
    for i, (lab, d, (lo, hi)) in enumerate(rows):
        y = len(rows) - 1 - i
        if d < xmin:
            ax.annotate("", xy=(xmin + 0.1, y), xytext=(xmin + 2.2, y),
                        arrowprops=dict(arrowstyle="-|>", color=ORANGE, lw=1.4, mutation_scale=8))
            ax.text(xmin + 2.5, y, f"{d:+.1f}".replace("-", "\u2212"), va="center", ha="left", fontsize=fs - 1, color=ORANGE)
            continue
        ax.plot([lo, hi], [y, y], color=GRAY, lw=1.6, solid_capstyle="round", zorder=2)
        ax.plot([d], [y], "o", ms=4.5, color=INK2, mec="white", mew=0.6, zorder=3)
    ax.axvline(0, color=INK2, lw=0.7, zorder=1)
    ax.axhline(0.5, color=GRID, lw=0.8)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0].replace("history $-$ parent, $x{=}{-}7$ mm", "history $-$ parent, $x{=}{-}7$")
                        for r in rows][::-1], fontsize=fs - 1)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.set_xlim(xmin, xmax)
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.set_xticks(range(-6, 7, 3))
    ax.set_xticklabels([f"{t:+d}".replace("-", "\u2212") if t else "0" for t in range(-6, 7, 3)])
    ax.set_xlabel("paired difference (pp)")
    ax.grid(axis="x", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.set_title("(a) history contrasts", loc="left", fontsize=fs, x=-0.9)
    # (b) seeds
    ax = fig.add_subplot(gs[1])
    sel = [float(x) for x in txt(V5, "b.seeds.slip_robust_history.selected.slip_mixed_id").split(" / ")]
    fin = [float(x) for x in txt(V5, "b.seeds.slip_robust_history.final.slip_mixed_id").split(" / ")]
    for i, (a, b) in enumerate(zip(sel, fin)):
        y = 4 - i
        ax.plot([b, a], [y, y], color=GRID, lw=2.2, zorder=1, solid_capstyle="round")
        ax.plot([a], [y], "o", ms=4.5, color=BLUE, mec="white", mew=0.6, zorder=3)
        ax.plot([b], [y], "o", ms=4.5, color=ORANGE, mec="white", mew=0.6, zorder=3)
    ax.set_yticks(range(5))
    ax.set_yticklabels([f"seed {k}" for k in range(1, 6)][::-1], fontsize=fs - 1)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.set_xlim(0, 100)
    ax.set_xlabel("E4 success, slip ID (%)")
    ax.grid(axis="x", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.set_title("(b) history policy per seed", loc="left", fontsize=fs, x=-0.32)
    h = [plt.Line2D([], [], marker="o", color=BLUE, ls="none", ms=4.5, label="selected"),
         plt.Line2D([], [], marker="o", color=ORANGE, ls="none", ms=4.5, label="final")]
    ax.legend(handles=h, loc="center left", bbox_to_anchor=(0.0, 0.47), frameon=False, fontsize=fs - 1.5,
              handletextpad=0.2, borderaxespad=0.1)
    # (c) E4 validation curves
    ax = fig.add_subplot(gs[2])
    for prof, lab, col in [("slip_robust_ff", "feed-forward", BLUE), ("slip_robust_history", "history", ORANGE),
                           ("slip_robust_repeat", "repeated frame", AQUA)]:
        curves = []
        for f in sorted((ROOT / "results/v5/slip/selection").glob(f"{prof}_s*.json")):
            j = json.loads(f.read_text())
            curves.append([(c["transitions"], 100 * c["success_rate"]) for c in j["candidates"]])
        xs = np.array([t for t, _ in curves[0]]) / 1e6
        ys = np.array([[v for _, v in c] for c in curves])
        ax.fill_between(xs, ys.min(0), ys.max(0), color=col, alpha=0.15, lw=0)
        ax.plot(xs, ys.mean(0), color=col, lw=1.3, marker="o", ms=2.2, label=lab)
    ax.set_xlim(0, 10.3)
    ax.set_ylim(0, 102)
    ax.set_xlabel("transitions (M)")
    ax.set_ylabel("validation success (%)")
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.legend(loc="lower left", frameon=False, fontsize=fs - 1.5, handlelength=1.3, borderaxespad=0.1)
    ax.set_title("(c) E4 validation", loc="left", fontsize=fs)
    fig.savefig(path)
    plt.close(fig)


def e3_heatmap(path: Path, width=3.45, height=2.15, fs=8.0):
    """Fig.: E3 held-out success of every controller on the four main conditions (annotated heatmap)."""
    import numpy as np
    from matplotlib.colors import LinearSegmentedColormap

    style(fs)
    rows = [("nominal", "succ.nominal.baseline"), ("fixed transform", "succ.geometry_fixed.baseline"),
            ("EMA, no giver ref.", "succ.geometry_ema.baseline"), ("calibrated (ours)", "succ.geometry_calibrated.baseline"),
            ("  + feed-forward PPO", "succ.combined_robust_ff.selected"),
            ("  + history PPO", "succ.combined_robust_history.selected"),
            ("  + repeated-frame PPO", "succ.combined_robust_repeat.selected"),
            ("residual-only PPO", "succ.residual_robust_history.selected")]
    cols = [("grasp_15mm", "15 mm"), ("mixed_id", "mixed ID"), ("mixed_ood", "mixed OOD"),
            ("boundary_x_minus_7", "$x{=}{-}7$ mm")]
    M = np.array([[float(txt(V4, f"{k}.{c}")) for c, _ in cols] for _, k in rows])
    cmap = LinearSegmentedColormap.from_list("seq", ["#f4f3ef", "#a9c8ee", BLUE, "#123f78"])
    fig, ax = plt.subplots(figsize=(width, height))
    ax.imshow(M, cmap=cmap, vmin=0, vmax=100, aspect="auto")
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            v = M[i, j]
            ax.text(j, i, f"{v:.1f}", ha="center", va="center", fontsize=fs - 0.5,
                    color="white" if v >= 75 else INK)
    ax.set_xticks(range(len(cols)))
    ax.set_xticklabels([c for _, c in cols])
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r for r, _ in rows])
    ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xticks(np.arange(-0.5, len(cols)), minor=True)
    ax.set_yticks(np.arange(-0.5, len(rows)), minor=True)
    ax.grid(which="minor", color="white", lw=1.5)
    ax.tick_params(which="minor", length=0)
    fig.savefig(path)
    plt.close(fig)


def paper(out: Path):
    vals = {}
    vals["outcomes"] = outcomes(out / "outcomes.pdf")
    regime_panels(out / "regime_panels.pdf")
    vals["residual"] = residual_vs_constant(out / "residual_constant.pdf")
    vals["memory"] = memory_rows()
    memory_wide(out / "memory_wide.pdf")
    e3_heatmap(out / "e3_heatmap.pdf")
    learning_curves(out / "learning_curves.pdf")
    return vals


# ---------------------------------------------------------------- talk figures (report/talk/figures)
def e1_bars(path: Path, width=6.0, height=3.2, fs=15.0):
    """E1 (V2) all-case success, from results/v2/summary/metrics_per_entry.csv and metrics_per_method.csv."""
    import csv

    style(fs)
    ent = {r["entry"]: r for r in csv.DictReader(open(ROOT / "results/v2/summary/metrics_per_entry.csv"))
           if r["condition_or_group"] == "all"}
    meth = {(r["method"], r["role"]): r for r in csv.DictReader(open(ROOT / "results/v2/summary/metrics_per_method.csv"))
            if r["condition_or_group"] == "all"}
    rate = lambda e: 100 * int(ent[e]["n_success"]) / int(ent[e]["scheduled"])  # noqa: E731
    rows = [("nominal", rate("nominal"), GRAY),
            ("nominal + PPO residual", 100 * float(meth[("residual", "selected")]["success_mean"]), ORANGE),
            ("geometry", rate("geometry_1p5cm"), BLUE),
            ("geometry + PPO residual", 100 * float(meth[("combined", "selected")]["success_mean"]), ORANGE),
            ("geometry + tuned constant", rate("const_geometry_1p5cm"), BLUE)]
    fig, ax = plt.subplots(figsize=(width, height))
    for i, (lab, v, c) in enumerate(rows):
        y = len(rows) - 1 - i - (0.35 if i >= 2 else 0)
        ax.barh(y, v, height=0.62, color=c, zorder=2)
        ax.text(v + 1.2, y, f"{v:.1f}%", va="center", ha="left", fontsize=fs - 1, color=INK)
        ax.text(-2, y, lab, va="center", ha="right", fontsize=fs - 1, color=INK)
    ax.set_xlim(0, 112)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("held-out success, 2,400 cases (%)")
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    fig.savefig(path)
    plt.close(fig)


def talk_r1(path: Path, width=7.4, height=4.2, fs=17.0):
    """R1: E1 module ablation, exclusive terminal outcomes (same data as paper Fig. 3a)."""
    style(fs)
    rows = [("no module", v2_outcome("ablation_1p5cm_none")), ("release gate", v2_outcome("ablation_1p5cm_G")),
            ("alignment", v2_outcome("ablation_1p5cm_A")), ("gate + alignment", v2_outcome("ablation_1p5cm_AG"))]
    cats = [("success", SUCCESS_C), ("collision", COLLIDE_C), ("drop", DROP_C), ("other", OTHER_C)]
    fig, ax = plt.subplots(figsize=(width, height))
    for i, (lab, vals) in enumerate(rows):
        y = len(rows) - 1 - i
        left = 0
        for (cname, col), v in zip(cats, vals):
            ax.barh(y, v, left=left, height=0.62, color=col, edgecolor="white", lw=1.5, zorder=2)
            if cname == "drop":
                ax.text(101.5, y, f"{v:.1f}%", ha="left", va="center", fontsize=fs, color=DROP_C, fontweight="bold")
            left += v
        ax.text(-2, y, lab, ha="right", va="center", fontsize=fs)
    ax.text(101.5, len(rows) - 0.35, "drops", ha="left", va="bottom", fontsize=fs - 2, color=INK2)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_xlim(0, 100)
    ax.set_ylim(-0.5, len(rows) - 0.1)
    ax.set_xlabel("E1 held-out episodes (%)")
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    h = [plt.Rectangle((0, 0), 1, 1, color=c) for _, c in cats]
    ax.legend(h, [c for c, _ in cats], loc="upper center", bbox_to_anchor=(0.42, -0.2), ncol=4, frameon=False,
              handlelength=1.0, handletextpad=0.4, columnspacing=1.2, fontsize=fs - 2)
    fig.savefig(path)
    plt.close(fig)
    return rows


def talk_r2(path: Path, width=7.4, height=4.4, fs=17.0):
    """R2: E3 matched ablation, fixed vs calibrated at the 25 mm bound (paper Fig. 4c)."""
    style(fs)
    xs = [0, 2, 5, 10, 15]
    conds = ["clean", "grasp_2mm", "grasp_5mm", "grasp_10mm", "grasp_15mm"]
    fig, ax = plt.subplots(figsize=(width, height))
    ys = {}
    for cfg, col, lab in [("ema0p2_fixed_a25", GRAY, "fixed grasp model"), ("ema0p2_cal050_a25", BLUE, "0.5 s calibration")]:
        ys[cfg] = [float(txt(V5, f"a.succ.{cfg}.{c}")) for c in conds]
        ax.plot(xs, ys[cfg], "-o", color=col, lw=3, ms=10, mec="white", mew=1.5, zorder=3)
        ax.text(15.6, ys[cfg][-1], lab, va="center", ha="left", fontsize=fs, color=col, fontweight="bold")
    ax.annotate("", xy=(15, ys["ema0p2_cal050_a25"][-1] - 3), xytext=(15, ys["ema0p2_fixed_a25"][-1] + 3),
                arrowprops=dict(arrowstyle="-|>", color=BLUE, lw=2, mutation_scale=18))
    ax.set_xticks(xs)
    ax.set_xlim(-0.8, 15.8)
    ax.set_ylim(-4, 106)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_xlabel("unknown in-grasp offset (mm)")
    ax.set_ylabel("E3 held-out success (%)")
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    fig.savefig(path)
    plt.close(fig)
    return ys


def talk_r3(path: Path, width=7.4, height=4.4, fs=17.0):
    """R3: learned residual vs tuned constant on a weak and a strong E1 parent (paper Fig. 6a, first two rows)."""
    style(fs)
    (_, np_, nr, nc), (_, gp, gr, gc) = residual_rows()[:2]
    groups = [("weak: nominal script", [("parent", np_, GRAY), ("+ tuned constant", nc, BLUE),
                                         ("+ PPO residual", nr, ORANGE)]),
              ("strong: geometry", [("parent", gp, GRAY), ("+ tuned constant", gc, BLUE),
                                    ("+ PPO residual", gr, ORANGE)])]
    fig, ax = plt.subplots(figsize=(width, height))
    y = 0
    ticks = []
    for gname, bars in groups:
        ax.text(0, y, gname, ha="left", va="center", fontsize=fs, fontweight="bold", color=INK)
        y -= 0.85
        for lab, v, col in bars:
            ax.barh(y, v, height=0.62, color=col, zorder=2)
            ax.text(v + 1, y, f"{v:.1f}%", va="center", ha="left", fontsize=fs - 1)
            ax.text(-1.5, y, lab, va="center", ha="right", fontsize=fs - 1)
            ticks.append(y)
            y -= 0.78
        y -= 0.45
    ax.set_xlim(0, 112)
    ax.set_ylim(y + 0.6, 0.45)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("E1 held-out success (%)")
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    fig.savefig(path)
    plt.close(fig)
    return groups


def talk_r4(path: Path, width=6.3, height=4.0, fs=16.0):
    """R4: the four preregistered history contrasts (paper Fig. 7a without the boundary row)."""
    style(fs)
    rows = memory_rows()[:4]
    fig, ax = plt.subplots(figsize=(width, height))
    for i, (lab, d, (lo, hi)) in enumerate(rows):
        y = len(rows) - 1 - i
        ax.plot([lo, hi], [y, y], color=ORANGE, lw=3.2, solid_capstyle="round", zorder=2)
        ax.plot([d], [y], "o", ms=11, color=ORANGE, mec="white", mew=1.5, zorder=3)
        ax.text(hi + 0.3, y, f"{d:+.1f}".replace("-", "−"), va="center", ha="left", fontsize=fs - 1, color=INK2)
    ax.axvline(0, color=INK, lw=1.4, zorder=1)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0].replace("$-$", "−") for r in rows][::-1])
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.set_xlim(-5, 6.5)
    ax.set_xticks([-4, -2, 0, 2, 4, 6])
    ax.set_xlabel("history minus control (pp)")
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    fig.savefig(path)
    plt.close(fig)
    return rows


def talk_seeds(path: Path, width=5.6, height=4.0, fs=16.0):
    """R4: E4 history policy per seed, selected vs final checkpoint (paper Fig. 7b)."""
    style(fs)
    sel = [float(x) for x in txt(V5, "b.seeds.slip_robust_history.selected.slip_mixed_id").split(" / ")]
    fin = [float(x) for x in txt(V5, "b.seeds.slip_robust_history.final.slip_mixed_id").split(" / ")]
    fig, ax = plt.subplots(figsize=(width, height))
    for i, (s, f) in enumerate(zip(sel, fin)):
        y = 4 - i
        if s - f > 5:
            ax.annotate("", xy=(f, y), xytext=(s, y), arrowprops=dict(arrowstyle="-|>", color=ORANGE, lw=2.2,
                                                                       mutation_scale=16, shrinkA=6, shrinkB=6))
        ax.plot([f], [y], "o", ms=11, color=ORANGE, mec="white", mew=1.5, zorder=3)
        ax.plot([s], [y], "o", ms=13, mfc="none", mec=BLUE, mew=2.4, zorder=4)
    ax.set_yticks(range(5))
    ax.set_yticklabels([f"seed {k}" for k in range(1, 6)][::-1])
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.set_xlim(0, 100)
    ax.set_xlabel("E4 history policy success (%)")
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    h = [plt.Line2D([], [], marker="o", mfc="none", mec=BLUE, mew=2.4, ls="none", ms=11, label="best checkpoint"),
         plt.Line2D([], [], marker="o", color=ORANGE, ls="none", ms=10, label="end of training")]
    ax.legend(handles=h, loc="lower center", bbox_to_anchor=(0.45, 1.0), frameon=False, ncol=2, fontsize=fs - 2,
              handletextpad=0.2, columnspacing=1.0)
    fig.savefig(path)
    plt.close(fig)
    return sel, fin


def talk_video(videos: Path, out: Path, scale=2):
    """Problem-slide clip: the Fig. 8 case, fixed (top) vs calibrated (bottom), real time, then a 1.5 s hold.

    Writes handover.mp4 and handover_poster.png (the last frame) to `out`."""
    import imageio
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont

    clips = {}
    for k, name in SCENE_VIDEOS.items():
        side = json.loads((videos / name.replace(".mp4", ".json")).read_text())
        assert side["replay_matches_evaluation"], name
        reader = imageio.get_reader(str(videos / name), "ffmpeg")
        clips[k] = ([np.asarray(f) for f in reader], side["replay_outcome"])
        reader.close()
    fx, fo = clips["fixed"]
    cx, co = clips["calibrated"]
    assert fo["terminal_reason"] == "prohibited_collision" and co["success"]
    crop = (250, 112, 770, 332)                        # 520 x 220 px: both grippers and the bar
    pw, ph = (crop[2] - crop[0]) * scale, (crop[3] - crop[1]) * scale
    gap = 16
    W, H = pw, 2 * ph + gap
    fonts = "/System/Library/Fonts/Supplemental/"
    big = ImageFont.truetype(fonts + "Arial Bold.ttf", 40)
    mid = ImageFont.truetype(fonts + "Arial.ttf", 34)

    def badge(dr, xy, text, fill, anchor="ra"):
        box = dr.textbbox(xy, text, font=big, anchor=anchor)
        dr.rounded_rectangle((box[0] - 14, box[1] - 10, box[2] + 14, box[3] + 10), radius=12, fill=fill)
        dr.text(xy, text, font=big, fill="white", anchor=anchor)

    def panel(img, label, t, phase=None, tag=None, tag_fill=None, dim=False):
        im = Image.fromarray(img[crop[1]:crop[3], crop[0]:crop[2]]).resize((pw, ph), Image.LANCZOS)
        if dim:
            im = Image.blend(im, Image.new("RGB", im.size, "white"), 0.35)
        dr = ImageDraw.Draw(im)
        badge(dr, (22, 20), label, "#3d3c3a", anchor="la")
        dr.text((pw - 22, ph - 18), f"{t:.2f} s", font=mid, fill="#0b0b0b", anchor="rd")
        if phase:
            dr.text((22, ph - 18), phase, font=mid, fill="#0b0b0b", anchor="ld")
        if tag:
            badge(dr, (pw - 22, 20), tag, tag_fill)
        return im

    def phase(t):
        return "approach" if t < 2.0 else "close" if t < 3.0 else "giver releases" if t < 3.8 else "receiver holds alone"

    n_hold = 30
    frames = []
    for i in range(len(cx) + n_hold):
        t = min(i, len(cx) - 1) / 20.0
        j = min(i, len(fx) - 1)
        hit = i >= len(fx) - 1
        top = panel(fx[j], "fixed grasp model", j / 20.0, None if hit else phase(j / 20.0),
                    "collision" if hit else None, "#d9493a", dim=i > len(fx) - 1)
        done = i >= len(cx) - 1
        bot = panel(cx[min(i, len(cx) - 1)], "0.5 s calibration", t, phase(t),
                    "success" if done else None, "#3a9a5b")
        canvas = Image.new("RGB", (W, H), "white")
        canvas.paste(top, (0, 0))
        canvas.paste(bot, (0, ph + gap))
        frames.append(np.asarray(canvas))
    out.mkdir(parents=True, exist_ok=True)
    imageio.mimwrite(str(out / "handover.mp4"), frames, fps=20, codec="libx264", quality=9, macro_block_size=8,
                     pixelformat="yuv420p", ffmpeg_params=["-movflags", "+faststart"])
    Image.fromarray(frames[-1]).save(out / "handover_poster.png", optimize=True)
    # title image: the whole scene during shared holding (2.9 s), rounded corners
    t = Image.fromarray(cx[58][60:520, 40:920]).resize((880 * 2, 460 * 2), Image.LANCZOS).convert("RGBA")
    mask = Image.new("L", t.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, t.size[0] - 1, t.size[1] - 1), radius=48, fill=255)
    t.putalpha(mask)
    t.save(out / "title_scene.png", optimize=True)
    return {"frames": len(frames), "seconds": len(frames) / 20.0, "size": (W, H)}


def talk(out: Path, videos: Path | None = None):
    out.mkdir(parents=True, exist_ok=True)
    global style
    serif_style = style
    style = lambda fs=8.0: serif_style(fs, sans=True)  # noqa: E731
    plt.rcParams["savefig.dpi"] = 250
    vals = {"r1": talk_r1(out / "r1_gate.png"), "r2": talk_r2(out / "r2_calibration.png"),
            "r3": talk_r3(out / "r3_residual.png"), "r4": talk_r4(out / "r4_history.png"),
            "seeds": talk_seeds(out / "r4_seeds.png")}
    style = serif_style
    if videos:
        vals["video"] = talk_video(videos, out)
    return vals


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--videos", type=Path, help="extracted videos/ directory of the v5.0.0 videos.tar.gz")
    ap.add_argument("--probe-traces", type=Path,
                    help="development/probe/mechanisms_r2/traces/calibrated_M6.json from raw-development.tar.gz")
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--talk", action="store_true", help="also regenerate the talk figures (report/talk/figures)")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    for name, v in paper(a.out).items():
        print(name, json.dumps(v, default=str))
    if a.talk:
        print("talk", json.dumps(talk(ROOT / "report/talk/figures", a.videos), default=str))
    if a.probe_traces:
        slip_mechanism(json.loads(a.probe_traces.read_text()), a.out / "slip_mechanism.pdf")
    if a.videos:
        frames(a.videos)
        print("scene", scene(a.videos, a.out / "scene_frames.pdf"))


if __name__ == "__main__":
    main()
