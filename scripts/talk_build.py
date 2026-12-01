#!/usr/bin/env python3
"""Build the 4.5-minute final talk (report/talk/talk.pptx; cue cards in the notes and in report/talk/cues.md).

    python scripts/paper_figures.py --talk --videos <v5.0.0 videos/>   # talk charts + handover.mp4
    python scripts/talk_build.py
    soffice --headless --convert-to pdf --outdir report/talk report/talk/talk.pptx

The talk follows the paper (report/paper/main.tex): problem, method, findings R1-R4, takeaway. Every number on a
slide is asserted against its audited source before the deck is written. Slide 2 embeds a 6.6 s clip that starts
automatically and loops; the PDF shows its poster frame.
"""
from __future__ import annotations

import copy
import csv
import json
import subprocess
import tempfile
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "report/talk"
FIG = OUT / "figures"
PFIG = ROOT / "report/paper/figures"
V5 = json.loads((ROOT / "results/v5/report_values.json").read_text())
V5 = V5.get("values", V5)
V4 = json.loads((ROOT / "results/v4/report_values.json").read_text())
V4 = V4.get("values", V4)

INK, INK2, BLUE, ORANGE, GREEN, RED, CARD = "0B0B0B", "52514E", "2A78D6", "EB6834", "3A9A5B", "D9493A", "F5F4F1"
FONT = "Arial"
# Fig. 1 at 300 dpi (2135 px wide) without its findings strip, which the result slides cover one by one
FIG1_CROPS = {"method_fig1": (0, 0, 2135, 826)}


def t5(key):
    return V5[key]["text"]


def t4(key):
    return V4[key]["text"]


def check():
    """Every number quoted on a slide, asserted against its source."""
    ent = {r["entry"]: r for r in csv.DictReader(open(ROOT / "results/v2/summary/metrics_per_entry.csv"))
           if r["condition_or_group"] == "all"}
    pct = lambda e, k: 100 * json.loads(ent[e]["terminal_reasons"]).get(k, 0) / int(ent[e]["scheduled"])  # noqa: E731
    assert f"{pct('ablation_1p5cm_none', 'drop'):.1f}" == "10.0" and f"{pct('ablation_1p5cm_G', 'drop'):.1f}" == "0.8"
    meth = {(r["method"], r["role"]): r for r in csv.DictReader(open(ROOT / "results/v2/summary/metrics_per_method.csv"))
            if r["condition_or_group"] == "all"}
    rate = lambda e: 100 * int(ent[e]["n_success"]) / int(ent[e]["scheduled"])  # noqa: E731
    assert f"{100 * float(meth[('residual', 'selected')]['success_mean']) - rate('nominal'):.1f}" == "17.4"
    assert t5("a.A1") == "+29.5 pp" and t5("a.A2") == "+93.0 pp"
    assert t5("b.c.tracking_minus_calibrated.slip_mixed_ood").startswith("+7.0 pp")
    assert t5("b.B1") == "−1.0 pp" and t5("b.B2") == "+0.9 pp"
    assert t4("succ.combined_robust_history.selected.boundary_x_minus_7") == "65.2"
    assert t4("succ.geometry_calibrated.baseline.boundary_x_minus_7") == "96.5"
    fin = [float(x) for x in t5("b.seeds.slip_robust_history.final.slip_mixed_id").split(" / ")]
    sel = [float(x) for x in t5("b.seeds.slip_robust_history.selected.slip_mixed_id").split(" / ")]
    assert sum(s - f > 5 for s, f in zip(sel, fin)) == 3
    tax = {}
    for line in t5("table.b.taxonomy").splitlines()[2:]:
        cells = [c.strip() for c in line.strip("|").split("|")]
        tax[cells[0]] = float(cells[3])                  # drop (%)
    geo = [k for k in tax if k != "nominal"]
    assert geo and all(tax[k] == 0.0 for k in geo), tax
    # "37 drops in 103,200 geometry-based E3 episodes" is computed by scripts/final_review_build.py (README, paper R1)


def fig1_crops():
    """Crop the method panels out of the paper's Fig. 1 (vector PDF rendered at 500 dpi)."""
    from PIL import Image

    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdftoppm", "-r", "500", "-png", "-singlefile", str(PFIG / "fig1/pipeline.pdf"),
                        f"{tmp}/fig1"], check=True)
        im = Image.open(f"{tmp}/fig1.png")
        k = im.size[0] / 2135
        for name, box in FIG1_CROPS.items():
            im.crop(tuple(round(v * k) for v in box)).save(FIG / f"{name}.png", optimize=True)


