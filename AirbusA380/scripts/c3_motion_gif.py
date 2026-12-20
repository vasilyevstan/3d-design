"""Assemble the rear-gear-on-the-stand animation frames rendered by c3_gear_scene.py into a looping GIF.

    python c3_motion_gif.py SCENE_DIR OUT.gif"""
import sys
from pathlib import Path

from PIL import Image


def gif(scene, out, step=4, fps=24):
    frames = sorted((scene/"motion-frames").glob("*.png"))
    if not frames:
        raise ValueError(("no motion frames", scene))
    imgs = [Image.open(f).convert("RGB") for f in frames]
    pal = imgs[len(imgs)//2].quantize(colors=128, method=Image.Quantize.MEDIANCUT)
    seq = [im.quantize(palette=pal, dither=Image.Dither.NONE) for im in imgs]
    seq[0].save(out, save_all=True, append_images=seq[1:], duration=round(1000*step/fps), loop=0, optimize=True)
    print("GIF", out, len(seq), "frames", round(out.stat().st_size/1e6, 2), "MB", flush=True)


if __name__ == "__main__":
    gif(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
