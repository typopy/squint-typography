#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""squint. — Visual proofreading for typography."""

__version__ = "0.1.0"

import sys
import os
import math
import shutil
import subprocess
from pathlib import Path
from collections import defaultdict, OrderedDict
from bisect import bisect_left, bisect_right
from statistics import median
import pymupdf as fitz

from PIL import Image, ImageFilter, ImageStat, ImageDraw

from PySide6.QtCore import Qt, QTimer, QEvent
from PySide6.QtGui import QPixmap, QImage, QShortcut, QKeySequence, QIcon, QAction
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel,
    QPushButton, QSlider, QSpinBox, QFileDialog,
    QScrollArea, QHBoxLayout, QVBoxLayout,
    QGroupBox, QMessageBox, QCheckBox
)


# -----------------------------------------------------
# Typographic analysis (independent of Qt)
# -----------------------------------------------------

def prepare_analysis(page, image, dpi):
    """Extract reusable text geometry and raster measurements.

    PDF word positions provide the geometry; the rendered image
    confirms whitespace and provides local gray values.
    """
    prepared = {"blocks": [], "lines": 0, "note": ""}
    if page.rotation:
        prepared["note"] = "Rotated PDF page: analysis unavailable."
        return prepared

    scale = dpi / 72
    gray = image.convert("L")
    bounds = (0, 0, image.width, image.height)

    def pixel_box(box):
        x0, y0, x1, y1 = box
        return (max(0, min(bounds[2], int(x0 * scale))),
                max(0, min(bounds[3], int(y0 * scale))),
                max(0, min(bounds[2], math.ceil(x1 * scale))),
                max(0, min(bounds[3], math.ceil(y1 * scale))))

    def ink(source, box):
        x0, y0, x1, y1 = pixel_box(box)
        if x1 <= x0 or y1 <= y0:
            return 0.0
        region = source.crop((x0, y0, x1, y1))
        count = (x1 - x0) * (y1 - y0)
        # Direct byte sums avoid the 256-bin histogram overhead on small
        # regions. Both methods compute the same exact arithmetic mean.
        mean = (sum(region.tobytes()) / count if count <= 3000
                else ImageStat.Stat(region).mean[0])
        return 1 - mean / 255

    # Shared TextPage: block and line indices match.
    tp = page.get_textpage(flags=fitz.TEXTFLAGS_WORDS)
    words_by_line = defaultdict(list)
    for word in page.get_text("words", textpage=tp):
        words_by_line[(word[5], word[6])].append(word)

    blocks = []
    for block in page.get_text("dict", textpage=tp)["blocks"]:
        if block["type"] != 0:
            continue
        lines = []
        for i, line in enumerate(block.get("lines", [])):
            if line["dir"][0] < .99 or abs(line["dir"][1]) > .05:
                continue
            words = sorted(words_by_line[(block["number"], i)], key=lambda w: w[0])
            spans = [span for span in line["spans"] if span["text"].strip()]
            if len(words) < 3 or not spans:
                continue
            em = median(span["size"] for span in spans)
            if em <= 0:
                continue
            baseline = median(span["origin"][1] for span in spans)
            y0, y1 = baseline - .78 * em, baseline + .17 * em
            x0, x1 = words[0][0], max(w[2] for w in words)
            if x1 - x0 < 5 * em:
                continue
            gaps = []
            right = words[0][2]
            for word in words[1:]:
                left = word[0]
                width = left - right
                if width >= .10 * em:
                    # Check the central portion of the gap: images,
                    # rules or overprinted text do not count as whitespace.
                    interior = (right + .18 * width, y0,
                                left - .18 * width, y1)
                    if ink(gray, interior) < .09:
                        gaps.append((right, y0, left, y1))
                right = max(right, word[2])
            lines.append({"em": em, "baseline": baseline, "x0": x0,
                          "x1": x1, "y0": y0, "y1": y1, "gaps": gaps})
        if lines:
            lines.sort(key=lambda l: l["baseline"])
            blocks.append(lines)

    prepared["lines"] = sum(len(lines) for lines in blocks)
    if not prepared["lines"]:
        prepared["note"] = "No analyzable text lines (scan, image or unsupported layout)."
        return prepared

    # Fixed, font-size-dependent blur for reproducible
    # measurements, independent of the preview slider.
    em_page = median(l["em"] for lines in blocks for l in lines)
    smooth = gray.filter(ImageFilter.GaussianBlur(radius=max(.5, .28 * em_page * scale)))

    for lines in blocks:
        samples = []
        for line in lines:
            em = line["em"]
            width = 3.6 * em
            step = 1.8 * em
            x = line["x0"] + .35 * em
            row = []
            while x + width <= line["x1"] - .35 * em:
                box = (x, line["y0"], x + width, line["y1"])
                row.append((box, ink(smooth, box)))
                x += step
            samples.append(row)

        prepared["blocks"].append((lines, samples))
    return prepared


