# SPDX-License-Identifier: AGPL-3.0-only
# Run from any directory with 64-bit Python and Inno Setup 6 installed.
$ErrorActionPreference = 'Stop'
Set-Location (Resolve-Path (Join-Path $PSScriptRoot '../..'))

function Assert-Exit([string]$Step) {
    if ($LASTEXITCODE -ne 0) { throw "$Step failed (exit $LASTEXITCODE)." }
}

$source = Get-Content -Raw 'squint.py'
$match = [regex]::Match($source, '(?m)^__version__\s*=\s*"(?<version>\d+\.\d+\.\d+)"')
if (-not $match.Success) { throw 'Could not read the application version.' }
$version = $match.Groups['version'].Value
if ($env:GITHUB_REF_TYPE -eq 'tag' -and $env:GITHUB_REF_NAME -ne "v$version") {
    throw "The tag must match the application version (v$version)."
}

# Find Inno Setup (preinstalled on GitHub's windows-2022 runner).
$command = Get-Command ISCC.exe -ErrorAction SilentlyContinue
if ($command) {
    $iscc = $command.Source
} else {
    $iscc = Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe'
    if (-not (Test-Path $iscc)) {
        $iscc = Join-Path $env:ProgramFiles 'Inno Setup 6\ISCC.exe'
    }
}
if (-not (Test-Path $iscc)) {
    throw 'Inno Setup 6 not found. Install it from https://jrsoftware.org/isinfo.php or add ISCC.exe to PATH.'
}

python -m venv --clear .build-venv
Assert-Exit 'Create build environment'
$python = (Resolve-Path '.build-venv/Scripts/python.exe').Path
& $python -c "import struct; assert struct.calcsize('P') == 8, '64-bit Python required'"
Assert-Exit 'Check architecture'
& $python -m pip install -r requirements.txt 'pyinstaller>=6.16,<7'
Assert-Exit 'Install dependencies'
& $python -m pip check
Assert-Exit 'Check dependencies'

# Validate the application and included PDF in the build environment.
$env:QT_QPA_PLATFORM = 'offscreen'
try {
    & $python -c "from PySide6.QtWidgets import QApplication; import squint; from pathlib import Path; app=QApplication([]); w=squint.Squint(); assert w.load_pdf(str(Path('example.pdf').resolve()), auto=True); assert w.doc.page_count > 0; w.close()"
    Assert-Exit 'PDF/application smoke test'
} finally {
    Remove-Item Env:QT_QPA_PLATFORM -ErrorAction SilentlyContinue
}

& $python -m PyInstaller --noconfirm --clean --onedir --windowed --name squint --icon squint.ico --add-data 'squint.png:.' squint.py
Assert-Exit 'PyInstaller build'

# Install the portable directory as a whole; retain the public project docs.
Copy-Item LICENSE dist/squint/LICENSE.txt
Copy-Item README.md,THIRD_PARTY_NOTICES.md,example.pdf,squint.png -Destination dist/squint/
Copy-Item integrations -Destination dist/squint/ -Recurse -Force
& $python packaging/windows/collect_notices.py dist/squint/third-party-notices
Assert-Exit 'Collect dependency notices'
& $python packaging/audit_bundle.py dist/squint/_internal dist/squint/third-party-notices
Assert-Exit 'Audit bundle contents'
# Preserve the licence from the installed Inno Setup compiler if present.
$innoLicense = Join-Path (Split-Path -Parent $iscc) 'license.txt'
if (Test-Path $innoLicense) {
    Copy-Item $innoLicense 'dist/squint/third-party-notices/Inno-Setup-LICENSE.txt'
}

foreach ($file in @('dist/squint/squint.exe', 'dist/squint/_internal', 'dist/squint/third-party-notices/build-environment.txt')) {
    if (-not (Test-Path $file)) { throw "Missing build output: $file." }
}
New-Item -ItemType Directory -Force 'dist/installer' | Out-Null
& $iscc "/DAppVersion=$version" 'packaging/windows/squint.iss'
Assert-Exit 'Inno Setup build'
$installer = "dist/installer/squint-$version-windows-x64-setup.exe"
if (-not (Test-Path $installer)) { throw "Installer not found: $installer." }
$checksum = (Get-FileHash -Algorithm SHA256 $installer).Hash.ToLowerInvariant()
"$checksum  $(Split-Path -Leaf $installer)" | Set-Content -Encoding ascii 'dist/installer/SHA256SUMS.txt'
Copy-Item 'dist/squint/third-party-notices/build-environment.txt' 'dist/installer/build-environment.txt'
Compress-Archive -Path 'dist/squint/third-party-notices/*' -DestinationPath 'dist/installer/third-party-notices.zip' -Force
Copy-Item 'dist/squint/third-party-notices/bundle-inventory.json' 'dist/installer/bundle-inventory.json'
Copy-Item 'dist/squint/third-party-notices/optional-qt-components.txt' 'dist/installer/optional-qt-components.txt'
Copy-Item 'dist/squint/third-party-notices/runtime-versions.json' 'dist/installer/runtime-versions.json'
Write-Host "Installer ready for Windows testing: $installer"
