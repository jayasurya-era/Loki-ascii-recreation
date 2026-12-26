"""
Live Colorful Micro-Dot & ASCII Python Player — Loki Holding The Multiverse (00:47 - 00:56)
Runs 100% in Python (zero pre-rendered video needed — processes frames live!).

Examples:
    python play_dots.py                       # Live colorful dots in terminal (default)
    python play_dots.py --mode braille        # Ultra-clear colorful 2x4 micro-dots in terminal
    python play_dots.py --mode halfblock      # Photo-clear colorful micro-pixels in terminal
    python play_dots.py --mode density        # Smooth 62-char density shading in terminal
    python play_dots.py --gui                 # Live 1280x672 colorful dotted Python window (q = quit)
    python play_dots.py --gui --step 5        # Tighter/finer dots in GUI window
"""

import argparse
import os
import shutil
import sys
import time
import cv2
import numpy as np

DEFAULT_VIDEO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "clip_47_56.mp4")

# Circular dot ramp (light/small -> bold/full)
DOT_RAMP = " .·•●"
DENSITY_RAMP = " `-.'_,:~\"=^;><!*+crL?zJsivCtIlZYfxnujoeaUhkwObXdqp#m80MWB$%&@"

# Unicode Braille 2x4 dot bit mapping (row, col) -> bit value
BRAILLE_BITS = (
    (0x01, 0x08),
    (0x02, 0x10),
    (0x04, 0x20),
    (0x40, 0x80),
)


def enable_windows_ansi():
    if os.name == "nt":
        os.system("")
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass


def enhance_frame(bgr, sat=1.32, val=1.18, unsharp=1.05):
    if bgr.shape[0] == 720 and bgr.shape[1] == 1280:
        bgr = bgr[24:696, :, :]
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=1.5, tileGridSize=(8, 8))
    l_eq = clahe.apply(l)
    l_blend = np.clip(0.38 * l_eq.astype(np.float32) + 0.62 * l.astype(np.float32), 0, 255).astype(np.uint8)
    blur = cv2.GaussianBlur(l_blend, (0, 0), 1.3)
    l_sharp = np.clip(l_blend.astype(np.float32) + unsharp * (l_blend.astype(np.float32) - blur.astype(np.float32)), 0, 255).astype(np.uint8)
    enhanced = cv2.cvtColor(cv2.merge([l_sharp, a, b]), cv2.COLOR_LAB2BGR)

    hsv = cv2.cvtColor(enhanced, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[:, :, 1] = np.clip(hsv[:, :, 1] * sat, 0, 255)
    hsv[:, :, 2] = np.clip(hsv[:, :, 2] * val + 12, 0, 255)
    rgb = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB)

    lum = l_sharp.astype(np.float32)
    p2, p98 = np.percentile(lum, (2, 98))
    if p98 - p2 > 15:
        lum = np.clip((lum - p2) / (p98 - p2), 0.0, 1.0)
    else:
        lum = lum / 255.0
    return rgb, lum


def render_terminal_dots(rgb, lum, cols, rows):
    small_rgb = cv2.resize(rgb, (cols, rows), interpolation=cv2.INTER_AREA)
    small_lum = cv2.resize(lum, (cols, rows), interpolation=cv2.INTER_AREA)
    rlen = len(DOT_RAMP) - 1
    lines = []
    for y in range(rows):
        parts = []
        last = None
        for x in range(cols):
            lv = float(small_lum[y, x])
            c = DOT_RAMP[max(1, int(round(lv * rlen)))] if lv > 0.06 else " "
            if c == " ":
                if last is not None:
                    parts.append("\x1b[0m")
                    last = None
                parts.append(" ")
                continue
            r, g, b = int(small_rgb[y, x, 0]), int(small_rgb[y, x, 1]), int(small_rgb[y, x, 2])
            col = (r, g, b)
            if col != last:
                parts.append(f"\x1b[38;2;{r};{g};{b}m{c}")
                last = col
            else:
                parts.append(c)
        if last is not None:
            parts.append("\x1b[0m")
        lines.append("".join(parts))
    return "\n".join(lines)


