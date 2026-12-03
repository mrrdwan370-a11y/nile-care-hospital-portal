#!/usr/bin/env python3
"""Render a terminal session (script(1) typescript + timing) into an MP4."""
import os
import re
import subprocess

from PIL import Image, ImageDraw, ImageFont

LOG = "/tmp/demo.log"
TIMING = "/tmp/demo.time"
OUTDIR = "/downloads/cyberproject/recording/frames"
OUT = "/downloads/cyberproject/recording/practical-demo.mp4"

W, H = 1920, 1080
MARGIN = 34
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
FSIZE = 19
FPS = 12
MAX_GAP = 1.8
LINE_H = 26
BG = (13, 17, 23)
FG = (201, 209, 217)
TEAL = (86, 214, 199)
AMBER = (240, 180, 90)
DIM = (120, 140, 155)
RED = (255, 123, 114)
GREEN = (126, 231, 135)


def load_timing():
    total_t, total_b = 0.0, 0
    marks = [(0.0, 0)]
    for line in open(TIMING, "r", errors="replace"):
        parts = line.split()
        if len(parts) < 2:
            continue
        try:
            delay = float(parts[0]); nbytes = int(parts[1])
        except ValueError:
            continue
        total_t += delay
        total_b += nbytes
        marks.append((total_t, total_b))
    return marks


def build_text():
    raw = open(LOG, "rb").read().decode("utf-8", "replace")
    raw = raw.replace("\r\n", "\n").replace("\r", "")
    raw = re.sub(r"^Script started on[^\n]*\n", "", raw)
    raw = re.sub(r"\nScript done on[^\n]*\n?$", "\n", raw)
    return raw


def color_for(line):
    s = line.strip()
    if s.startswith("====="):
        return AMBER
    if s.startswith("$ "):
        return TEAL
    if "HTTP 429" in line or "locked" in line:
        return RED
    if "leaked:" in line:
        return RED
    if "-> HTTP 4" in line or s.startswith("HTTP 4"):
        return GREEN
    if s.startswith("PART") or s.startswith("CYBERSECURITY"):
        return AMBER
    if s.startswith("|") or s.startswith("+"):
        return (170, 200, 210)
    if s.startswith("["):
        return DIM
    return FG


def blocks(text):
    """Split the session into display blocks and pace them for readability."""
    parts = re.split(r"\n\s*\n", text)
    out = []
    for p in parts:
        p = p.strip("\n")
        if not p.strip():
            continue
        out.append(p)
    return out


def main():
    text = build_text()
    font = ImageFont.truetype(FONT_PATH, FSIZE)
    bold = ImageFont.truetype(FONT_BOLD, FSIZE)

    bl = blocks(text)
    # timeline: each block is revealed in one go and held long enough to read
    timeline = []
    t = 0.6
    for b in bl:
        nlines = b.count("\n") + 1
        hold = min(6.0, 0.9 + 0.30 * nlines)
        timeline.append((t, b))
        t += hold
    end_video = t + 3.0

    os.makedirs(OUTDIR, exist_ok=True)
    for f in os.listdir(OUTDIR):
        os.remove(os.path.join(OUTDIR, f))

    max_lines = (H - 2 * MARGIN - 30) // LINE_H
    char_w = font.getlength("M")
    max_cols = int((W - 2 * MARGIN - 30) / char_w)

    def state_at(t):
        shown = []
        for vt, b in timeline:
            if vt <= t:
                shown.append(b)
            else:
                break
        return shown

    n_frames = int(end_video * FPS)
    for i in range(n_frames):
        t = i / FPS
        shown = state_at(t)
        out = []
        for b in shown:
            for ln in b.split("\n"):
                while len(ln) > max_cols:
                    out.append(ln[:max_cols]); ln = ln[max_cols:]
                out.append(ln)
            out.append("")
        visible = out[-max_lines:]
        img = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(img)
        d.rectangle([0, 0, W, 44], fill=(22, 27, 34))
        for j, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
            d.ellipse([20 + j * 26, 15, 34 + j * 26, 29], fill=c)
        d.text((W // 2 - 130, 13), "attack session - 127.0.0.1", font=font, fill=DIM)
        y = MARGIN + 34
        for ln in visible:
            d.text((MARGIN, y), ln, font=(bold if ln.startswith("===") else font), fill=color_for(ln))
            y += LINE_H
        if int(t * 2) % 2 == 0 and visible:
            cw = font.getlength(visible[-1]) if visible[-1] else 0
            d.rectangle([MARGIN + cw + 2, y - LINE_H + 4, MARGIN + cw + 12, y - 4], fill=TEAL)
        img.save(os.path.join(OUTDIR, "f%05d.png" % i))

    print("blocks", len(bl), "frames", n_frames, "video seconds", round(end_video, 1))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS),
                    "-i", os.path.join(OUTDIR, "f%05d.png"),
                    "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT], check=True)
    print("wrote", OUT, os.path.getsize(OUT) // 1024, "KB")


if __name__ == "__main__":
    main()