def rgb(h):
    return RGBColor.from_string(h)


class Deck:
    def __init__(self):
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = Inches(13.333), Inches(7.5)
        self.n = 0
        self.cues = []

    def slide(self, title=None, kicker=None):
        s = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        self.n += 1
        if title:
            if kicker:
                self.text(s, kicker, 0.6, 0.38, 12, 0.4, size=16, color=BLUE, bold=True)
            self.text(s, title, 0.6, 0.72, 12.2, 0.9, size=32, bold=True)
            line = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(1.6), Inches(1.2), Inches(0.06))
            line.fill.solid()
            line.fill.fore_color.rgb = rgb(BLUE)
            line.line.fill.background()
        self.text(s, str(self.n), 12.5, 7.0, 0.5, 0.3, size=11, color=INK2, align=PP_ALIGN.RIGHT)
        return s

    def text(self, s, txt, x, y, w, h, size=20, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
             after=6):
        tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = anchor
        tf.margin_left = tf.margin_right = Inches(0.02)
        lines = txt if isinstance(txt, list) else [txt]
        for i, ln in enumerate(lines):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = align
            runs = ln if isinstance(ln, list) else [(ln, {})]
            for seg, fmt in runs:
                r = p.add_run()
                r.text = seg
                r.font.name = FONT
                r.font.size = Pt(fmt.get("size", size))
                r.font.bold = fmt.get("bold", bold)
                r.font.color.rgb = rgb(fmt.get("color", color))
            p.space_after = Pt(after)
        return tb

    def card(self, s, x, y, w, h, fill=CARD, edge=None):
        c = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        c.adjustments[0] = 0.08
        c.fill.solid()
        c.fill.fore_color.rgb = rgb(fill)
        if edge:
            c.line.color.rgb = rgb(edge)
            c.line.width = Pt(1.5)
        else:
            c.line.fill.background()
        c.shadow.inherit = False
        return c

    def pic(self, s, path, x, y, w=None, h=None):
        kw = {}
        if w:
            kw["width"] = Inches(w)
        if h:
            kw["height"] = Inches(h)
        return s.shapes.add_picture(str(path), Inches(x), Inches(y), **kw)

    def big(self, s, items, x, y, w, gap=1.55):
        """Up to three big numbers, each with a short label."""
        for i, (num, label, color) in enumerate(items):
            self.text(s, [[(num, {"bold": True, "size": 36, "color": color})], [(label, {"size": 17, "color": INK2})]],
                      x, y + i * gap, w, gap, after=2)

    def cue(self, s, seconds, words):
        """Speaker cue card: a time budget and a few keywords, not a script."""
        s.notes_slide.notes_text_frame.text = f"[{seconds} s]  " + "  ·  ".join(words)
        self.cues.append((self.n, seconds, words))

    def movie(self, s, path, poster, x, y, w, h):
        """Embed a clip that starts with the slide, loops and has no sound."""
        mv = s.shapes.add_movie(str(path), Inches(x), Inches(y), Inches(w), Inches(h),
                                poster_frame_image=str(poster), mime_type="video/mp4")
        sid = mv.shape_id
        ns = "http://schemas.openxmlformats.org/presentationml/2006/main"
        old = s._element.find(f"{{{ns}}}timing")
        if old is not None:
            s._element.remove(old)
        timing = etree.fromstring(f"""
<p:timing xmlns:p="{ns}"><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot">
<p:childTnLst>
 <p:par><p:cTn id="2" fill="hold"><p:stCondLst><p:cond delay="indefinite"/><p:cond evt="onBegin" delay="0">
  <p:tn val="2"/></p:cond></p:stCondLst><p:childTnLst>
  <p:par><p:cTn id="3" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>
   <p:par><p:cTn id="4" presetID="1" presetClass="mediacall" presetSubtype="0" fill="hold" nodeType="afterEffect">
    <p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>
     <p:cmd type="call" cmd="playFrom(0.0)"><p:cBhvr><p:cTn id="5" dur="6550" fill="hold"/>
      <p:tgtEl><p:spTgt spid="{sid}"/></p:tgtEl></p:cBhvr></p:cmd>
    </p:childTnLst></p:cTn></p:par>
  </p:childTnLst></p:cTn></p:par>
 </p:childTnLst></p:cTn></p:par>
 <p:video><p:cMediaNode vol="80000" mute="1"><p:cTn id="6" repeatCount="indefinite" fill="hold" display="0">
  <p:stCondLst><p:cond delay="indefinite"/></p:stCondLst></p:cTn>
  <p:tgtEl><p:spTgt spid="{sid}"/></p:tgtEl></p:cMediaNode></p:video>
</p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>""")
        ext = s._element.find(f"{{{ns}}}extLst")
        if ext is not None:
            ext.addprevious(timing)
        else:
            s._element.append(timing)
        return mv