def render_terminal_braille(rgb, lum, cols, rows):
    # 2x4 true micro-dots inside every terminal character cell!
    pw, ph = cols * 2, rows * 4
    small_rgb = cv2.resize(rgb, (cols, rows), interpolation=cv2.INTER_AREA)
    small_lum = cv2.resize(lum, (pw, ph), interpolation=cv2.INTER_AREA)
    thresh = 0.24
    lines = []
    for y in range(rows):
        parts = []
        last = None
        by = y * 4
        for x in range(cols):
            bx = x * 2
            code = 0x2800
            for dy in range(4):
                row_bits = BRAILLE_BITS[dy]
                if small_lum[by + dy, bx] > thresh:
                    code |= row_bits[0]
                if small_lum[by + dy, bx + 1] > thresh:
                    code |= row_bits[1]
            # Always keep at least subtle center dot if color is bright enough
            if code == 0x2800:
                code = 0x2840 if small_lum[by + 3, bx] > 0.14 else 0x0020
            ch = chr(code)
            if ch == " ":
                if last is not None:
                    parts.append("\x1b[0m")
                    last = None
                parts.append(" ")
                continue
            r, g, b = int(small_rgb[y, x, 0]), int(small_rgb[y, x, 1]), int(small_rgb[y, x, 2])
            col = (r, g, b)
            if col != last:
                parts.append(f"\x1b[38;2;{r};{g};{b}m{ch}")
                last = col
            else:
                parts.append(ch)
        if last is not None:
            parts.append("\x1b[0m")
        lines.append("".join(parts))
    return "\n".join(lines)


def render_terminal_halfblock(rgb, cols, rows):
    # 2 vertical micro-pixels per character cell using '▀' (fg=top, bg=bottom)
    small = cv2.resize(rgb, (cols, rows * 2), interpolation=cv2.INTER_AREA)
    lines = []
    for y in range(rows):
        top = small[y * 2]
        bot = small[y * 2 + 1]
        parts = []
        for x in range(cols):
            tr, tg, tb = int(top[x, 0]), int(top[x, 1]), int(top[x, 2])
            br, bg, bb = int(bot[x, 0]), int(bot[x, 1]), int(bot[x, 2])
            parts.append(f"\x1b[38;2;{tr};{tg};{tb};48;2;{br};{bg};{bb}m▀")
        parts.append("\x1b[0m")
        lines.append("".join(parts))
    return "\n".join(lines)


def render_terminal_density(rgb, lum, cols, rows):
    small_rgb = cv2.resize(rgb, (cols, rows), interpolation=cv2.INTER_AREA)
    small_lum = cv2.resize(lum, (cols, rows), interpolation=cv2.INTER_AREA)
    rlen = len(DENSITY_RAMP) - 1
    lines = []
    for y in range(rows):
        parts = []
        last = None
        for x in range(cols):
            lv = float(small_lum[y, x])
            c = DENSITY_RAMP[int(round(lv * rlen))]
            if c == " ":
                parts.append(" ")
                continue
            r, g, b = int(small_rgb[y, x, 0]), int(small_rgb[y, x, 1]), int(small_rgb[y, x, 2])
            col = (r, g, b)
            if col != last:
                parts.append(f"\x1b[38;2;{r};{g};{b}m{c}")
                last = col
            else:
                parts.append(c)
        if last is not None:
            parts.append("\x1b[0m")
        lines.append("".join(parts))
    return "\n".join(lines)


