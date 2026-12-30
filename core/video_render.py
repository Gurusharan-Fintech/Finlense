"""Render vertical 9:16 analogy MP4s with Pillow frames, edge-tts and ffmpeg.

Never crashes on missing script fields: falls back to a silent audio track if
edge-tts is unavailable so the visual render still succeeds.
"""

from __future__ import annotations

import asyncio
import math
import re
import subprocess
import tempfile
import wave
from pathlib import Path

import edge_tts
from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT, FPS = 720, 1280, 24
VOICE = "en-US-AriaNeural"
RATE = "+5%"
PAD_SECONDS = 0.22
MIN_DURATION = 20.0
MAX_DURATION = 50.0

INK = (17, 17, 17)
CANVAS = (246, 244, 237)
PAPER = (255, 255, 255)
LIME = (199, 255, 61)
BLUE = (43, 78, 255)
MUTED = (90, 90, 85)

_FONT_DIR = Path("C:/Windows/Fonts")
_FONT_CACHE: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}

_NICHE_NAMES = {
    "roblox-brainrot": "ROBLOX BRAINROT",
    "car-edits": "CAR EDITS",
    "perfume-ads": "PERFUME ADS",
    "meme-formats": "NICHE MEME FORMATS",
}


def _font(kind: str, size: int) -> ImageFont.FreeTypeFont:
    key = (kind, size)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    candidates = {
        "bold": ["arialbd.ttf", "segoeuib.ttf", "DejaVuSans-Bold.ttf"],
        "regular": ["arial.ttf", "segoeui.ttf", "DejaVuSans.ttf"],
        "mono": ["consolab.ttf", "consola.ttf", "DejaVuSansMono.ttf"],
        "display": ["impact.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"],
        "serif": ["georgiab.ttf", "georgia.ttf", "arialbd.ttf"],
    }.get(kind, ["arialbd.ttf"])
    font = None
    for name in candidates:
        path = _FONT_DIR / name
        if path.exists():
            try:
                font = ImageFont.truetype(str(path), size)
                break
            except OSError:
                continue
    if font is None:
        font = ImageFont.load_default(size=size)
    _FONT_CACHE[key] = font
    return font


def _wrap(draw: ImageDraw.ImageDraw, text: str, font, max_width: int) -> list[str]:
    words = str(text or "").split()
    if not words:
        return [""]
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        trial = f"{current} {word}"
        box = draw.textbbox((0, 0), trial, font=font)
        if box[2] - box[0] <= max_width:
            current = trial
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def _fit_text(draw: ImageDraw.ImageDraw, text: str, max_width: int, max_height: int,
              kind: str, start_size: int, min_size: int = 30) -> tuple[list[str], ImageFont.FreeTypeFont]:
    for size in range(start_size, min_size - 1, -2):
        font = _font(kind, size)
        lines = _wrap(draw, text, font, max_width)
        line_h = int(size * 1.18)
        if len(lines) * line_h <= max_height:
            return lines, font
    font = _font(kind, min_size)
    return _wrap(draw, text, font, max_width), font


def _shadow_box(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], fill,
                outline=INK, width: int = 5, shadow: int = 10, radius: int = 16):
    x0, y0, x1, y1 = box
    draw.rounded_rectangle(
        (x0 + shadow, y0 + shadow, x1 + shadow, y1 + shadow),
        radius=radius, fill=outline,
    )
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def _niche_palette(niche_id: str) -> tuple[tuple[int, int, int], tuple[int, int, int], tuple[int, int, int]]:
    """Return (background, foreground text, accent)."""
    if niche_id == "car-edits":
        return INK, PAPER, LIME
    if niche_id == "perfume-ads":
        return CANVAS, INK, LIME
    if niche_id == "meme-formats":
        return PAPER, INK, BLUE
    return CANVAS, INK, LIME


