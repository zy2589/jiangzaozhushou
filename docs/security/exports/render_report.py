"""Render the complete Markdown audit into a readable PNG; no network access."""
from pathlib import Path
import hashlib
import re
import tempfile
from urllib.parse import urljoin
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "docs/security/降噪助手安全审核报告-20261215.md"
OUTPUT = Path(__file__).with_name("降噪助手安全审核报告-20261215-完整版.png")
W, M = 2000, 110
CW = W - 2 * M
REGULAR = "/System/Library/Fonts/STHeiti Light.ttc"
BOLD = "/System/Library/Fonts/STHeiti Medium.ttc"
fonts = {"body": ImageFont.truetype(REGULAR, 30),
         "small": ImageFont.truetype(REGULAR, 25),
         "table": ImageFont.truetype(REGULAR, 28),
         "title": ImageFont.truetype(BOLD, 65),
         "h2": ImageFont.truetype(BOLD, 42),
         "h3": ImageFont.truetype(BOLD, 34),
         "label": ImageFont.truetype(BOLD, 25)}
INK, MUTED, BLUE = "#172B43", "#52687C", "#175A87"
ops = []
y = 0
refs = []
source = SOURCE.read_text(encoding="utf-8")
base = "https://github.com/zy2589/jiangzaozhushou/blob/macos-cleanup-20261214/docs/security/"

def clean(text):
    def link(match):
        label, href = match.groups()
        href = urljoin(base, href)
        if href not in refs:
            refs.append(href)
        return f"{label}〔{refs.index(href) + 1}〕"
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, text).replace("`", "").replace("**", "")

def wrap(text, font, width):
    lines, line = [], ""
    for char in text:
        if char == "\n":
            lines.append(line)
            line = ""
        elif line and font.getlength(line + char) > width:
            lines.append(line)
            line = char
        else:
            line += char
    if line:
        lines.append(line)
    return lines or [""]

def rect(box, fill, outline=None, radius=0):
    ops.append(("rect", box, fill, outline, radius))

def text_block(text, x, top, width, kind="body", color=INK, leading=None):
    font = fonts[kind]
    leading = leading or round(font.size * 1.65)
    lines = wrap(text, font, width)
    for index, line in enumerate(lines):
        ops.append(("text", (x, top + index * leading), line, kind, color))
    return len(lines) * leading

def paragraph(text):
    global y
    y += text_block(clean(text), M, y, CW) + 24

def table(rows):
    global y
    count = len(rows[0])
    widths = [int(CW * .19), int(CW * .81)] if count == 2 else [int(CW * .08), int(CW * .46), int(CW * .46)]
    widths[-1] = CW - sum(widths[:-1])
    for index, cells in enumerate(rows):
        kind = "label" if index == 0 else "table"
        pad, line_height = 22, 45
        values = [clean(c) for c in cells]
        row_height = max(len(wrap(v, fonts[kind], w - 2 * pad)) for v, w in zip(values, widths)) * line_height + 2 * pad
        rect((M, y, W - M, y + row_height), "#E9F0F6" if index == 0 else ("#F7FAFC" if index % 2 else "#FFFFFF"), "#D6E1EB")
        x = M
        for value, width in zip(values, widths):
            text_block(value, x + pad, y + pad, width - 2 * pad, kind, BLUE if index == 0 else INK, line_height)
            x += width
        y += row_height
    y += 34

rect((0, 0, W, 375), "#102C45")
text_block("SECURITY REVIEW  /  macOS", M, 62, CW, "label", "#8CCBE5")
text_block("降噪助手 Mac 版安全审核报告", M, 120, CW, "title", "#FFFFFF")
text_block("2026 年 12 月 15 日 · 完整版 · 正文、证据与引用", M, 227, CW, "body", "#C7DCEB")
text_block("审核状态：问题待修复，未出具全软件安全验收通过结论", M, 292, CW, "small", "#FFE0A8")
y = 420
for index, (number, label) in enumerate([("9", "项发现 · 6 项中等 / 3 项低风险"), ("13", "项隔离检查 · 5 项复现风险"), ("0", "本轮实际修复的应用风险")]):
    gap = 22
    width = (CW - 2 * gap) // 3
    x = M + index * (width + gap)
    rect((x, y, x + width, y + 166), "#F0F5F9", radius=14)
    text_block(number, x + 25, y + 15, width - 50, "title", BLUE)
    text_block(label, x + 25, y + 105, width - 50, "small", MUTED)
y += 215

lines = source.splitlines()
i = 0
paragraphs = 0
tables = 0
headings = []
while i < len(lines):
    line = lines[i].strip()
    if not line or line.startswith("# "):
        i += 1
        continue
    if line.startswith("### "):
        title = clean(line[4:])
        headings.append(title)
        y += 20
        height = len(wrap(title, fonts["h3"], CW - 58)) * 56 + 36
        rect((M, y, W - M, y + height), "#EFF5F9", radius=10)
        rect((M, y + 12, M + 7, y + height - 12), "#C78323" if "中等风险" in title else "#377C9D", radius=3)
        text_block(title, M + 28, y + 18, CW - 58, "h3", INK, 56)
        y += height + 30
        i += 1
    elif line.startswith("## "):
        title = clean(line[3:])
        headings.append(title)
        y += 30
        rect((M, y, W - M, y + 2), "#CCDCE8")
        y += 32
        y += text_block(title, M, y, CW, "h2", BLUE) + 22
        i += 1
    elif line.startswith("|"):
        rows = []
        while i < len(lines) and lines[i].strip().startswith("|"):
            cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
            if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                rows.append(cells)
            i += 1
        table(rows)
        tables += 1
    else:
        block = [line]
        i += 1
        while i < len(lines) and lines[i].strip() and not lines[i].lstrip().startswith(("#", "|")):
            block.append(lines[i].strip())
            i += 1
        paragraph(" ".join(block))
        paragraphs += 1

y += 35
rect((M, y, W - M, y + 2), "#CCDCE8")
y += 32
y += text_block("引用链接 · 对应正文编号", M, y, CW, "h2", BLUE) + 26
for index, ref in enumerate(refs, 1):
    y += text_block(f"〔{index}〕 {ref}", M, y, CW, "small", BLUE, 40) + 16
y += 35
digest = hashlib.sha256(source.encode()).hexdigest()
rect((0, y, W, y + 185), "#102C45")
text_block("全文来源：docs/security/降噪助手安全审核报告-20261215.md", M, y + 30, CW, "small", "#D2E5F1")
text_block("源文 SHA-256：" + digest, M, y + 78, CW, "small", "#A6C1D5", 38)
y += 185

image = Image.new("RGB", (W, int(y)), "white")
draw = ImageDraw.Draw(image)
for op in ops:
    if op[0] == "rect":
        _, box, fill, outline, radius = op
        draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=1)
    else:
        _, pos, value, kind, color = op
        draw.text(pos, value, font=fonts[kind], fill=color, anchor="lt")
image.save(OUTPUT, optimize=True, dpi=(180, 180))
image.crop((0, 0, W, 2300)).resize((900, 1035)).save(Path(tempfile.gettempdir()) / "denoise-report-preview.png")
image.crop((0, max(0, image.height - 2300), W, image.height)).resize((900, 1035)).save(Path(tempfile.gettempdir()) / "denoise-report-end-preview.png")
assert sum(h.startswith("F0") for h in headings) == 9
assert tables == 3
print(f"Created: {OUTPUT}\nDimensions: {W} x {image.height}\nParagraphs: {paragraphs}; tables: {tables}; findings: 9; references: {len(refs)}\nBytes: {OUTPUT.stat().st_size}")
