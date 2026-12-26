import base64
import os
import subprocess
import sys
import time
import cv2
import numpy as np

BASE = r"C:\Users\acer\.gemini\antigravity\scratch\ascii-video"
CLIP_PATH = os.path.join(BASE, "clip_47_56.mp4")
COMPACT_PATH = os.path.join(BASE, "clip_src_compact.mp4")
OUT_LED_MP4 = os.path.join(BASE, "loki_47_56_colorful_dots.mp4")
OUT_HALF_MP4 = os.path.join(BASE, "loki_47_56_halftone_dots.mp4")
OUT_HTML = os.path.join(BASE, "index.html")
HTML_TPL = os.path.join(BASE, "index_template.html")

OUT_W, OUT_H = 1280, 672


def build_led_mask(out_w, out_h, step=5):
    # Precompute a razor-sharp anti-aliased dot-grid alpha mask (float32 0..1) ONCE!
    # Super fast vectorized rendering (~10x faster than PIL draw.ellipse loops!)
    yy, xx = np.mgrid[0:out_h, 0:out_w].astype(np.float32)
    cy = (yy % step) + 0.5 - step * 0.5
    cx = (xx % step) + 0.5 - step * 0.5
    dist = np.sqrt(cx * cx + cy * cy)
    rad = step * 0.42
    # Crisp 1px anti-aliased edge
    mask = np.clip((rad + 0.5 - dist), 0.0, 1.0)
    return mask[:, :, None]


def build_halftone_masks(step=6, levels=32):
    # Precompute circle tile masks at 32 smooth radii for blazing-fast halftone dots
    masks = []
    yy, xx = np.mgrid[0:step, 0:step].astype(np.float32)
    dist = np.sqrt((xx + 0.5 - step * 0.5) ** 2 + (yy + 0.5 - step * 0.5) ** 2)
    min_r = step * 0.14
    max_r = step * 0.49
    for i in range(levels):
        t = i / (levels - 1)
        rad = min_r + (max_r - min_r) * (t ** 0.75)
        masks.append(np.clip(rad + 0.45 - dist, 0.0, 1.0))
    return masks


def enhance_frame(bgr):
    if bgr.shape[0] == 720 and bgr.shape[1] == 1280:
        bgr = bgr[24:696, :, :]
    # Gentle LAB CLAHE so face, eyes, horns, emerald cloak & hands are crystal clear
    # without creating weird purple shadow casts!
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=1.5, tileGridSize=(8, 8))
    l_eq = clahe.apply(l)
    l_blend = np.clip(0.38 * l_eq.astype(np.float32) + 0.62 * l.astype(np.float32), 0, 255).astype(np.uint8)
    blur = cv2.GaussianBlur(l_blend, (0, 0), 1.3)
    l_sharp = np.clip(l_blend.astype(np.float32) + 1.05 * (l_blend.astype(np.float32) - blur.astype(np.float32)), 0, 255).astype(np.uint8)
    enhanced_bgr = cv2.cvtColor(cv2.merge([l_sharp, a, b]), cv2.COLOR_LAB2BGR)

    # Rich, natural cinema saturation (gold mist + emerald cape)
    hsv = cv2.cvtColor(enhanced_bgr, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[:, :, 1] = np.clip(hsv[:, :, 1] * 1.28, 0, 255)
    hsv[:, :, 2] = np.clip(hsv[:, :, 2] * 1.18 + 10, 0, 255)
    vivid_rgb = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB)

    lum = l_sharp.astype(np.float32)
    p2, p98 = np.percentile(lum, (2, 98))
    if p98 - p2 > 15:
        lum = np.clip((lum - p2) / (p98 - p2), 0.0, 1.0)
    else:
        lum = lum / 255.0
    return vivid_rgb, lum


def render_led_frame(vivid_rgb, led_mask, step=5):
    cols = OUT_W // step
    rows = OUT_H // step
    small = cv2.resize(vivid_rgb, (cols, rows), interpolation=cv2.INTER_AREA)
    # Repeat nearest neighbor cleanly to exact dot cells (cut any remainder)
    tiled = np.repeat(np.repeat(small, step, axis=0), step, axis=1)
    if tiled.shape[0] < OUT_H or tiled.shape[1] < OUT_W:
        tiled = cv2.resize(tiled, (OUT_W, OUT_H), interpolation=cv2.INTER_NEAREST)
    bg = np.array([[[4.0, 5.0, 6.0]]], dtype=np.float32)
    out = bg + (tiled.astype(np.float32) - bg) * led_mask
    return np.clip(out, 0, 255).astype(np.uint8)


