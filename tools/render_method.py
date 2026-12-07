"""Render the silent EtaEarth method film, poster, and optional captions."""

import argparse
import math
from functools import lru_cache
from pathlib import Path
import subprocess

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont, ImageOps


ASSETS = Path(__file__).resolve().parents[1] / "assets"
SIZE = (1280, 720)
FPS = 24
INK = "#f2f2ff"
MUTED = "#b0b7d3"
ACCENT = "#cba8fa"
BLUE = "#a8c2ff"
LINE = "#5b547c"
SURFACE = "#201d37"
SPATIAL_TASKS = (("block", "Block"), ("saliency", "Saliency-guided"), ("region", "Next-region"))
SCENES = (
    (0, "EtaEarth", "One Earth, observed at different scales, wavelengths, and times."),
    (5, "Sensor-adaptive tokenization", "Adapt patch sizes and spectral kernels while preserving acquisition times."),
    (13, "Wavelength-aware projection", "Interpolate neighboring kernels within the same spectral domain."),
    (18, "Hierarchical encoding", "Model each modality on its native grid, then align and fuse across modalities."),
    (28, "Layer-looped architecture", "Complete all repeats of Group A, then repeat Group B using its own shared weights."),
    (36, "Loop-conditioned residual modulation", "The layer index, loop count, and current step condition separate residual scales."),
    (44, "Elastic-depth training and inference", "Pretrain at multiple depths, then choose loop counts for downstream training and inference."),
    (54, "Structured spatial prediction", "A student predicts withheld spatial features. A momentum teacher supplies latent targets."),
    (62, "Historical-to-future forecasting", "Use historical observations to predict future latent states at queried times and locations."),
    (70, "EtaEarth", "Multisensor observations, shared layers, and unified spatiotemporal latent prediction."),
)
DURATION = 75


def smooth(value):
    value = min(1.0, max(0.0, value))
    return value * value * (3.0 - 2.0 * value)