def _draw_backdrop(img: Image.Image, niche_id: str, t: float, total: float, cover=None):
    draw = ImageDraw.Draw(img)
    if cover is not None:
        zoom = 1.0 + 0.08 * (t / max(total, 1.0))
        cw, ch = cover.size
        target_w, target_h = WIDTH * zoom, HEIGHT * zoom
        scale = max(target_w / cw, target_h / ch)
        nw, nh = max(WIDTH, int(cw * scale)), max(HEIGHT, int(ch * scale))
        resized = cover.resize((nw, nh), Image.Resampling.BICUBIC)
        left = max(0, (nw - WIDTH) // 2)
        top = max(0, (nh - HEIGHT) // 2)
        img.paste(resized.crop((left, top, left + WIDTH, top + HEIGHT)), (0, 0))
        veil = Image.new("RGBA", (WIDTH, HEIGHT), (17, 17, 17, 125))
        img.paste(Image.alpha_composite(img.convert("RGBA"), veil).convert("RGB"))
        draw = ImageDraw.Draw(img)

    if niche_id == "roblox-brainrot":
        draw.rectangle((0, 0, WIDTH, HEIGHT), fill=CANVAS)
        draw.rectangle((0, 0, WIDTH, 190), fill=LIME)
        draw.rectangle((0, 190, WIDTH, 198), fill=INK)
        for x in range(0, WIDTH + 60, 90):
            draw.line((x, 190, x, HEIGHT), fill=(225, 222, 212), width=2)
        for y in range(240, HEIGHT, 90):
            draw.line((0, y, WIDTH, y), fill=(225, 222, 212), width=2)
        shift = (t * 48) % 160
        for i in range(6):
            cx = -120 + ((i * 160 + shift) % 960)
            cy = 920 + (i % 2) * 140 + math.sin(t * 1.6 + i) * 14
            size = 58 + (i % 3) * 16
            draw.rectangle((cx + 10, cy + 10, cx + size + 10, cy + size + 10), fill=INK)
            draw.rectangle((cx, cy, cx + size, cy + size), fill=BLUE if i % 2 else LIME, outline=INK, width=4)
        draw.rectangle((0, HEIGHT - 150, WIDTH, HEIGHT), fill=BLUE)
        draw.rectangle((0, HEIGHT - 158, WIDTH, HEIGHT - 150), fill=INK)
    elif niche_id == "car-edits":
        draw.rectangle((0, 0, WIDTH, HEIGHT), fill=INK)
        for i in range(-2, 10):
            x = int(((i * 140 - t * 220) % (WIDTH + 420)) - 210)
            draw.polygon([(x, 0), (x + 46, 0), (x - 170, HEIGHT), (x - 216, HEIGHT)],
                         fill=(24, 24, 34))
        for i in range(3):
            y = 900 + i * 110 + (t * 40) % 110
            draw.line((0, y, WIDTH, y), fill=BLUE, width=3 if i == 1 else 2)
        # Tachometer arc in the lower right
        cx, cy, r = 600, 990, 130
        draw.arc((cx - r, cy - r, cx + r, cy + r), start=150, end=390, fill=(55, 55, 70), width=14)
        sweep = 150 + int(200 * (0.35 + 0.5 * abs(math.sin(t * 0.9))))
        draw.arc((cx - r, cy - r, cx + r, cy + r), start=150, end=sweep, fill=LIME, width=14)
    elif niche_id == "perfume-ads":
        draw.rectangle((0, 0, WIDTH, HEIGHT), fill=CANVAS)
        for y in range(0, HEIGHT, 24):
            shade = 242 - int(10 * (y / HEIGHT))
            draw.line((0, y, WIDTH, y), fill=(shade, shade - 2, shade - 8), width=24)
        zoom = 1.0 + 0.06 * (t / max(total, 1.0))
        bw, bh = int(340 * zoom), int(480 * zoom)
        bx, by = (WIDTH - bw) // 2, 340
        draw.rectangle((bx + 18, by + 18, bx + bw + 18, by + bh + 18), fill=INK)
        draw.rounded_rectangle((bx, by, bx + bw, by + bh), radius=26, fill=PAPER, outline=INK, width=6)
        draw.rectangle((bx + int(bw * 0.34), by - 78, bx + int(bw * 0.66), by), fill=INK)
        draw.rectangle((bx + int(bw * 0.38), by - 98, bx + int(bw * 0.62), by - 78), fill=LIME, outline=INK, width=4)
        draw.rectangle((bx + 22, by + int(bh * 0.34), bx + bw - 22, by + int(bh * 0.66)),
                       fill=LIME, outline=INK, width=4)
        sheen = int(bx + bw * (0.15 + 0.55 * (0.5 + 0.5 * math.sin(t * 0.8))))
        draw.line((sheen, by + 24, sheen - 40, by + bh - 24), fill=(232, 232, 224), width=8)
    elif niche_id == "meme-formats":
        draw.rectangle((0, 0, WIDTH, HEIGHT), fill=PAPER)
        split = 640
        draw.rectangle((0, split, WIDTH, HEIGHT), fill=LIME)
        draw.rectangle((0, split - 5, WIDTH, split + 5), fill=INK)
        draw.rectangle((28, 190, WIDTH - 28, split - 60), outline=(225, 222, 212), width=3)
    else:
        draw.rectangle((0, 0, WIDTH, HEIGHT), fill=CANVAS)


def _draw_chrome(img: Image.Image, niche_id: str, badge: str, target_label: str,
                 counter: str, elapsed: float, total: float, fg, accent):
    draw = ImageDraw.Draw(img)
    on_dark = niche_id == "car-edits"
    badge_fill = LIME if on_dark else INK
    badge_fg = INK if on_dark else PAPER
    badge_text = badge.upper()[:26]
    badge_font = _font("mono", 22)
    tw = draw.textbbox((0, 0), badge_text, font=badge_font)[2]
    _shadow_box(draw, (40, 42, 64 + tw, 98), badge_fill, outline=INK if not on_dark else PAPER,
                width=3, shadow=6, radius=12)
    draw.text((52, 55), badge_text, font=badge_font, fill=badge_fg)

    counter_font = _font("mono", 26)
    cw = draw.textbbox((0, 0), counter, font=counter_font)[2]
    counter_box = (WIDTH - 48 - cw - 28, 42, WIDTH - 48, 98)
    _shadow_box(draw, counter_box, PAPER if on_dark else LIME, outline=INK, width=3, shadow=6, radius=12)
    draw.text((counter_box[0] + 14, 54), counter, font=counter_font, fill=INK)

    label = (target_label or "FINLENS AI")[:30]
    lf = _font("mono", 20)
    lw = draw.textbbox((0, 0), label, font=lf)[2]
    label_box = (40, 118, 64 + lw, 158)
    draw.rounded_rectangle(label_box, radius=10,
                           fill=(28, 28, 28) if on_dark else PAPER,
                           outline=LIME if on_dark else INK, width=2)
    draw.text((52, 126), label, font=lf, fill=LIME if on_dark else INK)

    # Progress bar
    bar = (40, 1178, WIDTH - 40, 1216)
    _shadow_box(draw, bar, PAPER if not on_dark else (30, 30, 40),
                outline=INK if not on_dark else PAPER, width=4, shadow=6, radius=8)
    frac = min(1.0, max(0.0, elapsed / max(total, 0.1)))
    fill_w = int((bar[2] - bar[0] - 8) * frac)
    if fill_w > 4:
        draw.rounded_rectangle((bar[0] + 4, bar[1] + 4, bar[0] + 4 + fill_w, bar[3] - 4),
                               radius=4, fill=LIME)
    footer_font = _font("mono", 18)
    footer_color = PAPER if (on_dark or niche_id == "roblox-brainrot") else MUTED
    draw.text((40, 1230), "FINLENS AI / WALL STREET IN PLAIN ENGLISH",
              font=footer_font, fill=footer_color)


def _draw_caption(img: Image.Image, niche_id: str, text: str, elapsed_in_seg: float,
                  fg, accent, beat_idx: int, tag: str):
    draw = ImageDraw.Draw(img)
    on_dark = niche_id == "car-edits"
    box_fill = PAPER if on_dark else (LIME if (niche_id == "roblox-brainrot" and beat_idx % 2 == 0) else PAPER)
    box_outline = LIME if (on_dark and beat_idx % 2 == 0) else INK
    kind = "display" if niche_id == "meme-formats" else ("serif" if niche_id == "perfume-ads" else "bold")

    ease = min(1.0, max(0.0, elapsed_in_seg / 0.34))
    ease = 1.0 - (1.0 - ease) ** 3
    slide = int((1.0 - ease) * (60 if beat_idx % 2 == 0 else -60))
    bob = int(math.sin(elapsed_in_seg * 2.6) * 4)
    x0 = max(10, 42 + slide)
    x1 = min(WIDTH - 10, WIDTH - 42 + slide)
    y0, y1 = 520 + bob, 900 + bob

    lines, font = _fit_text(draw, text or "", 560, 300, kind, 62 if kind != "display" else 68, 32)
    line_h = int(font.size * 1.2)
    total_h = len(lines) * line_h
    top = y0 + (y1 - y0 - total_h) // 2
    _shadow_box(draw, (x0, y0, x1, y1), box_fill, outline=box_outline, width=6, shadow=12, radius=20)
    draw.rounded_rectangle((x0 + 24, y0 + 20, x0 + 118, y0 + 32), radius=6,
                           fill=BLUE if niche_id == "perfume-ads" else (LIME if box_fill == PAPER else INK))
    centered = niche_id in ("meme-formats", "perfume-ads")
    for i, line in enumerate(lines):
        bbox = draw.textbbox((0, 0), line, font=font)
        tw = bbox[2] - bbox[0]
        tx = x0 + (x1 - x0 - tw) // 2 if centered else x0 + 32
        ty = top + i * line_h
        draw.text((tx, ty), line, font=font, fill=INK)

    scene_font = _font("mono", 18)
    cue = str(tag or "").upper()[:56]
    cue_color = (185, 185, 195) if on_dark else MUTED
    draw.text((44, 1090), cue, font=scene_font, fill=cue_color)


def _make_frame(niche_id: str, badge: str, target_label: str, counter: str,
                caption: str, cue: str, elapsed: float, total: float,
                seg_elapsed: float, beat_idx: int, tag: str, cover=None) -> Image.Image:
    img = Image.new("RGB", (WIDTH, HEIGHT), CANVAS)
    _draw_backdrop(img, niche_id, elapsed, total, cover=cover)
    fg, accent = (PAPER, LIME) if niche_id == "car-edits" else (INK, LIME)
    _draw_chrome(img, niche_id, badge, target_label, counter, elapsed, total, fg, accent)
    _draw_caption(img, niche_id, caption, seg_elapsed, fg, accent, beat_idx, tag)
    return img


async def _synthesize_all(texts: list[str], out_dir: Path) -> list[Path | None]:
    async def one(idx: int, text: str):
        target = out_dir / f"seg_{idx:02d}.mp3"
        try:
            comm = edge_tts.Communicate(text or " ", VOICE, rate=RATE)
            await comm.save(str(target))
            if target.exists() and target.stat().st_size > 500:
                return target
        except Exception:
            return None
        return None

    return list(await asyncio.gather(*(one(i, t) for i, t in enumerate(texts))))


def _probe_duration(path: str | Path) -> float:
    try:
        out = subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
            stderr=subprocess.DEVNULL, timeout=15,
        )
        return float(str(out.decode("utf-8", "replace")).strip())
    except (subprocess.SubprocessError, ValueError, OSError):
        return 0.0


def video_duration(path: str) -> float:
    """ffprobe duration in seconds, 0.0 on failure."""
    return _probe_duration(path)


def _write_silence(path: Path, seconds: float):
    rate = 24000
    frames = max(1, int(round(rate * seconds)))
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(b"\x00\x00" * frames)


def _to_wav(mp3: Path, wav_path: Path):
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3),
         "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", str(wav_path)],
        check=True, timeout=60, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )


