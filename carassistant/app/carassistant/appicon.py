"""App and per-vehicle icons: upload your own, automatic sizes for favicon, home screen and web-app manifest.

The icon of the app itself cannot be changed - only the colours of its frame follow the design. A car has an icon of its own (``<files>/icons/v<id>.png``,
your logo or photo), put into the same frame. Sizes are generated on demand and cached.
"""

from __future__ import annotations

import functools
import io
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageOps, UnidentifiedImageError

from . import config

SIZES = (32, 48, 64, 96, 128, 180, 192, 256, 512)
MAX_BYTES = 5 * 1024 * 1024
STATIC = Path(__file__).parent / "static"
DEFAULT = STATIC / "appicon-default.png"  # the tile with rounded corners (transparent outside)
DEFAULT_FULL = STATIC / "appicon-full.png"  # a full square: iOS rounds the home-screen icon itself and paints anything transparent black
DEFAULT_MASKABLE = STATIC / "appicon-maskable.png"  # the whole tile inside the safe zone: Android may cut a circle or a squircle out of it
SCENE_LINES = (
    STATIC / "appicon-lines.png"
)  # the glows and lines of the logo as one channel: how strong they are at each point (tools/make_appicon.py)
SCENE_CAR = STATIC / "appicon-car.png"  # the car alone, transparent around it
SCENE_TILE = (23, 26, 33, 255)  # the dark of the tile of the logo
BACKGROUND = (13, 16, 22, 255)
FRAME_FROM = (226, 0, 26)  # the coloured frame of the real icon: red at the top left, green at the bottom right (the classic design)
FRAME_TO = (74, 222, 128)
CLASSIC = (FRAME_FROM, FRAME_TO)
FRAME_VERSION = "f6"  # part of the cache name: a new look of the frame makes new files
# The corner iOS cuts from a home-screen icon (since iOS 26): Apple's continuous ("squircle") corner. Apple publishes no figure; this share of the side was
# measured on a phone (2026-12). Older systems cut less there (0.2237), so their frame is wider in the corners.
IOS_CORNER = 0.26
_CORNER = (  # that corner in units of its radius, from the edge at the top round to the edge at the side: (start, control, control, end) of each curve
    ((1.52866483, 0.0), (1.08849323, 0.0), (0.86840689, 0.0), (0.66993427, 0.06549600)),
    ((0.63149399, 0.07491100), (0.37282392, 0.16905899), (0.16905899, 0.37282392), (0.07491100, 0.63149399)),
    ((0.06549600, 0.66993427), (0.0, 0.86840689), (0.0, 1.08849323), (0.0, 1.52866483)),
)


class IconError(ValueError):
    """Raised for files that are not a usable image."""


def _folder() -> Path:
    folder = config.files_dir() / "icons"
    (folder / "cache").mkdir(parents=True, exist_ok=True)
    return folder


def custom_path(vid: int) -> Path:
    return _folder() / f"v{int(vid)}.png"


def source(vid: int | None) -> Path:
    """The car's own icon, or the built-in one (the app itself has no icon of your own)."""
    if vid is not None and custom_path(vid).is_file():
        return custom_path(vid)
    return DEFAULT


def has_custom(vid: int | None) -> bool:
    return vid is not None and custom_path(vid).is_file()


def frame_colours(vid: int | None, conn=None) -> tuple[tuple[int, int, int], tuple[int, int, int]]:
    """The colours of the frame: red to green in the classic design, otherwise the colour of the design and its partner (a car with a design of its
    own wears that one). ``conn``: a connection the caller has open already (every new one costs a good millisecond on every page)."""
    import contextlib

    from . import db, themes

    with contextlib.nullcontext(conn) if conn is not None else db.tx() as use:
        own = None
        if vid is not None:
            row = use.execute("SELECT theme FROM vehicles WHERE id = ?", (vid,)).fetchone()
            own = row["theme"] if row else None
        theme = own if own in themes.available() else themes.current(use)
        accent = db.get_setting(use, themes.ACCENT_SETTING, "")
    return themes.frame_colours(accent) if themes.is_custom(theme) else CLASSIC


def themed(vid: int | None) -> bool:
    """The frame has colours other than the classic ones."""
    return frame_colours(vid) != CLASSIC


def _colour_key(colours) -> str:
    return "".join(f"{r:02x}{g:02x}{b:02x}" for r, g, b in colours)


def revision(vid: int | None, colours=None) -> int:
    """Changes whenever the icon changes (used as cache buster). The built-in icon changes with the installed version and with the look of the frame:
    a phone and every cache in between must fetch it again after an update, whatever the date of the file in the image says."""
    import zlib

    path = source(vid)
    colours = colours if colours is not None else frame_colours(vid)  # (a caller that has them already saves a connection to the database)
    if path == DEFAULT:
        return zlib.crc32((config.app_version() + FRAME_VERSION + _colour_key(colours)).encode())
    try:
        return (
            int(path.stat().st_mtime) + zlib.crc32((FRAME_VERSION + _colour_key(colours)).encode()) % 1000
        )  # a new frame look or colour is fetched again
    except OSError:
        return 0


