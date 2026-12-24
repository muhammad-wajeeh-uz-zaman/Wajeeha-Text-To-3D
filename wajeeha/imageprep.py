"""Image preprocessing exactly as the Dust model card prescribes:
flatten transparency on white, width x height <= 512^2, both sides multiples of 32."""
import base64
import io

from PIL import Image, ImageOps

MAX_AREA = 512 * 512


def fit(path) -> Image.Image:
    img = Image.open(path)
    try:
        img = ImageOps.exif_transpose(img)          # phone photos: honour the rotation flag
    except Exception:
        pass
    rgba = img.convert("RGBA")
    image = Image.new("RGB", rgba.size, "white")
    image.paste(rgba, mask=rgba.getchannel("A"))
    w, h = image.size
    size = (max(32, round(w / 32) * 32), max(32, round(h / 32) * 32))
    if size[0] * size[1] > MAX_AREA:
        beta = (w * h / MAX_AREA) ** 0.5
        size = (max(32, int(w / beta / 32) * 32), max(32, int(h / beta / 32) * 32))
    return image.resize(size, Image.Resampling.LANCZOS)


def to_data_url(img: Image.Image) -> str:
    buf = io.BytesIO()
    img.save(buf, format="PNG")                     # lossless
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
