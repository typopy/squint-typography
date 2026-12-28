# Changelog

## 0.1.0 — Initial release

- Application icons (PNG and multi-resolution ICO), optional Linux menu starter and portable build instructions.
- Drag and drop a PDF file onto either view to open it.
- Synchronized original and blurred PDF views with adjustable zoom, blur and resolution.
- Optional typographic gap and river detection and local grey-value analysis.
- Text block detection across paragraphs and optional white-margin cropping.
- Responsive rendering and analysis with bounded caching.
- Automatic reload of rebuilt PDFs, retaining the current page and view settings.
- Manual reload via F5, with incomplete PDFs rejected without interrupting the previous view.
- Experimental reverse SyncTeX via Ctrl-click (VSCodium / VS Code).
- LaTeX Workshop integration instructions and a diagnostic example PDF.
- Optional Scribus proof-export script and usage instructions (no reverse navigation).
- GitHub Actions workflow for building a Windows x64 test installer with PyInstaller and Inno Setup; no automatic public release.
- Experimental manual macOS DMG workflow with selectable Apple Silicon or Intel architecture.
- Updated the Windows artifact-upload action to use Node.js 24.
- Use PySide6-Essentials instead of the full PySide6 distribution to avoid unnecessary optional packages.
- Add a Help / About dialog and third-party licence index.
- Record actual bundled files, available runtime versions and licence notices with each test build.
- Updated application icons for Linux, Windows and macOS.
- Experimental manual Linux x86_64 AppImage build with embedded icon, pinned packaging tool and runtime, and build-specific review artifacts.