def analyze_page(page, image, dpi, sensitivity=50, min_river=4, prepared=None):
    """Classify potential issues using reusable page measurements."""
    if prepared is None:
        prepared = prepare_analysis(page, image, dpi)
    result = {"holes": [], "rivers": [], "light": [], "dark": [],
              "lines": prepared["lines"], "note": prepared["note"]}
    if result["note"]:
        return result

    scale = dpi / 72
    s = max(0, min(100, sensitivity)) / 100
    bounds = (0, 0, image.width, image.height)

    def pixel_box(box):
        x0, y0, x1, y1 = box
        return (max(0, min(bounds[2], int(x0 * scale))),
                max(0, min(bounds[3], int(y0 * scale))),
                max(0, min(bounds[2], math.ceil(x1 * scale))),
                max(0, min(bounds[3], math.ceil(y1 * scale))))

    def center(gap):
        return ((gap[0] + gap[2]) / 2, (gap[1] + gap[3]) / 2)

    for lines, samples in prepared["blocks"]:
        # Typical word spacing relative to font size. The upper limit
        # prevents uniformly stretched lines from becoming the baseline.
        widths = [(g[2] - g[0]) / l["em"] for l in lines for g in l["gaps"]]
        normal = max(.16, min(.36, median(widths))) if widths else .25
        for line in lines:
            em = line["em"]
            threshold = em * max(.76 - .38 * s, normal * (2.45 - 1.10 * s))
            for gap in line["gaps"]:
                if gap[2] - gap[0] >= threshold:
                    result["holes"].append(pixel_box(gap))

        # Rivers: connect the best-matching
        # gaps in consecutive lines. No branching or
        # connections across paragraph gaps or columns.
        chains = []
        active = {}
        previous = None
        for line in lines:
            gaps = line["gaps"]
            next_active = {}
            if previous is not None:
                em = min(previous["em"], line["em"])
                dy = line["baseline"] - previous["baseline"]
                same_text = (
                    .6 * em <= dy <= 1.95 * em
                    and max(previous["em"], line["em"]) <= 1.3 * em
                    and min(previous["x1"], line["x1"]) -
                        max(previous["x0"], line["x0"]) >= 3 * em
                )
                if same_text:
                    candidates = []
                    centers = [center(gap)[0] for gap in gaps]
                    max_dx = (.28 + .42 * s) * em
                    for j, chain in active.items():
                        a = chain[-1]
                        ax, _ = center(a)
                        lo = bisect_left(centers, ax - max_dx - 1e-9)
                        hi = bisect_right(centers, ax + max_dx + 1e-9)
                        for k in range(lo, hi):
                            b = gaps[k]
                            bx = centers[k]
                            dx = abs(bx - ax)
                            separation = max(0, max(a[0], b[0]) - min(a[2], b[2]))
                            if dx > (.28 + .42 * s) * em or separation > (.02 + .16 * s) * em:
                                continue
                            # Abrupt changes in direction are less likely to form real rivers.
                            bend = 0
                            if len(chain) >= 2:
                                old_dx = ax - center(chain[-2])[0]
                                bend = abs((bx - ax) - old_dx)
                                if bend > (.35 + .35 * s) * em:
                                    continue
                            candidates.append((dx + separation + .4 * bend, j, k))
                    used = set()
                    for _, j, k in sorted(candidates):
                        if j in used or k in next_active:
                            continue
                        chain = active[j]
                        chain.append(gaps[k])
                        next_active[k] = chain
                        used.add(j)
            for k, gap in enumerate(gaps):
                if k not in next_active:
                    chain = [gap]
                    chains.append(chain)
                    next_active[k] = chain
            previous, active = line, next_active
        for chain in chains:
            if len(chain) >= min_river:
                result["rivers"].append([tuple(round(v * scale) for v in center(g))
                                         for g in chain])

        # Gray value: sliding windows within the occupied line area.
        # Compare against the median of nearby lines of similar font size.
        # Exclude line ends, margins and normal paragraph spacing.
        for i, row in enumerate(samples):
            line = lines[i]
            neighbors = [
                density
                for j in range(max(0, i - 2), min(len(lines), i + 3))
                if abs(lines[j]["baseline"] - line["baseline"]) <= 4 * line["em"]
                and .8 <= lines[j]["em"] / line["em"] <= 1.25
                for _, density in samples[j]
            ]
            if len(neighbors) < 8:
                continue
            typical = median(neighbors)
            if typical < .035:
                continue
            delta = max(.065 - .035 * s, typical * (.46 - .24 * s))
            for kind, sign in (("dark", 1), ("light", -1)):
                merged = []
                for box, density in row:
                    if sign * (density - typical) < delta:
                        continue
                    if merged and box[0] <= merged[-1][2]:
                        old = merged[-1]
                        merged[-1] = (old[0], old[1], box[2], old[3])
                    else:
                        merged.append(box)
                result[kind].extend(pixel_box(box) for box in merged)
    return result


def draw_findings(image, findings, origin, zoom, enabled):
    """Draw colored markers on the scaled display image."""
    overlay = Image.new("RGBA", image.size)
    draw = ImageDraw.Draw(overlay)
    ox, oy = origin
    scale = zoom / 100

    def position(x, y):
        return (round((x - ox) * scale), round((y - oy) * scale))

    def rect(box):
        return (*position(box[0], box[1]), *position(box[2], box[3]))

    # Translucent fills and clear outlines in both views.
    colors = {"light": (210, 135, 0), "dark": (136, 62, 190),
              "holes": (0, 116, 210)}
    for kind in ("light", "dark", "holes"):
        if kind not in enabled:
            continue
        color = colors[kind]
        for box in findings[kind]:
            draw.rectangle(rect(box), fill=(*color, 36),
                           outline=(*color, 230), width=2)
    if "rivers" in enabled:
        for path in findings["rivers"]:
            points = [position(x, y) for x, y in path]
            draw.line(points, fill=(208, 38, 45, 110), width=7, joint="curve")
            draw.line(points, fill=(208, 38, 45, 255), width=2, joint="curve")
            for x, y in points:
                draw.ellipse((x - 2, y - 2, x + 2, y + 2),
                             fill=(208, 38, 45, 255))
    return Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")


class PageCache:
    """Small LRU cache; limit retained raster memory (approximate)."""

    def __init__(self, max_pages=4, max_bytes=96 * 1024 * 1024):
        self.max_pages = max_pages
        self.max_bytes = max_bytes
        self.entries = OrderedDict()
        self.bytes = 0

    def clear(self):
        self.entries.clear()
        self.bytes = 0

    def get(self, document, page_number, dpi):
        key = (page_number, dpi)
        if key in self.entries:
            self.entries.move_to_end(key)
            return self.entries[key]
        page = document.load_page(page_number)
        pix = page.get_pixmap(matrix=fitz.Matrix(dpi / 72, dpi / 72),
                              colorspace=fitz.csRGB, alpha=False)
        image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        # Pillow RGB memory is commonly four bytes per pixel internally.
        size = image.width * image.height * 4
        entry = {"image": image, "size": size, "prepared": None,
                 "analysis": None}
        self.entries[key] = entry
        self.bytes += size
        while len(self.entries) > 1 and (len(self.entries) > self.max_pages
                                         or self.bytes > self.max_bytes):
            _, old = self.entries.popitem(last=False)
            self.bytes -= old["size"]
        return entry


# -----------------------------------------------------
# PDF snapshots and synchronization (independent of Qt)
# -----------------------------------------------------

def file_signature(filename):
    """Detect in-place edits as well as atomic file replacement."""
    try:
        info = os.stat(filename)
        return (info.st_dev, info.st_ino, info.st_size,
                info.st_mtime_ns, info.st_ctime_ns)
    except OSError:
        return None


