# squint.

**See the page, not the words.**

A small, open-source visual proofreading tool for typography.

Typographers have long used a surprisingly simple technique to assess the visual balance of a printed page: squinting.

squint. does just that — with a little help from Python.

Instead of reading the words, it helps you see the page as a texture. Compare an original PDF page with a blurred view, and let the optional analysis point out potential irregularities in the typographic grey value.

![Example page shown as original text and blurred text with analysis marks](preview.png)

*Actual analysis output from the included example PDF, shown side by side. The application itself also includes navigation and analysis controls.*

## Features

- Synchronized original and blurred PDF views, with adjustable blur, resolution and zoom.
- Optional cropping of white margins or detection of the main text block.
- Optional analysis with adjustable sensitivity and minimum river length.
- Caching of page renders, blur and analysis measurements for responsive browsing.

### Analysis colours

| Colour | What it indicates |
| --- | --- |
| Blue | Unusually large word spaces (gaps) |
| Red | Typographic rivers across multiple lines |
| Orange | Locally lighter text areas |
| Purple | Locally darker text areas |

The markers are suggestions, not verdicts. A good typographer still has the last word.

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

1. Click **Open PDF** and choose a PDF. Try the included [example.pdf](example.pdf) first.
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

You can also open a document directly:

```sh
python squint.py example.pdf
python squint.py example.pdf 1
```

The second argument is an optional, one-based page number.

## How it works

The visual preview uses a Gaussian blur on a rendered PDF page. Analysis uses both the embedded PDF word positions and the rendered image: it checks inter-word gaps for whitespace, connects nearby gaps across consecutive text lines to find potential rivers, and compares local density in blurred regions of the text with nearby lines.

Analysis uses a separate, font-size-dependent blur, so changing the visual preview does not change the underlying findings.

## Current limitations

- Analysis requires a PDF with an extractable text layer and primarily horizontal, left-to-right text. Image-only scans and rotated pages are not yet supported by the analysis, although they can still be viewed.
- Complex layouts, text extraction quirks and different fonts may produce false positives or missed issues.
- This is version 0.1.0. The desktop application has been used on Linux by its creator. Windows and macOS have not yet been verified.
- The example is deliberately exaggerated to make the different markers easy to discover. It is not a benchmark for good typesetting.

## Licence

Licensed under the [GNU Affero General Public License v3.0](LICENSE) (AGPL-3.0-only).

squint. uses [PyMuPDF](https://pymupdf.readthedocs.io/), [Pillow](https://python-pillow.org/) and [PySide6](https://doc.qt.io/qtforpython-6/). These dependencies retain their respective licences.

Feedback and contributions are welcome. If you have an example of a typographic problem that squint. misses, please open an issue — without including confidential or copyrighted documents you do not have permission to share.