def save_custom(data: bytes, vid: int | None) -> None:
    if len(data) > MAX_BYTES:
        raise IconError("err.file_big")
    try:
        with Image.open(io.BytesIO(data)) as probe:
            if probe.format not in ("PNG", "JPEG", "WEBP", "GIF", "BMP", "TIFF"):
                raise IconError("err.file_type")
            probe.load()
            image = ImageOps.exif_transpose(probe).convert("RGBA")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise IconError("err.file_type") from exc
    # centred and cut to a full square (the picture fills the whole icon)
    side = min(image.size)
    image = ImageOps.fit(image, (side, side), Image.LANCZOS)
    if side > 1024:
        image = image.resize((1024, 1024), Image.LANCZOS)
    path = custom_path(vid)
    image.save(path, "PNG", optimize=True)  # re-encoded: no metadata, no foreign payload
    clear_cache()


def reset(vid: int | None) -> None:
    custom_path(vid).unlink(missing_ok=True)
    clear_cache()


def clear_cache() -> None:
    for old in (_folder() / "cache").glob("*.png"):
        old.unlink(missing_ok=True)


def favicon_ico(vid: int | None = None) -> bytes:
    """A multi-size favicon.ico (16/32/48) for browsers that ask for /favicon.ico."""
    big = Image.open(variant(vid, 64)).convert("RGBA")
    buf = io.BytesIO()
    big.save(buf, "ICO", sizes=[(16, 16), (32, 32), (48, 48)])
    return buf.getvalue()


