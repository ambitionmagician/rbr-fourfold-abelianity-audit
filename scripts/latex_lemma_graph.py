#!/usr/bin/env python3
"""Shared LaTeX lemma-graph parser (RBR Math Paper Audit Packages).

Reads a LaTeX paper (main file plus \\input / \\include files), numbers the
theorem-like environments and sections the way LaTeX would, and records which
labelled item refers to which other labelled item. Output:

  * a dependency table (CSV and a plain-text table),
  * a JSON file with nodes, edges and citations,
  * a layered graph diagram (PNG and SVG, needs matplotlib).

What counts as a dependency: a \\ref, \\eqref, \\autoref, \\cref or \\Cref inside
a theorem-like environment (theorem, proposition, lemma, corollary, claim,
remark) or inside the proof attached to it points to a label owned by another
node. A label is owned by the theorem-like environment (or its proof) that
contains it; labels outside such environments are owned by the enclosing
section or subsection ("prose" node). A proof environment is attached to the
statement that precedes it, or to the statement named in its optional
argument (for example "Proof of Theorem~\\ref{thm:main}").

Limits, stated plainly: this is a textual reference graph. It shows where the
author wrote a cross-reference. It cannot tell whether a dependency is used
correctly, and it misses dependencies that the author used silently, cites
without a \\ref, or put in a different file that is not \\input-ed. Macros that
rename environments or hide \\label inside custom commands are not expanded.

Also: theorem-like environments include assumption; external \\cite uses are
written to external_citations.csv; a pdftotext -layout file (.txt) can be parsed
instead of LaTeX, and --compare-pdf-text cross-checks a LaTeX parse against it.

Usage:
    python3 latex_lemma_graph.py path/to/main.tex --out OUTDIR [--title TEXT]
                                 [--include-sections] [--no-plot]
                                 [--compare-pdf-text paper.txt]
    python3 latex_lemma_graph.py paper.txt --out OUTDIR      (PDF text mode, approximate)

Standard library only, except the diagram (matplotlib). No network access.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import OrderedDict, defaultdict
from pathlib import Path

STATEMENT_ENVS = {"theorem", "proposition", "lemma", "corollary", "claim",
                  "conjecture", "remark", "definition", "fact", "assumption"}
# Environments that share the theorem counter in the sample paper. Remarks and
# definitions are numbered but drawn lighter in the diagram.
REF_CMDS = r"(?:ref|eqref|autoref|cref|Cref|pageref)"

TOKEN = re.compile(
    r"\\(?P<sec>section|subsection|subsubsection)\*?\s*(?:\[[^\]]*\])?\s*\{(?P<sectitle>(?:[^{}]|\{[^{}]*\})*)\}"
    r"|\\(?P<app>appendix)\b"
    r"|\\begin\{(?P<benv>[A-Za-z*]+)\}(?P<bopt>\s*\[(?:[^\]\[]|\[[^\]]*\])*\])?"
    r"|\\end\{(?P<eenv>[A-Za-z*]+)\}"
    r"|\\label\{(?P<label>[^}]*)\}"
    r"|\\(?P<refcmd>" + REF_CMDS + r")\{(?P<refs>[^}]*)\}"
    r"|\\(?P<citecmd>cite[a-z]*)\s*(?P<citeopt>\[[^\]]*\])?\s*\{(?P<cites>[^}]*)\}"
    r"|\\paragraph\*?\{(?P<para>[^}]*)\}"
)


def strip_comments(text: str) -> str:
    out = []
    for line in text.splitlines():
        m = re.search(r"(?<!\\)%", line)
        out.append(line[: m.start()] if m else line)
    return "\n".join(out)


def find_input(name: str, base: Path, root: Path) -> Path | None:
    name = name.strip()
    cands = [name, name + ".tex"]
    for c in cands:
        for d in (base, root, root / "sections"):
            p = d / c
            if p.is_file():
                return p
        # flat directory fallback: use basename only
        p = root / Path(c).name
        if p.is_file():
            return p
    return None


def expand(path: Path, root: Path, seen=None, missing=None) -> str:
    seen = seen or set()
    missing = missing if missing is not None else []
    text = strip_comments(path.read_text(encoding="utf8", errors="replace"))

    def repl(m):
        p = find_input(m.group(1), path.parent, root)
        if p is None:
            missing.append(m.group(1))
            return ""
        if p in seen:
            return ""
        return expand(p, root, seen | {path}, missing)

    return re.sub(r"\\(?:input|include)\{([^}]*)\}", repl, text)


def clean_title(t: str) -> str:
    """Drop citations, math delimiters and tildes from a heading or optional argument."""
    t = re.sub(r"\\cite[a-z]*\s*(\[[^\]]*\])?\{[^}]*\}", "", t)
    t = t.replace("~", " ").replace("$", "").replace("\\&", "&")
    t = re.sub(r"\\[A-Za-z]+\*?", "", t)
    t = t.replace("{", "").replace("}", "")
    t = re.sub(r"\s+", " ", t).strip(" ,;")
    return re.sub(r"\s+(from|in|of|by|see)$", "", t)


def to_roman_alpha(n: int) -> str:
    return chr(ord("A") + n - 1)


class Node:
    def __init__(self, nid, kind, number, title, section, order, level=None):
        self.id = nid
        self.kind = kind          # theorem / proposition / ... / section / prose
        self.number = number
        self.title = title
        self.section = section    # top-level section number string
        self.order = order
        self.level = level
        self.labels = []
        self.cites = []           # (key, locator)
        self.refs = []            # (label, cmd)
        self.has_proof = False
        self.heading_label = None  # label placed directly after the section heading

    def short(self):
        names = {"theorem": "Thm", "proposition": "Prop", "lemma": "Lem",
                 "corollary": "Cor", "remark": "Rem", "claim": "Claim",
                 "conjecture": "Conj", "definition": "Def", "fact": "Fact",
                 "assumption": "Assum"}
        if self.kind in names:
            return f"{names[self.kind]} {self.number}"
        if self.kind == "section":
            return f"Sec {self.number}"
        return self.id


def parse(main: Path):
    root = main.parent
    missing = []
    text = expand(main, root, missing=missing)
    m = re.search(r"\\begin\{document\}", text)
    body = text[m.end():] if m else text

    nodes: "OrderedDict[str, Node]" = OrderedDict()
    label_owner: dict[str, str] = {}
    label_kind: dict[str, str] = {}
    order = 0

    def add(node):
        nonlocal order
        nodes[node.id] = node
        order += 1
        return node

    sec = 0
    sub = 0
    appendix = False
    thm_counter = 0
    cur_section_node = None   # Node for current section (prose)
    cur_prose = None          # Node that owns prose labels right now
    env_stack = []            # list of (envname, node or None)
    last_statement = None
    pending_proof_target = None
    tail = "pre"              # text before first \section
    just_after_section = False
    sec_label = ""

    # Pre-create an "introduction/frontmatter" prose node
    front = add(Node("Front", "prose", "0", "Abstract and front matter", "0", order))
    cur_prose = front
    cur_section_node = front

    def sec_label_str():
        if appendix:
            base = to_roman_alpha(sec)
        else:
            base = str(sec)
        return base

    pos = 0
    for m in TOKEN.finditer(body):
        g = m.groupdict()
        if not g["label"] and not g["sec"]:
            just_after_section = False
        if g["sec"]:
            title = clean_title(g["sectitle"])
            if g["sec"] == "section":
                sec += 1
                sub = 0
                thm_counter = 0
                num = sec_label_str()
                node = add(Node(f"Sec {num}", "section", num, title, num, order, 1))
                cur_section_node = node
                cur_prose = node
            elif g["sec"] == "subsection":
                sub += 1
                num = f"{sec_label_str()}.{sub}"
                node = add(Node(f"Sec {num}", "section", num, title,
                                sec_label_str(), order, 2))
                cur_prose = node
            else:
                continue
            last_statement = None
            just_after_section = True
            continue
        elif g["app"]:
            appendix = True
            sec = 0
        elif g["benv"]:
            env = g["benv"].rstrip("*")
            node = None
            if env in STATEMENT_ENVS and not g["benv"].endswith("*"):
                thm_counter += 1
                num = f"{sec_label_str()}.{thm_counter}" if sec > 0 else f"0.{thm_counter}"
                opt = (g["bopt"] or "").strip()[1:-1] if g["bopt"] else ""
                title = clean_title(opt)
                node = add(Node(f"{env.capitalize()} {num}", env, num, title,
                                sec_label_str() if sec else "1", order))
                last_statement = node
            elif env == "proof":
                opt = (g["bopt"] or "")
                target = last_statement
                mm = re.findall(r"\\" + REF_CMDS + r"\{([^}]*)\}", opt)
                if mm:
                    owner = label_owner.get(mm[0].strip())
                    if owner in nodes:
                        target = nodes[owner]
                if target is not None:
                    target.has_proof = True
                node = target
            env_stack.append((env, node))
        elif g["eenv"]:
            env = g["eenv"].rstrip("*")
            # pop to matching env
            for i in range(len(env_stack) - 1, -1, -1):
                if env_stack[i][0] == env:
                    del env_stack[i:]
                    break
        elif g["label"]:
            lab = g["label"].strip()
            owner = None
            for e, n in reversed(env_stack):
                if n is not None:
                    owner = n
                    break
            if owner is None:
                owner = cur_prose
            label_owner[lab] = owner.id
            owner.labels.append(lab)
            if just_after_section and owner.kind == "section" and owner.heading_label is None:
                owner.heading_label = lab
            label_kind[lab] = "section" if owner.kind == "section" else owner.kind
        elif g["refcmd"]:
            owner = None
            for e, n in reversed(env_stack):
                if n is not None:
                    owner = n
                    break
            if owner is None:
                owner = cur_prose
            for lab in g["refs"].split(","):
                owner.refs.append((lab.strip(), g["refcmd"]))
        elif g["citecmd"]:
            owner = None
            for e, n in reversed(env_stack):
                if n is not None:
                    owner = n
                    break
            if owner is None:
                owner = cur_prose
            loc = (g["citeopt"] or "").strip("[]").strip()
            for key in g["cites"].split(","):
                owner.cites.append((key.strip(), loc))
    # Re-associate: label ownership above used the node current at parse time;
    # forward refs resolve later through label_owner.
    edges = defaultdict(lambda: {"count": 0, "cmds": set(), "labels": set()})
    unresolved = defaultdict(set)
    for n in nodes.values():
        for lab, cmd in n.refs:
            tgt = label_owner.get(lab)
            if tgt is None:
                unresolved[n.id].add(lab)
                continue
            if tgt == n.id:
                continue
            e = edges[(n.id, tgt)]
            e["count"] += 1
            e["cmds"].add(cmd)
            e["labels"].add(lab)
    return nodes, edges, label_owner, unresolved, missing


def top_section(node: Node) -> str:
    return node.section


def build_tables(nodes, edges):
    """Return list of dict rows for statement nodes and the used-by map."""
    used_by = defaultdict(set)
    for (s, t), _ in edges.items():
        used_by[t].add(s)
    rows = []
    deps = defaultdict(list)
    for (s, t), e in edges.items():
        deps[s].append((t, e))
    for n in nodes.values():
        if n.kind in ("prose",) and not deps[n.id] and not used_by[n.id]:
            continue
        d = sorted(deps[n.id], key=lambda te: nodes[te[0]].order)
        rows.append({
            "id": n.id, "kind": n.kind, "number": n.number,
            "title": n.title, "section": n.section,
            "has_proof": n.has_proof,
            "depends_on": [t for t, _ in d],
            "depends_on_labels": {t: sorted(e["labels"]) for t, e in d},
            "used_by": sorted(used_by[n.id], key=lambda i: nodes[i].order),
            "cites": [f"{k}" + (f" [{l}]" if l else "") for k, l in n.cites],
        })
    return rows


def text_table(rows, nodes, only_statements=True):
    lines = []
    hdr = f"{'Node':<18} {'Title':<34} Depends on"
    lines.append(hdr)
    lines.append("-" * len(hdr))
    for r in rows:
        if only_statements and r["kind"] in ("prose",):
            continue
        lines.append(f"{r['id']:<18} {r['title'][:33]:<34} {', '.join(r['depends_on']) or '-'}")
    return "\n".join(lines)


def draw(nodes, edges, out_png: Path, out_svg: Path, title: str,
         include_sections: bool):
    """Layered diagram: x = longest dependency chain below the node.

    Only theorem-like items are sources. Section prose (definitions and
    displayed equations that are not inside a theorem) appears as a grey node
    when a theorem-like item refers to it. Structural references to section
    labels are hidden unless --include-sections is given.
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

    def top_sec_id(n):
        for c in nodes.values():
            if c.kind == "section" and c.level == 1 and c.section == n.section:
                return c.id
        return n.id

    ed = {}
    for (s_, t_), e in edges.items():
        ns = nodes[s_]
        if ns.kind not in STATEMENT_ENVS:
            continue
        nt = nodes[t_]
        if nt.kind in STATEMENT_ENVS:
            tt = t_
        else:
            if not include_sections and all(
                    l.startswith(("sec:", "app:")) or l == nt.heading_label for l in e["labels"]):
                continue
            tt = top_sec_id(nt)
        if tt == s_:
            continue
        ed[(s_, tt)] = ed.get((s_, tt), 0) + e["count"]
    used = {n.id for n in nodes.values() if n.kind in STATEMENT_ENVS}
    for (s_, t_) in ed:
        used.add(s_)
        used.add(t_)
    # depth = longest chain of dependencies below the node (leaves have depth 0)
    out = defaultdict(list)
    for (s_, t_) in ed:
        out[s_].append(t_)
    depth = {}

    def dep(n, stack=()):
        if n in depth:
            return depth[n]
        if n in stack:
            return 0
        d = 0
        for t_ in out[n]:
            d = max(d, 1 + dep(t_, stack + (n,)))
        depth[n] = d
        return d

    for n in used:
        dep(n)
    cols = defaultdict(list)
    for n in sorted(used, key=lambda i: nodes[i].order):
        cols[depth[n]].append(n)
    ncol = max(cols) + 1
    maxrows = max(len(v) for v in cols.values())
    pos = {}
    for d, ids in cols.items():
        off = (maxrows - len(ids)) / 2.0
        for r, n in enumerate(ids):
            pos[n] = (d * 2.6, -(r + off) * 1.0)
    fig, ax = plt.subplots(figsize=(max(8.6, 1.55 * ncol + 1.5), max(5.0, 0.52 * maxrows + 1.4)))
    navy, gold = "#19376D", "#B8860B"
    fill = {"theorem": "#FDF3CC", "proposition": "#C9D6E8", "lemma": "#E8EEF6",
            "corollary": "#FDF3CC", "remark": "#F2F2F2", "section": "#EEEEEE",
            "assumption": "#F6DDDD", "definition": "#EFEFEF"}
    bw, bh = 1.9, 0.62
    for n, (x, y) in pos.items():
        nd = nodes[n]
        lab = nd.short() if nd.kind in STATEMENT_ENVS else f"Sec {nd.section} text"
        sub = (nd.title[:27] + ("..." if len(nd.title) > 27 else "")) if nd.kind in STATEMENT_ENVS and nd.title else ""
        top = nd.kind in ("theorem", "corollary")
        ax.add_patch(FancyBboxPatch((x - bw / 2, y - bh / 2), bw, bh,
                     boxstyle="round,pad=0.02,rounding_size=0.08",
                     fc=fill.get(nd.kind, "#FFFFFF"), ec=gold if top else navy,
                     lw=1.8 if top else 1.0, zorder=3))
        ax.text(x, y + (0.08 if sub else 0), lab, ha="center", va="center",
                fontsize=7.5, color=navy, fontweight="bold", zorder=4)
        if sub:
            ax.text(x, y - 0.17, sub, ha="center", va="center", fontsize=5.0,
                    color="#444444", zorder=4)
    palette = ["#19376D", "#B8860B", "#2E7D32", "#8B1A1A", "#6A4C93", "#00796B", "#5D4037"]
    for k, ((s_, t_), cnt) in enumerate(sorted(ed.items(), key=lambda kv: nodes[kv[0][0]].order)):
        (x0, y0), (x1, y1) = pos[s_], pos[t_]
        col = palette[int(depth[s_]) % len(palette)]
        if x1 < x0:
            a0, a1 = (x0 - bw / 2, y0), (x1 + bw / 2, y1)
            style = f"arc3,rad={0.08 + 0.02 * (k % 4)}"
        elif x1 > x0:
            a0, a1 = (x0 + bw / 2, y0), (x1 - bw / 2, y1)
            style = f"arc3,rad={-0.08 - 0.02 * (k % 4)}"
        else:
            a0, a1 = (x0 + bw / 2, y0), (x1 + bw / 2, y1)
            style = "arc3,rad=-0.6"
        ax.add_patch(FancyArrowPatch(a0, a1, connectionstyle=style, arrowstyle="-|>",
                     mutation_scale=8, lw=0.7 + 0.12 * min(cnt, 5), color=col,
                     alpha=0.6, zorder=1))
    for d in range(ncol):
        ax.text(d * 2.6, 0.75, "foundations" if d == 0 else f"chain depth {d}",
                ha="center", fontsize=7, color=gold, fontweight="bold")
    ax.set_xlim(-1.3, (ncol - 1) * 2.6 + 1.3)
    ax.set_ylim(-maxrows + 0.1, 1.1)
    ax.axis("off")
    ax.set_title(title + "\nArrow A to B: A contains a cross-reference to B (B is cited by A)",
                 fontsize=8.5, color=navy, loc="left")
    fig.tight_layout()
    fig.savefig(out_png, dpi=170)
    fig.savefig(out_svg)
    plt.close(fig)
    return ed


