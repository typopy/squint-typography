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

squint. uses [PyMuPDF](https://pymupdf.readthedocs.io/), [Pillow](https://python-pillow.org/) and [PySide6](https://doc.qt.io/qtforpython-6/). These dependencies retain their respective licences.

Feedback and contributions are welcome. If you have an example of a typographic problem that squint. misses, please open an issue — without including confidential or copyrighted documents you do not have permission to share.
