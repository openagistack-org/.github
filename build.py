"""Turn slides.md into slider.svg (auto-playing, images embedded)."""
import base64, mimetypes, re, urllib.request
from html import escape
from pathlib import Path

W, H, BAR, SECONDS, FADE = 800, 450, 50, 4, 0.6

slides = []
for line in Path("slides.md").read_text(encoding="utf-8").splitlines():
    m = re.match(r'\s*!\[([^\]]*)\]\(\s*<?(.+?)>?(?:\s+"[^"]*")?\s*\)\s*$', line)
    if m:
        slides.append(m.groups())
if not slides:
    raise SystemExit("No ![title](image) lines found in slides.md")

def embed(src):
    if src.startswith(("http://", "https://")):
        req = urllib.request.Request(src, headers={"User-Agent": "slider"})
        with urllib.request.urlopen(req, timeout=30) as r:
            data, kind = r.read(), r.headers.get_content_type()
    else:
        data, kind = Path(src).read_bytes(), mimetypes.guess_type(src)[0]
    return f"data:{kind};base64,{base64.b64encode(data).decode()}"

n = len(slides)
total = n * SECONDS
pct = lambda t: f"{t / total * 100:.3f}%"
css = ""
if n > 1:
    css = (f".s{{opacity:0;animation:f {total}s linear infinite}}"
           f"@keyframes f{{0%{{opacity:0}}{pct(FADE)},{pct(SECONDS)}{{opacity:1}}"
           f"{pct(SECONDS + FADE)},100%{{opacity:0}}}}")

body = ""
for i, (title, src) in enumerate(slides):
    delay = f' style="animation-delay:{i * SECONDS - FADE - total:.2f}s"' if n > 1 else ""
    body += (f'<g class="s"{delay}>'
             f'<image width="{W}" height="{H}" preserveAspectRatio="xMidYMid slice" href="{embed(src)}"/>'
             f'<text x="{W / 2}" y="{H + 32}">{escape(title)}</text></g>')

Path("slider.svg").write_text(
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H + BAR}" viewBox="0 0 {W} {H + BAR}">'
    f'<style>text{{font:600 20px sans-serif;fill:#fff;text-anchor:middle}}{css}</style>'
    f'<rect width="{W}" height="{H + BAR}" fill="#17242d"/>{body}</svg>', encoding="utf-8")
print(f"slider.svg built with {n} slides")
