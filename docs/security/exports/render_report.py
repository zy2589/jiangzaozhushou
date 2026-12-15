"""Full report in the user's reference style: white paper and navy tables."""
from pathlib import Path
import hashlib
import json
import re
import tempfile
from urllib.parse import urljoin
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "docs/security/降噪助手安全审核报告-20261215.md"
OUTPUT = Path(__file__).with_name("降噪助手安全审核报告-20261215-完整版.png")
W, M = 2200, 90
CW = W - 2 * M
INK, NAVY, BLUE = "#2C394B", "#193659", "#2D5D88"
BORDER, STRIPE = "#CFDBE5", "#F0F5FA"
REGULAR = "/System/Library/Fonts/Hiragino Sans GB.ttc"
BOLD = REGULAR
fonts = {key: ImageFont.truetype(path, size, index=2 if key in {"title", "h2", "h3", "th"} else 0)
         for key, path, size in [
    ("body", REGULAR, 30), ("small", REGULAR, 26), ("table", REGULAR, 29),
    ("title", BOLD, 58), ("h2", BOLD, 40), ("h3", BOLD, 33), ("th", BOLD, 29)]}
ops, refs, rendered_paragraphs, findings = [], [], [], []
y, rendered_rows = 90, 0
source = SOURCE.read_text(encoding="utf-8")
base = "https://github.com/zy2589/jiangzaozhushou/blob/macos-cleanup-20261214/docs/security/"
NO_START = set("，。；：！？、）》】」』〕％,.!?;:%)]}")
NO_END = set("（《【「『〔([{")

def clean(text):
    def link(match):
        label, href = match.groups()
        href = urljoin(base, href)
        if href not in refs:
            refs.append(href)
        return f"{label}〔{refs.index(href) + 1}〕"
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, text).replace("`", "").replace("**", "")

def wrap(text, font, width):
    """Keep Latin words intact and avoid Chinese punctuation at line starts."""
    output = []
    for paragraph in text.split("\n"):
        tokens = re.findall(r"[A-Za-z0-9_]+(?:[-.][A-Za-z0-9_]+)*|[^A-Za-z0-9_]", paragraph)
        line = ""
        for token in tokens:
            parts, part = [], ""
            for char in token:
                if part and font.getlength(part + char) > width:
                    parts.append(part)
                    part = ""
                part += char
            if part:
                parts.append(part)
            for part in parts:
                if line and font.getlength(line + part) > width:
                    if part[0] in NO_START:
                        trailing_word = re.search(r"[A-Za-z0-9_]+(?:[-.][A-Za-z0-9_]+)*$", line)
                        count = len(trailing_word[0]) if trailing_word else 1
                        if font.getlength(line[-count:] + part) > width:
                            count = 1
                        moved, line = line[-count:], line[:-count]
                        output.append(line.rstrip())
                        line = moved + part
                    else:
                        moved = ""
                        while line and line[-1] in NO_END:
                            moved, line = line[-1] + moved, line[:-1]
                        output.append(line.rstrip())
                        line = moved + part.lstrip()
                else:
                    line += part
        output.append(line.rstrip())
    return output

def text_block(text, x, top, width, kind="body", color=INK, leading=None):
    font = fonts[kind]
    leading = leading or round(font.size * 1.53)
    lines = wrap(text, font, width)
    for index, line in enumerate(lines):
        assert font.getlength(line) <= width + 1, (line, width)
        ops.append(("text", (x, top + index * leading), line, kind, color))
    return len(lines) * leading

def paragraph(text, bullet=False):
    global y
    rendered_paragraphs.append(text)
    text = clean(text)
    if bullet:
        pieces = [piece for piece in re.split(r"(?<=。)", text) if piece.strip()]
        for piece in pieces:
            text_block("·", M, y, 35, "body")
            y += text_block(piece, M + 35, y, CW - 35) + 24
    else:
        y += text_block(text, M, y, CW) + 27

def heading(title, level=2):
    global y
    y += 35 if level == 2 else 26
    kind = "h2" if level == 2 else "h3"
    y += text_block(clean(title), M, y, CW, kind, NAVY if level == 2 else BLUE) + 27

def table(rows, fractions):
    global y, rendered_rows
    widths = [round(CW * fraction) for fraction in fractions]
    widths[-1] = CW - sum(widths[:-1])
    for index, cells in enumerate(rows):
        kind = "th" if index == 0 else "table"
        pad, line_height, para_gap = 18, 43, 16
        prepared = []
        for cell, width in zip(cells, widths):
            paragraphs = cell if isinstance(cell, list) else [cell]
            if index:
                rendered_paragraphs.extend(paragraphs)
            values = [clean(value) for value in paragraphs]
            height = sum(len(wrap(value, fonts[kind], width - 2 * pad)) * line_height for value in values)
            prepared.append((values, height + max(0, len(values) - 1) * para_gap))
        row_height = max(height for _, height in prepared) + 2 * pad
        x = M
        for (values, _), width in zip(prepared, widths):
            fill = NAVY if index == 0 else (STRIPE if index % 2 == 0 else "#FFFFFF")
            ops.append(("rect", (x, y, x + width, y + row_height), fill, BORDER))
            top = y + pad
            for value in values:
                top += text_block(value, x + pad, top, width - 2 * pad, kind,
                                  "#FFFFFF" if index == 0 else INK, line_height) + para_gap
            x += width
        y += row_height
        rendered_rows += bool(index)
    y += 28

