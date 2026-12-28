#!/bin/sh
# Install only the per-user Linux desktop menu entry; no sudo required.
set -eu

if [ "$(uname -s)" != Linux ]; then
    printf '%s\n' 'This script is for Linux only.' >&2
    exit 1
fi
if [ "${1:-}" = '--help' ] || [ "$#" -gt 1 ]; then
    printf '%s\n' 'Usage: sh install-desktop.sh [installation-directory]'
    printf '%s\n' 'Default: /opt/squint (must contain squint and squint.png)'
    exit 0
fi
requested=${1:-/opt/squint}
if ! directory=$(cd -- "$requested" && pwd -P); then
    printf 'Installation directory not found: %s\n' "$requested" >&2
    exit 1
fi
if [ ! -x "$directory/squint" ] || [ ! -f "$directory/squint.png" ]; then
    printf '%s\n' 'Expected an executable squint and squint.png in that directory.' >&2
    exit 1
fi

# Desktop Exec quoting supports spaces. Reject exceptional shell/desktop
# metacharacters rather than emitting a potentially invalid launcher.
case "$directory" in
    *'"'*|*'\'*|*'$'*|*'`'*|*'%'*|*'
'*) printf '%s\n' 'Please use a path without quotation marks, backslashes, dollar signs, backticks, percent signs or newlines.' >&2; exit 1 ;;
esac
applications="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
mkdir -p "$applications"
temp=$(mktemp "$applications/.squint.XXXXXX.desktop")
trap 'rm -f -- "$temp"' EXIT HUP INT TERM
cat > "$temp" <<DESKTOP
[Desktop Entry]
Type=Application
Name=squint.
GenericName=Typographic Analysis
Comment=Visual proofreading and grey-value analysis for PDF documents
Exec="$directory/squint" %f
TryExec=$directory/squint
Icon=$directory/squint.png
Terminal=false
Categories=Graphics;Publishing;
MimeType=application/pdf;
Keywords=PDF;Typography;Proofreading;Typesetting;Rivers;LaTeX;
DESKTOP
if command -v desktop-file-validate >/dev/null 2>&1; then
    desktop-file-validate "$temp"
fi
chmod 644 "$temp"
mv -f -- "$temp" "$applications/squint.desktop"
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$applications" || true
fi
printf 'Installed launcher: %s\n' "$applications/squint.desktop"
printf '%s\n' 'squint. will appear in your application menu. Your default PDF viewer has not been changed.'
