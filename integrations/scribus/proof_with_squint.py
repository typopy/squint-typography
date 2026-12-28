# SPDX-License-Identifier: AGPL-3.0-only
"""Export a Scribus document to a local proof PDF and open it in squint.

Run from Scribus 1.6.x: Script > Execute Script.
The document must have been saved at least once. Unsaved changes are included
in the proof. The script does not save or edit the .sla file.
"""

import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import scribus


# Optional: set this to the full executable path if automatic detection fails.
SQUINT_EXECUTABLE = ""


def find_squint():
    for candidate in (
        SQUINT_EXECUTABLE,
        os.environ.get("SQUINT_EXECUTABLE"),
        shutil.which("squint"),
        "/opt/squint/squint",
    ):
        if candidate:
            path = Path(candidate).expanduser()
            if path.is_file() and os.access(str(path), os.X_OK):
                return str(path.resolve())

    selected = scribus.fileDialog(
        "Locate the squint executable", "All files (*)"
    )
    if not selected:
        return None
    path = Path(selected).expanduser()
    if not path.is_file() or not os.access(str(path), os.X_OK):
        raise RuntimeError("The selected file is not an executable.")
    return str(path.resolve())


def proof_path(source):
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    else:
        base = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    cache = base / "squint" / "scribus"
    cache.mkdir(parents=True, mode=0o700, exist_ok=True)

    # A stable path per document lets squint's auto-reload follow new exports.
    uid = hashlib.sha256(os.fsencode(str(source))).hexdigest()[:16]
    stem = re.sub(r"[^\w.-]", "_", source.stem)[:80] or "document"
    return cache / (stem + "-" + uid + ".pdf")


def export_proof(target, page_count):
    # Export in the same directory and atomically replace the previous proof.
    # This avoids exposing a partially written PDF to squint's auto-reloader.
    fd, filename = tempfile.mkstemp(suffix=".pdf", prefix=".export-", dir=str(target.parent))
    os.close(fd)
    staging = Path(filename)
    try:
        pdf = scribus.PDFfile()
        pdf.file = str(staging)
        pdf.pages = list(range(1, page_count + 1))
        pdf.version = 14
        pdf.outdst = 0       # Screen / web
        pdf.encrypt = False
        pdf.fontEmbedding = 0  # Embed fonts, rather than outline them.
        pdf.save()

        # Basic completeness check, not a full PDF parser.
        with staging.open("rb") as stream:
            if stream.read(5) != b"%PDF-":
                raise RuntimeError("Scribus did not produce a PDF.")
            stream.seek(max(0, staging.stat().st_size - 4096))
            if b"%%EOF" not in stream.read():
                raise RuntimeError("The proof PDF appears incomplete.")
        os.replace(str(staging), str(target))
    finally:
        if staging.exists():
            staging.unlink()


def run():
    if not scribus.haveDoc():
        scribus.messageBox("squint.", "Open a Scribus document first.",
                           scribus.ICON_INFORMATION)
        return

    name = scribus.getDocName()
    if not name or not Path(name).expanduser().is_file():
        scribus.messageBox("squint.", "Save the Scribus document once before creating a proof.",
                           scribus.ICON_INFORMATION)
        return

    source = Path(name).expanduser().resolve()
    target = proof_path(source)
    previous_proof = target.is_file()
    page = scribus.currentPage()
    export_proof(target, scribus.pageCount())

    if previous_proof:
        choice = scribus.messageBox(
            "squint.",
            "Proof updated.\n\n"
            "If this proof is already open in squint, auto-reload will update it.\n"
            "Open a new squint window?",
            scribus.ICON_INFORMATION,
            scribus.BUTTON_NO | scribus.BUTTON_DEFAULT,
            scribus.BUTTON_YES,
        )
        if choice != scribus.BUTTON_YES:
            return

    executable = find_squint()
    if executable is None:
        scribus.messageBox("squint.", "Proof saved locally at:\n" + str(target),
                           scribus.ICON_INFORMATION)
        return

    # The second CLI argument is the 1-based page number supported by squint.
    subprocess.Popen([executable, str(target), str(page)])


if __name__ == "__main__":
    try:
        run()
    except Exception as exc:
        scribus.messageBox("squint. — Error", str(exc), scribus.ICON_WARNING)