def open_pdf_snapshot(filename, strict=False):
    """Read an independent document, so recompiling cannot corrupt our view."""
    before = file_signature(filename)
    if before is None:
        raise OSError("PDF is temporarily unavailable.")
    data = Path(filename).read_bytes()
    after = file_signature(filename)
    if before != after or len(data) != before[2]:
        raise ValueError("PDF is still being written.")
    if strict and b"%%EOF" not in data[-4096:]:
        raise ValueError("PDF has not been completed yet.")
    document = fitz.open(stream=data, filetype="pdf")
    try:
        if document.needs_pass:
            raise ValueError("Password-protected PDF files are not supported.")
        if document.page_count == 0:
            raise ValueError("The PDF contains no pages.")
        if strict and document.is_repaired:
            raise ValueError("PDF is incomplete or damaged.")
    except Exception:
        document.close()
        raise
    return document, after


class ReloadTracker:
    """Require two equal changed file signatures before attempting reload."""

    def __init__(self):
        self.loaded = None
        self.pending = None

    def reset(self, signature):
        self.loaded = signature
        self.pending = None

    def observe(self, signature):
        if signature is None or signature == self.loaded:
            self.pending = None
            return False
        if signature != self.pending:
            self.pending = signature
            return False
        return True


def synctex_source(pdf, page, x, y):
    """Resolve a PDF position to a source file and line via the SyncTeX CLI."""
    executable = shutil.which("synctex")
    if executable is None:
        raise RuntimeError("SyncTeX is not installed or not on PATH.")
    # Do not let SyncTeX implicitly execute a user-defined shell command.
    env = os.environ.copy()
    env.pop("SYNCTEX_EDITOR", None)
    env.pop("SYNCTEX_VIEWER", None)
    process = subprocess.run(
        [executable, "edit", "-o", f"{page}:{x:.4f}:{y:.4f}:{pdf}"],
        capture_output=True, text=True, errors="replace", timeout=5,
        env=env, cwd=str(Path(pdf).parent)
    )
    if process.returncode:
        raise RuntimeError("No SyncTeX result. Compile with -synctex=1.")
    records = []
    record = None
    for line in process.stdout.splitlines():
        if line.startswith("Input:"):
            record = {"input": line[len("Input:"):].strip()}
            records.append(record)
        elif record is not None and line.startswith("Line:"):
            record["line"] = line[len("Line:"):].strip()
    for record in records:
        try:
            number = int(record.get("line", "0"))
        except ValueError:
            continue
        if number < 1:
            continue
        source = Path(record["input"])
        if source.is_absolute():
            options = [source]
        else:
            directory = Path(pdf).parent
            options = [directory / source, Path.cwd() / source,
                       directory.parent / source]
        existing = {str(path.resolve()) for path in options if path.is_file()}
        if len(existing) == 1:
            return existing.pop(), number
    raise RuntimeError("No unique source location found. Check the SyncTeX file.")


def detect_main_textblock(image, margin=15, dpi=150):
    """Estimate the body-text rectangle across all paragraphs.

    Use horizontal ink bands to distinguish text rows from paragraph gaps.
    Collect all multi-line groups rather than selecting the tallest group.
    If no reliable body text can be identified, keep the full content.
    """
    width, height = image.size
    mask = image.convert("L").point(lambda p: 255 if p < 245 else 0)
    full_bbox = mask.getbbox()
    if full_bbox is None:
        return (0, 0, width, height)

    def padded(bbox):
        x0, y0, x1, y1 = bbox
        return (max(0, x0 - margin), max(0, y0 - margin),
                min(width, x1 + margin), min(height, y1 + margin))

    raw = mask.tobytes()
    threshold = max(3, int(width * .002))
    # Bridge only very small interruptions within a single printed line.
    join = max(1, round(dpi / 150 * 2))
    bands = []
    for y in range(height):
        if raw[y * width:(y + 1) * width].count(255) >= threshold:
            if bands and y - bands[-1][1] <= join:
                bands[-1][1] = y
            else:
                bands.append([y, y])

    heights = [bottom - top + 1 for top, bottom in bands
               if bottom - top + 1 >= max(3, round(2 * dpi / 72))]
    if len(heights) < 3:
        return padded(full_bbox)
    line_height = median(heights)

    # Ignore thin rules and exceptionally tall regions. Require enough
    # horizontal ink extent to be a plausible text line rather than a folio.
    lines = []
    for top, bottom in bands:
        band_height = bottom - top + 1
        if not .48 * line_height <= band_height <= 1.7 * line_height:
            continue
        band_bbox = mask.crop((0, top, width, bottom + 1)).getbbox()
        if band_bbox is None or band_bbox[2] - band_bbox[0] < 4 * line_height:
            continue
        lines.append((band_bbox[0], top, band_bbox[2], bottom + 1))

    groups = []
    for line in lines:
        if groups and line[1] - groups[-1][-1][3] <= 1.65 * line_height:
            groups[-1].append(line)
        else:
            groups.append([line])
    anchors = [line for group in groups if len(group) >= 2 for line in group]
    if not anchors:
        return padded(full_bbox)

    # A paragraph break can be arbitrarily large: join the outer limits
    # of ALL substantial groups, including text or graphics between them.
    top = min(line[1] for line in anchors)
    bottom = max(line[3] for line in anchors)
    typical_width = median(line[2] - line[0] for line in anchors)
    for line in lines:
        # Keep isolated body-length lines as well (e.g. the last sentence
        # of a paragraph), even when separated by a generous blank gap.
        # Short isolated running headers and page numbers are less likely
        # to pass this width test; retain nearby shorter lines conservatively.
        line_width = line[2] - line[0]
        distance = max(0, top - line[3], line[1] - bottom)
        if (line_width >= .65 * typical_width or
                (distance <= line_height and line_width >= .3 * typical_width)):
            top = min(top, line[1])
            bottom = max(bottom, line[3])

    bbox = mask.crop((0, top, width, bottom)).getbbox()
    if bbox is None:
        return padded(full_bbox)
    return padded((bbox[0], top + bbox[1], bbox[2], top + bbox[3]))


def pdf_from_drop(mime_data):
    """Return one existing local PDF path; reject text, URLs and batches."""
    if not mime_data.hasUrls():
        return None
    urls = mime_data.urls()
    if len(urls) != 1 or not urls[0].isLocalFile():
        return None
    filename = urls[0].toLocalFile()
    if Path(filename).suffix.lower() != ".pdf" or not os.path.isfile(filename):
        return None
    return os.path.abspath(filename)


