# squint.

**See the page, not the words.**

A small, open-source visual proofreading tool for typography.

Typographers have long used a surprisingly simple technique to assess the visual balance of a printed page: squinting.

squint. does just that — with a little help from Python.

Instead of reading the words, it helps you see the page as a texture. Compare an original PDF page with a blurred view, and let the optional analysis point out potential irregularities in the typographic grey value.

![Example page shown as original text and blurred text with analysis marks](preview.png)

*Actual analysis output from the included example PDF, shown side by side. The application itself also includes navigation and analysis controls.*

## Features

- Open PDF files with drag and drop.
- Synchronized original and blurred PDF views, with adjustable blur, resolution and zoom.
- Optional cropping of white margins or detection of the main text block across multiple paragraphs.
- Optional analysis with adjustable sensitivity and minimum river length.
- Caching of page renders, blur and analysis measurements for responsive browsing.
- Auto-reload on PDF changes, with page position retained.
- Optional SyncTeX reverse search from the PDF into VSCodium or VS Code.
- Optional Scribus proof-export script (no reverse navigation).
- Help / About dialog with project and licensing information.

### Analysis colours

| Colour | What it indicates |
| --- | --- |
| Blue | Unusually large word spaces (gaps) |
| Red | Typographic rivers across multiple lines |
| Orange | Locally lighter text areas |
| Purple | Locally darker text areas |

The markers are suggestions, not verdicts. A good typographer still has the last word.

## About this project

squint. grew out of a practical need: checking the typographic grey value of a book in progress.

The concept, design decisions and practical testing come from its creator, a graphic designer and typographer. The Python implementation, iterative debugging, performance improvements and documentation were developed with the assistance of OpenAI's ChatGPT.

## Installation

This is an early desktop release distributed as Python source. You need Python 3.10 or later with pip, and a graphical desktop environment.

Download or clone this repository. On GitHub, you can use **Code → Download ZIP** and extract the archive to a folder.

Open a terminal in that folder and run:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python squint.py
```

The commands above are for Linux and macOS. On Windows, in PowerShell, use:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe squint.py
```

Qt may require system libraries on some Linux distributions. Check the error message if installation or launch fails.

## Portable builds and desktop integration

A PyInstaller build includes Python and the application libraries, so users of
that build do not need to install Python or pip. The source version above
remains available for anyone who prefers it. Executables must be built and
tested separately on each target operating system.

### Build a portable application

Install PyInstaller into the environment containing squint.'s dependencies:

```sh
python -m pip install -r requirements.txt pyinstaller
python -m PyInstaller --onedir --windowed --name squint --add-data "squint.png:." squint.py
```

On Windows, add the executable icon:

```powershell
python -m PyInstaller --onedir --windowed --name squint --icon squint.ico --add-data "squint.png:." squint.py
```

The generated `dist/squint` directory is portable as a whole: keep the
`_internal` directory next to the executable. On Windows, double-click
`squint.exe`. No Python installation is needed for the bundled application.

The PNG is used for the application window and the Linux desktop entry.
The ICO contains sizes suitable for Windows Explorer and shortcuts.

### Windows installer (GitHub Actions)

The repository includes a Windows x64 installer build using PyInstaller and
Inno Setup. The installer bundles Python and installs squint. for the current
user without administrator rights, with a Start menu entry, an optional desktop
shortcut and an uninstaller. It does not change the default PDF application.

To build it on GitHub:

1. Commit the entire repository, including the hidden `.github` directory,
   to the default branch. The workflow is
   [Windows installer](.github/workflows/windows-installer.yml).
2. In your GitHub repository, open **Actions → Build Windows installer →
   Run workflow** and select the default branch. If Actions is disabled,
   enable it in the repository settings first.
3. Once the workflow completes, open the run and download the
   **squint-windows-x64** artifact. Extract the ZIP and run
   `squint-0.1.0-windows-x64-setup.exe` on a Windows x64 test machine.
4. Test installation, launching, opening the included PDF, analysis,
   drag and drop, auto-reload and uninstallation. SyncTeX still needs an
   external TeX installation and a configured editor.

Pushing a version tag matching the application version (e.g. `v0.1.0`)
also starts a build. The workflow uploads the installer, its SHA-256 checksum,
a build-environment version list, a bundle inventory, runtime-version information, collected dependency notices and a ZIP of the exact project source.
It does **not** create or publish a GitHub Release automatically. The artifact
is retained for 30 days, subject to repository settings.

The installer is unsigned and has not yet been verified on Windows.
Windows may show a SmartScreen warning. Do not distribute the binary until
you have tested it and reviewed corresponding-source and notice obligations
for the actual bundled dependencies. The installer collects available package
metadata and licence notices, but this is not a complete licence review;
the project-source ZIP does not contain all dependency source code.
After those checks, attach the verified installer and required source and
notices to the matching GitHub Release.