# ---------------------------------------------------------------- PDF text mode
HEAD_RE = re.compile(
    r"^\s{0,3}(?P<kind>Theorem|Lemma|Proposition|Corollary|Remark|Definition|Assumption|"
    r"Conjecture|Claim)\s+(?P<num>[A-Z]\.\d+|\d+(?:\.\d+)?)\s*(?P<title>\([^)]*\))?\s*(?P<dot>\.)?(?=\s|$)")
PROOFOF_RE = re.compile(
    r"^\s*Proof of (?P<kind>Theorem|Lemma|Proposition|Corollary)\s+(?P<num>[A-Z]\.\d+|\d+(?:\.\d+)?)")
MENTION_RE = re.compile(
    r"\b(?P<kind>Theorem|Lemma|Proposition|Corollary|Remark|Definition|Assumption)s?\s+"
    r"(?P<num>[A-Z]\.\d+|\d+(?:\.\d+)?)")
SECHEAD_RE = re.compile(r"^\s{4,}(?P<num>\d+)\.\s+(?P<title>[A-Z][^\n]+)$")
APPHEAD_RE = re.compile(r"^\s{4,}Appendix\s+(?P<num>[A-Z])\.\s+(?P<title>[A-Z][^\n]+)$")
PROOF_START = re.compile(r"^\s{0,3}(Proof\b|Specialness\.|Fundamental groups and conclusion\.)")
PAGE_NOISE = re.compile(r"^\s*(\d+\s+OPENAI|A CONDITIONAL .*\s\d+|OPENAI\s*)$")


