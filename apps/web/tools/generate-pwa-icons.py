"""Generate the original OCWP PWA icons; requires Pillow for artwork editing only.

The generated PNGs and this source are covered by the repository's REUSE.toml.
The application build uses the checked-in PNGs, not Pillow.
"""

from pathlib import Path

from PIL import Image, ImageDraw

OUTPUT = Path(__file__).resolve().parents[1] / "public"
SCALE = 4


def draw_icon(size: int) -> None:
    unit = size * SCALE / 512
    image = Image.new("RGB", (size * SCALE, size * SCALE), "#145c55")
    draw = ImageDraw.Draw(image)

    def point(x: int, y: int) -> tuple[int, int]:
        return round(x * unit), round(y * unit)

    white = "#f7f8f8"
    width = round(16 * unit)
    for x in (150, 362):
        draw.ellipse(
            (*point(x - 72, 282 - 72), *point(x + 72, 282 + 72)), outline=white, width=width
        )
    draw.line(
        [point(150, 282), point(210, 192), point(270, 282), point(150, 282)],
        fill=white,
        width=width,
        joint="curve",
    )
    draw.line(
        [point(210, 192), point(320, 192), point(362, 282), point(270, 282)],
        fill=white,
        width=width,
        joint="curve",
    )
    draw.line([point(198, 176), point(234, 176)], fill=white, width=width)
    draw.line(
        [point(305, 166), point(328, 166), point(342, 199)], fill=white, width=width, joint="curve"
    )
    image = image.resize((size, size), Image.Resampling.LANCZOS)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    image.save(OUTPUT / f"pwa-{size}.png", optimize=True)


if __name__ == "__main__":
    for icon_size in (192, 512):
        draw_icon(icon_size)
