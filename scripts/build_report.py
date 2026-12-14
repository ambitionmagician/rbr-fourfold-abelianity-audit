#!/usr/bin/env python3
"""Builds audit_report.docx in the RBR house style (python-docx).

Usage: python3 build_report.py SRC_DIR OUT_DIR
  SRC_DIR  directory holding the paper's main.tex, inertia.tex and sections/
  OUT_DIR  package directory (writes audit_report.docx, reads lemma_graph/)

The dependency tables are generated from the LaTeX by latex_lemma_graph.py;
everything else is the audit text. Requires python-docx.
"""
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_BREAK
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor, Twips

sys.path.insert(0, str(Path(__file__).parent))
import latex_lemma_graph as llg  # noqa: E402

NAVY, GOLD, LIGHT, MID = "19376D", "B8860B", "E8EEF6", "C9D6E8"
GOLD_L, AMBER, GREEN, RED_L = "FDF3CC", "FFF3CD", "E8F5E9", "FDE8E8"
BODY = "222222"
BANNER = ("All source papers are unrefereed preprints. This audit is automated "
          "triage, not verification of correctness.")
EMAIL = "ambitionmagician@gmail.com"
ETH = "0x8C25164E9234E6A30b8E44485B79c5cE8419cF2B"
FOOT = "Radical Blueprinting Research  •  radicalblueprintingresearch.org  •  ORCID: 0009-0007-1004-0742"


def rgb(h):
    return RGBColor.from_string(h)


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def cell_margins(cell, top=70, bottom=70, left=110, right=110):
    tcPr = cell._tc.get_or_add_tcPr()
    mar = OxmlElement("w:tcMar")
    for k, v in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        e = OxmlElement(f"w:{k}")
        e.set(qn("w:w"), str(v))
        e.set(qn("w:type"), "dxa")
        mar.append(e)
    tcPr.append(mar)


def table_borders(tbl, color="AABBD0", sz=8):
    tblPr = tbl._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for k in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{k}")
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), str(sz))
        e.set(qn("w:space"), "0")
        e.set(qn("w:color"), color)
        b.append(e)
    tblPr.append(b)


def fixed_layout(tbl):
    tblPr = tbl._tbl.tblPr
    lay = OxmlElement("w:tblLayout")
    lay.set(qn("w:type"), "fixed")
    tblPr.append(lay)


def para_border(p, side, color, sz):
    pPr = p._p.get_or_add_pPr()
    pb = pPr.find(qn("w:pBdr"))
    if pb is None:
        pb = OxmlElement("w:pBdr")
        pPr.append(pb)
    e = OxmlElement(f"w:{side}")
    e.set(qn("w:val"), "single")
    e.set(qn("w:sz"), str(sz))
    e.set(qn("w:space"), "4")
    e.set(qn("w:color"), color)
    pb.append(e)


def run(p, text, size=9.5, bold=False, italic=False, color=BODY, font="Arial"):
    r = p.add_run(text)
    r.font.name = font
    r._element.rPr.rFonts.set(qn("w:eastAsia"), font)
    r._element.rPr.rFonts.set(qn("w:cs"), font)
    r.font.size = Pt(size)
    r.bold = bold
    r.italic = italic
    r.font.color.rgb = rgb(color)
    return r