def _concat_wavs(paths: list[Path], out_path: Path):
    list_path = out_path.parent / "concat.txt"
    with list_path.open("w", encoding="utf-8") as fh:
        for p in paths:
            fh.write(f"file '{p.as_posix()}'\n")
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
         "-i", str(list_path), "-c:a", "pcm_s16le", str(out_path)],
        check=True, timeout=60, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    return out_path


def _audio_track(texts: list[str], durations: list[float], work: Path) -> Path:
    mp3s = asyncio.run(_synthesize_all(texts, work)) if texts else []
    pieces: list[Path] = []
    for idx, (mp3, duration) in enumerate(zip(mp3s, durations)):
        wav_path = work / f"piece_{idx:02d}.wav"
        if mp3 is not None and _probe_duration(mp3) > 0.15:
            try:
                _to_wav(mp3, wav_path)
                pieces.append(wav_path)
            except (subprocess.SubprocessError, OSError):
                _write_silence(wav_path, duration)
                pieces.append(wav_path)
        else:
            _write_silence(wav_path, duration)
            pieces.append(wav_path)
        pad_path = work / f"pad_{idx:02d}.wav"
        _write_silence(pad_path, PAD_SECONDS)
        pieces.append(pad_path)
    combined = work / "combined.wav"
    _concat_wavs(pieces, combined)
    return combined