class Film:
    def __init__(self, font_dir):
        self.font_dir = font_dir
        self.earth = Image.open(ASSETS / "earth-orbit.webp").convert("RGB")
        self.tiles = [Image.open(ASSETS / f"tile-{name}.webp").convert("RGBA")
                      for name in ("aerial", "optical", "sar", "hyper")]
        self.examples = {
            (name, role): Image.open(ASSETS / f"prediction-{name}-{role}.webp").convert("RGB")
            for name in ("block", "saliency", "region", "sequence")
            for role in ("context", "target")
        }
        self.grid = self.make_grid()
        self.wordmark, self.wordmark_mask = self.make_wordmark()

    @lru_cache(maxsize=None)
    def font(self, size, bold=False):
        weight = "Bold" if bold else "Medium"
        return ImageFont.truetype(str(self.font_dir / f"Montserrat-{weight}.otf"), size)

    def text(self, draw, xy, text, size=24, fill=INK, bold=False, anchor="la"):
        draw.text(xy, text, font=self.font(size, bold), fill=fill, anchor=anchor)

    def make_wordmark(self):
        mask = Image.new("L", (660, 155))
        self.text(ImageDraw.Draw(mask), (0, 0), "EtaEarth", 116, 255, True)
        width = mask.getbbox()[2]
        ramp = Image.new("RGB", (2, 1))
        ramp.putdata([(193, 139, 236), (154, 186, 255)])
        return ramp.resize((width, mask.height), Image.Resampling.BILINEAR), mask.crop((0, 0, width, mask.height))

    @staticmethod
    def make_grid():
        small = Image.new("RGB", (160, 90))
        small.putdata([
            (12 + round(18 * level), 14 + round(13 * level), 28 + round(28 * level))
            for y in range(90) for x in range(160)
            for level in [max(0, 1 - math.hypot((x - 110) / 130, (y - 45) / 65))]
        ])
        base = small.resize(SIZE, Image.Resampling.BICUBIC)
        draw = ImageDraw.Draw(base)
        for x in range(64, SIZE[0], 24):
            for y in range(244, 617, 24):
                draw.ellipse((x, y, x + 1, y + 1), fill="#3b3960")
        return base

    def tile(self, frame, box, index):
        x, y, w, h = box
        draw = ImageDraw.Draw(frame)
        draw.rounded_rectangle((x, y, x + w, y + h), 5, fill="white", outline=LINE, width=2)
        img = ImageOps.contain(self.tiles[index], (w - 4, h - 4), Image.Resampling.LANCZOS)
        frame.paste(img, (x + (w - img.width) // 2, y + (h - img.height) // 2), img)

    def prediction_image(self, frame, example, role, x, y, width, height):
        image = ImageOps.pad(self.examples[example, role], (width, height), Image.Resampling.LANCZOS, color="white")
        frame.paste(image, (x, y))

    @lru_cache(maxsize=None)
    def diagram(self, name, width, height):
        with Image.open(ASSETS / f"{name}.webp") as image:
            return ImageOps.pad(image.convert("RGB"), (width, height), Image.Resampling.LANCZOS, color="white")

    def box(self, draw, bounds, label, color=ACCENT, size=21, fill=SURFACE):
        x0, y0, x1, y1 = bounds
        draw.rounded_rectangle(bounds, radius=9, outline=color, width=2, fill=fill)
        self.text(draw, ((x0 + x1) / 2, (y0 + y1) / 2), label, size, color, True, "mm")

    @staticmethod
    def wire(draw, points, progress, color=ACCENT):
        draw.line(points, fill=LINE, width=2, joint="curve")
        distances = [math.dist(a, b) for a, b in zip(points, points[1:])]
        distance = min(.999, max(0, progress)) * sum(distances)
        for (x0, y0), (x1, y1), length in zip(points, points[1:], distances):
            if distance < length:
                ratio = distance / length
                x, y = x0 + ratio * (x1 - x0), y0 + ratio * (y1 - y0)
                draw.ellipse((x - 8, y - 8, x + 8, y + 8), fill="#554574")
                draw.ellipse((x - 4, y - 4, x + 4, y + 4), fill=color)
                break
            distance -= length

    def cover(self, time, closing=False):
        width = round(SIZE[0] * (1.0 + smooth(time / 8) * .07))
        frame = ImageOps.fit(self.earth, (width, round(width * 9 / 16)), centering=(.5, .46))
        frame = frame.crop((width - SIZE[0], 0, width, SIZE[1]))
        shade = Image.new("RGB", SIZE, "#100e21")
        mask = Image.new("L", (SIZE[0], 1))
        mask.putdata([round(225 * (1 - smooth((x - 120) / 900)) + 18) for x in range(SIZE[0])])
        frame = Image.composite(shade, frame, mask.resize(SIZE))
        draw = ImageDraw.Draw(frame)
        self.text(draw, (72, 205), "EARTH OBSERVATION FOUNDATION MODEL", 18, ACCENT, True)
        frame.paste(self.wordmark, (65, 242), self.wordmark_mask)
        copy = ("Shared layers. Adjustable depth.", "Unified spatiotemporal latent prediction.") if closing else (
            "Elastic-Depth Multimodal", "Earth Observation Foundation Model")
        for i, line in enumerate(copy):
            self.text(draw, (73, 391 + i * 41), line, 30, "#d9def5")
        return frame

    def sensors(self, frame, draw, time):
        panels = (
            ("spatial", "Adapt patch size to GSD"),
            ("spectral", "Interpolate kernels by wavelength"),
            ("temporal", "Keep time-indexed tokens"),
        )
        for i, (name, caption) in enumerate(panels):
            x = 72 + i * 384
            frame.paste(self.diagram(f"tokenizer-{name}", 368, 252), (x, 240))
            self.text(draw, (x + 184, 521), caption, 17, INK, True, "mm")
        for i, label in enumerate(("Aerial", "Multispectral", "SAR", "Hyperspectral")):
            x = 95 + i * 282
            self.tile(frame, (x, 565, 68, 52), i)
            self.text(draw, (x + 78, 591), label, 18, MUTED, False, "lm")

    def kernels(self, frame, draw, time):
        frame.paste(self.diagram("wavelength-aware-projection", 1000, 332), (140, 235))
        self.text(draw, (640, 612), "SAR adds a polarization-specific residual for VV or VH.", 19, MUTED, False, "mm")

    def hierarchy(self, frame, draw, time):
        frame.paste(self.diagram("encoder-hierarchy", 355, 324), (72, 241))
        frame.paste(self.diagram("encoder-fusion", 720, 204), (490, 282))
        self.wire(draw, [(431, 384), (485, 384)], (time * .44) % 1, BLUE)
        self.text(draw, (250, 594), "Layer-looped encoders", 20, BLUE, True, "mm")
        self.text(draw, (850, 516), "Spatial alignment and cross-modal fusion", 20, ACCENT, True, "mm")
        self.text(draw, (850, 548), "Time-resolved features and a fused spatial map", 18, MUTED, False, "mm")

    def depth(self, frame, draw, time):
        frame.paste(self.diagram("encoder-loops", 588, 369), (72, 239))
        count = 1 if time < 2.4 else 3
        step_time = time if count == 1 else time - 2.4
        active = min(2 * count - 1, int(step_time / .82))
        self.text(draw, (696, 242), "EtaEarth-Base · one layer per group", 20, MUTED)
        self.box(draw, (696, 281, 814, 328), f"K = {count}", ACCENT, 24)
        for i, (label, color) in enumerate((("A", ACCENT), ("B", BLUE))):
            y = 353 + i * 79
            self.text(draw, (696, y + 23), f"Group {label}", 20, color, True, "lm")
            for j in range(count):
                x = 817 + j * 89
                cell = i * count + j
                fill = "#594279" if cell == active else SURFACE
                edge = color if cell <= active else LINE
                self.box(draw, (x, y, x + 72, y + 46), label, edge, 24, fill)
        self.text(draw, (696, 530), f"{2 * count} layer applications per encoder", 23, INK, True)
        self.text(draw, (696, 570), "2 distinct layers in either configuration", 19, MUTED)

    def residual_modulation(self, frame, draw, time):
        frame.paste(self.diagram("encoder-lrm", 369, 405), (97, 232))
        self.text(draw, (542, 258), "Loop-conditioned Residual Modulator (LRM)", 24, INK, True)
        step = 1 + int(time / 1.1) % 3
        self.box(draw, (542, 323, 822, 382), f"K = 3  ·  step {step} of 3", ACCENT, 23)
        self.text(draw, (542, 427), "Inputs: layer index, r / K, and 1 / K", 21, MUTED)
        self.wire(draw, [(823, 352), (883, 352), (883, 312), (918, 312)], (time * .6) % 1, BLUE)
        self.wire(draw, [(823, 352), (883, 352), (883, 396), (918, 396)], (time * .6 - .2) % 1, ACCENT)
        self.box(draw, (920, 286, 1196, 338), "Attention residual", BLUE, 19)
        self.box(draw, (920, 370, 1196, 422), "Feed-forward residual", ACCENT, 19)
        self.text(draw, (542, 524), "Inverse-loop scaling moderates", 23, INK, True)
        self.text(draw, (542, 558), "how much the residuals accumulate.", 23, INK, True)

    def training_and_inference(self, frame, draw, time):
        cards = (
            ("Warm-up", "Student K = 3", "First 15% of pretraining"),
            ("Elastic pretraining", "Student K = 1, 2, or 3", "Sampled each optimization step"),
            ("Downstream adaptation", "Choose train and inference K", "Inference depth can exceed training depth"),
        )
        active = min(2, int(time / 3))
        for i, (title, setting, detail) in enumerate(cards):
            x = 72 + i * 386
            edge = ACCENT if i == active else LINE
            draw.rounded_rectangle((x, 270, x + 365, 455), 10, fill=SURFACE, outline=edge, width=2)
            self.text(draw, (x + 182, 310), title, 23, INK, True, "mm")
            self.text(draw, (x + 182, 360), setting, 20, ACCENT, True, "mm")
            self.text(draw, (x + 182, 412), detail, 15, MUTED, False, "mm")
        draw.line((72, 487, 823, 487), fill=BLUE, width=2)
        self.text(draw, (447, 528), "Momentum teacher stays at K = 3 throughout pretraining.", 20, BLUE, False, "mm")
        self.text(draw, (640, 604), "The shared backbone keeps the same parameter count at every depth.", 20, MUTED, False, "mm")

    def spatial(self, frame, draw, time):
        for i, (name, label) in enumerate(SPATIAL_TASKS):
            x = 70 + i * 387
            draw.rounded_rectangle((x, 256, x + 366, 564), 10, fill=SURFACE, outline=LINE, width=2)
            self.text(draw, (x + 183, 295), label, 26, INK, True, "mm")
            self.prediction_image(frame, name, "context", x + 20, 336, 146, 146)
            self.prediction_image(frame, name, "target", x + 200, 336, 146, 146)
            self.wire(draw, [(x + 169, 409), (x + 197, 409)], (time * .56 - i * .22) % 1)
            self.text(draw, (x + 93, 514), "Context", 18, BLUE, True, "mm")
            self.text(draw, (x + 273, 514), "Target", 18, ACCENT, True, "mm")
        self.text(draw, (70, 595), "Spatial examples from the EtaEarth paper", 18, MUTED)

    def temporal(self, frame, draw, time):
        self.prediction_image(frame, "sequence", "context", 144, 252, 220, 270)
        self.prediction_image(frame, "sequence", "target", 916, 252, 220, 270)
        self.wire(draw, [(364, 387), (490, 387)], (time * .52) % 1, BLUE)
        self.box(draw, (490, 351, 790, 423), "Latent forecasting", ACCENT, 23)
        self.wire(draw, [(790, 387), (916, 387)], (time * .52 - .24) % 1)
        self.text(draw, (254, 552), "Context · historical observations", 19, BLUE, True, "mm")
        self.text(draw, (1026, 552), "Target · future observations", 19, ACCENT, True, "mm")
        self.text(draw, (640, 607), "Future targets receive unimodal supervision.", 19, MUTED, False, "mm")

    def frame(self, time):
        index = max(i for i, (start, _, _) in enumerate(SCENES) if time >= start)
        start, title, subtitle = SCENES[index]
        local = time - start
        if index in (0, len(SCENES) - 1):
            frame = self.cover(local, index != 0)
        else:
            frame = self.grid.copy()
            draw = ImageDraw.Draw(frame)
            self.text(draw, (70, 48), "ETAEARTH   /   METHOD", 17, ACCENT, True)
            self.text(draw, (67, 85), title, 52, INK, True)
            self.text(draw, (70, 159), subtitle, 20, MUTED)
            draw.line((70, 211, 1210, 211), fill=LINE, width=1)
            scenes = (
                self.sensors, self.kernels, self.hierarchy, self.depth,
                self.residual_modulation, self.training_and_inference, self.spatial, self.temporal,
            )
            scene = scenes[index - 1]
            scene(frame, draw, local)
        draw = ImageDraw.Draw(frame)
        draw.rounded_rectangle((71, 656, 1208, 660), 2, fill=LINE)
        draw.rounded_rectangle((71, 656, max(75, round(71 + 1137 * time / DURATION)), 660), 2, fill=ACCENT)
        if local < .28 and index > 0:
            frame = Image.blend(Image.new("RGB", SIZE, "#0c0e1c"), frame, smooth(local / .28))
        return frame


def caption_time(seconds):
    minutes, seconds = divmod(seconds, 60)
    return f"{minutes:02d}:{seconds:02d}.000"


def write_captions():
    captions = ["WEBVTT", ""]
    for i, (start, _, line) in enumerate(SCENES):
        end = SCENES[i + 1][0] if i + 1 < len(SCENES) else DURATION
        captions.extend((f"{caption_time(start)} --> {caption_time(end)}", line, ""))
    (ASSETS / "method-captions.vtt").write_text("\n".join(captions) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font-dir", type=Path, default=Path("/usr/share/fonts/julietaula-montserrat"),
                        help="Directory containing Montserrat-Bold.otf and Montserrat-Medium.otf")
    args = parser.parse_args()
    film = Film(args.font_dir)
    film.cover(2).save(ASSETS / "method-poster.webp", quality=90, method=5)
    write_captions()

    output = ASSETS / "etaearth-method.mp4"
    temporary = output.with_suffix(".tmp.mp4")
    command = [
        imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y",
        "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", "1280x720",
        "-framerate", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-threads", "4",
        "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", str(temporary),
    ]
    try:
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            for index in range(FPS * DURATION):
                encoder.stdin.write(film.frame(index / FPS).tobytes())
            encoder.stdin.close()
            if encoder.wait() != 0:
                raise RuntimeError("FFmpeg could not encode the method film")
        temporary.replace(output)
    finally:
        temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
