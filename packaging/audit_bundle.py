#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Record the actual bundle and useful runtime metadata without certifying licences."""
import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import ssl
import sys


def file_hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def windows_version(path):
    """Use optional pefile (normally present in Windows PyInstaller builds)."""
    try:
        import pefile
        pe = pefile.PE(str(path), fast_load=True)
        try:
            pe.parse_data_directories(
                directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_RESOURCE"]])
            info = getattr(pe, "VS_FIXEDFILEINFO", [])
            if not info:
                return ""
            item = info[0]
            return ".".join(str(v) for v in (
                item.FileVersionMS >> 16, item.FileVersionMS & 0xFFFF,
                item.FileVersionLS >> 16, item.FileVersionLS & 0xFFFF))
        finally:
            pe.close()
    except Exception:
        return ""


def inventory(bundle):
    entries = []
    # Walk without following symlinks, especially macOS framework links.
    for directory, dirs, files in os.walk(bundle, followlinks=False):
        for name in sorted(dirs + files):
            path = Path(directory) / name
            rel = path.relative_to(bundle).as_posix()
            if path.is_symlink():
                entries.append({"path": rel, "symlink": os.readlink(path)})
            elif path.is_file():
                record = {"path": rel, "bytes": path.stat().st_size,
                          "sha256": file_hash(path)}
                if sys.platform == "win32" and path.suffix.lower() in (".dll", ".pyd", ".exe"):
                    version = windows_version(path)
                    if version:
                        record["pe_file_version"] = version
                entries.append(record)
    return sorted(entries, key=lambda x: x["path"])


def runtime_versions():
    result = {"python": sys.version, "platform": platform.platform(),
              "python_ssl": ssl.OPENSSL_VERSION}
    for name in ("PyMuPDF", "PySide6-Essentials", "shiboken6", "Pillow", "PyInstaller"):
        try:
            result[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            result[name] = "not installed"
    try:
        import pymupdf
        result["MuPDF"] = str(getattr(pymupdf, "mupdf_version", "unknown"))
    except Exception as exc:
        result["MuPDF"] = f"unavailable: {type(exc).__name__}"
    try:
        from PySide6.QtCore import qVersion
        result["Qt"] = qVersion()
    except Exception as exc:
        result["Qt"] = f"unavailable: {type(exc).__name__}"
    try:
        from PIL import features
        result["Pillow features (build environment)"] = {
            name: features.version(name) for name in features.get_supported()
        }
    except Exception as exc:
        result["Pillow features"] = f"unavailable: {type(exc).__name__}"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if not args.bundle.is_dir():
        parser.error("bundle directory does not exist")
    args.output.mkdir(parents=True, exist_ok=True)
    records = inventory(args.bundle)
    (args.output / "bundle-inventory.json").write_text(
        json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (args.output / "runtime-versions.json").write_text(
        json.dumps(runtime_versions(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    # Summarise optional libraries; do not silently delete libraries or certify
    # their absence across statically linked components.
    candidates = ("qt6pdf", "qpdf.", "qt6webengine", "qt6virtualkeyboard",
                  "qtvirtualkeyboardplugin")
    optional = [r["path"] for r in records
                if any(x in r["path"].lower() for x in candidates)]
    text = "Optional Qt PDF/WebEngine/virtual keyboard files detected by filename:\n"
    text += ("\n".join(optional) if optional else "(none detected)") + "\n"
    text += "Filename checks do not prove the absence of statically linked code.\n"
    (args.output / "optional-qt-components.txt").write_text(text, encoding="utf-8")
    print(f"Recorded {len(records)} bundle entries")
    print(text)


if __name__ == "__main__":
    main()