def parse_pdf_text(path: Path):
    """Approximate reference graph from pdftotext -layout output.

    Statement headings (for example "Lemma 2.1 (Title).") start a node; mentions
    such as "Lemma 2.1" or "Proposition 3.1" inside the statement or its proof are
    recorded as references. Proofs are attached to the preceding statement or to
    the statement named in "Proof of ...". The text is cut at the first paragraph
    for items that have no proof. Approximate by construction: use it to
    cross-check a LaTeX parse, not to replace one.
    """
    lines = path.read_text(encoding="utf8", errors="replace").splitlines()
    nodes: "OrderedDict[str, Node]" = OrderedDict()
    order = 0
    sec_label = "1"
    node_text = defaultdict(list)
    cur = None
    in_proof = False
    seen_head = set()
    prev_nonempty = ""
    line_count_in_stmt = 0
    cur_section = None
    for raw in lines:
        line = raw.rstrip("\f")
        if PAGE_NOISE.match(line):
            continue
        m_app = APPHEAD_RE.match(line)
        m_sec = SECHEAD_RE.match(line)
        if m_app or m_sec:
            mm = m_app or m_sec
            num = mm.group("num")
            nid = f"Sec {num}"
            if nid not in nodes:
                nodes[nid] = Node(nid, "section", num, clean_title(mm.group("title")), num, order, 1)
                order += 1
            cur_section = nodes[nid]
            cur = None
            in_proof = False
            continue
        mp = PROOFOF_RE.match(line)
        if mp:
            tid = f"{mp.group('kind')} {mp.group('num')}"
            if tid in nodes:
                cur = nodes[tid]
                cur.has_proof = True
                in_proof = True
                line = line[mp.end():]
        else:
            mh = HEAD_RE.match(line)
            if mh and (mh.group("title") or mh.group("dot")):
                tid = f"{mh.group('kind')} {mh.group('num')}"
                if tid not in nodes and tid not in seen_head:
                    seen_head.add(tid)
                    kind = mh.group("kind").lower()
                    num = mh.group("num")
                    title = clean_title((mh.group("title") or "").strip("()"))
                    sec_no = num.split(".")[0]
                    nodes[tid] = Node(tid, kind, num, title, sec_no, order)
                    order += 1
                    cur = nodes[tid]
                    in_proof = False
                    line_count_in_stmt = 0
                    prev_nonempty = ""
                    line = line[mh.end():]
            elif PROOF_START.match(line) and cur is not None:
                cur.has_proof = True
                in_proof = True
        if cur is None:
            continue
        if not in_proof and line_count_in_stmt >= 1 and re.match(r"^\s{2,}\S", raw) \
                and prev_nonempty.rstrip().endswith((".", "□")) and not re.match(r"^\s{6,}", raw) \
                and not re.match(r"^\s*\(?[ivx]+\)|^\s*\(\d+\)", raw):
            cur_stop = True
        else:
            cur_stop = False
        if cur_stop:
            cur = None
            continue
        node_text[cur.id].append(line)
        if line.strip():
            prev_nonempty = line
        line_count_in_stmt += 1
    edges = defaultdict(lambda: {"count": 0, "cmds": set(), "labels": set()})
    for nid, chunk in node_text.items():
        txt = " ".join(chunk)
        for m in MENTION_RE.finditer(txt):
            tid = f"{m.group('kind')} {m.group('num')}"
            if tid in nodes and tid != nid:
                e = edges[(nid, tid)]
                e["count"] += 1
                e["cmds"].add("text")
                e["labels"].add(tid)
    return nodes, edges, {}, {}, []


