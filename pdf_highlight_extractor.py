import argparse
import fitz
import re
import math


def quad_rects(annot):
    v = annot.vertices
    if not v:
        return [annot.rect]
    r = []
    for i in range(0, len(v), 4):
        r.append(fitz.Quad(v[i : i + 4]).rect)
    return r


def normspace(s):
    return re.sub(r"\s+", " ", s).strip()


def dehyphenate(lines):
    t = "\n".join(lines)
    t = re.sub(r"-\s*\n\s*", "", t)
    t = t.replace("\n", " ")
    return normspace(t)


def fixlig(s):
    return s.replace("\ufb01", "fi").replace("\ufb02", "fl")


def words_in_rect(words, rect, expand=0.8):
    if expand:
        rect = fitz.Rect(
            rect.x0 - expand, rect.y0 - expand, rect.x1 + expand, rect.y1 + expand
        )
    sel = []
    for w in words:
        cx = (w[0] + w[2]) / 2.0
        cy = (w[1] + w[3]) / 2.0
        if rect.contains(fitz.Point(cx, cy)):
            sel.append(w)
    sel.sort(key=lambda w: (w[5], w[6], w[7], w[1], w[0]))
    return sel


def words_to_text(words):
    if not words:
        return ""
    lines, cur, buf = [], (words[0][5], words[0][6]), []
    for w in words:
        key = (w[5], w[6])
        if key != cur:
            lines.append(" ".join([t[4] for t in buf]))
            buf, cur = [w], key
        else:
            buf.append(w)
    if buf:
        lines.append(" ".join([t[4] for t in buf]))
    t = dehyphenate(lines)
    t = fixlig(t)
    t = re.sub(r"\s+([,.;:?!])", r"\1", t)
    return t


def extract_highlights(pdf_path, minlen=1):
    doc = fitz.open(pdf_path)
    out = []
    for pno in range(len(doc)):
        page = doc[pno]
        words = page.get_text("words")
        ann = page.first_annot
        temp = []
        while ann:
            try:
                if ann.type[1].lower() == "highlight":
                    rects = quad_rects(ann)
                    parts = []
                    for r in rects:
                        parts.append(words_to_text(words_in_rect(words, r, expand=0.8)))
                    txt = normspace(" ".join([p for p in parts if p]))
                    if txt and len(txt) >= minlen:
                        r0 = rects[0] if rects else ann.rect
                        temp.append((pno + 1, round(r0.y0, 1), round(r0.x0, 1), txt))
            except:
                pass
            ann = ann.next
        temp.sort(key=lambda h: (h[1], h[2]))
        seen, dedup = set(), []
        for h in temp:
            key = (h[3], h[1])
            if key not in seen:
                seen.add(key)
                dedup.append(h)
        out.extend(dedup)
    out.sort(key=lambda h: (h[0], h[1], h[2]))
    doc.close()
    return out


def make_summary_pdf(highlights, output_path):
    doc = fitz.open()
    margin = 56
    width, height = fitz.paper_size("letter")
    fontsize = 11
    line_h = fontsize * 1.6
    box_w = width - 2 * margin

    def new_page():
        return doc.new_page(width=width, height=height)

    page = new_page()
    y = margin

    def flush(text):
        nonlocal y, page
        rect = fitz.Rect(margin, y, margin + box_w, height - margin)
        wrote = page.insert_textbox(
            rect, text, fontsize=fontsize, fontname="helv", align=0
        )
        if wrote != 0:
            page = new_page()
            y = margin
            rect = fitz.Rect(margin, y, margin + box_w, height - margin)
            page.insert_textbox(rect, text, fontsize=fontsize, fontname="helv", align=0)
        est_lines = max(1, math.ceil(len(text) / 100))
        y += est_lines * line_h
        if y > height - 2 * margin:
            page = new_page()
            y = margin

    buf = []
    for pg, _, _, txt in highlights:
        if not txt:
            continue
        buf.append(f"• {txt}  [p.{pg}]")
        if len(buf) >= 12:
            flush("\n\n".join(buf))
            buf = []
    if buf:
        flush("\n\n".join(buf))

    if len(doc) == 0:
        doc.new_page(width=width, height=height)
    doc.save(output_path)
    doc.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input_pdf")
    ap.add_argument("-o", "--output")
    args = ap.parse_args()
    in_path = args.input_pdf
    out_path = args.output or (in_path.rsplit(".", 1)[0] + "_highlights.pdf")
    hl = extract_highlights(in_path)
    make_summary_pdf(hl, out_path)


if __name__ == "__main__":
    main()