class Report:
    def __init__(self):
        self.doc = Document()
        st = self.doc.styles["Normal"]
        st.font.name = "Arial"
        st.font.size = Pt(9.5)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
        sec = self.doc.sections[0]
        self._page(sec, landscape=False)
        self._header_footer(sec)

    # ---- page setup
    def _page(self, sec, landscape):
        if landscape:
            sec.orientation = WD_ORIENT.LANDSCAPE
            sec.page_width, sec.page_height = Twips(15840), Twips(12240)
            sec.left_margin = sec.right_margin = Twips(1260)
            sec.top_margin = sec.bottom_margin = Twips(1080)
        else:
            sec.orientation = WD_ORIENT.PORTRAIT
            sec.page_width, sec.page_height = Twips(12240), Twips(15840)
            sec.left_margin = sec.right_margin = Twips(1260)
            sec.top_margin = sec.bottom_margin = Twips(1080)
        sec.header_distance = Twips(500)
        sec.footer_distance = Twips(500)

    def _header_footer(self, sec, width=9360):
        sec.header.is_linked_to_previous = False
        sec.footer.is_linked_to_previous = False
        hp = sec.header.paragraphs[0]
        hp.style = self.doc.styles["Normal"]
        hp.text = ""
        hp.paragraph_format.tab_stops.add_tab_stop(Twips(width), WD_TAB_ALIGNMENT.RIGHT)
        run(hp, "RADICAL BLUEPRINTING RESEARCH • PAPER AUDIT: FOURFOLD ORBIFOLD ABELIANITY",
            7.5, True, color=NAVY)
        run(hp, "\tDr. Brent Allen Jensen", 7.5, color="666666")
        para_border(hp, "bottom", NAVY, 4)
        fp = sec.footer.paragraphs[0]
        fp.style = self.doc.styles["Normal"]
        fp.text = ""
        fp.paragraph_format.tab_stops.add_tab_stop(Twips(width), WD_TAB_ALIGNMENT.RIGHT)
        run(fp, FOOT, 7.5, color="888888")
        run(fp, "\t" + EMAIL, 7.5, color="888888")
        para_border(fp, "top", NAVY, 4)

    def landscape_section(self):
        sec = self.doc.add_section(WD_SECTION.NEW_PAGE)
        self._page(sec, True)
        self._header_footer(sec, 12960)
        return sec

    def portrait_section(self):
        sec = self.doc.add_section(WD_SECTION.NEW_PAGE)
        self._page(sec, False)
        self._header_footer(sec, 9360)
        return sec

    # ---- text blocks
    def spacing(self, p, before=4, after=5, line=None):
        pf = p.paragraph_format
        pf.space_before, pf.space_after = Pt(before), Pt(after)
        if line:
            pf.line_spacing = line

    def h1(self, text):
        p = self.doc.add_paragraph()
        self.spacing(p, 20, 8)
        run(p, text, 14, True, color=NAVY)
        para_border(p, "bottom", NAVY, 8)
        p.paragraph_format.keep_with_next = True
        return p

    def h2(self, text):
        p = self.doc.add_paragraph()
        self.spacing(p, 14, 6)
        run(p, text, 11, True, color=NAVY)
        p.paragraph_format.keep_with_next = True
        return p

    def h3(self, text):
        p = self.doc.add_paragraph()
        self.spacing(p, 10, 4)
        run(p, text, 10, True, color=GOLD)
        p.paragraph_format.keep_with_next = True
        return p

    def p(self, *parts, before=4, after=5, align=None):
        """parts: str or (str, 'b'|'i'|'bi'|'m')"""
        p = self.doc.add_paragraph()
        self.spacing(p, before, after)
        if align:
            p.alignment = align
        for part in parts:
            if isinstance(part, str):
                run(p, part)
            else:
                t, f = part
                if f == "m":
                    run(p, t, 9, color=NAVY, font="Courier New")
                else:
                    run(p, t, 9.5, bold="b" in f, italic="i" in f,
                        color=NAVY if "b" in f else BODY)
        return p

    def eq(self, text, label=""):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self.spacing(p, 6, 6)
        run(p, text, 9.5, True, color=NAVY, font="Courier New")
        if label:
            run(p, "   " + label, 8, False, True, "777777")
        return p

    def step(self, text):
        p = self.doc.add_paragraph()
        p.paragraph_format.left_indent = Twips(720)
        self.spacing(p, 2, 2)
        run(p, text, 9, color=NAVY, font="Courier New")
        return p

    def bullet(self, prefix, body):
        p = self.doc.add_paragraph()
        pf = p.paragraph_format
        pf.left_indent, pf.first_line_indent = Twips(540), Twips(-300)
        self.spacing(p, 3, 3)
        run(p, "•  ", 9.5, True, color=GOLD)
        if prefix:
            run(p, prefix + " ", 9.5, True, color=NAVY)
        run(p, body)
        return p

    def pagebreak(self):
        self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    # ---- tables
    def _tbl(self, ncols, widths):
        t = self.doc.add_table(rows=0, cols=ncols)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        fixed_layout(t)
        table_borders(t)
        t._widths = widths
        for i, w in enumerate(widths):
            t.columns[i].width = Twips(w)
        tblPr = t._tbl.tblPr
        tw = tblPr.find(qn("w:tblW"))
        if tw is None:
            tw = OxmlElement("w:tblW")
            tblPr.append(tw)
        tw.set(qn("w:w"), str(sum(widths)))
        tw.set(qn("w:type"), "dxa")
        return t

    def _cell(self, t, row, i, text, size, bold, color, fill, align=None, mono=False):
        c = row.cells[i]
        c.width = Twips(t._widths[i])
        shade(c, fill)
        cell_margins(c)
        c.paragraphs[0].text = ""
        lines = text.split("\n")
        for k, line in enumerate(lines):
            para = c.paragraphs[0] if k == 0 else c.add_paragraph()
            para.paragraph_format.space_before = Pt(0)
            para.paragraph_format.space_after = Pt(1)
            if align:
                para.alignment = align
            run(para, line, size, bold, color=color, font="Courier New" if mono else "Arial")

    def table(self, header, rows, widths, hl=None, mono_cols=(), dark=False, size=8.5):
        assert sum(widths) <= 9400 or sum(widths) > 9400
        t = self._tbl(len(header), widths)
        r = t.add_row()
        # repeat header row
        trPr = r._tr.get_or_add_trPr()
        th = OxmlElement("w:tblHeader")
        th.set(qn("w:val"), "true")
        trPr.append(th)
        for i, h in enumerate(header):
            self._cell(t, r, i, h, 9, True, "FFFFFF" if dark else NAVY, NAVY if dark else MID,
                       WD_ALIGN_PARAGRAPH.CENTER)
        for k, row in enumerate(rows):
            r = t.add_row()
            trPr = r._tr.get_or_add_trPr()
            cs = OxmlElement("w:cantSplit")
            cs.set(qn("w:val"), "true")
            trPr.append(cs)
            fill = "FFFFFF" if k % 2 == 0 else LIGHT
            if hl and k in hl:
                fill = hl[k]
            for i, v in enumerate(row):
                self._cell(t, r, i, v, size, False, NAVY if i in mono_cols else BODY, fill,
                           mono=i in mono_cols)
        if len(rows) <= 4:
            for row_ in t.rows[:-1]:
                for c_ in row_.cells:
                    for p_ in c_.paragraphs:
                        p_.paragraph_format.keep_with_next = True
        sp = self.doc.add_paragraph()
        self.spacing(sp, 0, 4)
        return t

    def callout(self, label, body, left="19376D", right=LIGHT):
        t = self._tbl(2, [1120, 8240])
        r = t.add_row()
        cs = OxmlElement("w:cantSplit")
        cs.set(qn("w:val"), "true")
        r._tr.get_or_add_trPr().append(cs)
        self._cell(t, r, 0, label, 8.5, True, "FFFFFF", left, WD_ALIGN_PARAGRAPH.CENTER)
        r.cells[0].vertical_alignment = 1
        self._cell(t, r, 1, body, 9, False, BODY, right)
        sp = self.doc.add_paragraph()
        self.spacing(sp, 0, 4)

    def abstract_box(self, label, text):
        t = self._tbl(1, [9360])
        r = t.add_row()
        c = r.cells[0]
        c.width = Twips(9360)
        shade(c, LIGHT)
        cell_margins(c, 160, 160, 240, 240)
        c.paragraphs[0].text = ""
        run(c.paragraphs[0], label, 10, True, color=NAVY)
        para = c.add_paragraph()
        para.paragraph_format.space_before = Pt(3)
        run(para, text, 9, color=BODY)
        sp = self.doc.add_paragraph()
        self.spacing(sp, 0, 4)

    def metrics(self, items):
        t = self._tbl(len(items), [9360 // len(items)] * len(items))
        r = t.add_row()
        for i, (label, val) in enumerate(items):
            c = r.cells[i]
            c.width = Twips(t._widths[i])
            shade(c, NAVY)
            cell_margins(c, 100, 100, 100, 100)
            c.paragraphs[0].text = ""
            c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            run(c.paragraphs[0], label, 8, False, color="DDBB66")
            q = c.add_paragraph()
            q.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run(q, val, 15, True, color="FFFFFF")
        sp = self.doc.add_paragraph()
        self.spacing(sp, 0, 4)


# --------------------------------------------------------------------- data
def short(n):
    if n.kind in llg.STATEMENT_ENVS:
        return n.short()
    return "§" + n.number


TITLES_MAIN = {
    "Definition 1.1": "[Specialness, differential-line form]",
    "Theorem 1.3": "[Main theorem]",
    "Proposition 4.1": "[Eightfold meeting the transfer criterion]",
}
TITLES_ALT = {
    "Theorem 1.1": "[Main theorem of the note]",
    "Lemma 4.1": "[Descent of a reduction]",
    "Lemma 4.2": "[Countable families of subvarieties]",
    "Proposition 4.3": "[Intermediate fibration]",
    "Proposition 4.4": "[Fibrewise bigness]",
    "Lemma 5.1": "[Iitaka fibre has kappa 0]",
    "Lemma 5.2": "[Bigness on common fibres]",
    "Lemma 5.3": "[Iitaka fibres are torus translates]",
    "Lemma 5.4": "[Vertical boundary]",
    "Proposition 5.5": "[Base adjoint is big]",
    "Lemma 5.6": "[Neat base and source]",
}
# Dependencies noticed on reading that carry no \ref in the source.
IMPLICIT_MAIN = {
    "Theorem 1.3": "Def 1.1 (meaning of special)",
    "Proposition 3.1": "Def 1.1, Rem 2.3 (conventions)",
    "Lemma 4.3": "Lem 4.2 (i), (ii): the fixed parameter a",
    "Lemma 4.4": "Lem 4.2 (i), (iii), (iv): the fixed parameter a",
    "Proposition 4.1": "Lem 4.2, Lem 4.3, Lem 4.4 (only 4.4 is cited)",
    "Proposition A.3": "Prop 3.1 and Assum 1.2 in the closing paragraph of App A",
}
IMPLICIT_ALT = {
    "Theorem 1.1": "Prop 4.4 and Prop 4.3 (only through b in Sec 5.1)",
    "Proposition 4.4": "Lem 3.3 (actual inertia), Prop 3.8 (remaining case), Assum 1.6",
    "Proposition 5.5": "Prop 4.4 through the minimum b in Sec 5.1",
    "Proposition 4.3": "Prop 3.8 (the remaining case)",
}


def graph_rows(nodes, edges, titles, implicit):
    used_by, deps = {}, {}
    for (s, t) in edges:
        deps.setdefault(s, []).append(t)
        used_by.setdefault(t, []).append(s)
    rows = []
    for n in nodes.values():
        if n.kind not in llg.STATEMENT_ENVS:
            continue
        dp = []
        for t in sorted(deps.get(n.id, []), key=lambda i: nodes[i].order):
            s = short(nodes[t])
            if s not in dp:
                dp.append(s)
        ub = []
        for t in sorted(used_by.get(n.id, []), key=lambda i: nodes[i].order):
            s = short(nodes[t])
            if s not in ub:
                ub.append(s)
        rows.append([n.short(), n.title or titles.get(n.id, "(untitled)"), ", ".join(dp) or "-",
                     implicit.get(n.id, "-"), ", ".join(ub) or "-"])
    return rows


def build(src, out):
    src = Path(src)
    nodes_m, edges_m, *_ = llg.parse(src / "main.tex")
    nodes_a, edges_a, *_ = llg.parse(src / "inertia.tex")
    n_m = sum(1 for n in nodes_m.values() if n.kind in llg.STATEMENT_ENVS)
    n_a = sum(1 for n in nodes_a.values() if n.kind in llg.STATEMENT_ENVS)
    R = Report()
    d = R.doc

    # ------------------------------------------------------------- title block
    p = d.add_paragraph()
    R.spacing(p, 20, 4)
    run(p, "FOURFOLD ORBIFOLD", 32, True, color=NAVY)
    p = d.add_paragraph()
    R.spacing(p, 0, 6)
    run(p, "ABELIANITY", 32, True, color=NAVY)
    p = d.add_paragraph()
    R.spacing(p, 2, 10)
    run(p, "Audit report: a reading map, a dependency graph and an honest list of what to check first",
        15, True, True, GOLD)
    para_border(p, "bottom", GOLD, 24)
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    R.spacing(p, 6, 2)
    run(p, "Dr. Brent Allen Jensen", 14, True, color=NAVY)
    for line in ("Radical Blueprinting Research",
                 f"ORCID 0009-0007-1004-0742  •  {EMAIL}  •  2026-12-15"):
        p = d.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        R.spacing(p, 0, 2)
        run(p, line, 9, color="888888")
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    R.spacing(p, 6, 8)
    run(p, "Source: OpenAI, “A conditional abelianity theorem for special fourfold pairs with a "
           "half-weight divisor”, OpenAI Math Release preprint, October 5, 2026 (14 pages), plus the "
           "alternative note inertia.tex in the same set.", 9, False, True, "555555")

    R.callout("STATUS", BANNER + " Nothing here declares the proof correct or incorrect. "
              "Items marked “check here first” are places where a human reader's time is "
              "best spent, ranked by how much of the argument rests on them.",
              "856404", AMBER)

    R.metrics([("MAIN-PAPER ITEMS", str(n_m)), ("ALT-NOTE ITEMS", str(n_a)),
               ("KEY IMPORT", "1 assumed"), ("SANITY CHECKS", "20 / 20")])

    R.abstract_box(
        "PLAIN-LANGUAGE SUMMARY",
        "Campana's “special” varieties are those with no positive-dimensional general-type "
        "orbifold base; his abelianity conjecture predicts that their fundamental groups are virtually "
        "abelian, that is, contain an abelian subgroup of finite index. The preprint treats a pair "
        "(X, D): X a smooth projective fourfold, D a nonempty smooth connected divisor given weight "
        "1/2, which means the orbifold where D is a mirror with a sign symmetry. It proves that if this "
        "orbifold is special, then the group of loops in the complement of D, modulo the normal subgroup "
        "generated by squares of small loops around D, is virtually abelian. The result is conditional: "
        "it assumes, as a black box, the manifold version of the abelianity theorem for every special "
        "compact Kähler manifold, taken from a separate companion preprint that is not in this set. "
        "The strategy turns the orbifold problem into a manifold problem. Section 4 builds, for any such "
        "pair, a smooth projective eightfold Y over X whose general fibre is a product of four genus-one "
        "curves (each the common zero set of two diagonal quadrics in projective 3-space) and whose "
        "pullback of D is twice a divisor. Section 3 shows that, if the orbifold is special, so is Y, and "
        "that the fundamental group of Y maps onto the required quotient group. The black-box theorem "
        "then applies to Y. An appendix gives a second construction (a fourteenfold), and a separate note "
        "gives a longer route that uses five stated results from the companion paper.")


    # ------------------------------------------------------------- 1
    R.h1("1. The claim in exact form")
    R.p("Notation follows the preprint. X is a connected smooth projective complex fourfold, D a nonempty "
        "smooth connected reduced divisor, γ a positively oriented meridian about D transported to a "
        "base point. Section references are to the preprint.")
    R.eq("G = π₁(X \\ D) / ⟨⟨γ²⟩⟩", "(1.3) the orbifold group")
    R.eq("Assumption 1.2  and  (X, ½D) special   ⇒   G has a finite-index abelian subgroup", "Theorem 1.3")
    R.p("Assumption 1.2 is Theorem 1.1 of the companion preprint [Ope26], quoted without proof: every "
        "connected smooth compact Kähler manifold that is special in the sense of Definition 1.1 has a "
        "virtually abelian fundamental group, in every dimension. The preprint states that no orbifold "
        "extension of that theorem is assumed. The theorem therefore does not stand alone: it is exactly as "
        "strong as that one imported statement, applied in dimension 8 (and 14 in the appendix).")

    R.h1("2. Proof strategy, step by step")
    for pre, body in [
        ("Step 1 (Sec 1).", "Fix the meaning of special: Definition 1.1 says there is no line bundle L "
         "mapping nonzero into Ω^p with Iitaka dimension exactly p. The preprint presents this as the "
         "root-orbifold form of a criterion in [Cam11a, Theorem 8.9]; Remark 2.3 compares it with the "
         "usual orbifold symmetric-differential rule."),
        ("Step 2 (Sec 2).", "Elementary differential tools: Lemma 2.1 (ratios of sections of L^m "
         "have differentials wedging to zero with the form, so κ(L) ≤ p, and equality gives a "
         "generating p-form), Lemma 2.2 (saturating a meromorphic line direction in a bundle), "
         "Lemma 2.4 (a function constant on general fibres descends)."),
        ("Step 3 (Sec 3).", "Transfer criterion, Prop 3.1. For g: Y → X with g*D = 2E, trivial "
         "cotangent bundle on general fibres, and submersive points over general points of every base "
         "divisor, a differential line contradicting specialness of Y descends to one on the root "
         "orbifold. Meridians over D map to powers γ^(2e), giving π₁(Y) ↠ G."),
        ("Step 4 (Sec 4).", "Construction. Four copies of a projective bundle over the root orbifold, "
         "each cut by two diagonal quadrics with coefficients chosen from H⁰(M) and H⁰(M(−D)). "
         "Lemma 4.2 picks one parameter that gives smoothness, freeness of the sign action, a "
         "codimension-two bad set Z, and nonvanishing minors on an open set. Lemmas 4.3 and 4.4 give "
         "projectivity and the fibre and submersion statements. Prop 4.1 assembles Y of dimension 8."),
        ("Step 5 (Sec 1, Thm 1.3).", "Apply Prop 3.1 to the Y of Prop 4.1, then Assumption 1.2 in "
         "dimension 8, then pass to the quotient G."),
        ("Appendix A.", "Alternative Y of dimension 14 from a (Z/2)^5 Galois cover branched along five "
         "auxiliary divisors, an affine action on a product of ten elliptic curves, a blow-up of five "
         "disjoint fixed loci and a quotient."),
        ("Alternative note.", "Not used by the main proof (the preprint says so). It reproves the "
         "theorem by splitting into trivial meridian, meridian visible in a finite quotient, and the "
         "remaining infinite-kernel case, which it excludes with two minima (ℓ over fibrations of "
         "Albanese fibres, b over models and isogenies) and the five companion results."),
    ]:
        R.bullet(pre, body)

    # ------------------------------------------------------------- 3 dependency
    R.h1("3. Lemma and section dependency graph")
    R.p("Tables 3.1 and 3.2 are generated by the shared parser latex_lemma_graph.py from the LaTeX "
        "cross-references (\\ref, \\eqref). They record where the author wrote a reference. The column "
        "“Added on reading” lists dependencies noticed on reading that carry no cross-reference; those "
        "are reader additions, not parser output. A section symbol means a reference into displayed "
        "equations or definitions of that section's prose rather than a numbered statement. Titles in "
        "square brackets were added by this audit for statements the author left untitled.")
    R.p(("Cross-check. ", "b"),
        "The numbering produced by the parser from main.tex was compared with the compiled main.pdf: "
        "the same 15 theorem-like items appear in the same order with the same numbers (Definition 1.1, "
        "Assumption 1.2, Theorem 1.3, Lemmas 2.1, 2.2, 2.4, Remark 2.3, Proposition 3.1, Lemmas 4.2 to "
        "4.4, Proposition 4.1, Appendix A items). A second, approximate parse of the text extracted from "
        "the PDF found 14 of the 14 statement-to-statement edges of the LaTeX parse and 3 further edges "
        "(Prop A.3 to Assum 1.2, Prop 3.1 and Thm 1.3), which come from the concluding paragraph of "
        "Appendix A and are real dependencies written outside the proof environment. No compiled PDF of "
        "the alternative note was supplied, so its numbers come from LaTeX counters only.")
    R.h2("Table 3.1. Main paper (main.tex and sections)")
    rows = graph_rows(nodes_m, edges_m, TITLES_MAIN, IMPLICIT_MAIN)
    hl = {i: GOLD_L for i, r in enumerate(rows) if r[0] == "Thm 1.3"}
    hl.update({i: RED_L for i, r in enumerate(rows) if r[0].startswith("Assum")})
    R.table(["Item", "Title", "Explicit refs (parsed)", "Added on reading", "Referenced by"],
            rows, [950, 1900, 2100, 2410, 2000], hl=hl, size=8)
    R.p(("Reading the table. ", "b"),
        "The spine is Assum 1.2 (imported) and Lemmas 2.1, 2.2, 2.4 into Prop 3.1, then Prop 3.1 and Lem 4.4 "
        "into Prop 4.1, then Prop 4.1 and Prop 3.1 into Thm 1.3. Lemma 4.2 is cited by nothing: Lemmas 4.3 "
        "and 4.4 and Prop 4.1 use the parameter it fixes without a reference, so a reader should treat it "
        "as feeding all of Section 4. Prop A.3 is the appendix replacement for Prop 4.1.")
    R.h2("Table 3.2. Alternative note (inertia.tex and its four section files)")
    rows = graph_rows(nodes_a, edges_a, TITLES_ALT, IMPLICIT_ALT)
    hl = {i: GOLD_L for i, r in enumerate(rows) if r[0] == "Thm 1.1"}
    hl.update({i: RED_L for i, r in enumerate(rows) if r[0].startswith("Assum")})
    R.table(["Item", "Title", "Explicit refs (parsed)", "Added on reading", "Referenced by"],
            rows, [950, 1900, 2300, 2210, 2000], hl=hl, size=8)
    R.p(("Reading the table. ", "b"),
        "Five imported statements (Assum 1.2 to 1.6, quoted from the companion) sit at the base. The long "
        "chain is Lem 3.3 and 3.4 (inertia) into Prop 3.6 (Albanese kernel), Prop 3.8 (remaining group), "
        "Prop 4.3 and 4.4 (intermediate fibration, fibrewise bigness), Lem 5.3 to 5.5 (torus fibres, "
        "vertical boundary, big base), then Lem 5.6 and Thm 1.1.")
    R.landscape_section()
    R.h2("Figure 3.1. Main paper: reference graph (arrow from A to B: A refers to B)")
    d.add_picture(str(Path(out) / "lemma_graph" / "main" / "lemma_graph.png"), height=Inches(5.7))
    d.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    R.p("Columns are the longest chain of references below each node. Rose boxes are imported "
        "assumptions; gold border marks the main theorem. Generated by: python3 scripts/latex_lemma_graph.py "
        "main.tex --out lemma_graph/main", before=2)
    R.pagebreak()
    R.h2("Figure 3.2. Alternative note: reference graph")
    d.add_picture(str(Path(out) / "lemma_graph" / "inertia" / "lemma_graph.png"), height=Inches(5.7))
    d.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    R.p("Grey boxes are section prose that holds referenced equations. Generated by: "
        "python3 scripts/latex_lemma_graph.py inertia.tex --out lemma_graph/inertia", before=2)
    R.portrait_section()

    # ------------------------------------------------------------- 4 imports
    R.h1("4. Imported results table")
    R.p("Each external result the argument needs, what the preprint needs from it, where it is used, "
        "and whether the scope stated in the preprint visibly covers the use. “Cannot tell” means the "
        "cited source is not part of this set and was not read. The bibliography file (references.bib) "
        "was not supplied; locators below come from the \\cite arguments in the LaTeX and from the "
        "reference list printed in main.pdf.")
    R.h2("4.1 Main paper")
    imp = [
        ["Companion [Ope26], Theorem 1.1 (stated as Assumption 1.2)",
         "Y connected, smooth, compact Kähler, special in the sense of Definition 1.1. Conclusion needed: "
         "the entire discrete π₁(Y) has a finite-index abelian subgroup. Needed in dimension 8 for Y of "
         "Prop 4.1, and dimension 14 for Prop A.3.",
         "Proof of Thm 1.3; last paragraph of Prop 3.1; end of App A",
         "Cannot tell. The statement as quoted says every dimension, so 8 and 14 are covered on its face, "
         "and Y is projective. The companion is not in the set; whether its notion of special is the "
         "differential-line form of Def 1.1 is asserted, not visible."],
        ["Campana [Cam11a], Theorem 8.9 (Bogomolov-sheaf criterion)",
         "Needed to identify Definition 1.1 with Campana's specialness for smooth root orbifolds "
         "(orbifold symmetric differentials, Bogomolov sheaves of rank one in Sym^m of Ω^p).",
         "Definition 1.1, Remark 2.3, hence the meaning of the hypothesis of Thm 1.3",
         "Not visibly covered. The preprint calls Def 1.1 the finite-integral root form of the cited "
         "theorem and offers Remark 2.3 as a local comparison; hypotheses of the cited theorem (class of "
         "orbifold, Kähler or projective) are not restated."],
        ["Campana [Cam11a] Conjecture 12.10(1); [Cam11b] Conjecture 11.2",
         "Statement of the target conjecture (smooth integral special orbifold, coarse space bimeromorphic "
         "to compact Kähler).", "Sec 1 (context)",
         "No logical use found. The theorem covers a special case only: projective fourfold, one smooth "
         "connected divisor, weight 1/2, plus the assumption."],
        ["Campana [Cam04]", "General theory of special varieties.", "Sec 1 (context)",
         "No logical use found."],
        ["Serre, GAGA [Ser56]",
         "Finite coherent algebras and bundles on a complex projective variety are algebraic; "
         "a finite analytic space over a projective variety algebraizes.",
         "Conventions; Lemma 4.3 (projectivity of S)",
         "Covered by the standard statement. The space S is first built analytically from root charts, so "
         "the gluing of the finite algebra across charts is the point to read."],
        ["Hironaka [Hir64]", "Resolution of singularities in characteristic zero for a reduced "
         "irreducible finite cover.", "Lemma 2.1", "Covered (standard)."],
        ["Demailly [Dem12] (book level, no theorem number)",
         "Holomorphic forms on a compact Kähler manifold are closed.", "Lemma 2.1",
         "Covered: the resolution V' is smooth projective. No numbered locator given."],
        ["Ehresmann [Ehr52]", "A proper surjective submersion is a locally trivial fibre bundle.",
         "Prop 3.1, fundamental-group part (over B)", "Covered: g is proper and smooth over B."],
        ["Stacks Project Tag 01WG (Section 29.45, contains Lemma 29.45.16, “a finite morphism is "
         "projective”; looked up 2026-12-15)", "S → Q finite algebraic morphism, Q projective over C.",
         "Lemma 4.3", "Covered by the lemma as displayed. Tag is a section tag; the lemma number was "
         "found by lookup."],
        ["Stacks Project Tag 01XS (Section 30.8, cohomology of projective space; looked up 2026-12-15)",
         "H⁰(C, O_C) = C from the Koszul resolution of a complete intersection in P³.",
         "Lemma 4.4 (connectedness of the curve)", "Plausibly covered; section-level tag only, the "
         "Koszul vanishing steps are the reader's to follow."],
        ["Uncited standard tools",
         "Generic smoothness and the fibre-dimension theorem in characteristic zero; Bertini (Lemma A.1); "
         "adjunction; implicit function theorem; transversality for meridian generation of the kernel of "
         "π₁(complement) → π₁; blow-up of smooth centres; quotient by a finite group acting freely or by "
         "reflections.", "Throughout", "Standard; no scope concern noted, but several are used in "
         "slightly nonstandard forms (root charts, equivariant settings)."],
    ]
    R.table(["Source and item", "Hypotheses needed from it", "Where used", "Scope visibly covered?"],
            imp, [1800, 3100, 1700, 2760], hl={0: RED_L, 1: AMBER}, size=8)
    R.h2("4.2 Alternative note")
    imp2 = [
        ["Companion Theorem 1.1", "Same as Assum 1.2 of the main paper, applied to smooth projective "
         "special manifolds in dimension at most 4 (finite-cover cases) via Prop 2.3 and Sec 3.1.",
         "Sec 3.1", "Cannot tell. Dimensions used are small and covered by “every dimension”."],
        ["Companion Theorem 2.1",
         "Kähler specialness is bimeromorphically invariant and preserved by connected finite étale "
         "covers; the Albanese map of a special manifold is surjective with connected fibres; "
         "κ(L) ≤ p for L → Ω^p.", "Lemma 2.2 (κ bound), Sec 3.1 (Albanese), Prop 3.6, Prop 3.8",
         "Cannot tell. Used for X and for projective covers, which are within the stated scope."],
        ["Companion Theorem 2.3",
         "For a compact Kähler M and a homomorphism ρ from π₁(M) to any group P (no linearity), a "
         "meromorphic fibration whose general fibre group has finite image and which contracts every "
         "such compact subvariety through a very general point.",
         "Lemma 4.1, Prop 4.3", "Cannot tell. Application is to smooth projective sources T and S, "
         "inside the stated scope. The “very general point” clause is what Prop 4.3 relies on."],
        ["Companion Theorem 2.5",
         "Z smooth compact Kähler, (Z, Θ) klt, g: Z → torus a fibration: κ(Z, K+Θ) ≥ κ(F, K_F+Θ|F) "
         "for general fibre F; if κ(Z, K+Θ) = 0 the Albanese map is surjective with connected fibres. "
         "Torus may be a point.", "Sec 5.1 (lower bound), Lemma 5.3 (twice)",
         "Partly visible. Klt follows from SNC support with coefficients below 1, as the note says. "
         "Second use is on the Iitaka fibre H with the point torus, covered by “may be a point”. The "
         "note also points to [Wang] for related results."],
        ["Companion Theorem 4.1",
         "Y smooth compact Kähler, boundary SNC with coefficients 1 − 1/m_i, orbifold group surjecting "
         "onto an infinite group Q with only finite linear images; a dominating Kähler S with "
         "ν: π₁(S) → Q of finite-index image compatible on a dense open; for every finite-index Q₀ a "
         "finite étale cover S' with gdim ≥ d for every infinite quotient. Conclusion: K_Y + Δ big.",
         "Prop 4.4", "Cannot tell. The note checks each listed hypothesis; the quantified last "
         "hypothesis is verified only for Q₀ = Q because Q has no proper finite-index subgroup."],
        ["Wlodarczyk, Theorems 1.0.2 to 1.0.3", "Canonical equivariant resolution in characteristic zero.",
         "Lemma 2.1", "Covered as cited; entry not supplied."],
        ["Campana [Cam11a], Prop 9.11, Def 2.23, Prop 2.24",
         "Specialness preserved by orbifold étale morphisms between smooth connected geometric "
         "orbifolds in Fujiki class C, étale in codimension one in the orbifold sense.",
         "Prop 2.3 (finite stability)", "Partly visible. The note verifies the local condition "
         "e·m_source = m_target for order-two divisors; class-C and dimension hypotheses are asserted."],
        ["Campana survey (key CampanaSurvey, inferred to be [Cam11b]), Theorems 4.14 to 4.15",
         "Saturated Bogomolov-sheaf criterion for specialness.", "Sec 2 text before Prop 2.3",
         "Cannot tell. Same identification question as item 2 of Table 4.1."],
        ["Nica (key Nica), Malcev's theorem", "Finitely generated complex linear groups are residually "
         "finite.", "Prop 3.8", "Covered for the finitely generated images used; entry not supplied."],
        ["GAGA, Hironaka, Stacks (no tag), flattening and resolution", "Standard algebraic geometry.",
         "Lemma 4.2, Lemma 5.6", "Standard; no locators given for flattening."],
    ]
    R.table(["Source and item", "Hypotheses needed from it", "Where used", "Scope visibly covered?"],
            imp2, [1800, 3100, 1700, 2760], hl={0: RED_L, 4: AMBER}, size=8)

    # ------------------------------------------------------------- 5 constants
    R.h1("5. Constants, parameters and quantifier-order tracker")
    R.h2("5.1 Fixed numbers and where they enter")
    const = [
        ["dim X", "4", "Thm 1.3", "Enters through dim D = 3 and the counts below."],
        ["weight / order", "2 (root of D)", "(1.1), (1.2)", "g*D = 2E; meridian power γ²; T⊗2 = π*O(D)."],
        ["factors", "4", "Sec 4, (4.2)", "Four determinant conditions beat dim D = 3 by one (reader's count)."],
        ["equations", "2 per factor, 4 coordinates", "(4.1)", "Each factor is a curve of degree 4 in P³, genus 1."],
        ["dim Y", "4 + 4 = 8", "Prop 4.1", "Dimension at which Assumption 1.2 is applied."],
        ["codim Z", ">= 2", "Lem 4.2 (iii)", "Rank <= 1 locus in 2x3 matrices has codimension 2."],
        ["M", "M and M(−D) globally generated", "Sec 4", "Chosen once, before the coefficients."],
        ["App A: group", "(Z/2)^5, five divisors B_i", "Lem A.1", "At most three B_i meet a point of D in a "
         "fourfold, so 5 − |I(x)| >= 2."],
        ["App A: fibre", "abelian variety of dim 10 = pairs i<j", "Lem A.2", "c in E[2] nonzero; codim 4 fixed loci."],
        ["App A: dim Y", "4 + 10 = 14", "Prop A.3", "Dimension for Assumption 1.2 in the appendix route."],
    ]
    R.table(["Symbol", "Value", "Defined", "Role and note"], const, [1500, 2300, 1300, 4260], mono_cols=(1,))
    R.p("Reader note: the dimension of X is visible in Section 4 only through dim D = 3 (four factors) "
        "and in Appendix A through the bound of three auxiliary divisors at a point of D (five divisors). "
        "Proposition 3.1 is stated in arbitrary dimension. The preprint does not state a higher-dimensional "
        "version of the construction, and none is claimed here.")
    R.h2("5.2 Quantifier order, main paper")
    R.p("Order of choices, outermost first. A choice may not secretly depend on a later one.")
    for s in [
        "GIVEN: X, D (fourfold, smooth connected reduced divisor, nonempty); the root orbifold of (X, D) is special.",
        "CHOOSE: M with M and M(−D) globally generated (a high power of an ample bundle).",
        "CHOOSE: one parameter a in A with (i) smooth in root charts, (ii) free, (iii) Z of codim >= 2, "
        "(iv) B open with all minors nonzero.   [Lem 4.2: finitely many dense open conditions]",
        "THEN: Z and B depend on a.   [Lem 4.2, 4.4]",
        "THEN: Y is the unique component of S_a dominating X.   [Prop 4.1]",
        "FOR ALL (L, i) with i: L → Ω^p_Y nonzero and κ(L) = p (Prop 3.1): choose m and s_0..s_p "
        "(Lem 2.1), then a general fibre F depending on i and s_0, then shrink B so σ is holomorphic and "
        "nowhere zero.   [Prop 3.1]",
        "FOR ALL prime divisors P of X other than D: a general point and a submersive point above it "
        "(hypothesis (iii)); for D: a point with submersive root lift (iv).   [Prop 3.1, Lem 4.4]",
        "APPLY: Assumption 1.2 to Y in dimension 8.   [Thm 1.3]",
    ]:
        R.step(s)
    R.callout("NOTE",
              "The set B appears twice: Lemma 4.2 (iv) gives B, and the proof of Prop 3.1 shrinks it again "
              "so that σ is holomorphic and nowhere zero. Hypothesis (ii) of Prop 3.1 only asks for some "
              "nonempty open, so this is consistent as written; it is listed so a reader tracks which open "
              "is in force at each step.")
    R.h2("5.3 Quantifier order, alternative note")
    for s in [
        "GIVEN: X, D; reductions to the case γ ≠ 1 invisible in every finite quotient; K = ker(G → π₁(X)) "
        "infinite, finitely generated, no proper finite-index subgroup.   [Sec 3.1, Prop 3.6, 3.8]",
        "DEFINE: ℓ = min over good Albanese parameters a and fibrations b: P_a ⇢ V with K/C_b infinite "
        "of dim V; 1 <= ℓ <= s.   [Sec 4.2]",
        "FOR ALL prepared models and all torus isogenies: fibre of Z → A is big for K + Δ.   [Prop 4.4]",
        "DEFINE: b = min over those models and isogenies of κ(Z, K_Z + Δ_Z) >= ℓ; attained.   [Sec 5.1]",
        "CHOOSE: k with kΛ_T0 ⊆ M0, the isogeny [k], the torus-bundle model Z*, then the neat base and "
        "source (Lem 5.6), then a rational ε with 0 < ε <= 1 after the finitely many primes are listed "
        "(Prop 3.6).",
        "CONCLUDE: 1 <= ℓ <= b <= 4 and a forbidden differential line on a special orbifold.   [proof of Thm 1.1]",
    ]:
        R.step(s)
    R.callout("NOTE",
              "Two minima are taken over families that the proof then uses at a single minimizer, while also "
              "asserting the lower bound for all further models and isogenies. The quantified last hypothesis "
              "of Companion Theorem 4.1 (for every infinite quotient, on the same S) is applied with one S "
              "and every infinite quotient ψ. These are the places where the order of “min”, “for every” "
              "and “very general” is easiest to get wrong.")

    # ------------------------------------------------------------- 6 computations
    R.h1("6. What was run and what happened")
    R.p("The source set contains no verification scripts, certificates or data. Everything below was "
        "produced for this audit. Environment: Python 3.11.2 (Linux), NumPy 2.4.6, matplotlib, python-docx. "
        "The paper was not compiled; the compiled main.pdf supplied with the set was used.")
    R.table(["Program", "Input", "Result", "Exit"],
            [["latex_lemma_graph.py", "main.tex + sections (with --compare-pdf-text)",
              "21 nodes (15 theorem-like), 26 edges, 37 labels, 12 cite uses; 14 statement edges match the PDF-text parse",
              "0"],
             ["latex_lemma_graph.py", "inertia.tex + 4 section files",
              "42 nodes (27 theorem-like), 69 edges, 57 labels, 15 cite uses", "0"],
             ["sanity_checks.py", "none (self-contained)",
              "20 checks passed, 0 failed (3 groups below)", "0"],
             ["build_report.py", "parser output", "this DOCX; PDF by LibreOffice", "0"]],
            [1900, 2500, 4300, 660], mono_cols=(0,), hl={0: GREEN, 1: GREEN, 2: GREEN, 3: GREEN})
    R.h3("sanity_checks.py: what the 20 checks are")
    R.table(["Group", "What it does", "Result"],
            [["A. Appendix A combinatorics", "Enumerates the 31 nonzero elements of (Z/2)^5 acting on ten "
              "elliptic factors by the rule in Lemma A.2; confirms only the five e_i have fixed points, each "
              "with a codimension-4 fixed locus; confirms that for |I| <= 3 the stabiliser elements with "
              "fixed points are exactly the e_i with i in I; confirms that four auxiliary divisors would "
              "not suffice at |I| = 3.", "all PASS"],
             ["B. Section 4 counts", "Fibre dimension 4, dim Y = 8, 4 − dim D = 1, codimension 2 of the "
              "rank <= 1 locus, Euler characteristic 0 for the (Z/2)^3 cover of a line cut by four "
              "coordinate planes, K = 0 for a complete intersection of two quadrics, dim 14.", "all PASS"],
             ["C. Spot check of Lemma 4.4", "Random complex 2x4 matrices with all 2x2 minors nonzero: the "
              "Jacobian of the two diagonal quadrics has rank 2 at sampled points of the curve; with two "
              "proportional columns the rank drops to 1 at an explicit point.", "all PASS"]],
            [1900, 6200, 1260], hl={0: GREEN, 1: GREEN, 2: GREEN})
    R.callout("SCOPE",
              "These are sanity checks of finite arithmetic and linear algebra stated in the text. They do "
              "not test the descent argument of Prop 3.1, the smoothness and genericity claims of Lemma 4.2 "
              "over all of X, the blow-up and quotient in Prop A.3, any step of the alternative note, or the "
              "imported theorem.", "856404", AMBER)

    # ------------------------------------------------------------- 7 obligations
    R.h1("7. Open proof obligations: check here first")
    R.p("Ranked by how much of the argument rests on the item and how little of it is covered by anything "
        "that ran. Rank 1 is where a human reader's time is best spent first. This is triage; a low rank "
        "does not mean an item was verified.")
    ob = [
        ["1", "The imported manifold theorem (Assum 1.2, companion Thm 1.1)",
         "The whole result is conditional on it. Confirm the companion states it for smooth compact Kähler "
         "(or projective) manifolds in dimensions 8 and 14, for the same notion of special, and for the "
         "entire discrete fundamental group, and that its proof does not itself use an orbifold or "
         "abelianity statement of the kind being proved.", "Not in this set; nothing ran."],
        ["2", "Definition 1.1 versus Campana's specialness (Def 1.1, Rem 2.3, Lem 2.2; also the rounding "
              "rule floor(t(1 − 1/m)))",
         "Thm 1.3 is a statement about orbifolds special in the paper's own line-bundle sense. Check that "
         "this agrees with the orbifold Bogomolov-sheaf criterion in [Cam11a] for smooth order-two root "
         "orbifolds (equivariant sections, saturation, divisible powers), so that the theorem is a case of "
         "the conjecture it cites. The same question recurs for Prop 2.3 in the note.",
         "Read; not tested."],
        ["3", "Pole exclusion in the descent, Prop 3.1 (eq 3.3 and the paragraph after it)",
         "A tensor (π*b_a)τ^m with a possible pole along a base divisor is declared holomorphic using one "
         "submersive point over a general point of each prime divisor, equivariance, and extension over "
         "codimension two. Check that a single witness point per divisor, plus the stated invariance of the "
         "polar locus, is enough, including over D in the root chart and for components of g*D mapping to "
         "smaller subsets of D.", "Read; not tested."],
        ["4", "Lemma 4.2, simultaneous parameter choice",
         "One a with smoothness in root charts, freeness over D, codim Z >= 2 and nonzero minors on an "
         "open. Check the incidence dimension count (4.2), the claim that evaluation onto the four matrices "
         "is surjective at points of D with coefficients in M(−D), and the generic-smoothness step in the "
         "equivariant chart setting.", "Counts reproduced (Group B); logic not."],
        ["5", "Lemma 4.4 and Prop 4.1: fibres, submersive points, one dominating component",
         "Smooth connected genus-one fibres over B, a submersive point over every point outside Z "
         "including w = 0 on D, and g*D = 2 f*D with f*D an integral Cartier divisor.",
         "Group C spot check of the Jacobian rank."],
        ["6", "Fundamental-group passage at the end of Prop 3.1",
         "Meridians of components of g*D map to conjugates of γ^(2e); all meridians of D are conjugate; "
         "π₁(g⁻¹B) ↠ π₁(B) ↠ π₁(X \\ D); the map factors through π₁(Y). Check the winding computation for "
         "components with singular reduced support.", "Read; not tested."],
        ["7", "Lemma 4.3, projectivity of S",
         "Gluing of the finite algebra over S → Q across root-chart transitions before applying GAGA.",
         "Read; Stacks lemma located."],
        ["8", "Appendix A: Lemma A.1, Prop A.3",
         "Normalization of the (Z/2)^5 cover over points of D, smoothness of the blow-up quotient at the "
         "exceptional divisors, multiplicity exactly two of f*D, submersion over B_i at ξ = 0.",
         "Combinatorics reproduced (Group A); geometry not."],
        ["9", "Alternative note: Companion Thms 2.3, 2.5, 4.1 and the two minima (ℓ, b)",
         "Not needed for the main proof, per the preprint. If the note is used: check the quantified "
         "hypothesis of Thm 4.1, the attainment and stability of ℓ and b under isogenies and models, and "
         "the final divisibility step m_B | e·r_E (Lem 3.4, Lem 3.5, proof of Thm 1.1).",
         "Read; not tested."],
    ]
    R.table(["Rank", "Place to look", "What to check", "Coverage so far"], ob,
            [800, 2200, 4400, 1960], hl={0: RED_L, 1: RED_L, 2: RED_L}, size=8)

    # ------------------------------------------------------------- 8 software
    R.h1("8. Software prospects")
    R.p("Labels follow the audit brief. Nothing here is a commercial claim.").paragraph_format.keep_with_next = True
    R.table(["Label", "Candidate", "Honest note"],
            [["none", "The mathematics of the preprint", "No direct software prospect. The paper is pure "
              "algebraic geometry; the only computable content is dimension counting and a finite "
              "combinatorial check, both reproduced in minutes by hand."],
             ["TOOLING", "Shared LaTeX lemma-graph parser (this package)",
              "Works on any LaTeX source with labels; now also handles assumptions, lists external "
              "citation uses, and can cross-check against PDF-extracted text. Limits: textual "
              "references only."],
             ["EDUCATION", "sanity_checks.py",
              "A small worked illustration of why four factors and five divisors appear. Not a verifier."]],
            [1350, 2900, 5110])

    # ------------------------------------------------------------- 9 coverage
    R.h1("9. Reading coverage, licence and what was not verified")
    R.h2("Reading coverage")
    R.bullet("Read in full:", "main.pdf, all 14 pages, via extracted text (pages 7 and 12 also viewed as "
             "images to confirm the displayed formulas); the four alternative-note section files "
             "(inertia-inputs, foundations, minimality, descent) and inertia.tex, line by line in LaTeX. "
             "Stacks Project Tags 01WG and 01XS were looked up online.")
    R.bullet("Used structurally:", "the main-paper section files (introduction, differentials, transfer, "
             "quadrics, branched): parsed for labels, numbering, references and citations, and compared "
             "with the PDF; their prose was read from the PDF, not re-read line by line in LaTeX.")
    R.bullet("Not available:", "references.bib (the bibliography file was not supplied); a compiled PDF of "
             "the alternative note; the companion preprint; Campana's papers and every other cited work.")
    R.h2("What was not verified")
    for s in ["The truth or falsity of Theorem 1.3 or of the alternative note. This audit takes no position.",
              "Any statement imported from the companion preprint or from the literature (Sec 4).",
              "Any geometric step of Sections 3 and 4 or Appendix A beyond the finite checks of Sec 6.",
              "The identification of Definition 1.1 with Campana's notion of specialness.",
              "The mapping of bibliography keys in the alternative note to entries (Wlodarczyk, Nica, Wang, "
              "CampanaSurvey): keys only, no entries were supplied."]:
        R.bullet("", s)
    R.h2("Licence of the source repository")
    R.callout("STATUS",
              "Not verified. The set carries no licence file and no repository access was used. The "
              "README of the set points to github.com/openai/math; please check its licence before "
              "redistributing anything from the preprint. This package contains no paper text beyond short "
              "paraphrase and quotations of at most 15 words, no copy of the paper's LaTeX or PDF, and the "
              "scripts take the source path as an argument.", "856404", AMBER)

    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run(p, f"{EMAIL}  •  ETH/EVM: {ETH}", 7.5, color="666666", font="Courier New")

    d.core_properties.title = "Audit: A conditional abelianity theorem for special fourfold pairs"
    d.core_properties.author = "Dr. Brent Allen Jensen, Radical Blueprinting Research"
    out_path = Path(out) / "audit_report.docx"
    d.save(out_path)
    print("wrote", out_path)


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