def build():
    check()
    fig1_crops()
    d = Deck()

    # 1 ---------------------------------------------------------------- title
    s = d.slide()
    d.text(s, "CSCI 645 ROBOT MANIPULATION  ·  FINAL PROJECT", 0.75, 1.55, 5.9, 0.4, size=14, bold=True, color=BLUE)
    d.text(s, ["Where Is the Object", "in the Giver's Hand?"], 0.75, 1.95, 6.0, 1.4, size=38, bold=True, after=0)
    rule = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.78), Inches(3.45), Inches(1.2), Inches(0.07))
    rule.fill.solid()
    rule.fill.fore_color.rgb = rgb(BLUE)
    rule.line.fill.background()
    d.text(s, "Robust bimanual handover: estimate the grasp first, then learn what remains", 0.75, 3.7, 5.6, 1.0,
           size=20, color=INK2)
    d.text(s, [[("Yan Wen", {"bold": True, "size": 20})],
               [("University of Southern California  ·  Fall 2026", {"size": 15, "color": INK2})]],
           0.75, 5.1, 5.9, 0.9, after=2)
    d.pic(s, FIG / "title_scene.png", 6.85, 2.0, w=5.9)
    d.text(s, "Isaac Lab  ·  two Franka arms  ·  parallel-jaw grippers  ·  18 cm bar", 6.85, 5.2, 5.9, 0.4,
           size=13, color=INK2, align=PP_ALIGN.CENTER)
    d.cue(s, 10, ["Hi, I'm Yan", "one question: where is the object in the giver's hand?"])

    # 2 ---------------------------------------------------------------- problem (video)
    s = d.slide("Handover fails when the receiver misjudges the bar", "THE PROBLEM")
    d.movie(s, FIG / "handover.mp4", FIG / "handover_poster.png", 0.6, 1.9, 5.75, 4.95)
    d.text(s, "same held-out case · 15 mm in-grasp offset · real time", 0.6, 6.88, 5.75, 0.35, size=12, color=INK2,
           align=PP_ALIGN.CENTER)
    d.card(s, 6.85, 1.95, 5.9, 1.3)
    d.text(s, [[("Spatial error", {"bold": True, "size": 24, "color": RED})],
               [("wrong bar estimate → the receiver hits it", {"size": 18})]], 7.1, 2.07, 5.5, 1.1)
    d.card(s, 6.85, 3.45, 5.9, 1.3)
    d.text(s, [[("Timing error", {"bold": True, "size": 24})],
               [("the giver opens too early → the bar drops", {"size": 18})]], 7.1, 3.57, 5.5, 1.1)
    d.card(s, 6.85, 5.1, 5.9, 1.75, fill="EAF2FC", edge=BLUE)
    d.text(s, ["Where is the bar in the giver's hand?", "Does learning help find it?"], 7.1, 5.2, 5.5, 1.55, size=22,
           bold=True, anchor=MSO_ANCHOR.MIDDLE)
    d.cue(s, 40, ["two Franka arms, one bar", "top: fixed grasp model hits the bar end",
                  "bottom: 0.5 s calibration → success", "two failures: collision, drop",
                  "residual RL is the usual fix — when does it help?"])

    # 3 ---------------------------------------------------------------- method
    s = d.slide("Estimate the grasp, align, hold, then release", "METHOD")
    d.pic(s, FIG / "method_fig1.png", 0.45, 2.05, w=12.43)
    d.cue(s, 45, ["training-free: ① estimate (fixed / 0.5 s calibration / tracking)", "② align ③ hold ④ release gate",
                  "optional PPO residual, ±2 cm, never sees the offset",
                  "four regimes E1–E4, each harder", "controls: tuned constant, input profiles, preregistered tests"])

    # 4 ---------------------------------------------------------------- R1
    s = d.slide("Contact-gated release removes drops", "R1  RELEASE GATE")
    d.pic(s, FIG / "r1_gate.png", 0.5, 2.05, w=7.7)
    d.big(s, [("10.0% → 0.8%", "drops in E1, gate alone", INK),
              ("37 in 103,200", "drops in E3, geometry-based", BLUE),
              ("0", "geometry drops under slip (E4)", BLUE)], 8.75, 2.0, 4.2)
    d.cue(s, 30, ["gate: giver opens only when the receiver holds", "drops 10 → 0.8 %",
                  "alignment fixes collisions", "together 96.6 %, no drops", "holds in every regime"])

    # 5 ---------------------------------------------------------------- R2
    s = d.slide("The in-hand estimate decides success", "R2  IN-HAND ESTIMATE")
    d.pic(s, FIG / "r2_calibration.png", 0.4, 2.15, w=8.0)
    d.big(s, [("+93.0 pp", "0.5 s calibration at 15 mm", BLUE),
              ("+29.5 pp", "on mixed unknown offsets", BLUE),
              ("+7.0 pp", "tracking after a slip", BLUE)], 8.95, 2.0, 4.0)
    d.cue(s, 40, ["with drops gone, failures are collisions = wrong estimate",
                  "fixed model collapses past 5 mm", "half-second calibration fixes it: +93 at 15 mm",
                  "matched ablation: the giver reference carries the gain", "slip: tracking +7"])

    # 6 ---------------------------------------------------------------- R3
    s = d.slide("Learning helps only a weak controller", "R3  LEARNED RESIDUAL")
    d.pic(s, FIG / "r3_residual.png", 0.5, 2.0, w=7.6)
    d.big(s, [("+17.4 pp", "residual on the nominal script", ORANGE),
              ("≈ constant", "on a good estimate, in E1–E4", INK)], 8.75, 2.2, 4.2, gap=1.8)
    d.cue(s, 35, ["weak parent: residual +17, follows the object", "strong parent: no gain over a tuned constant",
                  "it learns a fixed −1 to −2.5 mm shift", "same in E3 and E4"])

    # 7 ---------------------------------------------------------------- R4
    s = d.slide("Observation history brings no measurable gain", "R4  MEMORY")
    d.text(s, "4 preregistered tests: no gain", 0.6, 1.95, 6.4, 0.5, size=20, bold=True)
    d.pic(s, FIG / "r4_history.png", 0.5, 2.55, w=6.6)
    d.text(s, "3 of 5 seeds collapse late in training", 7.55, 1.95, 5.3, 0.5, size=20, bold=True)
    d.pic(s, FIG / "r4_seeds.png", 7.55, 2.45, w=5.1)
    d.text(s, [[("−31.3 pp", {"bold": True, "size": 22, "color": ORANGE}),
                ("  outside the training range (E3, x = −7 mm)", {"size": 17, "color": INK2})]],
           0.6, 6.35, 6.6, 0.5)
    d.cue(s, 35, ["history should infer offset or slip", "all four intervals include zero",
                  "reverse / repeat / constant: same outcome", "fails outside training range, unstable training"])

    # 8 ---------------------------------------------------------------- takeaway
    s = d.slide("Estimate first, then learn what remains", "TAKEAWAY")
    items = [("1", "Estimate the grasp and keep it fresh", "calibration +29.5 pp · tracking under slip"),
             ("2", "Gate the release on receiver contact", "drops 10.0% → 0.8%"),
             ("3", "Test learning against a constant", "a residual ≈ constant on a good estimate · memory adds nothing")]
    for i, (num, head, sub) in enumerate(items):
        y = 2.0 + i * 1.45
        d.card(s, 0.6, y, 12.15, 1.25)
        d.text(s, num, 0.9, y + 0.17, 0.6, 0.9, size=38, bold=True, color=BLUE)
        d.text(s, [[(head, {"bold": True, "size": 24})], [(sub, {"size": 17, "color": INK2})]], 1.7, y + 0.14, 10.9,
               1.0, after=2)
    d.text(s, "Code, raw records, checkpoints and videos: github.com/ywen0511/CSCI645-Project", 0.6, 6.5, 12.1, 0.4,
           size=16, color=INK2)
    d.cue(s, 20, ["knowing where the object is matters most", "estimate, gate, then learn — and beat a constant",
                  "thank you"])

    OUT.mkdir(parents=True, exist_ok=True)
    d.prs.save(OUT / "talk.pptx")
    total = sum(sec for _, sec, _ in d.cues)
    lines = ["# Talk cue cards (4 min 30 s, no Q&A)", "",
             f"Planned {total // 60} min {total % 60:02d} s, which leaves {270 - total} s for slide changes. "
             "Keywords only: speak freely, do not read.", ""]
    t = 0
    for n, sec, words in d.cues:
        lines += [f"## Slide {n}  ({t // 60}:{t % 60:02d}–{(t + sec) // 60}:{(t + sec) % 60:02d})", ""]
        lines += [f"- {w}" for w in words] + [""]
        t += sec
    (OUT / "cues.md").write_text("\n".join(lines))
    print(f"{d.n} slides, {total} s planned")


if __name__ == "__main__":
    build()