For an optional local build, install 64-bit Python 3.12 and
[Inno Setup 6](https://jrsoftware.org/isinfo.php), then run the following
from the repository root in PowerShell:

```powershell
.\packaging\windows\build.ps1
```

The installer is written to `dist/installer/`. The build script creates an
isolated `.build-venv` and uses the version defined in `squint.py`.

### macOS DMG (GitHub Actions, experimental)

The separate [macOS workflow](.github/workflows/macos-dmg.yml) builds a
self-contained `squint.app` bundle and packages it in a DMG disk image.
No installed Python, Homebrew or Mac App Store account is required for
users of the bundled app.

1. In GitHub, open **Actions → Build macOS DMG → Run workflow**.
2. Select `arm64` for a Mac with Apple Silicon (M series) or `x86_64`
   for an Intel Mac. Choose the correct architecture by checking
   **Apple menu → About This Mac**. Only the selected build runs.
3. Download the matching artifact and extract the ZIP. Open the DMG,
   drag `squint.app` into Applications and eject the disk image.
4. Test launching the app, loading the included example PDF, analysis,
   drag and drop, page navigation and auto-reload.

The app is locally (ad-hoc) signed by PyInstaller, but it does not have an
Apple Developer ID signature and is not notarized. macOS Gatekeeper may
block it. For private testing, use only a build you trust and have verified;
refer to [Apple's official guidance](https://support.apple.com/en-us/102445)
if macOS offers a per-app approval option. Do not disable Gatekeeper
globally. Some managed systems may not allow exceptions. The workflow
does not publish the installer automatically.

For LaTeX Workshop, the optional external viewer command is
`/Applications/squint.app/Contents/MacOS/squint` with `["%PDF%"]` as
the arguments. A separate TeX installation and a reachable SyncTeX
executable are still necessary for reverse navigation. The macOS GUI may
have a different PATH than your interactive shell.

The workflow uses macOS 15 GitHub-hosted runners and selects a native
architecture. The automatically uploaded test artifact includes a bundle inventory,
runtime-version information and a ZIP of collected dependency notices. Compatibility with older macOS versions has not been
verified. It collects available dependency notices and the exact project
source archive alongside the DMG, but as with Windows, complete
redistribution and corresponding-source obligations must be reviewed before
a public binary release. Tests in an actual Mac environment are pending.

### Linux AppImage (GitHub Actions, experimental)

The [Linux workflow](.github/workflows/linux-appimage.yml) packages the portable
PyInstaller build as one executable AppImage for 64-bit Intel/AMD PCs. No
installed Python, pip or administrator privileges are needed to run it.

1. Open **Actions → Build Linux AppImage → Run workflow** on GitHub.
2. Download the **squint-linux-x86_64** artifact and extract the ZIP.
3. Make the AppImage executable and launch it:

```sh
chmod +x squint-0.1.0-x86_64.AppImage
./squint-0.1.0-x86_64.AppImage
```

You can also mark it executable in your file manager. The AppImage does not
install itself or change the default PDF viewer. To open a specific PDF,
pass its path as an argument. For LaTeX Workshop, use the absolute path to
the AppImage as the external viewer command, with the same `["%PDF%"]`
arguments shown below. Reverse SyncTeX still needs an external TeX installation.

If FUSE mounting is unavailable on your system, try:

```sh
./squint-0.1.0-x86_64.AppImage --appimage-extract-and-run
```

The build uses Ubuntu 22.04 as a compatibility baseline. Standard Linux
graphics and display-system libraries may still be required; compatibility
with older distributions and different desktop environments is not guaranteed.
ARM Linux is not currently targeted. The AppImage workflow is experimental
and a real desktop launch still needs testing.

This manual workflow uploads a test artifact, not a public release. It includes
the app's source archive, collected licence notices, a bundle inventory,
AppImage runtime source and build information, and SHA-256 checksums.
The runtime's statically linked dependencies also need a licence review
before public binary distribution.

### Linux application menu (optional)

You can install your portable directory anywhere, including in your home
directory, without root privileges. For a conventional system-wide location,
copy the entire built directory to `/opt/squint`. Copy the supplied
`squint.png` next to the executable, then run this from the source directory:

```sh
sh install-desktop.sh /opt/squint
```

For example, if the executable is in `$HOME/Applications/squint` instead:

```sh
sh install-desktop.sh "$HOME/Applications/squint"
```

This installs only a per-user menu entry in `$XDG_DATA_HOME/applications`
(or `~/.local/share/applications` by default). It does not copy or move your
application, require sudo, or change the default PDF viewer. To remove the
entry, remove the generated `squint.desktop` file from that directory.

Alternatively, the supplied `squint.desktop` is a ready-made starter for the
`/opt/squint` layout. Copy it to `~/.local/share/applications/`, or adapt its
`Exec`, `TryExec` and `Icon` paths manually. Leave `%f` in the Exec entry to
allow opening a single PDF via the file manager.

### LaTeX Workshop with the portable application

When using a bundled executable, use its full path as the external viewer
command and pass only the document path:

```json
{
    "latex-workshop.view.pdf.external.viewer.command": "/opt/squint/squint",
    "latex-workshop.view.pdf.external.viewer.args": ["%PDF%"]
}
```

The executable still uses the external SyncTeX command for optional
reverse search; see the integration section below.

**Build status:** The creator has tested a local Linux PyInstaller build.
The earlier Windows installer has been built successfully with GitHub Actions and
tested by the creator; the reduced-dependency build and About dialog still require
a fresh Windows test. The macOS workflow is experimental and has not yet
been run or tested on a Mac. The icon-bearing Linux build must also
be tested before publishing binary downloads. Binary distribution must also include the
applicable dependency licence notices and satisfy corresponding-source
obligations; the project licence alone is not a complete binary distribution
licence review.

## Using squint.

1. Click **Open PDF** and choose a PDF, or drag a single PDF from your file manager onto the window. Try the included [example.pdf](example.pdf) first. Dropping another PDF replaces the displayed document, starts at its first page and retains the current view and analysis settings.
2. Adjust **Blur** until the texture of the page becomes apparent.
3. Enable **Analysis** to reveal potential gaps, rivers and grey-value irregularities.
4. Adjust **Sensitivity** and **Min. river length** to suit the typeface and layout. Each class of marker can be hidden individually.
5. Use **Fit to window**, **Hide white margins** or **Detect text block** as needed.

| Shortcut | Action |
| --- | --- |
| Mouse wheel | Previous/next PDF page |
| Left/right arrow | Previous/next PDF page |
| Ctrl or Shift + mouse wheel | Zoom in/out |
| F | Fit to window |
| Ctrl+O | Open PDF |
| F5 | Reload PDF |
| Ctrl + click a page position | Open source in VSCodium/VS Code (SyncTeX) |

You can also open a document directly:

```sh
python squint.py example.pdf
python squint.py example.pdf 1
```

The second argument is an optional, one-based page number.

## LaTeX Workshop integration (VSCodium / VS Code)

squint. can be used as an additional typographic proofing window alongside the
standard LaTeX Workshop PDF preview. You do not need a separate extension.

1. Install squint. as described above.
2. In VSCodium or VS Code, open the Command Palette (Ctrl+Shift+P on Windows/Linux,
   Cmd+Shift+P on macOS) and select **Preferences: Open User Settings (JSON)**.
3. Add the following two settings to your existing JSON object (preserving any
   other settings and inserting commas as needed):

```json
{
    "latex-workshop.view.pdf.external.viewer.command": "/absolute/path/to/squint/.venv/bin/python",
    "latex-workshop.view.pdf.external.viewer.args": [
        "/absolute/path/to/squint/squint.py",
        "%PDF%"
    ]
}
```

Replace the example paths with the actual location of your Python interpreter and
the script. On Windows, the virtual environment interpreter is
`.venv/Scripts/python.exe`; use forward slashes or escaped backslashes in JSON.
If the dependencies were installed into your system Python rather than a virtual
environment, you can use `"python3"` as the command on Linux/macOS.

4. Open your LaTeX document and compile it.
5. In the Command Palette, select **LaTeX Workshop: View LaTeX PDF file in external viewer**.

LaTeX Workshop replaces `%PDF%` with the full path to the compiled PDF. The normal
internal viewer remains available. If you prefer squint. as your default viewer,
you can additionally set `"latex-workshop.view.pdf.viewer": "external"`.

LaTeX Workshop describes external viewing as experimental; see its
[viewer documentation](https://github.com/James-Yu/LaTeX-Workshop/wiki/View#external-pdf-viewer).

**Auto-reload** is enabled by default. Keep squint. open, edit your document and
compile as usual. The current page and view settings are retained; if the rebuilt
document has fewer pages, squint. moves to the last available page. Incomplete
or temporarily missing PDFs do not replace the previous view. The Reload PDF
button and F5 allow manual reloading.

### Reverse SyncTeX (experimental)

Compile with SyncTeX enabled (e.g. pass `-synctex=1` to LuaLaTeX).
Make sure the `synctex` command and `codium` or `code` are on your PATH, and that
the matching `.synctex.gz` file is next to the PDF. Then Ctrl-click a position
in either page view to open the corresponding source line in your editor.

By default squint. looks for VSCodium first, then VS Code. To specify a particular
editor executable, set the environment variable `SQUINT_EDITOR` to its path.
External viewers, SyncTeX metadata and unusual build-directory layouts vary, so
if a lookup fails the status bar reports the issue. This first implementation
supports PDF-to-source navigation only; source-to-PDF navigation remains available
through LaTeX Workshop's standard internal PDF viewer.

## Scribus integration (optional, experimental)

Scribus users can open a proof of their current layout in squint. without
manually exporting a PDF each time. This is a standalone Scripter script
for Scribus 1.6.x, developed for the 1.6.7 workflow, rather than a Scribus
plugin. LaTeX remains the primary integration.

### Set up and use

1. Build or install the squint. executable as described under
   [Portable builds and desktop integration](#portable-builds-and-desktop-integration).
   The optional Scribus script runs in Scribus's own Python environment and
   needs no additional Python packages there.
2. Open a Scribus document and save it at least once.
3. In Scribus, choose **Script → Execute Script** (the menu wording may vary
   with the interface language).
4. Select [integrations/scribus/proof_with_squint.py](integrations/scribus/proof_with_squint.py)
   from the downloaded repository.
5. The script exports all pages of the current document, including unsaved
   layout changes, and opens squint. on the current Scribus page.

The script looks for an executable named `squint` on PATH or at
`/opt/squint/squint`. If it cannot find one, a file dialog lets you choose
the executable manually (e.g. `squint.exe` on Windows). To use a different
location permanently, set `SQUINT_EXECUTABLE` near the top of the script to
its full path, or set the environment variable of the same name before
starting Scribus. Users running squint. from source can instead open
the exported proof PDF manually.

### Updating a proof

After making changes in Scribus, run the same script again (you can use
Scribus's recent scripts menu where available). Each document has a stable
proof filename. If that proof has already been exported, the script asks
whether to open a new squint. window:

- Choose **No** if the proof is already open in squint. and auto-reload is
  enabled. The existing window will update, retaining its current page.
- Choose **Yes** if you need to open a new window, for example after closing
  squint. The new window starts on the current Scribus page.

The proof is stored locally in `$XDG_CACHE_HOME/squint/scribus/` on Linux
(default: `~/.cache/squint/scribus/`) or in
`%LOCALAPPDATA%/squint/scribus/` on Windows. The script does not save or edit
the original SLA file. The generated proof PDFs persist on disk and may
contain unpublished material; you can remove them from the cache when you
no longer need them.

**Limitations:** This is a one-way, manually triggered export, not live
synchronisation with the Scribus canvas. Ctrl-click reverse SyncTeX is
specific to LaTeX and does not jump back into a Scribus text frame. The
script requests embedded fonts for text extraction; fonts that must be
outlined or other non-extractable text may limit analysis. The integration
is experimental; contributions, including Scribus-to-PDF navigation or
reverse navigation, are welcome.

## How it works

The visual preview uses a Gaussian blur on a rendered PDF page. Analysis uses both the embedded PDF word positions and the rendered image: it checks inter-word gaps for whitespace, connects nearby gaps across consecutive text lines to find potential rivers, and compares local density in blurred regions of the text with nearby lines.

Analysis uses a separate, font-size-dependent blur, so changing the visual preview does not change the underlying findings.

## Current limitations

- Analysis requires a PDF with an extractable text layer and primarily horizontal, left-to-right text. Image-only scans and rotated pages are not yet supported by the analysis, although they can still be viewed.
- Complex layouts, text extraction quirks and different fonts may produce false positives or missed issues. Text block detection is heuristic; use Hide white margins or disable cropping if a region is omitted.
- This is version 0.1.0. The earlier desktop version has been used on Linux by its creator. The new snapshot/reload logic and the SyncTeX CLI lookup have been tested, but the new Qt interactions and Windows/macOS have not yet been verified. Whole-PDF snapshots use additional memory for large documents.
- The example is deliberately exaggerated to make the different markers easy to discover. It is not a benchmark for good typesetting.

## Licence

Licensed under the [GNU Affero General Public License v3.0](LICENSE) (AGPL-3.0-only).

squint. uses [PyMuPDF](https://pymupdf.readthedocs.io/), [Pillow](https://python-pillow.org/) and [PySide6-Essentials](https://doc.qt.io/qtforpython-6/) (the QtCore, QtGui and QtWidgets interfaces). These dependencies retain their respective licences. For the licence index and the remaining binary redistribution checks, see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

Feedback and contributions are welcome. If you have an example of a typographic problem that squint. misses, please open an issue — without including confidential or copyrighted documents you do not have permission to share.