def run_gui(video_path, step=5, loop=True):
    out_w, out_h = 1280, 672
    yy, xx = np.mgrid[0:out_h, 0:out_w].astype(np.float32)
    cy = (yy % step) + 0.5 - step * 0.5
    cx = (xx % step) + 0.5 - step * 0.5
    dist = np.sqrt(cx * cx + cy * cy)
    dot_mask = np.clip((step * 0.43) + 0.5 - dist, 0.0, 1.0)[:, :, None]
    bg = np.array([[[6.0, 5.0, 4.0]]], dtype=np.float32)  # BGR

    cap = cv2.VideoCapture(video_path)
    src_fps = cap.get(cv2.CAP_PROP_FPS) or 60.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration = total_frames / src_fps
    cols = out_w // step
    rows = out_h // step

    win = "Loki 00:47-00:56 // Live Colorful Dots (Press Q to quit)"
    cv2.namedWindow(win, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(win, out_w, out_h)

    try:
        while True:
            t0 = time.perf_counter()
            while True:
                elapsed = time.perf_counter() - t0
                if elapsed >= duration:
                    break
                target = min(total_frames - 1, int(elapsed * src_fps))
                cap.set(cv2.CAP_PROP_POS_FRAMES, target)
                ok, frame = cap.read()
                if not ok:
                    break
                rgb, _ = enhance_frame(frame)
                bgr_vivid = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
                small = cv2.resize(bgr_vivid, (cols, rows), interpolation=cv2.INTER_AREA)
                tiled = np.repeat(np.repeat(small, step, axis=0), step, axis=1)
                if tiled.shape[0] < out_h or tiled.shape[1] < out_w:
                    tiled = cv2.resize(tiled, (out_w, out_h), interpolation=cv2.INTER_NEAREST)
                canvas = np.clip(bg + (tiled.astype(np.float32) - bg) * dot_mask, 0, 255).astype(np.uint8)
                cv2.imshow(win, canvas)
                key = cv2.waitKey(1) & 0xFF
                if key in (ord("q"), 27):
                    return
            if not loop:
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()


def main():
    parser = argparse.ArgumentParser(description="Live Colorful Micro-Dot Python Player for Loki 00:47-00:56")
    parser.add_argument("video", nargs="?", default=DEFAULT_VIDEO)
    parser.add_argument("--mode", choices=["dots", "braille", "halfblock", "density"], default="dots")
    parser.add_argument("--cols", type=int, default=0, help="Columns (0 = auto fit terminal)")
    parser.add_argument("--fps", type=float, default=20.0)
    parser.add_argument("--gui", action="store_true", help="Open live 1280x672 colorful dotted Python window")
    parser.add_argument("--step", type=int, default=5, help="Dot spacing in pixels for --gui mode")
    parser.add_argument("--no-loop", action="store_true")
    args = parser.parse_args()

    if not os.path.exists(args.video):
        print(f"Video not found: {args.video}")
        sys.exit(1)

    if args.gui:
        run_gui(args.video, step=max(3, args.step), loop=not args.no_loop)
        return

    enable_windows_ansi()
    term = shutil.get_terminal_size((140, 42))
    cols = args.cols if args.cols > 0 else max(70, min(180, term.columns - 2))
    rows = max(18, min(term.lines - 3, int(round(cols * (672 / 1280) * 0.50))))

    cap = cv2.VideoCapture(args.video)
    src_fps = cap.get(cv2.CAP_PROP_FPS) or 60.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration = total_frames / src_fps
    frame_dt = 1.0 / args.fps

    sys.stdout.write("\x1b[?25l\x1b[2J")
    sys.stdout.flush()
    try:
        while True:
            t0 = time.perf_counter()
            while True:
                elapsed = time.perf_counter() - t0
                if elapsed >= duration:
                    break
                target = min(total_frames - 1, int(elapsed * src_fps))
                cap.set(cv2.CAP_PROP_POS_FRAMES, target)
                ok, frame = cap.read()
                if not ok:
                    break
                rgb, lum = enhance_frame(frame)
                if args.mode == "braille":
                    art = render_terminal_braille(rgb, lum, cols, rows)
                elif args.mode == "halfblock":
                    art = render_terminal_halfblock(rgb, cols, rows)
                elif args.mode == "density":
                    art = render_terminal_density(rgb, lum, cols, rows)
                else:
                    art = render_terminal_dots(rgb, lum, cols, rows)
                header = f"\x1b[H\x1b[38;2;245;185;66mLOKI // LIVE PYTHON DOTS\x1b[0m  00:{47 + elapsed:04.1f} / 00:56.0  [{args.mode.upper()}]  Ctrl+C to quit\n"
                sys.stdout.write(header + art)
                sys.stdout.flush()
                sl = frame_dt - ((time.perf_counter() - t0) - elapsed)
                if sl > 0:
                    time.sleep(sl)
            if args.no_loop:
                break
    except KeyboardInterrupt:
        pass
    finally:
        cap.release()
        sys.stdout.write("\x1b[0m\x1b[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