class Squint(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "squint. – Typographic Analysis"
        )

        self.doc = None
        self.filename = None
        self.page_number = 0
        self.reload_tracker = ReloadTracker()

        self.dpi = 150
        self.zoom = 100

        self.original = None
        self.blurred = None

        self.auto_fit = True
        self.page_cache = PageCache()
        self.page_data = None
        self.crop_cache = None
        self.preview_bounds = None
        self.preview_original = None
        self.preview_blur_key = None
        self.scaled_images = {}
        self.display_keys = {}

        # Mouse wheel controls
        self.wheel_accumulator = 0
        self.zoom_accumulator = 0

        self.build_ui()
        self.setup_about_menu()
        self.setAcceptDrops(True)
        self.setup_shortcuts()
        self.resize(1500, 900)

    # -------------------------------------------------
    # User interface
    # -------------------------------------------------

    def setup_about_menu(self):
        help_menu = self.menuBar().addMenu("&Help")
        self.about_action = QAction("About squint.", self)
        self.about_action.setMenuRole(QAction.MenuRole.AboutRole)
        self.about_action.triggered.connect(self.show_about)
        help_menu.addAction(self.about_action)

    def show_about(self):
        QMessageBox.about(
            self, "About squint.",
            f"<h2>squint. {__version__}</h2>"
            "<p><i>See the page, not the words.</i></p>"
            "<p>Open-source visual proofreading for typography.<br>"
            "Developed by typopy with the assistance of ChatGPT.</p>"
            "<p>Project: <a href='https://github.com/typopy'>github.com/typopy</a><br>"
            "Licence: GNU Affero General Public License v3.0 (AGPL-3.0-only).</p>"
            "<p>Uses PyMuPDF and MuPDF (AGPL), Qt and PySide6 "
            "(LGPLv3/GPLv3 community editions), Pillow and Python. "
            "These retain their respective licences.</p>"
            "<p>See LICENSE and THIRD_PARTY_NOTICES.md in the distribution "
            "for licensing and source information. Bundled builds also "
            "include build-specific inventory and notices.</p>"
        )

    def build_ui(self):

        central = QWidget()
        self.setCentralWidget(central)

        main = QVBoxLayout(central)

        toolbar = QHBoxLayout()

        self.open_btn = QPushButton("Open PDF")
        self.open_btn.clicked.connect(self.open_pdf)
        toolbar.addWidget(self.open_btn)

        self.prev_btn = QPushButton("◀ Previous")
        self.prev_btn.clicked.connect(
            lambda: self.change_page(-1)
        )
        toolbar.addWidget(self.prev_btn)

        self.page_spin = QSpinBox()
        self.page_spin.setMinimum(1)
        self.page_spin.setEnabled(False)
        self.page_spin.valueChanged.connect(
            self.goto_page
        )
        toolbar.addWidget(self.page_spin)

        self.page_total = QLabel("/ –")
        toolbar.addWidget(self.page_total)

        self.next_btn = QPushButton("Next ▶")
        self.next_btn.clicked.connect(
            lambda: self.change_page(1)
        )
        toolbar.addWidget(self.next_btn)

        toolbar.addWidget(QLabel("Zoom:"))

        self.zoom_slider = QSlider(
            Qt.Orientation.Horizontal
        )

        self.zoom_slider.setRange(10, 200)
        self.zoom_slider.setValue(100)
        self.zoom_slider.setFixedWidth(120)

        self.zoom_slider.valueChanged.connect(
            self.change_zoom
        )

        toolbar.addWidget(self.zoom_slider)

        self.zoom_label = QLabel("100 %")
        toolbar.addWidget(self.zoom_label)

        # Fit to window

        self.fit_checkbox = QCheckBox(
            "Fit to window"
        )

        self.fit_checkbox.setChecked(True)

        self.fit_checkbox.toggled.connect(
            self.toggle_auto_fit
        )

        toolbar.addWidget(self.fit_checkbox)

        # Hide white margins

        self.crop_checkbox = QCheckBox(
            "Hide white margins"
        )

        self.crop_checkbox.setChecked(False)

        self.crop_checkbox.toggled.connect(
            self.change_crop
        )

        toolbar.addWidget(self.crop_checkbox)

        # Detect text block

        self.textblock_checkbox = QCheckBox(
            "Detect text block"
        )

        self.textblock_checkbox.setChecked(False)

        self.textblock_checkbox.toggled.connect(
            self.change_textblock
        )

        toolbar.addWidget(self.textblock_checkbox)

        # Extra margin

        self.margin_spin = QSpinBox()

        self.margin_spin.setRange(0, 100)
        self.margin_spin.setValue(15)
        self.margin_spin.setSuffix(" px")

        self.margin_spin.setToolTip(
            "Extra padding around the text block"
        )

        self.margin_spin.valueChanged.connect(
            self.change_crop_margin
        )

        toolbar.addWidget(self.margin_spin)

        toolbar.addStretch()

        main.addLayout(toolbar)

        # Two image views

        views = QHBoxLayout()

        (
            self.original_group,
            self.original_view,
            self.original_image_label
        ) = self.create_view("Original")

        (
            self.blur_group,
            self.blur_view,
            self.blurred_image_label
        ) = self.create_view("Blurred")

        views.addWidget(self.original_group)
        views.addWidget(self.blur_group)

        main.addLayout(views, 1)

        # Intercept mouse wheel events

        self.original_view.viewport().installEventFilter(self)
        self.blur_view.viewport().installEventFilter(self)

        self.original_image_label.installEventFilter(self)
        self.blurred_image_label.installEventFilter(self)

        # Receive PDF drops over either image and the surrounding blank space.
        for target in (self.original_view.viewport(), self.blur_view.viewport(),
                       self.original_image_label, self.blurred_image_label):
            target.setAcceptDrops(True)
            target.setToolTip("Drop a PDF here to open it")

        # Synchronized scrolling

        self.original_view.verticalScrollBar().valueChanged.connect(
            self.sync_vertical
        )

        self.blur_view.verticalScrollBar().valueChanged.connect(
            self.sync_vertical
        )

        self.original_view.horizontalScrollBar().valueChanged.connect(
            self.sync_horizontal
        )

        self.blur_view.horizontalScrollBar().valueChanged.connect(
            self.sync_horizontal
        )

        # Bottom toolbar

        controls = QHBoxLayout()

        controls.addWidget(QLabel("Blur:"))

        self.blur_slider = QSlider(
            Qt.Orientation.Horizontal
        )

        self.blur_slider.setRange(0, 150)
        self.blur_slider.setValue(80)
        self.blur_slider.setFixedWidth(300)

        self.blur_slider.valueChanged.connect(
            self.change_blur
        )

        controls.addWidget(self.blur_slider)

        self.blur_label = QLabel("8.0 px")
        controls.addWidget(self.blur_label)

        controls.addSpacing(30)

        controls.addWidget(QLabel("Resolution:"))

        self.dpi_spin = QSpinBox()

        self.dpi_spin.setRange(72, 300)
        self.dpi_spin.setValue(150)
        self.dpi_spin.setSuffix(" dpi")

        self.dpi_spin.valueChanged.connect(
            self.change_dpi
        )

        controls.addWidget(self.dpi_spin)

        controls.addSpacing(15)
        self.auto_reload_checkbox = QCheckBox("Auto-reload")
        self.auto_reload_checkbox.setChecked(True)
        self.auto_reload_checkbox.setToolTip(
            "Reload the current page when the PDF is rebuilt"
        )
        self.auto_reload_checkbox.toggled.connect(self.toggle_auto_reload)
        controls.addWidget(self.auto_reload_checkbox)
        self.reload_btn = QPushButton("Reload PDF")
        self.reload_btn.clicked.connect(self.reload_pdf)
        self.reload_btn.setToolTip("Reload PDF (F5)")
        controls.addWidget(self.reload_btn)

        controls.addStretch()

        main.addLayout(controls)

        # Analysis toolbar: independent of blur and zoom.
        analysis = QHBoxLayout()
        self.analysis_checkbox = QCheckBox("Analysis")
        self.analysis_checkbox.toggled.connect(self.change_analysis)
        analysis.addWidget(self.analysis_checkbox)

        self.analysis_filters = {}
        for key, title, color in (
            ("holes", "Gaps", "#0074d2"),
            ("rivers", "Rivers", "#d0262d"),
            ("light", "Too light", "#c08000"),
            ("dark", "Too dark", "#883ebe"),
        ):
            checkbox = QCheckBox(title)
            checkbox.setChecked(True)
            checkbox.setStyleSheet(f"QCheckBox {{ color: {color}; }}")
            checkbox.toggled.connect(self.change_analysis)
            self.analysis_filters[key] = checkbox
            analysis.addWidget(checkbox)

        analysis.addSpacing(15)
        analysis.addWidget(QLabel("Sensitivity:"))
        self.sensitivity_slider = QSlider(Qt.Orientation.Horizontal)
        self.sensitivity_slider.setRange(0, 100)
        self.sensitivity_slider.setValue(50)
        self.sensitivity_slider.setFixedWidth(120)
        self.sensitivity_slider.setToolTip("Higher sensitivity = more potential issues")
        self.sensitivity_slider.sliderReleased.connect(self.change_analysis)
        self.sensitivity_slider.valueChanged.connect(self.schedule_analysis)
        analysis.addWidget(self.sensitivity_slider)

        analysis.addWidget(QLabel("Min. river length:"))
        self.river_spin = QSpinBox()
        self.river_spin.setRange(3, 10)
        self.river_spin.setValue(4)
        self.river_spin.setSuffix(" lines")
        self.river_spin.valueChanged.connect(self.change_analysis)
        analysis.addWidget(self.river_spin)
        analysis.addStretch()
        main.addLayout(analysis)

        self.analysis_summary = QLabel("Analysis disabled")
        self.analysis_summary.setWordWrap(True)
        main.addWidget(self.analysis_summary)

        self.analysis_timer = QTimer(self)
        self.analysis_timer.setSingleShot(True)
        self.analysis_timer.setInterval(180)
        self.analysis_timer.timeout.connect(self.change_analysis)

        # Coalesce rapid slider and resize events instead of rendering every tick.
        self.preview_timer = QTimer(self)
        self.preview_timer.setSingleShot(True)
        self.preview_timer.setInterval(30)
        self.preview_timer.timeout.connect(self.update_images)
        self.zoom_slider.sliderReleased.connect(self.flush_preview)
        self.blur_slider.sliderReleased.connect(self.flush_preview)

        self.fit_timer = QTimer(self)
        self.fit_timer.setSingleShot(True)
        self.fit_timer.setInterval(80)
        self.fit_timer.timeout.connect(self.fit_to_window)

        # A low-cost stat poll handles both overwrite and atomic replacement.
        # Wait for a stable file rather than trying to read during compilation.
        self.reload_timer = QTimer(self)
        self.reload_timer.setInterval(500)
        self.reload_timer.timeout.connect(self.check_for_pdf_update)

        self.statusBar().showMessage(
            "No PDF open – open or drop a PDF file"
        )

        self.update_navigation()

    # -------------------------------------------------
    # Create image views
    # -------------------------------------------------

    def create_view(self, title):

        group = QGroupBox(title)

        layout = QVBoxLayout(group)

        scroll = QScrollArea()

        scroll.setWidgetResizable(False)

        scroll.setAlignment(
            Qt.AlignmentFlag.AlignLeft |
            Qt.AlignmentFlag.AlignTop
        )

        label = QLabel()

        label.setAlignment(
            Qt.AlignmentFlag.AlignLeft |
            Qt.AlignmentFlag.AlignTop
        )

        label.setStyleSheet(
            "background: white;"
        )

        scroll.setWidget(label)

        layout.addWidget(scroll)

        return group, scroll, label

    # -------------------------------------------------
    # Keyboard shortcuts
    # -------------------------------------------------

    def setup_shortcuts(self):

        QShortcut(
            QKeySequence("Left"), self
        ).activated.connect(
            lambda: self.change_page(-1)
        )

        QShortcut(
            QKeySequence("Right"), self
        ).activated.connect(
            lambda: self.change_page(1)
        )

        QShortcut(
            QKeySequence("Ctrl+O"), self
        ).activated.connect(self.open_pdf)

        QShortcut(
            QKeySequence("F"), self
        ).activated.connect(self.enable_auto_fit)

        QShortcut(QKeySequence("F5"), self).activated.connect(self.reload_pdf)

    # -------------------------------------------------
    # Load PDF
    # -------------------------------------------------

    def load_pdf(self, filename, preserve_page=False, auto=False):
        filename = os.path.abspath(filename)
        new_doc = None
        try:
            new_doc, signature = open_pdf_snapshot(filename, strict=preserve_page)
            page = min(self.page_number, new_doc.page_count - 1) if preserve_page else 0
            # Verify that the target page renders before replacing the old
            # document or invalidating its cache.
            new_cache = PageCache()
            new_cache.get(new_doc, page, self.dpi)
            if signature != file_signature(filename):
                raise ValueError("PDF is still being written.")
        except Exception as error:
            if new_doc is not None:
                new_doc.close()
            if auto or preserve_page:
                self.statusBar().showMessage(
                    f"Waiting for a complete PDF: {error}", 3000)
            else:
                QMessageBox.critical(self, "PDF error", str(error))
            return False

        previous_scroll = (
            self.original_view.horizontalScrollBar().value(),
            self.original_view.verticalScrollBar().value()
        ) if preserve_page and not self.auto_fit else None

        old_doc = self.doc
        self.doc = new_doc
        self.page_cache = new_cache
        self.filename = filename
        self.page_number = page
        self.reload_tracker.reset(signature)
        if old_doc is not None:
            old_doc.close()

        self.page_spin.setEnabled(True)
        self.page_spin.blockSignals(True)
        self.page_spin.setRange(1, self.doc.page_count)
        self.page_spin.blockSignals(False)
        self.render_page()

        if previous_scroll is not None:
            self.original_view.horizontalScrollBar().setValue(previous_scroll[0])
            self.original_view.verticalScrollBar().setValue(previous_scroll[1])
            self.blur_view.horizontalScrollBar().setValue(previous_scroll[0])
            self.blur_view.verticalScrollBar().setValue(previous_scroll[1])
        if self.auto_reload_checkbox.isChecked():
            self.reload_timer.start()
        else:
            self.reload_timer.stop()
        if preserve_page:
            self.statusBar().showMessage(
                f"PDF reloaded – Page {self.page_number + 1} of {self.doc.page_count}",
                4000)
        return True

    def toggle_auto_reload(self, checked):
        self.reload_tracker.pending = None
        if checked and self.filename:
            self.reload_timer.start()
        else:
            self.reload_timer.stop()

    def check_for_pdf_update(self):
        if not self.filename or not self.auto_reload_checkbox.isChecked():
            return
        signature = file_signature(self.filename)
        if self.reload_tracker.observe(signature):
            # A failed reload leaves the old snapshot intact and is retried
            # on the following poll; no modal dialog interrupts editing.
            self.load_pdf(self.filename, preserve_page=True, auto=True)

    def reload_pdf(self, *_):
        if self.filename:
            self.load_pdf(self.filename, preserve_page=True)

    def open_pdf(self):

        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Select PDF",
            "",
            "PDF files (*.pdf)"
        )

        if filename:
            self.load_pdf(filename)

    # -------------------------------------------------
    # Render PDF page
    # -------------------------------------------------

    def render_page(self):

        if not self.doc:
            return

        self.preview_timer.stop()
        self.fit_timer.stop()
        self.analysis_timer.stop()
        self.page_data = self.page_cache.get(self.doc, self.page_number, self.dpi)
        self.original = self.page_data["image"]
        self.crop_cache = None
        self.preview_bounds = None
        self.preview_original = None
        self.preview_blur_key = None
        self.blurred = None
        self.scaled_images.clear()
        self.display_keys.clear()

        self.page_spin.blockSignals(True)
        self.page_spin.setValue(self.page_number + 1)
        self.page_spin.blockSignals(False)

        self.page_total.setText(
            f"/ {self.doc.page_count}"
        )

        if self.auto_fit:
            self.fit_to_window()
        else:
            self.update_images()
        self.update_navigation()

        self.statusBar().showMessage(
            f"{self.filename} – Page "
            f"{self.page_number + 1} of {self.doc.page_count}"
        )

        # A second fit after layout changes is cheap if the zoom is unchanged.
        if self.auto_fit:
            self.fit_timer.start()

    # -------------------------------------------------
    # Text block detection
    # -------------------------------------------------

    def detect_textblock_bounds(self, image):
        return detect_main_textblock(image, self.margin_spin.value(), self.dpi)

    # -------------------------------------------------
    # Cropping (preserve coordinates for overlays)
    # -------------------------------------------------

    def crop_bounds(self, image):
        key = (self.textblock_checkbox.isChecked(),
               self.crop_checkbox.isChecked(), self.margin_spin.value())
        if self.crop_cache is not None and self.crop_cache[0] == key:
            return self.crop_cache[1]
        bounds = (0, 0, image.width, image.height)
        if key[0]:
            bounds = self.detect_textblock_bounds(image)
        elif key[1]:
            bbox = image.convert("L").point(lambda p: 255 if p < 245 else 0).getbbox()
            if bbox:
                left, top, right, bottom = bbox
                margin = key[2]
                bounds = (max(0, left - margin), max(0, top - margin),
                          min(image.width, right + margin),
                          min(image.height, bottom + margin))
        self.crop_cache = (key, bounds)
        return bounds

    def crop_page(self, image):
        return image.crop(self.crop_bounds(image))

    def schedule_analysis(self, *_):
        if self.analysis_checkbox.isChecked():
            self.analysis_timer.start()

    def change_analysis(self, *_):
        self.analysis_timer.stop()
        if self.original is not None:
            self.update_images()
        else:
            self.analysis_summary.setText("Please open a PDF." if
                self.analysis_checkbox.isChecked() else "Analysis disabled")

    def get_findings(self):
        if not self.analysis_checkbox.isChecked() or self.doc is None:
            self.analysis_summary.setText("Analysis disabled")
            return None
        key = (self.sensitivity_slider.value(), self.river_spin.value())
        if self.page_data["analysis"] is None or self.page_data["analysis"][0] != key:
            try:
                page = self.doc.load_page(self.page_number)
                if self.page_data["prepared"] is None:
                    self.page_data["prepared"] = prepare_analysis(page, self.original, self.dpi)
                result = analyze_page(page, self.original, self.dpi, *key,
                                      prepared=self.page_data["prepared"])
            except Exception as error:
                self.analysis_summary.setText(f"Analysis failed: {error}")
                return None
            self.page_data["analysis"] = (key, result)
        result = self.page_data["analysis"][1]
        if result["note"]:
            self.analysis_summary.setText(result["note"])
        else:
            self.analysis_summary.setText(
                f"Potential issues on this page: {len(result['holes'])} gaps  ·  "
                f"{len(result['rivers'])} rivers  ·  "
                f"{len(result['light'])} light areas  ·  {len(result['dark'])} dark areas"
                f"  |  {result['lines']} text lines")
        return result

    # -------------------------------------------------
    # Update images
    # -------------------------------------------------

    def update_images(self):

        if self.original is None:
            return

        self.preview_timer.stop()
        bounds = self.crop_bounds(self.original)
        if bounds != self.preview_bounds:
            self.preview_bounds = bounds
            if bounds == (0, 0, self.original.width, self.original.height):
                self.preview_original = self.original
            else:
                self.preview_original = self.original.crop(bounds)
        display_original = self.preview_original
        findings = self.get_findings()
        enabled = {k for k, box in self.analysis_filters.items() if box.isChecked()}

        blur = self.blur_slider.value() / 10

        blur_key = (bounds, blur)
        if self.preview_blur_key != blur_key:
            self.blurred = (display_original.filter(ImageFilter.GaussianBlur(blur))
                            if blur else display_original)
            self.preview_blur_key = blur_key

        self.blur_label.setText(
            f"{blur:.1f} px"
        )

        self.display_image(
            display_original,
            self.original_image_label, findings, bounds[:2], enabled
        )

        self.display_image(
            self.blurred,
            self.blurred_image_label, findings, bounds[:2], enabled
        )

    # -------------------------------------------------
    # Display image
    # -------------------------------------------------

    def display_image(self, image, label, findings=None, origin=(0, 0), enabled=()):

        width = max(
            1,
            round(image.width * self.zoom / 100)
        )

        height = max(
            1,
            round(image.height * self.zoom / 100)
        )

        cached = self.scaled_images.get(label)
        if cached is not None and cached[0] is image and cached[1] == (width, height):
            resized = cached[2]
        else:
            resized = (image if image.size == (width, height) else
                       image.resize((width, height), Image.Resampling.LANCZOS))
            self.scaled_images[label] = (image, (width, height), resized)

        if not enabled:
            findings = None
        settings = (origin, self.zoom, frozenset(enabled) if findings else frozenset())
        previous = self.display_keys.get(label)
        if (previous is not None and previous[0] is resized
                and previous[1] is findings and previous[2] == settings):
            return
        display_key = (resized, findings, settings)
        if findings is not None and any(findings[k] for k in enabled):
            resized = draw_findings(resized, findings, origin, self.zoom, enabled)

        data = resized.tobytes()

        qimage = QImage(
            data,
            width,
            height,
            width * 3,
            QImage.Format.Format_RGB888
        ).copy()

        label.setPixmap(
            QPixmap.fromImage(qimage)
        )

        label.setFixedSize(
            width,
            height
        )
        self.display_keys[label] = display_key

    # -------------------------------------------------
    # Synchronized scrolling
    # -------------------------------------------------

    def sync_vertical(self, value):

        sender = self.sender()

        if sender == self.original_view.verticalScrollBar():
            target = self.blur_view.verticalScrollBar()
        else:
            target = self.original_view.verticalScrollBar()

        target.blockSignals(True)
        target.setValue(value)
        target.blockSignals(False)

    def sync_horizontal(self, value):

        sender = self.sender()

        if sender == self.original_view.horizontalScrollBar():
            target = self.blur_view.horizontalScrollBar()
        else:
            target = self.original_view.horizontalScrollBar()

        target.blockSignals(True)
        target.setValue(value)
        target.blockSignals(False)

    # -------------------------------------------------
    # Mouse wheel controls
    # -------------------------------------------------

    def open_tex_source(self, label, position):
        if not self.doc or not self.filename:
            return
        if self.doc.load_page(self.page_number).rotation:
            self.statusBar().showMessage("SyncTeX is unavailable on rotated pages.", 5000)
            return
        if file_signature(self.filename) != self.reload_tracker.loaded:
            self.statusBar().showMessage("Reload the updated PDF before using SyncTeX.", 5000)
            return
        display = self.display_keys.get(label)
        if display is None:
            return
        origin, zoom, _ = display[2]
        x = (origin[0] + position.x() * 100 / zoom) * 72 / self.dpi
        y = (origin[1] + position.y() * 100 / zoom) * 72 / self.dpi
        try:
            filename, line = synctex_source(self.filename, self.page_number + 1, x, y)
            editor = (os.environ.get("SQUINT_EDITOR") or
                      shutil.which("codium") or shutil.which("code"))
            if not editor:
                raise RuntimeError("VSCodium/VS Code not found. Set SQUINT_EDITOR.")
            # A list of arguments, never a shell command.
            subprocess.Popen([editor, "--reuse-window", "--goto",
                              f"{filename}:{line}"])
            self.statusBar().showMessage(f"Source: {filename}:{line}", 5000)
        except (OSError, RuntimeError, subprocess.SubprocessError) as error:
            self.statusBar().showMessage(f"SyncTeX: {error}", 8000)

    # -------------------------------------------------
    # Drag and drop
    # -------------------------------------------------

    def accept_pdf_drag(self, event):
        filename = pdf_from_drop(event.mimeData())
        if filename is not None and event.possibleActions() & Qt.DropAction.CopyAction:
            # Opening never moves or modifies the file dragged from the desktop.
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
            return filename
        event.ignore()
        return None

    def dragEnterEvent(self, event):
        self.accept_pdf_drag(event)

    def dragMoveEvent(self, event):
        self.accept_pdf_drag(event)

    def dropEvent(self, event):
        filename = self.accept_pdf_drag(event)
        if filename is not None and not self.load_pdf(filename):
            event.ignore()

    def eventFilter(self, source, event):

        if event.type() in (QEvent.Type.DragEnter, QEvent.Type.DragMove):
            self.accept_pdf_drag(event)
            return True

        if event.type() == QEvent.Type.Drop:
            self.dropEvent(event)
            return True

        if (event.type() == QEvent.Type.MouseButtonPress
                and source in (getattr(self, "original_image_label", None),
                               getattr(self, "blurred_image_label", None))
                and event.button() == Qt.MouseButton.LeftButton
                and event.modifiers() & Qt.KeyboardModifier.ControlModifier):
            self.open_tex_source(source, event.position())
            event.accept()
            return True

        if event.type() == QEvent.Type.Wheel:

            delta = event.angleDelta().y()

            if delta == 0:
                return False

            modifiers = event.modifiers()

            # Shift or Ctrl + mouse wheel = zoom

            if (
                modifiers & Qt.KeyboardModifier.ShiftModifier
                or modifiers & Qt.KeyboardModifier.ControlModifier
            ):

                self.zoom_accumulator += delta

                while abs(self.zoom_accumulator) >= 120:

                    if self.zoom_accumulator > 0:

                        new_zoom = min(
                            200,
                            self.zoom + 5
                        )

                        self.zoom_accumulator -= 120

                    else:

                        new_zoom = max(
                            10,
                            self.zoom - 5
                        )

                        self.zoom_accumulator += 120

                    self.zoom_slider.setValue(
                        new_zoom
                    )

            # Mouse wheel alone = change page

            else:

                self.wheel_accumulator += delta

                steps = int(self.wheel_accumulator / 120)
                self.wheel_accumulator -= steps * 120
                if steps and self.doc:
                    target = max(0, min(self.doc.page_count - 1,
                                        self.page_number - steps))
                    if target != self.page_number:
                        self.page_number = target
                        self.render_page()

            event.accept()
            return True

        return super().eventFilter(source, event)

    # -------------------------------------------------
    # Page navigation
    # -------------------------------------------------

    def change_page(self, direction):

        if not self.doc:
            return

        new_page = self.page_number + direction

        if 0 <= new_page < self.doc.page_count:

            self.page_number = new_page
            self.render_page()

    def goto_page(self, page):

        if self.doc and 1 <= page <= self.doc.page_count:

            self.page_number = page - 1
            self.render_page()

    # -------------------------------------------------
    # Zoom
    # -------------------------------------------------

    def change_zoom(self, value):

        self.auto_fit = False

        self.fit_checkbox.blockSignals(True)
        self.fit_checkbox.setChecked(False)
        self.fit_checkbox.blockSignals(False)

        self.zoom = value

        self.zoom_label.setText(
            f"{value} %"
        )

        self.fit_timer.stop()
        if self.original is not None:
            self.preview_timer.start()

    def flush_preview(self):
        if self.original is not None and self.preview_timer.isActive():
            self.update_images()

    # -------------------------------------------------
    # Automatically fit to window
    # -------------------------------------------------

    def toggle_auto_fit(self, checked):

        self.auto_fit = checked
        if not checked:
            self.fit_timer.stop()

        if checked:
            self.fit_to_window()

    def enable_auto_fit(self):

        self.fit_checkbox.setChecked(True)

    def fit_to_window(self):

        if self.original is None:
            return

        left, top, right, bottom = self.crop_bounds(self.original)

        available_width = min(
            self.original_view.viewport().width(),
            self.blur_view.viewport().width()
        )

        available_height = min(
            self.original_view.viewport().height(),
            self.blur_view.viewport().height()
        )

        margin = 20

        width_ratio = (
            (available_width - margin) / (right - left)
        )

        height_ratio = (
            (available_height - margin) / (bottom - top)
        )

        scale = min(
            width_ratio,
            height_ratio,
            2.0
        )

        self.zoom = max(
            10,
            int(scale * 100)
        )

        self.zoom_slider.blockSignals(True)
        self.zoom_slider.setValue(self.zoom)
        self.zoom_slider.blockSignals(False)

        self.zoom_label.setText(
            f"{self.zoom} %"
        )

        self.update_images()

    # -------------------------------------------------
    # Handle window resizing
    # -------------------------------------------------

    def resizeEvent(self, event):

        super().resizeEvent(event)

        if (getattr(self, "original", None) is not None and self.auto_fit
                and hasattr(self, "fit_timer")):
            self.fit_timer.start()

    # -------------------------------------------------
    # Blur
    # -------------------------------------------------

    def change_blur(self, value):
        self.blur_label.setText(f"{value / 10:.1f} px")
        if self.original is not None:
            self.preview_timer.start()

    # -------------------------------------------------
    # Cropping controls
    # -------------------------------------------------

    def change_crop(self, checked):
        if checked:
            self.textblock_checkbox.blockSignals(True)
            self.textblock_checkbox.setChecked(False)
            self.textblock_checkbox.blockSignals(False)
        self.refresh_crop()


    def change_textblock(self, checked):
        if checked:
            self.crop_checkbox.blockSignals(True)
            self.crop_checkbox.setChecked(False)
            self.crop_checkbox.blockSignals(False)
        self.refresh_crop()


    def change_crop_margin(self, value):
        self.refresh_crop()

    def refresh_crop(self):
        if self.original is not None:
            if self.auto_fit:
                self.fit_to_window()
            else:
                self.update_images()

    # -------------------------------------------------
    # Resolution
    # -------------------------------------------------

    def change_dpi(self, value):

        self.dpi = value

        if self.doc:
            self.render_page()

    # -------------------------------------------------
    # Update navigation
    # -------------------------------------------------

    def update_navigation(self):

        active = self.doc is not None
        self.reload_btn.setEnabled(active)

        self.prev_btn.setEnabled(
            active and self.page_number > 0
        )

        self.next_btn.setEnabled(
            active and self.page_number < self.doc.page_count - 1
        )

    # -------------------------------------------------
    # Close window
    # -------------------------------------------------

    def closeEvent(self, event):

        self.reload_timer.stop()
        if self.doc:
            self.doc.close()

        event.accept()


