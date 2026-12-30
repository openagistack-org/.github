"""Turn slides.md into slider.svg (auto-playing, images embedded)."""
import base64
import io
import mimetypes
import re
import urllib.request
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path

try:
    from PIL import Image, ImageOps
except ImportError:
    Image = ImageOps = None

W, H, BAR, SECONDS, FADE = 800, 450, 50, 4, 0.6
BG_COLOR = "#17242d"
ROOT = Path(__file__).resolve().parent

mimetypes.add_type("image/webp", ".webp")
mimetypes.add_type("image/svg+xml", ".svg")


def detect_image_mime(data: bytes, fallback: str | None) -> str | None:
    """Determine an image MIME type from header/extension or magic bytes."""
    if fallback and fallback.startswith("image/"):
        return fallback
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if b"<svg" in data[:512].lower():
        return "image/svg+xml"
    return None


def optimize_raster(data: bytes, kind: str) -> tuple[bytes, str]:
    """Resize oversized raster slides to display size and JPEG-compress them."""
    if Image is None or kind == "image/svg+xml":
        return data, kind
    with Image.open(io.BytesIO(data)) as im:
        im = ImageOps.exif_transpose(im)
        scale = max(W / im.width, H / im.height)
        if scale < 1:
            size = (max(W, round(im.width * scale)), max(H, round(im.height * scale)))
            im = im.resize(size, Image.Resampling.LANCZOS)
        if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
            rgba = im.convert("RGBA")
            bg = Image.new("RGBA", rgba.size, BG_COLOR)
            rgb = Image.alpha_composite(bg, rgba).convert("RGB")
        else:
            rgb = im.convert("RGB")
        buf = io.BytesIO()
        rgb.save(buf, format="JPEG", quality=84, optimize=True)
        compressed = buf.getvalue()
    if len(compressed) < len(data) or len(data) > 250_000:
        return compressed, "image/jpeg"
    return data, kind


def embed(src: str) -> str:
    """Load an image from URL or relative path and return a base64 data URI."""
    if src.startswith(("http://", "https://")):
        req = urllib.request.Request(src, headers={"User-Agent": "slider"})
        with urllib.request.urlopen(req, timeout=30) as r:
            data, content_type = r.read(), r.headers.get_content_type()
        kind = detect_image_mime(data, content_type)
        if not kind:
            raise SystemExit(
                f"URL did not return an image ({content_type}): {src}"
            )
    else:
        path = Path(src)
        if not path.is_file():
            path = ROOT / src.lstrip("/\\")
        if not path.is_file():
            raise SystemExit(f"Slide image not found: {src}")
        data = path.read_bytes()
        kind = detect_image_mime(data, mimetypes.guess_type(path.name)[0])
        if not kind:
            raise SystemExit(f"File is not a recognized image: {path}")

    data, kind = optimize_raster(data, kind)
    return f"data:{kind};base64,{base64.b64encode(data).decode()}"


def render_caption(title: str) -> str:
    """Render the slide title centered in the bottom bar, scaling down if long."""
    if not title:
        return ""
    attrs = f'x="{W / 2}" y="{H + 32}"'
    if len(title) > 64:
        size = max(13, round(20 * 64 / len(title)))
        attrs += f' style="font-size:{size}px"'
    return f"<text {attrs}>{escape(title)}</text>"


def main() -> None:
    slides_path = ROOT / "slides.md"
    slides: list[tuple[str, str]] = []
    for line in slides_path.read_text(encoding="utf-8").splitlines():
        m = re.match(
            r'\s*!\[([^\]]*)\]\(\s*<?(.+?)>?(?:\s+"[^"]*")?\s*\)\s*$', line
        )
        if m:
            slides.append(m.groups())
    if not slides:
        raise SystemExit("No ![title](image) lines found in slides.md")

    n = len(slides)
    total = n * SECONDS
    pct = lambda t: f"{t / total * 100:.4f}%"
    css = ""
    if n > 1:
        css = (
            f".s:first-of-type{{opacity:1}}"
            f".s{{opacity:0;animation:f {total}s linear infinite}}"
            f"@keyframes f{{0%{{opacity:0}}{pct(FADE)},{pct(SECONDS)}{{opacity:1}}"
            f"{pct(SECONDS + FADE)},100%{{opacity:0}}}}"
        )

    body = ""
    for i, (title, src) in enumerate(slides):
        delay = (
            f' style="animation-delay:{i * SECONDS - FADE - total:.2f}s"'
            if n > 1
            else ""
        )
        body += (
            f'<g class="s"{delay}>'
            f'<image width="{W}" height="{H}" preserveAspectRatio="xMidYMid slice" href="{embed(src)}"/>'
            f"{render_caption(title)}</g>"
        )

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H + BAR}" '
        f'viewBox="0 0 {W} {H + BAR}">'
        f"<style>text{{font:600 20px sans-serif;fill:#fff;text-anchor:middle}}{css}</style>"
        f'<rect width="{W}" height="{H + BAR}" fill="{BG_COLOR}"/>{body}</svg>'
    )
    ET.fromstring(svg)
    (ROOT / "slider.svg").write_text(svg, encoding="utf-8")
    print(f"slider.svg built with {n} slides ({len(svg) / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
