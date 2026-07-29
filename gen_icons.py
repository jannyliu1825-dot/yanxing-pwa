#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_icons.py
------------
為「鹽行居」PWA 產生 icons/ 資料夾內所需的所有圖示檔案。

用法：
    python3 gen_icons.py

需求套件：
    pip install pillow

輸出：
    icons/icon-72x72.png
    icons/icon-96x96.png
    icons/icon-128x128.png
    icons/icon-144x144.png
    icons/icon-152x152.png
    icons/icon-180x180.png   (Apple Touch Icon)
    icons/icon-192x192.png
    icons/icon-384x384.png
    icons/icon-512x512.png
    icons/icon-maskable-192x192.png
    icons/icon-maskable-512x512.png
    icons/favicon.ico       (16/32/48 多尺寸)
"""

from PIL import Image, ImageDraw, ImageFont
import os

# ---------------------------------------------------------
# 基本設定
# ---------------------------------------------------------
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons")
CANVAS = 1024  # 高解析度基準畫布，之後再縮放到各尺寸，畫面較銳利

# 品牌色（與網站 Tailwind primary 色票一致）
COLOR_BG_TOP = (13, 148, 136, 255)     # primary-600 #0d9488
COLOR_BG_BOTTOM = (15, 118, 110, 255)  # primary-700 #0f766e
COLOR_ICON = (255, 255, 255, 255)      # 白色圖示
COLOR_ACCENT = (204, 251, 241, 255)    # primary-100 淡色點綴（煙囪窗戶）

# 一般 icon 尺寸（含圓角背景，適合大多數平台）
STANDARD_SIZES = [72, 96, 128, 144, 152, 180, 192, 384, 512]
# maskable icon 尺寸（Android 自適應圖示，需保留安全區）
MASKABLE_SIZES = [192, 512]


def vertical_gradient(size, top_color, bottom_color):
    """建立由上到下的漸層背景圖層"""
    base = Image.new("RGBA", (size, size), top_color)
    top = Image.new("RGBA", (size, size), top_color)
    bottom = Image.new("RGBA", (size, size), bottom_color)
    mask = Image.new("L", (size, size))
    mask_data = []
    for y in range(size):
        mask_data.extend([int(255 * (y / size))] * size)
    mask.putdata(mask_data)
    base.paste(bottom, (0, 0), mask)
    return base


def rounded_mask(size, radius_ratio=0.22):
    """建立圓角矩形遮罩，讓圖示呈現 iOS/Android 常見的圓角風格"""
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    radius = int(size * radius_ratio)
    draw.rounded_rectangle([(0, 0), (size - 1, size - 1)], radius=radius, fill=255)
    return mask


def draw_house_glyph(draw, size, color=COLOR_ICON, accent=COLOR_ACCENT, scale=1.0, offset=(0, 0)):
    """
    在畫布中央繪製一個簡化的「小屋 + 煙囪」圖示，
    呼應網站上使用的 fa-house-chimney-window 意象，
    同時代表「居」的意象，適合作為租屋品牌 icon。
    """
    cx, cy = size / 2 + offset[0], size / 2 + offset[1]
    unit = size * 0.34 * scale  # 基本比例單位

    # 屋頂（三角形）
    roof_half_w = unit * 1.15
    roof_top = (cx, cy - unit * 1.55)
    roof_left = (cx - roof_half_w, cy - unit * 0.35)
    roof_right = (cx + roof_half_w, cy - unit * 0.35)
    draw.polygon([roof_top, roof_left, roof_right], fill=color)

    # 煙囪（在屋頂左後方的小方塊）
    chim_w = unit * 0.28
    chim_h = unit * 0.65
    chim_x = cx + roof_half_w * 0.35
    chim_y_top = cy - unit * 1.35
    draw.rectangle(
        [chim_x, chim_y_top, chim_x + chim_w, chim_y_top + chim_h],
        fill=color,
    )

    # 屋身（矩形）
    body_half_w = unit * 0.95
    body_top = cy - unit * 0.38
    body_bottom = cy + unit * 1.05
    draw.rectangle(
        [cx - body_half_w, body_top, cx + body_half_w, body_bottom],
        fill=color,
    )

    # 窗戶（圓角方形，使用點綴色，呼應「window」意象）
    win_size = unit * 0.62
    win_top = body_top + unit * 0.18
    draw.rounded_rectangle(
        [cx - win_size / 2, win_top, cx + win_size / 2, win_top + win_size],
        radius=win_size * 0.18,
        fill=accent,
    )
    # 窗戶十字分割線
    line_w = max(2, int(size * 0.006))
    draw.line(
        [(cx, win_top), (cx, win_top + win_size)], fill=color, width=line_w
    )
    draw.line(
        [(cx - win_size / 2, win_top + win_size / 2), (cx + win_size / 2, win_top + win_size / 2)],
        fill=color,
        width=line_w,
    )


def build_base_icon(size, maskable=False):
    """
    建立單一尺寸的完整 icon 圖層。
    maskable=True 時，圖形內容會縮小並置中，四周留出安全邊界，
    背景以滿版正方形呈現（不做圓角，交由系統依裝置形狀裁切）。
    """
    bg = vertical_gradient(size, COLOR_BG_TOP, COLOR_BG_BOTTOM)

    if not maskable:
        mask = rounded_mask(size)
        rounded = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        rounded.paste(bg, (0, 0), mask)
        icon = rounded
        glyph_scale = 1.0
    else:
        icon = bg
        # maskable icon 建議把主要圖案縮到約 80% 安全區內
        glyph_scale = 0.72

    draw = ImageDraw.Draw(icon)
    draw_house_glyph(draw, size, scale=glyph_scale)
    return icon


def save_png(img, path):
    img.save(path, format="PNG")
    print(f"  已產生：{path}")


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    print(f"輸出資料夾：{OUTPUT_DIR}\n")

    # 先在高解析度畫布上畫好一般版與 maskable 版本，再依比例縮放，畫質較佳
    base_normal = build_base_icon(CANVAS, maskable=False)
    base_maskable = build_base_icon(CANVAS, maskable=True)

    print("產生標準圖示：")
    for size in STANDARD_SIZES:
        resized = base_normal.resize((size, size), Image.LANCZOS)
        save_png(resized, os.path.join(OUTPUT_DIR, f"icon-{size}x{size}.png"))

    print("\n產生 maskable（Android 自適應）圖示：")
    for size in MASKABLE_SIZES:
        resized = base_maskable.resize((size, size), Image.LANCZOS)
        save_png(resized, os.path.join(OUTPUT_DIR, f"icon-maskable-{size}x{size}.png"))

    print("\n產生 favicon.ico：")
    favicon_sizes = [16, 32, 48]
    favicon_images = [base_normal.resize((s, s), Image.LANCZOS) for s in favicon_sizes]
    favicon_path = os.path.join(OUTPUT_DIR, "favicon.ico")
    favicon_images[0].save(
        favicon_path,
        format="ICO",
        sizes=[(s, s) for s in favicon_sizes],
        append_images=favicon_images[1:],
    )
    print(f"  已產生：{favicon_path}")

    print("\n全部圖示產生完成！")


if __name__ == "__main__":
    main()