# -----------------------------------------------------
# Application entry point
# -----------------------------------------------------

if __name__ == "__main__":

    app = QApplication(sys.argv)
    app.setApplicationName("squint.")
    app.setApplicationVersion(__version__)
    # Resolve relative to the script (also works with PyInstaller --add-data).
    icon_path = Path(__file__).resolve().with_name("squint.png")
    if icon_path.is_file():
        app.setWindowIcon(QIcon(str(icon_path)))

    window = Squint()
    window.show()

    if len(sys.argv) > 1:

        pdf_file = os.path.abspath(
            os.path.expanduser(sys.argv[1])
        )

        if os.path.isfile(pdf_file):

            if pdf_file.lower().endswith(".pdf"):

                if window.load_pdf(pdf_file):

                    if len(sys.argv) > 2:

                        try:
                            page = int(sys.argv[2])

                            if 1 <= page <= window.doc.page_count:

                                window.page_number = page - 1
                                window.render_page()

                            else:

                                QMessageBox.warning(
                                    window,
                                    "Invalid page number",
                                    f"The PDF has only "
                                    f"{window.doc.page_count} pages."
                                )

                        except ValueError:

                            QMessageBox.warning(
                                window,
                                "Invalid page number",
                                "Please enter a valid page number."
                            )

            else:

                QMessageBox.warning(
                    window,
                    "Invalid file",
                    "The specified file is not a PDF."
                )

        else:

            QMessageBox.warning(
                window,
                "File not found",
                f"The file could not be found:\n{pdf_file}"
            )

    sys.exit(app.exec())