def _pad_durations(durations: list[float]) -> list[float]:
    total = sum(durations) + len(durations) * PAD_SECONDS
    if total < MIN_DURATION:
        extra = (MIN_DURATION + 0.6 - total) / len(durations)
        durations = [d + extra for d in durations]
    elif total > MAX_DURATION - 1.0:
        scale = (MAX_DURATION - 1.0 - len(durations) * PAD_SECONDS) / max(0.1, sum(durations))
        durations = [d * scale for d in durations]
    return durations


def render_video(script: dict, out_path: str, image_path: str | None = None) -> str:
    """Render script dict to a vertical 720x1280 MP4. Returns out_path."""
    script = script if isinstance(script, dict) else {}
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    niche_id = str(script.get("niche_id") or "roblox-brainrot")
    target_label = str(script.get("target_label") or script.get("target_id") or "FinLens AI")
    badge = _NICHE_NAMES.get(niche_id, niche_id.replace("-", " ").upper()[:26])
    beats = script.get("beats") if isinstance(script.get("beats"), list) else []
    beats = [b for b in beats[:5] if isinstance(b, dict)]
    while len(beats) < 5:
        beats.append({})

    segments = [
        ("HOOK", str(script.get("hook") or target_label), "Opening hook / first 2 seconds"),
    ]
    for idx, beat in enumerate(beats, 1):
        segments.append((
            f"{idx:02d}/05",
            str(beat.get("caption") or script.get("hook") or target_label),
            str(beat.get("visual_cue") or f"Beat {idx} visual"),
        ))
    segments.append(("PUNCH", str(script.get("punchline") or "Plain English takeaway"), "Punchline reveal"))
    segments.append(("CTA", str(script.get("cta") or "Follow FinLens AI to learn finance in your language."),
                     "Follow FinLens AI"))

    texts = [seg[1] for seg in segments]
    fallback_durations = [max(2.0, min(5.2, len(t.split()) * 0.42 + 0.5)) for t in texts]

    with tempfile.TemporaryDirectory(prefix="finlens_video_") as tmp:
        work = Path(tmp)
        audio_path = _audio_track(texts, list(fallback_durations), work)
        measured = [max(0.15, _probe_duration(work / f"piece_{i:02d}.wav") - PAD_SECONDS)
                    for i in range(len(segments))]
        if any(measured):
            # Use real measured speech durations, with a short floor for very fast lines.
            durations = [max(1.8, m) if m > 0.15 else fallback_durations[i]
                         for i, m in enumerate(measured)]
        else:
            durations = fallback_durations
        durations = _pad_durations(durations)

        for idx, dur in enumerate(durations[1:6], 1):
            beats[idx - 1]["duration"] = round(dur, 2)
        script["beats"] = beats
        total = round(sum(durations) + len(durations) * PAD_SECONDS, 3)
        script["duration_est"] = total

        # Rebuild the timeline pads if padding was adjusted for the 20-50s window.
        for i, dur in enumerate(durations):
            piece = work / f"piece_{i:02d}.wav"
            if not piece.exists():
                _write_silence(piece, dur)
        combined = _concat_wavs([work / f"piece_{i:02d}.wav" for i in range(len(segments))]
                                + [work / f"pad_{i:02d}.wav" for i in range(len(segments))],
                                audio_path)
        probed = _probe_duration(combined)
        if probed > 0:
            total = round(min(probed, total + 0.1), 3)

        cover = None
        if image_path:
            try:
                with Image.open(image_path) as im:
                    cover = im.convert("RGB")
            except (OSError, ValueError):
                cover = None

        cmd = [
            "ffmpeg", "-y", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WIDTH}x{HEIGHT}",
            "-r", str(FPS), "-i", "pipe:0",
            "-i", str(combined),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "28",
            "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-c:a", "aac", "-b:a", "96k", "-ar", "24000", "-ac", "1",
            "-movflags", "+faststart", "-t", f"{total:.3f}",
            str(out),
        ]
        stderr_log = work / "ffmpeg.log"
        with stderr_log.open("wb") as err_fh:
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=err_fh)
            try:
                assert proc.stdin is not None
                cursor = 0.0
                for seg_i, (counter, caption, cue) in enumerate(segments):
                    seg_dur = durations[seg_i]
                    n_frames = max(1, int(round(seg_dur * FPS)))
                    for f_i in range(n_frames):
                        seg_elapsed = f_i / FPS
                        t = cursor + seg_elapsed
                        frame = _make_frame(
                            niche_id, badge, target_label, counter, caption, cue,
                            t, total, seg_elapsed, seg_i, counter, cover=cover,
                        )
                        proc.stdin.write(frame.tobytes())
                    cursor += seg_dur
                proc.stdin.close()
            except Exception as exc:
                try:
                    proc.stdin.close()
                except Exception:
                    pass
                proc.kill()
                proc.wait()
                detail = stderr_log.read_text(encoding="utf-8", errors="replace")[-800:]
                raise RuntimeError(f"frame stream failed: {exc}; ffmpeg: {detail}") from exc
            code = proc.wait()
        if code != 0:
            detail = stderr_log.read_text(encoding="utf-8", errors="replace")[-800:]
            raise RuntimeError(f"ffmpeg failed ({code}): {re.sub(chr(10), ' ', detail)}")
    return str(out)
