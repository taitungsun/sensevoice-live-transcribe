"""Draws icon.ico: every size on its own, so small ones stay sharp. Needs Noto Sans TC (in Windows 11)."""
import io, struct
from PIL import Image, ImageDraw, ImageFont
FONT = "C:/Windows/Fonts/NotoSansTC-VF.ttf"


def draw(n):
    k = 8
    big = n * k
    im = Image.new("RGBA", (big, big), "#5E6A2B00")
    d = ImageDraw.Draw(im)
    d.ellipse((0, 0, big - 1, big - 1), fill="#5E6A2B")
    share = 23 / 32 if n <= 24 else 21 / 32 if n <= 48 else 19 / 32   # larger character on small icons
    def font(z):
        f = ImageFont.truetype(FONT, z)
        f.set_variation_by_axes([700])
        return f
    b = font(400).getbbox("字")
    f = font(round(400 * round(n * share) * k / max(b[2] - b[0], b[3] - b[1])))
    b = f.getbbox("字")
    # Start on a whole pixel of the final size, which keeps strokes crisp.
    x, y = (round((big - (b[i + 2] - b[i])) / 2 / k) * k - b[i] for i in (0, 1))
    d.text((x, y), "字", font=f, fill="#FFFFFF")
    return im.resize((n, n), Image.BOX)


sizes = (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)
blobs = []
for n in sizes:
    b = io.BytesIO()
    draw(n).save(b, "PNG")
    blobs.append(b.getvalue())
at = 6 + 16 * len(sizes)
head = struct.pack("<HHH", 0, 1, len(sizes))
for n, b in zip(sizes, blobs):
    head += struct.pack("<BBBBHHII", n % 256, n % 256, 0, 0, 1, 32, len(b), at)
    at += len(b)
with open("icon.ico", "wb") as f:
    f.write(head + b"".join(blobs))