def render_halftone_frame(vivid_rgb, lum_full, masks, step=6):
    cols = OUT_W // step
    rows = OUT_H // step
    levels = len(masks) - 1
    small_rgb = cv2.resize(vivid_rgb, (cols, rows), interpolation=cv2.INTER_AREA)
    small_lum = cv2.resize(lum_full, (cols, rows), interpolation=cv2.INTER_AREA)

    # Vectorized mask assembly
    idx = np.clip(np.round(small_lum * levels).astype(np.int32), 0, levels)
    mask_arr = np.stack(masks, axis=0)  # (levels, step, step)
    # Shape: (rows, cols, step, step) -> (rows*step, cols*step)
    grid_mask = mask_arr[idx].transpose(0, 2, 1, 3).reshape(rows * step, cols * step)

    tiled_rgb = np.repeat(np.repeat(small_rgb, step, axis=0), step, axis=1)
    bg = np.array([[[4.0, 5.0, 6.0]]], dtype=np.float32)
    canvas = np.full((OUT_H, OUT_W, 3), 4, dtype=np.uint8)
    rh, rw = rows * step, cols * step
    out = bg + (tiled_rgb.astype(np.float32) - bg) * grid_mask[:, :, None]
    canvas[:rh, :rw] = np.clip(out, 0, 255).astype(np.uint8)
    return canvas


def encode_dot_mp4s():
    t0 = time.time()
    cap = cv2.VideoCapture(CLIP_PATH)
    src_fps = cap.get(cv2.CAP_PROP_FPS) or 60.0
    total_src = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    target_fps = 24
    duration = total_src / src_fps
    total_out = int(round(duration * target_fps))

    led_mask = build_led_mask(OUT_W, OUT_H, step=5)
    half_masks = build_halftone_masks(step=6, levels=32)

    print(f"Rendering {total_out} frames @ {OUT_W}x{OUT_H} 24fps (LED step=5, Halftone step=6)...", flush=True)

    err_l_p = os.path.join(BASE, "ff_led.err")
    err_h_p = os.path.join(BASE, "ff_half.err")
    err_l_f = open(err_l_p, "wb")
    err_h_f = open(err_h_p, "wb")

    def start_ffmpeg(out_path, err_f):
        return subprocess.Popen(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-f", "rawvideo",
                "-vcodec", "rawvideo",
                "-pix_fmt", "rgb24",
                "-s", f"{OUT_W}x{OUT_H}",
                "-r", str(target_fps),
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
                out_path,
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=err_f,
        )

    p_led = start_ffmpeg(OUT_LED_MP4, err_l_f)
    p_half = start_ffmpeg(OUT_HALF_MP4, err_h_f)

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
            vivid_rgb, lum_full = enhance_frame(frame)
            b_led = render_led_frame(vivid_rgb, led_mask, step=5).tobytes()
            b_half = render_halftone_frame(vivid_rgb, lum_full, half_masks, step=6).tobytes()
            for _ in out_map[src_idx]:
                p_led.stdin.write(b_led)
                p_half.stdin.write(b_half)
                done += 1
                if done % 36 == 0 or done == total_out:
                    print(f"  Rendered {done}/{total_out} frames ({time.time() - t0:.1f}s)", flush=True)
        src_idx += 1

    cap.release()
    for label, proc, err_f, err_p in [
        ("led", p_led, err_l_f, err_l_p),
        ("halftone", p_half, err_h_f, err_h_p),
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
    print(f"Encoded dotted MP4s in {time.time() - t0:.1f}s!", flush=True)


def build_html():
    with open(COMPACT_PATH, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    with open(HTML_TPL, "r", encoding="utf-8") as f:
        html = f.read()
    html = html.replace("__VIDEO_DATA_URI__", f"data:video/mp4;base64,{b64}")
    with open(OUT_HTML, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Saved interactive HTML: {OUT_HTML} ({os.path.getsize(OUT_HTML) / 1024:.1f} KiB)", flush=True)


if __name__ == "__main__":
    encode_dot_mp4s()
    build_html()
    print("ALL DONE!", flush=True)
