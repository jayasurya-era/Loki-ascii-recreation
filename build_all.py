import base64
import os
import subprocess
import sys
import time
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE = r"C:\Users\acer\.gemini\antigravity\scratch\ascii-video"
CLIP_PATH = os.path.join(BASE, "clip_47_56.mp4")
COMPACT_PATH = os.path.join(BASE, "clip_src_compact.mp4")
FONT_PATH = r"C:\Windows\Fonts\consola.ttf"

OUT_MONO_MP4 = os.path.join(BASE, "loki_47_56_density_mono.mp4")
OUT_COLOR_MP4 = os.path.join(BASE, "loki_47_56_density_color.mp4")
OUT_TXT = os.path.join(BASE, "loki_key_frames_ascii.txt")
OUT_HTML = os.path.join(BASE, "index.html")
HTML_TPL = os.path.join(BASE, "index_template.html")

# Ink-coverage-calibrated 62-char ASCII ramp measured directly from Consola
DENSITY_RAMP = " `-.'_,:~\"=^;><!*+crL?zJsivCtIlZYfxnujoeaUhkwObXdqp#m80MWB$%&@"
RAMP_LEN = len(DENSITY_RAMP) - 1


def prepare_grid(src_w=1280, src_h=672, cols=210, font_size=10):
    font = ImageFont.truetype(FONT_PATH, font_size)
    cw = max(1, int(round(font.getlength("M"))))
    ch = max(cw, int(round(font_size * 1.04)))
    rows = max(10, int(round(cols * (src_h / src_w) * (cw / ch))))
    img_w = cols * cw
    img_h = rows * ch
    out_w = img_w + (img_w % 2)
    out_h = img_h + (img_h % 2)
    return font, cw, ch, cols, rows, out_w, out_h


def build_glyph_atlas(font, cw, ch):
    atlas = {}
    for c in set(DENSITY_RAMP):
        tile = Image.new("L", (cw, ch), 0)
        if c != " ":
            ImageDraw.Draw(tile).text((0, 0), c, font=font, fill=255)
        atlas[c] = np.asarray(tile, dtype=np.float32) / 255.0
    return atlas


def enhance_density_frame(bgr, cols, rows, contrast=1.18, gamma=1.0):
    if bgr.shape[0] == 720 and bgr.shape[1] == 1280:
        bgr = bgr[24:696, :, :]
    rgb_full = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).astype(np.float32)
    lum = 0.299 * rgb_full[:, :, 0] + 0.587 * rgb_full[:, :, 1] + 0.114 * rgb_full[:, :, 2]

    # Gentle CLAHE for silky facial, horn, cape, and finger tonal gradients
    clahe = cv2.createCLAHE(clipLimit=1.8, tileGridSize=(8, 8))
    lum_clahe = clahe.apply(np.clip(lum, 0, 255).astype(np.uint8)).astype(np.float32)
    l = 0.55 * lum_clahe + 0.45 * lum

    p2, p98 = np.percentile(l, (2, 98))
    if p98 - p2 > 15:
        l = np.clip((l - p2) / (p98 - p2), 0.0, 1.0) * 255.0
    l = np.clip((l - 128.0) * contrast + 128.0, 0.0, 255.0) / 255.0
    l = np.power(np.clip(l, 0.0, 1.0), gamma)

    lum_small = cv2.resize(l, (cols, rows), interpolation=cv2.INTER_AREA)

    small_bgr = cv2.resize(bgr, (cols, rows), interpolation=cv2.INTER_AREA)
    hsv = cv2.cvtColor(small_bgr, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[:, :, 1] = np.clip(hsv[:, :, 1] * 1.38, 0, 255)
    hsv[:, :, 2] = np.clip(hsv[:, :, 2] * 1.16 + 10, 0, 255)
    rgb_boost = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB).astype(np.float32)
    return lum_small, rgb_boost


def render_density_rgb(lum_small, rgb_boost, atlas, cw, ch, cols, rows, out_w, out_h, mode="mono"):
    buf = np.empty((out_h, out_w, 3), dtype=np.uint8)
    buf[:] = (5, 5, 5)
    bg = np.array([5.0, 5.0, 5.0], dtype=np.float32)
    is_mono = mode == "mono"

    for y in range(rows):
        y0 = y * ch
        y1 = y0 + ch
        for x in range(cols):
            lv = float(lum_small[y, x])
            c = DENSITY_RAMP[int(round(lv * RAMP_LEN))]
            if c == " ":
                continue
            if is_mono:
                v = 110.0 + 145.0 * lv
                col = np.array([v, v, v], dtype=np.float32)
            else:
                col = rgb_boost[y, x]
            x0 = x * cw
            x1 = x0 + cw
            buf[y0:y1, x0:x1] = (bg + (col - bg) * atlas[c][:, :, None]).astype(np.uint8)
    return buf


