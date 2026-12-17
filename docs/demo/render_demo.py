"""Render a terminal recording (MP4 + GIF) from a transcript of real command output.

Transcript format (UTF-8):
  $ command          -> typed out character by character
  @pause 1.5         -> hold for N seconds
  @clear             -> clear the screen
  anything else      -> printed as output (streamed line by line)

Usage: python render_demo.py transcript.txt out_basename
Requires Pillow and ffmpeg on PATH.
"""
import re
import subprocess
import sys
from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 720
FPS = 20
PAD_X, TOP = 28, 64
FONT_PATHS = ["C:/Windows/Fonts/CascadiaMono.ttf", "/System/Library/Fonts/Menlo.ttc",
              "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"]
SIZE = 17
font = next((ImageFont.truetype(p, SIZE) for p in FONT_PATHS if __import__("os").path.exists(p)), ImageFont.load_default())
bold = font
CW = font.getlength("M")
LH = int(SIZE * 1.45)
COLS = int((W - 2 * PAD_X) // CW)
ROWS = (H - TOP - 20) // LH

BG, BAR, FG, DIM = (13, 17, 23), (22, 27, 34), (230, 237, 243), (139, 148, 158)
SEV = {"[CRITICAL]": (248, 81, 73), "[HIGH]": (219, 109, 40), "[MEDIUM]": (210, 153, 34),
       "[LOW]": (88, 166, 255), "[INFO]": DIM}
PROMPT = (63, 185, 80)
ACCENT = (188, 140, 255)


def color_for(line):
    for k, c in SEV.items():
        if line.startswith(k):
            return c
    if re.match(r"^(VERDICT|Verdict|COMPROMISED)", line) or "COMPROMISED" in line[:40]:
        return (248, 81, 73)
    if line.startswith(("exit=0", "Counts: {'CRITICAL': 0")):
        return PROMPT
    if line.startswith("exit="):
        return (248, 81, 73)
    if line.startswith(("#", "==", "--")) or re.match(r"^[A-Z][A-Za-z /&()-]+:$", line):
        return ACCENT
    return FG


def wrap(line):
    import textwrap
    if len(line) <= COLS:
        return [line]
    ind = len(line) - len(line.lstrip()) + (3 if re.match(r"^\s*(\d+\.|-)\s", line) else 2)
    return textwrap.wrap(line, COLS, subsequent_indent=" " * ind, break_long_words=True) or [line]


class Term:
    def __init__(self, title):
        self.lines = []  # list of (text, color, is_prompt)
        self.title = title
        self.frames = []

    def frame(self, cursor=False):
        im = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, W, 40], fill=BAR)
        for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
            d.ellipse([18 + i * 22, 14, 30 + i * 22, 26], fill=c)
        d.text((W / 2, 20), self.title, font=font, fill=DIM, anchor="mm")
        vis = self.lines[-ROWS:]
        for r, (t, c, p) in enumerate(vis):
            y = TOP + r * LH
            if p:
                d.text((PAD_X, y), "$", font=bold, fill=PROMPT)
                d.text((PAD_X + 2 * CW, y), t, font=font, fill=FG)
            else:
                d.text((PAD_X, y), t, font=font, fill=c)
        if cursor and vis:
            t, c, p = vis[-1]
            x = PAD_X + (len(t) + (2 if p else 0)) * CW
            d.rectangle([x, TOP + (len(vis) - 1) * LH + 2, x + CW - 2, TOP + len(vis) * LH - 4], fill=FG)
        return im

    def hold(self, secs, cursor=True):
        n = max(1, int(secs * FPS))
        for i in range(n):
            self.frames.append(self.frame(cursor and (i // (FPS // 2)) % 2 == 0))

    def type_cmd(self, cmd):
        self.lines.append(("", FG, True))
        self.hold(0.4)
        for i, ch in enumerate(cmd):
            t, c, p = self.lines[-1]
            self.lines[-1] = (t + ch, c, p)
            if len(self.lines[-1][0]) > COLS - 2:  # soft wrap long commands
                self.lines.append(("  ", FG, False))
            if i % 2 == 0:
                self.frames.append(self.frame(True))
        self.hold(0.5)

    def output(self, line, per_line=0.06):
        for part in wrap(line):
            self.lines.append((part, color_for(line), False))
            self.hold(per_line, cursor=False)


def main(src, out):
    term = Term("agent-config-audit — demo")
    for raw in open(src, encoding="utf-8").read().splitlines():
        if raw.startswith("$ "):
            term.type_cmd(raw[2:])
        elif raw.startswith("@pause"):
            term.hold(float(raw.split()[1]))
        elif raw == "@clear":
            term.lines = []
            term.hold(0.2)
        else:
            term.output(raw)
    term.hold(2.5)
    print(f"{len(term.frames)} frames, {len(term.frames)/FPS:.1f}s")

    ff = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
          "-r", str(FPS), "-i", "-"]
    p = subprocess.Popen(ff + ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23",
                               "-movflags", "+faststart", f"{out}.mp4"], stdin=subprocess.PIPE)
    for f in term.frames:
        p.stdin.write(f.tobytes())
    p.stdin.close(); p.wait()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{out}.mp4", "-vf",
                    "fps=10,scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=64[p];[b][p]paletteuse=dither=none",
                    f"{out}.gif"], check=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