def compare_graphs(tex_nodes, tex_edges, pdf_nodes, pdf_edges):
    """Compare statement-to-statement edges of the LaTeX parse and the PDF-text parse."""
    def stmt_edges(nodes, edges):
        out = set()
        for (s_, t_) in edges:
            if nodes[s_].kind in STATEMENT_ENVS and nodes[t_].kind in STATEMENT_ENVS:
                out.add((s_, t_))
        return out
    a = stmt_edges(tex_nodes, tex_edges)
    b = stmt_edges(pdf_nodes, pdf_edges)
    ids_a = {n for n in tex_nodes if tex_nodes[n].kind in STATEMENT_ENVS}
    ids_b = {n for n in pdf_nodes if pdf_nodes[n].kind in STATEMENT_ENVS}
    return {"nodes_only_tex": sorted(ids_a - ids_b), "nodes_only_pdf": sorted(ids_b - ids_a),
            "edges_both": sorted(a & b), "edges_only_tex": sorted(a - b),
            "edges_only_pdf": sorted(b - a)}


def write_citations(nodes, path: Path):
    """External citations: key, locator, where used (theorem-like item or section)."""
    rows = []
    for n in nodes.values():
        for key, loc in n.cites:
            rows.append((key, loc, n.short() if n.kind in STATEMENT_ENVS else n.id))
    rows.sort()
    with open(path, "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(["cite_key", "locator", "used_in"])
        w.writerows(rows)
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("main_tex", type=Path)
    ap.add_argument("--out", type=Path, default=Path("lemma_graph_out"))
    ap.add_argument("--title", default="Reference graph of theorem-like items")
    ap.add_argument("--include-sections", action="store_true",
                    help="also draw edges that only point at section labels")
    ap.add_argument("--no-plot", action="store_true")
    ap.add_argument("--compare-pdf-text", type=Path, default=None,
                    help="pdftotext -layout output of the compiled paper; prints a comparison "
                         "of statement-to-statement edges with the LaTeX parse")
    args = ap.parse_args(argv)

    if args.main_tex.suffix == ".txt":
        nodes, edges, label_owner, unresolved, missing = parse_pdf_text(args.main_tex)
    else:
        nodes, edges, label_owner, unresolved, missing = parse(args.main_tex)
    rows = build_tables(nodes, edges)
    args.out.mkdir(parents=True, exist_ok=True)

    with open(args.out / "dependency_table.csv", "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(["id", "kind", "title", "section", "has_proof", "depends_on",
                    "used_by", "citations"])
        for r in rows:
            w.writerow([r["id"], r["kind"], r["title"], r["section"], r["has_proof"],
                        "; ".join(r["depends_on"]), "; ".join(r["used_by"]),
                        "; ".join(r["cites"])])
    (args.out / "dependency_table.txt").write_text(text_table(rows, nodes) + "\n", encoding="utf8")
    js = {
        "nodes": [{"id": n.id, "kind": n.kind, "number": n.number, "title": n.title,
                   "section": n.section, "labels": n.labels,
                   "has_proof": n.has_proof, "cites": n.cites} for n in nodes.values()],
        "edges": [{"from": s, "to": t, "count": e["count"],
                   "labels": sorted(e["labels"])} for (s, t), e in edges.items()],
        "unresolved_refs": {k: sorted(v) for k, v in unresolved.items()},
        "missing_inputs": missing,
    }
    if args.compare_pdf_text:
        pn, pe, _, _, _ = parse_pdf_text(args.compare_pdf_text)
        js["pdf_text_comparison"] = compare_graphs(nodes, edges, pn, pe)
    (args.out / "graph.json").write_text(json.dumps(js, indent=1) + "\n", encoding="utf8")
    cites = write_citations(nodes, args.out / "external_citations.csv")

    n_stmt = sum(1 for n in nodes.values() if n.kind in STATEMENT_ENVS)
    print(f"Parsed {len(nodes)} nodes ({n_stmt} theorem-like), {len(edges)} edges, "
          f"{len(label_owner)} labels.")
    if args.compare_pdf_text:
        c = js["pdf_text_comparison"]
        print(f"PDF-text cross-check: {len(c['edges_both'])} statement edges in both, "
              f"{len(c['edges_only_tex'])} only in LaTeX, {len(c['edges_only_pdf'])} only in PDF text; "
              f"statements only in LaTeX: {c['nodes_only_tex'] or 'none'}, "
              f"only in PDF text: {c['nodes_only_pdf'] or 'none'}")
    print(f"{len(cites)} external citation uses written to external_citations.csv")
    if missing:
        print("WARNING: \\input files not found:", ", ".join(missing))
    if unresolved:
        n_un = sum(len(v) for v in unresolved.values())
        print(f"WARNING: {n_un} references to labels not defined in the parsed files "
              f"(for example a bibliography or an omitted file).")
    print()
    print(text_table(rows, nodes))
    if not args.no_plot:
        try:
            draw(nodes, edges, args.out / "lemma_graph.png", args.out / "lemma_graph.svg",
                 args.title, args.include_sections)
            print(f"\nWrote {args.out/'lemma_graph.png'} and .svg")
        except ImportError:
            print("matplotlib not installed: diagram skipped (table and JSON written).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