def parse_markdown(text):
    blocks, lines, index = [], text.splitlines(), 0
    while index < len(lines):
        line = lines[index].strip()
        if not line:
            index += 1
            continue
        if line.startswith("#"):
            match = re.match(r"(#+)\s+(.+)", line)
            blocks.append(("heading", len(match[1]), match[2]))
            index += 1
        elif line.startswith("|"):
            rows = []
            while index < len(lines) and lines[index].strip().startswith("|"):
                cells = [c.strip() for c in lines[index].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                    rows.append(cells)
                index += 1
            blocks.append(("table", rows))
        else:
            paragraphs = [line]
            index += 1
            while index < len(lines) and lines[index].strip() and not lines[index].lstrip().startswith(("#", "|")):
                paragraphs.append(lines[index].strip())
                index += 1
            blocks.append(("paragraph", " ".join(paragraphs)))
    return blocks

blocks = parse_markdown(source)
y += text_block(blocks[0][2], M, y, CW, "title", NAVY) + 52
index, intro = 1, True
while index < len(blocks):
    block = blocks[index]
    if block[0] == "heading" and block[1] == 2 and block[2] == "发现":
        heading("发现")
        rows = [["ID / 严重度", "证据位置", "风险、前提与影响", "建议（未实施）"]]
        index += 1
        while index < len(blocks) and blocks[index][0] == "heading" and blocks[index][1] == 3:
            finding_title = blocks[index][2]
            findings.append(finding_title)
            index += 1
            paragraphs = []
            while index < len(blocks) and blocks[index][0] == "paragraph":
                paragraphs.append(blocks[index][1])
                index += 1
            assert paragraphs and paragraphs[-1].startswith("建议"), finding_title
            match = re.match(r"(F\d+)\s+([^，]+)，(.+)", finding_title)
            assert match, finding_title
            identity = f"{match[1]} / {match[2]}\n{match[3]}"
            evidence, risk = [paragraphs[0]], paragraphs[1:-1]
            if match[1] in {"F04", "F06", "F09"}:
                evidence.append(risk.pop(0))
            rows.append([identity, evidence, risk, [paragraphs[-1]]])
        table(rows, [.12, .23, .40, .25])
        continue
    if block[0] == "heading":
        intro = False
        heading(block[2], block[1])
    elif block[0] == "table":
        table(block[1], [.20, .80] if len(block[1][0]) == 2 else [.08, .45, .47])
    else:
        paragraph(block[1], bullet=intro)
    index += 1

heading("引用链接")
for index, ref in enumerate(refs, 1):
    y += text_block(f"〔{index}〕 {ref}", M, y, CW, "small", INK, 39) + 14
y += 28
text_block("全文来源：docs/security/降噪助手安全审核报告-20261215.md", M, y, CW, "small", BLUE)
y += 50
digest = hashlib.sha256(source.encode()).hexdigest()
y += text_block("源文 SHA-256：" + digest, M, y, CW, "small", INK, 39)
y += 90

# Preserve every original paragraph and table cell; finding titles move into column one.
expected = [b[1] for b in blocks if b[0] == "paragraph"]
for block in blocks:
    if block[0] == "table":
        expected.extend(cell for row in block[1][1:] for cell in row)
missing = [value for value in expected if value not in rendered_paragraphs]
assert not missing, missing
assert len(findings) == 9 and rendered_rows == 39, (len(findings), rendered_rows)

image = Image.new("RGB", (W, int(y)), "white")
draw = ImageDraw.Draw(image)
for operation in ops:
    if operation[0] == "rect":
        _, box, fill, outline = operation
        draw.rectangle(box, fill=fill, outline=outline, width=1)
    else:
        _, pos, value, kind, color = operation
        draw.text(pos, value, font=fonts[kind], fill=color, anchor="lt")
image.save(OUTPUT, optimize=True, dpi=(180, 180))
temp = Path(tempfile.gettempdir())
for label, top in [("top", 0), ("table", 2400), ("end", image.height - 2400)]:
    image.crop((0, top, W, top + 2400)).resize((1100, 1200)).save(temp / f"denoise-report-new-{label}.png")
print(json.dumps({"output": str(OUTPUT), "dimensions": image.size, "bytes": OUTPUT.stat().st_size,
                  "source_paragraphs": len([b for b in blocks if b[0] == "paragraph"]),
                  "findings": len(findings), "body_rows": rendered_rows, "references": len(refs),
                  "missing_paragraphs_or_cells": len(missing), "source_sha256": digest,
                  "preview_directory": str(temp)}, ensure_ascii=False, indent=2))
