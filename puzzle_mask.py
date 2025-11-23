# realistic_puzzle_masks_10.py
from PIL import Image, ImageDraw
import os

SIZE = 72  # final mask size (72x72)

def make_piece(size=SIZE, config=("tab", "indent", "none", "indent")):
    """
    config = (top, right, bottom, left)
    values: "tab", "indent", "none"
    Returns L-mode mask.
    """
    w = h = size
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)

    # --- main body (big rounded rectangle) ---
    body_w = int(size * 0.6)
    body_h = int(size * 0.6)
    body_left = (w - body_w) // 2
    body_top  = (h - body_h) // 2
    body_right = body_left + body_w
    body_bottom = body_top + body_h
    corner_r = int(size * 0.10)

    d.rounded_rectangle(
        (body_left, body_top, body_right, body_bottom),
        radius=corner_r,
        fill=255
    )

    # --- tab / indent geometry (knob + short neck) ---
    knob_r = int(size * 0.10)   # bulb radius (slightly smaller)
    neck_w = int(size * 0.22)   # neck width
    neck_h = int(size * 0.06)   # short neck height

    cx = w // 2
    cy = h // 2

    def draw_feature(side, mode):
        """
        Draws one side:
        mode = "tab"   -> outward (fill=255)
        mode = "indent"-> inward (fill=0)
        mode = "none"  -> flat, do nothing
        """
        if mode == "none":
            return

        fill = 255 if mode == "tab" else 0

        if side == "top":
            neck_box = (
                cx - neck_w // 2,
                body_top - neck_h,
                cx + neck_w // 2,
                body_top
            )
            bulb_cx, bulb_cy = cx, body_top - neck_h // 2

        elif side == "bottom":
            neck_box = (
                cx - neck_w // 2,
                body_bottom,
                cx + neck_w // 2,
                body_bottom + neck_h
            )
            bulb_cx, bulb_cy = cx, body_bottom + neck_h // 2

        elif side == "left":
            neck_box = (
                body_left - neck_h,
                cy - neck_w // 2,
                body_left,
                cy + neck_w // 2
            )
            bulb_cx, bulb_cy = body_left - neck_h // 2, cy

        else:  # right
            neck_box = (
                body_right,
                cy - neck_w // 2,
                body_right + neck_h,
                cy + neck_w // 2
            )
            bulb_cx, bulb_cy = body_right + neck_h // 2, cy

        # neck
        d.rectangle(neck_box, fill=fill)

        # bulb (circle)
        bulb_box = (
            bulb_cx - knob_r,
            bulb_cy - knob_r,
            bulb_cx + knob_r,
            bulb_cy + knob_r
        )
        d.ellipse(bulb_box, fill=fill)

    top, right, bottom, left = config
    draw_feature("top", top)
    draw_feature("right", right)
    draw_feature("bottom", bottom)
    draw_feature("left", left)

    return mask


if __name__ == "__main__":
    os.makedirs("masks", exist_ok=True)

    # 10 varied configurations: (top, right, bottom, left)
    configs = [
        ("tab",   "indent", "none",  "indent"),
        ("tab",   "none",   "indent","none"),
        ("none",  "tab",    "indent","indent"),
        ("indent","tab",    "none",  "indent"),
        ("tab",   "none",   "none",  "indent"),
        ("none",  "indent", "tab",   "none"),
        ("tab",   "indent", "tab",   "none"),
        ("indent","none",   "tab",   "indent"),
        ("tab",   "tab",    "indent","none"),
        ("none",  "tab",    "tab",   "indent"),
    ]

    for i, cfg in enumerate(configs):
        m = make_piece(SIZE, cfg)
        path = f"masks/puzzle_mask_{i:02d}.png"
        m.save(path)
        print("Saved", path, "config =", cfg)