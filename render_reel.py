"""
Viral 9:16 Instagram Reel / YouTube Shorts Generator (1080x1920 @ 30fps)
Top:    Ultra-clear colorful micro-dot Loki output (00:47 - 00:56)
Bottom: Fast syntax-highlighted VS Code Python code typing out live!
Audio:  Original synced Loki soundtrack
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
OUT_REEL = os.path.join(BASE, "loki_viral_reel_9x16.mp4")

FONT_MONO = r"C:\Windows\Fonts\consola.ttf"
FONT_MONO_B = r"C:\Windows\Fonts\consolab.ttf"
FONT_SANS_B = r"C:\Windows\Fonts\segoeuib.ttf"
FONT_SANS = r"C:\Windows\Fonts\segoeui.ttf"

W, H = 1080, 1920
FPS = 30

# Top video box (exact 1280:672 aspect ratio inside 1040px width!)
VX, VY, VW, VH = 20, 134, 1040, 546
DOT_STEP = 4  # 260 x 136 = 35,360 ultra-clear colorful tiny dots!

# Bottom VS Code typing editor box
EX, EY, EW, EH = 20, 822, 1040, 1018
E_BAR_H = 52
E_PAD_X = 24
E_PAD_Y = 20

# Real Python code snippet that types out smoothly at high speed across the 9 seconds
CODE_LINES = [
    "# Loki: Holding The Multiverse — Live Micro-Dot Engine",
    "import cv2, numpy as np, time",
    "",
    'VIDEO = "loki_47_56.mp4"',
    "OUT_W, OUT_H, STEP = 1040, 546, 4  # 35,360 dots/frame",
    "",
    "def build_dot_mask(w, h, step=4):",
    "    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)",
    "    cy = (yy % step) + 0.5 - step * 0.5",
    "    cx = (xx % step) + 0.5 - step * 0.5",
    "    dist = np.sqrt(cx * cx + cy * cy)",
    "    rad = step * 0.43",
    "    return np.clip(rad + 0.5 - dist, 0.0, 1.0)[:, :, None]",
    "",
    "def enhance_face_and_color(bgr):",
    "    bgr = bgr[24:696, :, :]  # crop letterbox",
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
    "    vivid = enhance_face_and_color(frame)",
    "    small = cv2.resize(vivid, (cols, rows), cv2.INTER_AREA)",
    "    tiled = np.repeat(np.repeat(small, STEP, 0), STEP, 1)",
    "    bg = np.array([[[6.0, 5.0, 4.0]]], dtype=np.float32)",
    "    return np.clip(bg + (tiled - bg) * mask, 0, 255).astype(np.uint8)",
    "",
    "# Live playback loop — 00:47 to 00:56",
    "cap = cv2.VideoCapture(VIDEO)",
    "mask = build_dot_mask(OUT_W, OUT_H, STEP)",
    "cols, rows = OUT_W // STEP, OUT_H // STEP",
    "",
    'win = "LOKI // GOD OF MULTIVERSE"',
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

# VS Code Dark+ palette
COL_BG = (11, 14, 18)
COL_COMMENT = (106, 153, 85)
COL_KEYWORD = (197, 134, 192)
COL_DEF = (86, 156, 214)
COL_STRING = (206, 145, 120)
COL_NUMBER = (181, 206, 168)
COL_FUNC = (220, 220, 170)
COL_DEFAULT = (212, 220, 228)
COL_PUNCT = (160, 175, 190)
COL_LINENO = (86, 102, 114)

KW_CONTROL = {"import", "from", "as", "return", "if", "not", "while", "continue", "break", "and", "or", "in"}
KW_DEF = {"def", "class", "True", "False", "None"}
BUILTIN_FN = {"np", "cv2", "print", "float32", "uint8", "int"}

TOKEN_RE = re.compile(
    r'(#.*$)|("[^"]*"|\'[^\']*\')|(\b\d+(?:\.\d+)?\b)|(\b[A-Za-z_][A-Za-z0-9_]*\b)|([^\s\w])|(\s+)'
)


def tokenize_line(line):
    tokens = []
    for m in TOKEN_RE.finditer(line):
        com, stri, num, ident, punct, ws = m.groups()
        if com:
            tokens.append((com, COL_COMMENT))
        elif stri:
            tokens.append((stri, COL_STRING))
        elif num:
            tokens.append((num, COL_NUMBER))
        elif ident:
            if ident in KW_CONTROL:
                tokens.append((ident, COL_KEYWORD))
            elif ident in KW_DEF:
                tokens.append((ident, COL_DEF))
            elif ident in BUILTIN_FN:
                tokens.append((ident, (78, 201, 176)))
            else:
                # Check if next char is '(' -> function call color
                end = m.end()
                if end < len(line) and line[end] == "(":
                    tokens.append((ident, COL_FUNC))
                else:
                    tokens.append((ident, (156, 220, 254)))
        elif punct:
            tokens.append((punct, COL_PUNCT))
        elif ws:
            tokens.append((ws, COL_DEFAULT))
    return tokens


def build_base_background():
    # Deep obsidian gradient with subtle emerald + gold top glow
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    base = np.zeros((H, W, 3), dtype=np.float32)
    base[:, :, 0] = 6.0
    base[:, :, 1] = 8.0
    base[:, :, 2] = 11.0

    # Subtle gold halo behind top video
    d_gold = ((xx - W * 0.5) / 560.0) ** 2 + ((yy - 400.0) / 380.0) ** 2
    glow_g = np.exp(-d_gold * 1.4)
    base[:, :, 0] += glow_g * 28.0
    base[:, :, 1] += glow_g * 19.0
    base[:, :, 2] += glow_g * 5.0

    # Subtle emerald glow near bottom code editor
    d_em = ((xx - W * 0.5) / 620.0) ** 2 + ((yy - 1350.0) / 520.0) ** 2
    glow_e = np.exp(-d_em * 1.6)
    base[:, :, 0] += glow_e * 4.0
    base[:, :, 1] += glow_e * 18.0
    base[:, :, 2] += glow_e * 13.0

    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
    draw = ImageDraw.Draw(img)

    f_title = ImageFont.truetype(FONT_SANS_B, 34)
    f_badge = ImageFont.truetype(FONT_MONO_B, 21)
    f_tab = ImageFont.truetype(FONT_MONO_B, 22)
    f_small = ImageFont.truetype(FONT_MONO, 19)

    # Top header bar
    draw.rounded_rectangle((20, 32, W - 20, 114), radius=18, fill=(13, 18, 22), outline=(36, 52, 58), width=2)
    draw.ellipse((46, 62, 66, 82), fill=(52, 211, 153))
    draw.text((84, 50), "LOKI  //  MULTIVERSE IN PYTHON", font=f_title, fill=(240, 248, 244))

    # Right pill badge
    pill_box = (W - 284, 50, W - 40, 96)
    draw.rounded_rectangle(pill_box, radius=23, fill=(18, 34, 28), outline=(52, 211, 153), width=2)
    draw.text((W - 258, 61), "35,360 DOTS", font=f_badge, fill=(94, 234, 182))

    # Video bezel border
    draw.rounded_rectangle((VX - 4, VY - 4, VX + VW + 4, VY + VH + 4), radius=18, fill=(5, 7, 8), outline=(245, 185, 66), width=3)

    # VS Code editor window frame
    draw.rounded_rectangle((EX, EY, EX + EW, EY + EH), radius=20, fill=(12, 16, 20), outline=(42, 56, 62), width=2)
    # Titlebar inside editor
    draw.rounded_rectangle((EX, EY, EX + EW, EY + E_BAR_H), radius=20, fill=(20, 26, 32))
    draw.rectangle((EX, EY + 28, EX + EW, EY + E_BAR_H), fill=(20, 26, 32))
    draw.line((EX, EY + E_BAR_H, EX + EW, EY + E_BAR_H), fill=(40, 52, 58), width=2)

    # macOS traffic dots
    draw.ellipse((EX + 22, EY + 17, EX + 38, EY + 33), fill=(255, 95, 86))
    draw.ellipse((EX + 50, EY + 17, EX + 66, EY + 33), fill=(255, 189, 46))
    draw.ellipse((EX + 78, EY + 17, EX + 94, EY + 33), fill=(39, 201, 63))

    # Active tab
    draw.rounded_rectangle((EX + 124, EY + 8, EX + 340, EY + E_BAR_H), radius=10, fill=(12, 16, 20))
    draw.text((EX + 148, EY + 15), "loki_dots.py", font=f_tab, fill=(245, 185, 66))
    draw.text((EX + EW - 246, EY + 16), "Python 3.11  •  LIVE", font=f_small, fill=(120, 150, 140))

    # Bottom footer pill strip
    draw.text((38, 1856), "● cv2 + numpy  |  Real-Time Render  |  No Filter Used", font=f_small, fill=(120, 146, 138))
    draw.text((W - 266, 1856), "Follow for more!", font=ImageFont.truetype(FONT_SANS_B, 21), fill=(245, 185, 66))

    return np.asarray(img, dtype=np.uint8)


def build_dot_mask(w, h, step=DOT_STEP):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cy = (yy % step) + 0.5 - step * 0.5
    cx = (xx % step) + 0.5 - step * 0.5
    dist = np.sqrt(cx * cx + cy * cy)
    rad = step * 0.43
    return np.clip(rad + 0.5 - dist, 0.0, 1.0)[:, :, None]


def enhance_and_dot(bgr, dot_mask, cols, rows):
    if bgr.shape[0] == 720 and bgr.shape[1] == 1280:
        bgr = bgr[24:696, :, :]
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
    out = np.clip(bg + (tiled.astype(np.float32) - bg) * dot_mask, 0, 255).astype(np.uint8)
    return out


def render_hook_strip(draw, t):
    if t < 3.2:
        text = "Turning Loki into 35,360 Live Python Dots"
        col = (240, 248, 244)
    elif t < 6.2:
        text = "Pure Real-Time Code  •  Zero Pre-Made Filter"
        col = (94, 234, 182)
    else:
        text = 'Comment "CODE" for the Full Python Script'
        col = (245, 194, 78)

    f_hook = ImageFont.truetype(FONT_SANS_B, 34)
    bbox = draw.textbbox((0, 0), text, font=f_hook)
    tw = bbox[2] - bbox[0]
    tx = (W - tw) // 2
    ty = 738
    draw.rounded_rectangle((tx - 28, ty - 8, tx + tw + 28, ty + 52), radius=26, fill=(14, 20, 24), outline=(44, 62, 68), width=2)
    draw.text((tx, ty), text, font=f_hook, fill=col)


def build_code_stream():
    # Flatten all lines into (line_idx, col_x, char, color) for ultra-fast incremental typing!
    f_code = ImageFont.truetype(FONT_MONO_B, 23)
    cw = f_code.getlength("M")
    line_h = 33
    stream = []
    for li, raw in enumerate(CODE_LINES):
        toks = tokenize_line(raw)
        cx = 0
        for txt, col in toks:
            for ch in txt:
                stream.append((li, cx, ch, col))
                cx += 1
        stream.append((li, cx, "\n", COL_DEFAULT))
    return stream, f_code, cw, line_h


def render_reel():
    t0 = time.time()
    base_rgb = build_base_background()
    dot_mask = build_dot_mask(VW, VH, DOT_STEP)
    cols, rows = VW // DOT_STEP, VH // DOT_STEP

    # Pre-render the FULL syntax-highlighted code canvas ONCE — then just slice/crop cleanly per frame!
    stream, f_code, cw, line_h = build_code_stream()
    f_lineno = ImageFont.truetype(FONT_MONO, 21)
    inner_w = EW - 12
    inner_h = EH - E_BAR_H - 12
    total_lines = len(CODE_LINES)
    visible_lines = max(10, (inner_h - E_PAD_Y * 2) // line_h)

    full_code_h = total_lines * line_h + E_PAD_Y * 2 + 40
    code_img = Image.new("RGB", (inner_w, full_code_h), (12, 16, 20))
    code_draw = ImageDraw.Draw(code_img)

    code_x0 = 66
    for li in range(total_lines):
        py = E_PAD_Y + li * line_h
        code_draw.text((16, py + 2), f"{li + 1:02d}", font=f_lineno, fill=COL_LINENO)

    # Map each line -> end index in stream
    char_positions = []  # (li, col_idx)
    for li, col_idx, ch, col in stream:
        char_positions.append((li, col_idx, ch))
        if ch != "\n":
            px = code_x0 + int(round(col_idx * cw))
            py = E_PAD_Y + li * line_h
            code_draw.text((px, py), ch, font=f_code, fill=col)

    code_arr = np.asarray(code_img, dtype=np.uint8)
    total_chars = len(stream)

    cap = cv2.VideoCapture(CLIP_PATH)
    src_fps = cap.get(cv2.CAP_PROP_FPS) or 60.0
    total_src = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration = total_src / src_fps
    total_out = int(round(duration * FPS))

    print(f"Rendering Viral 9:16 Reel: {W}x{H} @ {FPS}fps, {total_out} frames, {total_chars} code chars...", flush=True)

    err_p = os.path.join(BASE, "ff_reel.err")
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

    # Pre-read source frame indices sequentially
    out_map = {}
    for i in range(total_out):
        sidx = min(total_src - 1, int(round((i / FPS) * src_fps)))
        out_map.setdefault(sidx, []).append(i)

    cached_dots = None
    src_idx = 0
    done = 0

    while done < total_out:
        ok, frame = cap.read()
        if not ok:
            break
        if src_idx in out_map:
            cached_dots = enhance_and_dot(frame, dot_mask, cols, rows)
            for out_i in out_map[src_idx]:
                t = out_i / FPS
                prog = min(1.0, out_i / max(1, total_out - 18))  # finishes typing slightly before end for satisfying reveal!
                # Fast smooth ease for typing
                typed_n = min(total_chars, max(1, int(round(total_chars * prog))))
                cur_li, cur_col, _ = char_positions[typed_n - 1]

                canvas_arr = base_rgb.copy()
                # Paste colorful dotted video at top
                canvas_arr[VY:VY + VH, VX:VX + VW] = cached_dots

                # Thin animated gold/emerald progress bar along bottom edge of video box
                bar_w = int(VW * min(1.0, t / duration))
                canvas_arr[VY + VH - 5:VY + VH, VX:VX + bar_w] = (52, 211, 153)

                # Compute smooth scroll so active typing line sits comfortably in view
                target_scroll_line = max(0, cur_li - (visible_lines - 4))
                scroll_y = min(max(0, full_code_h - inner_h), target_scroll_line * line_h)

                # Slice already-rendered syntax-highlighted code region & mask untyped tail!
                view = code_arr[scroll_y:scroll_y + inner_h, :inner_w].copy()
                local_y = E_PAD_Y + cur_li * line_h - scroll_y
                local_x = code_x0 + int(round((cur_col + 1) * cw))

                # Hide everything strictly BELOW the current typing line
                if local_y + line_h < inner_h:
                    view[max(0, local_y + line_h):, :] = (12, 16, 20)
                # Hide everything to the RIGHT of the current cursor on the active line
                if 0 <= local_y < inner_h and local_x < inner_w:
                    view[max(0, local_y):min(inner_h, local_y + line_h), max(0, local_x):] = (12, 16, 20)

                # Blinking emerald/gold typing cursor
                if (out_i // 5) % 2 == 0 or prog < 1.0:
                    cx0 = max(code_x0, min(inner_w - 14, local_x))
                    cy0 = max(0, min(inner_h - line_h, local_y + 3))
                    view[cy0:cy0 + line_h - 6, cx0:cx0 + 11] = (52, 211, 153)

                # Active line subtle highlight band
                if 0 <= local_y < inner_h - line_h:
                    band = view[local_y:local_y + line_h, :].astype(np.float32)
                    view[local_y:local_y + line_h, :] = np.clip(band + 10.0, 0, 255).astype(np.uint8)

                canvas_arr[EY + E_BAR_H + 6:EY + E_BAR_H + 6 + inner_h, EX + 6:EX + 6 + inner_w] = view

                # Draw dynamic viral hook pill between video & code
                pil_frame = Image.fromarray(canvas_arr)
                d = ImageDraw.Draw(pil_frame)
                render_hook_strip(d, t)

                proc.stdin.write(pil_frame.tobytes())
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
    print(f"VIRAL REEL READY: {OUT_REEL} ({os.path.getsize(OUT_REEL) / (1024 * 1024):.2f} MB) in {time.time() - t0:.1f}s!", flush=True)


if __name__ == "__main__":
    render_reel()
