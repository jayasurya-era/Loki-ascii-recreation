"""
Terminal ASCII Density-Shading Video Player — Loki (00:47 - 00:56)
Usage:
    python play_terminal.py
    python play_terminal.py --mode mono --cols 140
    python play_terminal.py --mode color --cols 120
    python play_terminal.py --mode emerald
    python play_terminal.py --mode amber --no-loop
"""

import argparse
import os
import shutil
import sys
import time
import cv2
import numpy as np

DEFAULT_VIDEO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "clip_47_56.mp4")
# Ink-coverage-calibrated 62-char ASCII density ramp (Consola)
DENSITY_RAMP = " `-.'_,:~\"=^;><!*+crL?zJsivCtIlZYfxnujoeaUhkwObXdqp#m80MWB$%&@"
RAMP_LEN = len(DENSITY_RAMP) - 1


def enable_windows_ansi():
    if os.name == "nt":
        os.system("")


def frame_to_density_ansi(bgr, cols, rows, mode="mono", contrast=1.18, invert=False):
    if bgr.shape[0] == 720 and bgr.shape[1] == 1280:
        bgr = bgr[24:696, :, :]
    rgb_full = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).astype(np.float32)
    lum = 0.299 * rgb_full[:, :, 0] + 0.587 * rgb_full[:, :, 1] + 0.114 * rgb_full[:, :, 2]

    clahe = cv2.createCLAHE(clipLimit=1.8, tileGridSize=(8, 8))
    lum_clahe = clahe.apply(np.clip(lum, 0, 255).astype(np.uint8)).astype(np.float32)
    l = 0.55 * lum_clahe + 0.45 * lum
    p2, p98 = np.percentile(l, (2, 98))
    if p98 - p2 > 15:
        l = np.clip((l - p2) / (p98 - p2), 0.0, 1.0) * 255.0
    l = np.clip((l - 128.0) * contrast + 128.0, 0.0, 255.0) / 255.0
    lum_small = cv2.resize(l, (cols, rows), interpolation=cv2.INTER_AREA)
    if invert:
        lum_small = 1.0 - lum_small

    small_bgr = cv2.resize(bgr, (cols, rows), interpolation=cv2.INTER_AREA)
    hsv = cv2.cvtColor(small_bgr, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[:, :, 1] = np.clip(hsv[:, :, 1] * 1.38, 0, 255)
    hsv[:, :, 2] = np.clip(hsv[:, :, 2] * 1.15 + 10, 0, 255)
    rgb_b = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB)

    lines = []
    for y in range(rows):
        parts = []
        last_rgb = None
        for x in range(cols):
            lv = float(lum_small[y, x])
            c = DENSITY_RAMP[int(round(lv * RAMP_LEN))]
            if c == " ":
                if last_rgb is not None:
                    parts.append("\x1b[0m")
                    last_rgb = None
                parts.append(" ")
                continue
            if mode == "color":
                col = (int(rgb_b[y, x, 0]), int(rgb_b[y, x, 1]), int(rgb_b[y, x, 2]))
            elif mode == "emerald":
                v = int(np.clip(95 + 160 * lv, 40, 255))
                col = (int(v * 0.22), v, int(v * 0.52))
            elif mode == "amber":
                v = int(np.clip(100 + 155 * lv, 40, 255))
                col = (v, int(v * 0.72), int(v * 0.24))
            else:  # mono density shading
                v = int(np.clip(110 + 145 * lv, 50, 255))
                col = (v, v, v)

            if col != last_rgb:
                parts.append(f"\x1b[38;2;{col[0]};{col[1]};{col[2]}m{c}")
                last_rgb = col
            else:
                parts.append(c)
        if last_rgb is not None:
            parts.append("\x1b[0m")
        lines.append("".join(parts))
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Play Loki 47s-56s clip using pure ASCII density shading.")
    parser.add_argument("video", nargs="?", default=DEFAULT_VIDEO)
    parser.add_argument("--mode", choices=["mono", "color", "emerald", "amber"], default="mono")
    parser.add_argument("--cols", type=int, default=0, help="Character columns (0 = auto fit)")
    parser.add_argument("--fps", type=float, default=20.0)
    parser.add_argument("--invert", action="store_true")
    parser.add_argument("--no-loop", action="store_true")
    args = parser.parse_args()

    if not os.path.exists(args.video):
        print(f"Video not found: {args.video}")
        sys.exit(1)

    enable_windows_ansi()
    term = shutil.get_terminal_size((140, 42))
    cols = args.cols if args.cols > 0 else max(64, min(180, term.columns - 2))
    rows = max(18, min(term.lines - 3, int(round(cols * (672 / 1280) * 0.50))))

    cap = cv2.VideoCapture(args.video)
    src_fps = cap.get(cv2.CAP_PROP_FPS) or 60.0
    total_src = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration = total_src / src_fps
    frame_dt = 1.0 / args.fps

    sys.stdout.write("\x1b[?25l\x1b[2J")
    sys.stdout.flush()
    try:
        while True:
            t_start = time.perf_counter()
            while True:
                elapsed = time.perf_counter() - t_start
                if elapsed >= duration:
                    break
                src_idx = min(total_src - 1, int(elapsed * src_fps))
                cap.set(cv2.CAP_PROP_POS_FRAMES, src_idx)
                ok, frame = cap.read()
                if not ok:
                    break
                art = frame_to_density_ansi(frame, cols, rows, mode=args.mode, invert=args.invert)
                header = f"\x1b[H\x1b[38;2;230;230;230mLOKI // DENSITY SHADING ASCII\x1b[0m  00:{47 + elapsed:04.1f} / 00:56.0  [{args.mode.upper()}]  Ctrl+C to quit\n"
                sys.stdout.write(header + art)
                sys.stdout.flush()
                sleep_for = frame_dt - ((time.perf_counter() - t_start) - elapsed)
                if sleep_for > 0:
                    time.sleep(sleep_for)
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
