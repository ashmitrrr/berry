"""Build per-frame PNGs for the cat (default) or penguin.

Use python scripts/build_cat_assets.py penguin for the bundled penguin sheet.

Hue-shifts the original art to raspberry/magenta while keeping:
  - Near-black outline pixels untouched (value < 0.18)
  - Shading/value intact (only hue is remapped)
  - Alpha channel preserved

Writes frames to src/berry/assets/<species>/<mood>/frame_NN.png
"""

import argparse
import colorsys
from pathlib import Path

from PIL import Image

RAW = Path(__file__).parent.parent / "raw-assets" / "Pet Cats Pack" / "Cat-1"
OUT = Path(__file__).parent.parent / "src" / "berry" / "assets"

# Target hue in degrees — raspberry/magenta sits around 330°
TARGET_HUE = 330 / 360.0
# Pixels with HSV value below this are treated as outline/shadow and kept black
OUTLINE_VALUE_THRESHOLD = 0.18
# Pixels with saturation below this are treated as white/grey and skipped
MIN_SATURATION = 0.08

SHEETS = [
    ("Cat-1-Idle.png",        10, "idle"),
    ("Cat-1-Stretching.png",  13, "happy"),
    ("Cat-1-Meow.png",         4, "hungry"),
    ("Cat-1-Sleeping1.png",    1, "sleeping"),
    ("Cat-1-Sleeping2.png",    1, "sleeping"),   # appended as frame 2
    ("Cat-1-Itch.png",         2, "alert"),
    ("Cat-1-Run.png",          8, "running"),
]

FRAME_W = 50
FRAME_H = 50


def recolor_pixel(r: int, g: int, b: int) -> tuple[int, int, int]:
    """Hue-shift one RGB pixel toward raspberry/magenta."""
    rf, gf, bf = r / 255.0, g / 255.0, b / 255.0
    _, s, v = colorsys.rgb_to_hsv(rf, gf, bf)

    if v < OUTLINE_VALUE_THRESHOLD:
        return r, g, b

    if s < MIN_SATURATION:
        return r, g, b

    nr, ng, nb = colorsys.hsv_to_rgb(TARGET_HUE, s, v)
    return int(nr * 255), int(ng * 255), int(nb * 255)


def recolor_image(img: Image.Image) -> Image.Image:
    img = img.convert("RGBA")
    pixels = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = pixels[x, y]
            if a == 0:
                continue
            nr, ng, nb = recolor_pixel(r, g, b)
            pixels[x, y] = (nr, ng, nb, a)
    return img


def slice_sheet(img: Image.Image, n_frames: int) -> list[Image.Image]:
    frames = []
    for i in range(n_frames):
        box = (i * FRAME_W, 0, (i + 1) * FRAME_W, FRAME_H)
        frames.append(img.crop(box))
    return frames


MENUBAR_PAD = 2   # transparent-free margin kept around the cropped content


def _union_bbox(frames: list[Image.Image]) -> tuple[int, int, int, int]:
    """Return the union of all non-transparent bounding boxes in frames."""
    bboxes = [f.getbbox() for f in frames]
    bboxes = [b for b in bboxes if b is not None]
    if not bboxes:
        return (0, 0, FRAME_W, FRAME_H)
    return (
        min(b[0] for b in bboxes),
        min(b[1] for b in bboxes),
        max(b[2] for b in bboxes),
        max(b[3] for b in bboxes),
    )


def cat_frames() -> dict[str, list[Image.Image]]:
    moods: dict[str, list[Image.Image]] = {}
    for filename, n_frames, mood in SHEETS:
        src = RAW / filename
        if not src.exists():
            print(f"  SKIP (not found): {src}")
            continue
        with Image.open(src) as sheet:
            moods.setdefault(mood, []).extend(slice_sheet(recolor_image(sheet), n_frames))
    return moods


def penguin_frames() -> dict[str, list[Image.Image]]:
    """Each row of the original penguin sheet is a four-frame loop."""
    moods = ("idle", "happy", "hungry", "sleeping", "alert", "running")
    with Image.open(Path(__file__).with_name("penguin.png")) as sheet:
        if sheet.size != (4 * FRAME_W, len(moods) * FRAME_H):
            raise ValueError("Expected four penguin frames per mood")
        return {
            mood: slice_sheet(sheet.crop((0, i * FRAME_H, sheet.width, (i + 1) * FRAME_H)), 4)
            for i, mood in enumerate(moods)
        }


def write_frames(folder: Path, frames: list[Image.Image]) -> None:
    """Use one crop for the whole mood so the icon doesn't jitter between frames."""
    folder.mkdir(parents=True, exist_ok=True)
    left, top, right, bottom = _union_bbox(frames)
    crop = (
        max(0, left - MENUBAR_PAD),
        max(0, top - MENUBAR_PAD),
        min(FRAME_W, right + MENUBAR_PAD),
        min(FRAME_H, bottom + MENUBAR_PAD),
    )
    for index, frame in enumerate(frames, start=1):
        name = f"frame_{index:02d}"
        frame.save(folder / f"{name}.png")
        cropped = frame.crop(crop)
        for size, suffix in [(20, "_menubar"), (40, "_menubar@2x")]:
            cropped.resize((size, size), Image.Resampling.NEAREST).save(
                folder / f"{name}{suffix}.png"
            )


def main() -> None:
    parser = argparse.ArgumentParser(description="Build berry sprites")
    parser.add_argument("species", nargs="?", choices=("cat", "penguin"), default="cat")
    species = parser.parse_args().species
    moods = cat_frames() if species == "cat" else penguin_frames()
    for mood, frames in moods.items():
        folder = OUT / species / mood
        write_frames(folder, frames)
        print(f"  wrote {len(frames)} frames to {folder}")


if __name__ == "__main__":
    main()
