# SPDX-License-Identifier: AGPL-3.0-only
"""Collect available package metadata and notices for review, not a licence audit."""
import importlib.metadata as md
from pathlib import Path
import shutil
import sys

target = Path(sys.argv[1])
target.mkdir(parents=True, exist_ok=True)
records = []
for dist in sorted(md.distributions(), key=lambda d: d.metadata["Name"].lower()):
    name = dist.metadata["Name"]
    version = dist.version
    records.append(f"{name}=={version}")
    dest = target / f"{name}-{version}"
    # Wheel metadata includes licences, notices and upstream project links.
    for entry in dist.files or []:
        parts = entry.parts
        if ".." in parts or entry.is_absolute():
            continue
        basename = entry.name.lower()
        in_metadata = any(".dist-info" in part.lower() for part in parts)
        named_notice = any(t in basename for t in ("license", "licence", "notice", "copying", "copyright"))
        in_licences = any(part.lower() in ("licenses", "licences") for part in parts)
        # Include licence text outside dist-info too, e.g. Qt's own licence
        # directory; avoid unrelated code/binary names that contain "license".
        text_notice = entry.suffix.lower() in ("", ".txt", ".md", ".rst", ".html", ".json", ".xml")
        if (
            (in_metadata and basename == "metadata")
            or in_licences
            or (named_notice and text_notice)
        ):
            src = Path(dist.locate_file(entry))
            if src.is_file():
                out = dest.joinpath(*parts)
                out.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, out)

for base in (Path(sys.base_prefix), Path(sys.base_prefix).parent):
    for name in ("LICENSE.txt", "LICENSE"):
        source = base / name
        if source.is_file():
            shutil.copyfile(source, target / "Python-LICENSE.txt")
            break
    if (target / "Python-LICENSE.txt").is_file():
        break
(target / "build-environment.txt").write_text(
    f"Python {sys.version}\n" + "\n".join(records) + "\n", encoding="utf-8"
)
(target / "README.txt").write_text(
    "These files contain available package metadata and notices copied from "
    "the build environment. The list includes build-only packages and is not "
    "a complete inventory of native components. Before redistributing a "
    "binary, review all applicable notices and corresponding-source duties "
    "for the actual bundled components, including MuPDF and Qt.\n",
    encoding="utf-8"
)
