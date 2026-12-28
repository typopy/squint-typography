# Third-party licences and source information

squint.'s own code is distributed under AGPL-3.0-only; see [LICENSE](LICENSE).
The project is published by typopy. Contributions and third-party components
retain their respective copyright and licence terms.

## Direct dependencies

| Component | Licence / distribution terms | Upstream source and information |
| --- | --- | --- |
| PyMuPDF / MuPDF | AGPL-3.0 (community distribution) | [PyMuPDF releases](https://github.com/pymupdf/PyMuPDF/releases), [MuPDF source](https://mupdf.com/releases/index.html), [licensing](https://pymupdf.readthedocs.io/en/latest/about.html) |
| Qt for Python (PySide6-Essentials and Shiboken6) | LGPL-3.0 / GPL-3.0 community editions; module-specific and third-party terms apply | [Qt for Python sources](https://download.qt.io/official_releases/QtForPython/), [licensing](https://doc.qt.io/qtforpython-6/), [Qt source archives](https://download.qt.io/official_releases/qt/) |
| Pillow | See the licence in the exact Pillow release (permissive PIL/Pillow licence); embedded codecs have their own terms | [Pillow releases](https://github.com/python-pillow/Pillow/releases), [licence](https://github.com/python-pillow/Pillow/blob/main/LICENSE) |
| CPython, when bundled | Python Software Foundation licence and incorporated software licences | [Python releases](https://www.python.org/downloads/), [licences](https://docs.python.org/3/license.html) |

## Packaging tools and other components

- PyInstaller: GPL with a special exception for application bundles; see
  [PyInstaller licensing](https://pyinstaller.org/en/stable/license.html).
- Inno Setup (Windows installer): see the [Inno Setup licence](https://github.com/jrsoftware/issrc/blob/main/license.txt)
  and its [commercial use information](https://jrsoftware.org/inno-setup/purchase).
- Native dependencies may include OpenSSL, image and font libraries, Qt
  plugins and translations, a Mesa software renderer and Windows runtime
  libraries. See the build-specific inventory for actual contents. Do not
  infer that every package installed in the build environment is distributed.

## Build-specific records

Test installer artifacts include a package version list, native runtime
version information where available, a bundle inventory (file hashes, sizes,
relative paths and Windows file version metadata when available), collected
upstream licence files and a copy of the exact project sources.

**Important:** this document is a preliminary index, not a complete binary
redistribution licence audit or an offer of complete corresponding source.
Before a public binary release, verify the actual bundled libraries, their
exact source archives (including modifications and build scripts), all
applicable licence/copyright notices, permissions for proprietary redistributables,
and the ability to replace or rebuild LGPL components. Make required source
available with clear directions beside the published binary and keep it
available as required by the applicable licences. The upstream links above
are starting points, not a substitute for these obligations.

Source installations use the published project files and let pip obtain the
dependencies from their upstream distributors. No additional commercial
licence is being asserted by this project.