def encode_mp4_pair():
    t0 = time.time()
    cap = cv2.VideoCapture(CLIP_PATH)
    src_fps = cap.get(cv2.CAP_PROP_FPS) or 60.0
    total_src = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    target_fps = 24
    duration = total_src / src_fps
    total_out = int(round(duration * target_fps))

    font, cw, ch, cols, rows, out_w, out_h = prepare_grid(1280, 672, cols=210, font_size=10)
    atlas = build_glyph_atlas(font, cw, ch)
    print(f"Density Grid: {cols}x{rows} chars, cell {cw}x{ch}px -> video {out_w}x{out_h}px @ {target_fps}fps ({total_out} frames)", flush=True)

    err_m_path = os.path.join(BASE, "ff_m.err")
    err_c_path = os.path.join(BASE, "ff_c.err")
    err_m_f = open(err_m_path, "wb")
    err_c_f = open(err_c_path, "wb")

    def start_ffmpeg(out_path, err_f):
        return subprocess.Popen(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-f", "rawvideo",
                "-vcodec", "rawvideo",
                "-pix_fmt", "rgb24",
                "-s", f"{out_w}x{out_h}",
                "-r", str(target_fps),
                "-i", "-",
                "-i", CLIP_PATH,
                "-map", "0:v:0",
                "-map", "1:a:0",
                "-c:v", "libx264",
                "-preset", "medium",
                "-crf", "20",
                "-pix_fmt", "yuv420p",
                "-c:a", "aac",
                "-b:a", "128k",
                "-shortest",
                "-movflags", "+faststart",
                out_path,
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=err_f,
        )

    p_mono = start_ffmpeg(OUT_MONO_MP4, err_m_f)
    p_color = start_ffmpeg(OUT_COLOR_MP4, err_c_f)

    out_map = {}
    for i in range(total_out):
        sidx = min(total_src - 1, int(round((i / target_fps) * src_fps)))
        out_map.setdefault(sidx, []).append(i)

    done = 0
    src_idx = 0
    while done < total_out:
        ok, frame = cap.read()
        if not ok:
            break
        if src_idx in out_map:
            lum_small, rgb_boost = enhance_density_frame(frame, cols, rows)
            b_mono = render_density_rgb(lum_small, rgb_boost, atlas, cw, ch, cols, rows, out_w, out_h, mode="mono").tobytes()
            b_color = render_density_rgb(lum_small, rgb_boost, atlas, cw, ch, cols, rows, out_w, out_h, mode="color").tobytes()
            for _ in out_map[src_idx]:
                p_mono.stdin.write(b_mono)
                p_color.stdin.write(b_color)
                done += 1
                if done % 36 == 0 or done == total_out:
                    print(f"  Rendered {done}/{total_out} frames ({time.time() - t0:.1f}s)", flush=True)
        src_idx += 1

    cap.release()
    for label, proc, err_f, err_p in [
        ("mono", p_mono, err_m_f, err_m_path),
        ("color", p_color, err_c_f, err_c_path),
    ]:
        proc.stdin.close()
        rc = proc.wait()
        err_f.close()
        if rc != 0:
            with open(err_p, "r", encoding="utf-8", errors="ignore") as ef:
                print(f"FFmpeg {label} failed ({rc}):\n{ef.read()[-1000:]}", flush=True)
            sys.exit(rc)
        try:
            os.remove(err_p)
        except OSError:
            pass
    print(f"Encoded density MP4s in {time.time() - t0:.1f}s!", flush=True)


def export_key_frames_txt():
    cap = cv2.VideoCapture(CLIP_PATH)
    src_fps = cap.get(cv2.CAP_PROP_FPS) or 60.0
    cols = 112
    rows = 30
    shots = [
        (0.5, "00:47.5 - Walking Into The Temporal Storm"),
        (3.0, "00:50.0 - Emerald Cape Billowing"),
        (5.2, "00:52.2 - Horned Crown Reveal"),
        (7.5, "00:54.5 - Hands Outstretched (Holding The Multiverse)"),
    ]
    chunks = [
        "=" * cols,
        "  LOKI HOLDING THE MULTIVERSE (00:47 - 00:56) | PURE DENSITY SHADING ASCII",
        f"  Calibrated 62-level ramp: {DENSITY_RAMP}",
        "  Source: https://www.youtube.com/watch?v=Y4LpPs2dc28",
        "=" * cols,
        "",
    ]
    for sec, label in shots:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(sec * src_fps)))
        ok, frame = cap.read()
        if not ok:
            continue
        lum_small, _ = enhance_density_frame(frame, cols, rows, contrast=1.22)
        chunks.append(f"[ {label} ]")
        chunks.append("-" * cols)
        for y in range(rows):
            chunks.append("".join(DENSITY_RAMP[int(round(float(lum_small[y, x]) * RAMP_LEN))] for x in range(cols)))
        chunks.append("-" * cols)
        chunks.append("")
    cap.release()
    with open(OUT_TXT, "w", encoding="utf-8") as f:
        f.write("\n".join(chunks))
    print(f"Saved pure density text art: {OUT_TXT}", flush=True)


def build_html():
    with open(COMPACT_PATH, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    with open(HTML_TPL, "r", encoding="utf-8") as f:
        html = f.read()
    html = html.replace("__VIDEO_DATA_URI__", f"data:video/mp4;base64,{b64}")
    with open(OUT_HTML, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Saved standalone interactive HTML: {OUT_HTML} ({os.path.getsize(OUT_HTML) / 1024:.1f} KiB)", flush=True)


if __name__ == "__main__":
    encode_mp4_pair()
    export_key_frames_txt()
    build_html()
    print("ALL DONE!", flush=True)
