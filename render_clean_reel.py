"""
Clean 50/50 Split-Screen Reel (1080x1920 @ 30fps) — Minimal, Zero Clutter
Top Half (0..960):     Zoomed-in ultra-clear colorful micro-dot Loki output
Bottom Half (960..1920): Clean plain dark editor with fast-typing Python code
Audio:                 Original synced Loki soundtrack
"""

import os
import re
import subprocess
import sys
import time
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE = r"C:\Users\acer\.gemini\antigravity\scratch\ascii-video"
CLIP_PATH = os.path.join(BASE, "clip_47_56.mp4")
OUT_REEL = os.path.join(BASE, "loki_clean_reel_9x16.mp4")
FONT_MONO = r"C:\Windows\Fonts\consola.ttf"
FONT_MONO_B = r"C:\Windows\Fonts\consolab.ttf"

W, H = 1080, 1920
HALF_H = 960
FPS = 30

# Zoomed top output: center-crop 864x672 from 1280x672 -> fits 1080x840 nicely (1.54x bigger than before!)
CROP_W = 864
VW, VH = 1080, 840
VY = (HALF_H - VH) // 2  # 60px clean top/bottom breathing inside top half
DOT_STEP = 4             # 270 x 210 = 56,700 crisp colorful tiny dots!

CODE_LINES = [
    "import cv2",
    "import numpy as np",
    "",
    'VIDEO = "loki_47_56.mp4"',
    "OUT_W, OUT_H, STEP = 1080, 840, 4",
    "",
    "def build_dot_mask(w, h, step=4):",
    "    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)",
    "    cy = (yy % step) + 0.5 - step * 0.5",
    "    cx = (xx % step) + 0.5 - step * 0.5",
    "    dist = np.sqrt(cx * cx + cy * cy)",
    "    rad = step * 0.43",
    "    return np.clip(rad + 0.5 - dist, 0.0, 1.0)[:, :, None]",
    "",
    "def enhance_frame(bgr):",
    "    bgr = bgr[24:696, 208:1072]",
    "    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)",
    "    l, a, b = cv2.split(lab)",
    "    clahe = cv2.createCLAHE(clipLimit=1.5, tileGridSize=(8, 8))",
    "    l_eq = clahe.apply(l)",
    "    l_mix = np.clip(0.38 * l_eq + 0.62 * l, 0, 255).astype(np.uint8)",
    "    blur = cv2.GaussianBlur(l_mix, (0, 0), 1.3)",
    "    sharp = np.clip(l_mix + 1.05 * (l_mix - blur), 0, 255)",
    "    merged = cv2.merge([sharp.astype(np.uint8), a, b])",
    "    hsv = cv2.cvtColor(cv2.cvtColor(merged, cv2.COLOR_LAB2BGR),",
    "                       cv2.COLOR_BGR2HSV).astype(np.float32)",
    "    hsv[:, :, 1] = np.clip(hsv[:, :, 1] * 1.28, 0, 255)",
    "    hsv[:, :, 2] = np.clip(hsv[:, :, 2] * 1.18 + 10, 0, 255)",
    "    return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)",
    "",
    "def render_dots(frame, mask, cols, rows):",
    "    vivid = enhance_frame(frame)",
    "    small = cv2.resize(vivid, (cols, rows), cv2.INTER_AREA)",
    "    tiled = np.repeat(np.repeat(small, STEP, 0), STEP, 1)",
    "    bg = np.array([[[5.0, 5.0, 6.0]]], dtype=np.float32)",
    "    return np.clip(bg + (tiled - bg) * mask, 0, 255).astype(np.uint8)",
    "",
    "cap = cv2.VideoCapture(VIDEO)",
    "mask = build_dot_mask(OUT_W, OUT_H, STEP)",
    "cols, rows = OUT_W // STEP, OUT_H // STEP",
    "",
    'win = "Loki Dots"',
    "cv2.namedWindow(win, cv2.WINDOW_NORMAL)",
    "while cap.isOpened():",
    "    ok, frame = cap.read()",
    "    if not ok:",
    "        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)",
    "        continue",
    "    dots = render_dots(frame, mask, cols, rows)",
    "    cv2.imshow(win, dots)",
    '    if cv2.waitKey(16) & 0xFF == ord("q"):',
    "        break",
    "cap.release()",
    "cv2.destroyAllWindows()",
]

BG_TOP = (4, 5, 6)
BG_BOT = (11, 14, 18)
DIVIDER = (34, 42, 52)