def logo_stops(colours) -> tuple[tuple[int, int, int], ...]:
    """The three colours the lines of the logo run through, left to right: red, yellow, green in the classic design, else the design's colour a little lighter,
    the middle of the two and its partner (the About page and the icon draw the same)."""
    if colours == CLASSIC:
        return (255, 45, 70), (255, 209, 102), (74, 222, 128)
    first, second = colours
    light = tuple(min(255, int(v + (255 - v) * 0.2)) for v in first)
    return light, tuple((a + b) // 2 for a, b in zip(first, second, strict=True)), tuple(second)


def scene_inside(colours=CLASSIC) -> Image.Image:
    """The inside of the built-in icon: the car in front of the lines of the logo, which run in the colours of the design. Cut to what the frame leaves free."""
    with Image.open(SCENE_LINES) as lines, Image.open(SCENE_CAR) as car:
        side = lines.width
        left, middle, right = logo_stops(colours)
        row = Image.new("RGB", (512, 1))
        for x in range(512):
            t = min(max((x - 24) / 464, 0.0), 1.0) * 2  # (the lines of the logo run from 24 to 488 of 512)
            a, b, u = (left, middle, t) if t < 1 else (middle, right, t - 1)
            row.putpixel((x, 0), tuple(round(a[k] + (b[k] - a[k]) * u) for k in range(3)))
        layer = row.resize((side, side), Image.BILINEAR).convert("RGBA")
        layer.putalpha(lines.convert("L"))
        out = Image.new("RGBA", (side, side), SCENE_TILE)
        out.alpha_composite(layer)
        out.alpha_composite(car.convert("RGBA"))
    edge = round(side * 0.047)
    return out.crop((edge, edge, side - edge, side - edge))


def ios_mask(side: int, radius: float, inset: float = 0.0) -> Image.Image:
    """A square of ``side`` px with the corners of an iPhone icon of this corner radius: white inside, black outside. ``inset``: the same shape moved inwards by
    that much everywhere (the inside of a frame that is equally wide all round)."""
    corner = []  # (distance from the right edge, distance from the top) of the top right corner, both as they grow
    for p0, p1, p2, p3 in _CORNER:
        for i in range(33):
            t = i / 32
            a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t**3
            corner.append(tuple(radius * (a * p0[k] + b * p1[k] + c * p2[k] + d * p3[k]) for k in (0, 1)))
    points = [(side - x, y) for x, y in corner]  # top right, then clockwise: the same corner mirrored
    points += [(side - x, side - y) for x, y in reversed(corner)]
    points += [(x, side - y) for x, y in corner]
    points += [(x, y) for x, y in reversed(corner)]
    if inset:  # every point goes inwards at a right angle to the line (the points run clockwise)
        ring = [p for i, p in enumerate(points) if math.dist(p, points[i - 1]) > 1e-6]
        points = []
        for i, (x, y) in enumerate(ring):
            (ax, ay), (bx, by) = ring[i - 1], ring[(i + 1) % len(ring)]
            length = math.hypot(bx - ax, by - ay)
            points.append((x - (by - ay) / length * inset, y + (bx - ax) / length * inset))
    mask = Image.new("L", (side, side), 0)
    ImageDraw.Draw(mask).polygon(points, fill=255)
    return mask


def framed(picture: Image.Image, side: int = 1024, colours=CLASSIC, square: bool = False) -> Image.Image:
    """Your picture inside the coloured frame of the real icon: a dark tile with rounded corners, a red-to-green edge and the picture inside it.

    Drawn at twice the size and scaled down, so the edges are smooth. Transparent outside the tile (the corners). ``square``: the home-screen icon of the iPhone - the
    frame fills the whole square and the phone cuts the corners itself (``IOS_CORNER``); the edge of the picture inside runs parallel to that cut, so the frame is
    one thickness all round, in the curves too.
    """
    big = side * 2
    # the tile goes to the edge; the edge is as thick as a stroke of the name beside it
    margin, edge, radius = 0, round(big * 0.045), round(big * 0.22)
    box = (margin, margin, big - margin, big - margin)
    inner = (box[0] + edge, box[1] + edge, box[2] - edge, box[3] - edge)
    across = Image.linear_gradient("L").resize((big, big)).rotate(90)  # 0 at the left .. 255 at the right
    down = Image.linear_gradient("L").resize((big, big))  # 0 at the top .. 255 at the bottom
    ramp = ImageChops.add(across, down, scale=2)  # diagonal: red at the top left, green at the bottom right, as in the real icon
    gradient = Image.composite(Image.new("RGB", (big, big), colours[1]), Image.new("RGB", (big, big), colours[0]), ramp)
    mask_outer = Image.new("L", (big, big), 0)
    ImageDraw.Draw(mask_outer).rounded_rectangle(box, radius=0 if square else radius, fill=255)
    tile = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    tile.paste(gradient, (0, 0), mask_outer)
    inner_side = inner[2] - inner[0]
    cover = ImageOps.fit(picture.convert("RGBA"), (inner_side, inner_side), Image.LANCZOS)
    dark = Image.new("RGBA", (inner_side, inner_side), BACKGROUND)
    dark.alpha_composite(cover)  # a transparent picture sits on the dark of the app
    if square:
        mask_inner = ios_mask(big, big * IOS_CORNER, inset=edge).crop(inner)
    else:
        mask_inner = Image.new("L", (inner_side, inner_side), 0)
        ImageDraw.Draw(mask_inner).rounded_rectangle((0, 0, inner_side - 1, inner_side - 1), radius=max(radius - edge, 1), fill=255)
    tile.paste(dark, (inner[0], inner[1]), mask_inner)
    return tile.resize((side, side), Image.LANCZOS)


@functools.lru_cache(maxsize=8)
def _framed_master(path: str, stamp: int, colours, square: bool = False) -> Image.Image:
    """The framed picture at full size, made once per picture and colours (the sizes are cut from it). The built-in icon is drawn new from its parts:
    the car and the lines of the logo, the lines and the frame in the colours of the design."""
    if path == str(DEFAULT):
        return framed(scene_inside(colours), colours=colours, square=square)
    with Image.open(path) as image:
        picture = image.convert("RGBA")
    return framed(picture, colours=colours, square=square)


def variant(vid: int | None, size: int, kind: str = "any") -> Path:
    """Path of the icon scaled to ``size`` px (cached). ``kind``: "any" (the tile; 180 px for the iPhone is a full square) or "maskable" (Android)."""
    if size not in SIZES or kind not in ("any", "maskable"):
        raise KeyError(size)
    src = source(vid)
    colours = frame_colours(vid)
    original = src == DEFAULT and colours == CLASSIC  # the classic design: the icon exactly as drawn
    if original:
        art = DEFAULT_MASKABLE if kind == "maskable" else DEFAULT_FULL if size == 180 else DEFAULT
        tag = "d" + art.stem.removeprefix("appicon")
        stamp = int(art.stat().st_mtime)
    else:
        art, tag, stamp = src, f"{src.stem}-{FRAME_VERSION}-{_colour_key(colours)}", int(src.stat().st_mtime)
    target = _folder() / "cache" / f"{tag}-{kind}-{size}-{stamp}.png"
    if not target.is_file():
        with Image.open(art) as image:
            icon = image.convert("RGBA")
            if not original:
                icon = _framed_master(
                    str(art), stamp, colours, size == 180 and kind == "any"
                ).copy()  # the frame in the colours of the design (the iPhone icon: a full square, the phone rounds it)
            if not original and kind == "maskable":  # in the safe zone, on the page colour
                inner = icon.resize((round(size * 0.78),) * 2, Image.LANCZOS)
                canvas = Image.new("RGBA", (size, size), BACKGROUND)
                canvas.alpha_composite(inner, ((size - inner.width) // 2,) * 2)
                icon = canvas
            icon = icon.resize((size, size), Image.LANCZOS)
        if size == 180 and kind == "any":
            flat = Image.new("RGBA", icon.size, BACKGROUND)
            flat.alpha_composite(icon)
            icon = flat.convert("RGB")  # iOS paints transparency black: the home-screen icon has no alpha channel at all
        icon.save(target, "PNG", optimize=True)
    return target