COL_COMMENT = (106, 153, 85)
COL_KEYWORD = (197, 134, 192)
COL_DEF = (86, 156, 214)
COL_STRING = (206, 145, 120)
COL_NUMBER = (181, 206, 168)
COL_FUNC = (220, 220, 170)
COL_MOD = (78, 201, 176)
COL_VAR = (156, 220, 254)
COL_PUNCT = (165, 178, 192)
COL_LINENO = (78, 92, 106)

KW_CTRL = {"import", "from", "as", "return", "if", "not", "while", "continue", "break", "and", "or", "in"}
KW_DEF = {"def", "class", "True", "False", "None"}
MODS = {"np", "cv2", "float32", "uint8"}

TOKEN_RE = re.compile(
    r'(#.*$)|("[^"]*"|\'[^\']*\')|(\b\d+(?:\.\d+)?\b)|(\b[A-Za-z_][A-Za-z0-9_]*\b)|([^\s\w])|(\s+)'
)


def tokenize_line(line):
    toks = []
    for m in TOKEN_RE.finditer(line):
        com, stri, num, ident, punct, ws = m.groups()
        if com:
            toks.append((com, COL_COMMENT))
        elif stri:
            toks.append((stri, COL_STRING))
        elif num:
            toks.append((num, COL_NUMBER))
        elif ident:
            if ident in KW_CTRL:
                toks.append((ident, COL_KEYWORD))
            elif ident in KW_DEF:
                toks.append((ident, COL_DEF))
            elif ident in MODS:
                toks.append((ident, COL_MOD))
            elif m.end() < len(line) and line[m.end()] == "(":
                toks.append((ident, COL_FUNC))
            else:
                toks.append((ident, COL_VAR))
        elif punct:
            toks.append((punct, COL_PUNCT))
        elif ws:
            toks.append((ws, COL_VAR))
    return toks


def build_dot_mask(w, h, step=DOT_STEP):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cy = (yy % step) + 0.5 - step * 0.5
    cx = (xx % step) + 0.5 - step * 0.5
    dist = np.sqrt(cx * cx + cy * cy)
    rad = step * 0.43
    return np.clip(rad + 0.5 - dist, 0.0, 1.0)[:, :, None]


def render_zoomed_dots(bgr, dot_mask, cols, rows):
    # Remove letterbox bars (y=24..696 -> 672px) and center-zoom (x=208..1072 -> 864px)
    if bgr.shape[0] == 720 and bgr.shape[1] == 1280:
        bgr = bgr[24:696, :, :]
    x0 = (bgr.shape[1] - CROP_W) // 2
    bgr = bgr[:, x0:x0 + CROP_W, :]

    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=1.5, tileGridSize=(8, 8))
    l_eq = clahe.apply(l)
    l_mix = np.clip(0.38 * l_eq.astype(np.float32) + 0.62 * l.astype(np.float32), 0, 255).astype(np.uint8)
    blur = cv2.GaussianBlur(l_mix, (0, 0), 1.3)
    sharp = np.clip(l_mix.astype(np.float32) + 1.05 * (l_mix.astype(np.float32) - blur.astype(np.float32)), 0, 255).astype(np.uint8)
    enhanced = cv2.cvtColor(cv2.merge([sharp, a, b]), cv2.COLOR_LAB2BGR)

    hsv = cv2.cvtColor(enhanced, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[:, :, 1] = np.clip(hsv[:, :, 1] * 1.30, 0, 255)
    hsv[:, :, 2] = np.clip(hsv[:, :, 2] * 1.20 + 12, 0, 255)
    rgb = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB)

    small = cv2.resize(rgb, (cols, rows), interpolation=cv2.INTER_AREA)
    tiled = np.repeat(np.repeat(small, DOT_STEP, axis=0), DOT_STEP, axis=1)
    if tiled.shape[0] < VH or tiled.shape[1] < VW:
        tiled = cv2.resize(tiled, (VW, VH), interpolation=cv2.INTER_NEAREST)
    bg = np.array([[[4.0, 5.0, 6.0]]], dtype=np.float32)
    return np.clip(bg + (tiled.astype(np.float32) - bg) * dot_mask, 0, 255).astype(np.uint8)


def main():
    t0 = time.time()
    dot_mask = build_dot_mask(VW, VH, DOT_STEP)
    cols, rows = VW // DOT_STEP, VH // DOT_STEP

    # Pre-render clean plain Python code bitmap once
    f_code = ImageFont.truetype(FONT_MONO_B, 25)
    f_lineno = ImageFont.truetype(FONT_MONO, 22)
    cw = f_code.getlength("M")
    line_h = 36
    pad_y = 26
    code_x0 = 72
    total_lines = len(CODE_LINES)
    visible_lines = max(10, (HALF_H - pad_y * 2) // line_h)

    full_h = max(HALF_H, total_lines * line_h + pad_y * 2 + 40)
    code_img = Image.new("RGB", (W, full_h), BG_BOT)
    draw = ImageDraw.Draw(code_img)

    stream = []
    for li, raw in enumerate(CODE_LINES):
        py = pad_y + li * line_h
        draw.text((20, py + 2), f"{li + 1:02d}", font=f_lineno, fill=COL_LINENO)
        cx = 0
        for txt, col in tokenize_line(raw):
            for ch in txt:
                stream.append((li, cx))
                draw.text((code_x0 + int(round(cx * cw)), py), ch, font=f_code, fill=col)
                cx += 1
        stream.append((li, cx))  # newline

    code_arr = np.asarray(code_img, dtype=np.uint8)
    total_chars = len(stream)

    cap = cv2.VideoCapture(CLIP_PATH)
    src_fps = cap.get(cv2.CAP_PROP_FPS) or 60.0
    total_src = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration = total_src / src_fps
    total_out = int(round(duration * FPS))

    print(f"Rendering Clean 50/50 Reel: {W}x{H} @ {FPS}fps ({cols}x{rows} dots = {cols*rows:,})...", flush=True)

    err_p = os.path.join(BASE, "ff_clean.err")
    err_f = open(err_p, "wb")
    proc = subprocess.Popen(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-f", "rawvideo",
            "-vcodec", "rawvideo",
            "-pix_fmt", "rgb24",
            "-s", f"{W}x{H}",
            "-r", str(FPS),
            "-i", "-",
            "-i", CLIP_PATH,
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "19",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "128k",
            "-shortest",
            "-movflags", "+faststart",
            OUT_REEL,
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=err_f,
    )

    out_map = {}
    for i in range(total_out):
        sidx = min(total_src - 1, int(round((i / FPS) * src_fps)))
        out_map.setdefault(sidx, []).append(i)

    done = 0
    src_idx = 0
    while done < total_out:
        ok, frame = cap.read()
        if not ok:
            break
        if src_idx in out_map:
            dots_img = render_zoomed_dots(frame, dot_mask, cols, rows)
            for out_i in out_map[src_idx]:
                canvas = np.empty((H, W, 3), dtype=np.uint8)
                canvas[:HALF_H, :] = BG_TOP
                canvas[VY:VY + VH, :] = dots_img
                canvas[HALF_H - 1:HALF_H + 1, :] = DIVIDER

                prog = min(1.0, out_i / max(1, total_out - 15))
                typed_n = min(total_chars, max(1, int(round(total_chars * prog))))
                cur_li, cur_col = stream[typed_n - 1]

                scroll_line = max(0, cur_li - (visible_lines - 4))
                scroll_y = min(max(0, full_h - HALF_H), scroll_line * line_h)

                view = code_arr[scroll_y:scroll_y + HALF_H, :].copy()
                local_y = pad_y + cur_li * line_h - scroll_y
                local_x = code_x0 + int(round((cur_col + 1) * cw))

                # Hide untyped lines below & right of cursor
                if local_y + line_h < HALF_H:
                    view[max(0, local_y + line_h):, :] = BG_BOT
                if 0 <= local_y < HALF_H and local_x < W:
                    view[max(0, local_y):min(HALF_H, local_y + line_h), max(0, local_x):] = BG_BOT

                # Active line faint highlight + blinking cursor
                if 0 <= local_y < HALF_H - line_h:
                    band = view[local_y:local_y + line_h, :].astype(np.float32)
                    view[local_y:local_y + line_h, :] = np.clip(band + 8.0, 0, 255).astype(np.uint8)

                if (out_i // 5) % 2 == 0 or prog < 1.0:
                    cx0 = max(code_x0, min(W - 14, local_x))
                    cy0 = max(0, min(HALF_H - line_h, local_y + 4))
                    view[cy0:cy0 + line_h - 8, cx0:cx0 + 10] = (230, 240, 248)

                canvas[HALF_H:, :] = view
                proc.stdin.write(canvas.tobytes())
                done += 1
                if done % 45 == 0 or done == total_out:
                    print(f"  Rendered {done}/{total_out} frames ({time.time() - t0:.1f}s)", flush=True)
        src_idx += 1

    cap.release()
    proc.stdin.close()
    rc = proc.wait()
    err_f.close()
    if rc != 0:
        with open(err_p, "r", encoding="utf-8", errors="ignore") as ef:
            print(f"FFmpeg failed ({rc}):\n{ef.read()[-1000:]}", flush=True)
        sys.exit(rc)
    try:
        os.remove(err_p)
    except OSError:
        pass
    print(f"CLEAN 50/50 REEL READY: {OUT_REEL} ({os.path.getsize(OUT_REEL) / (1024 * 1024):.2f} MB) in {time.time() - t0:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
