# Package only the explicit runtime allowlist; never include local saves,
# downloaded game files, fixture scripts or credentials.
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.IO.Compression.FileSystem
$root = $PSScriptRoot
$manifest = Get-Content -Raw -LiteralPath (Join-Path $root "mod.json") | ConvertFrom-Json
if ($manifest.version -notmatch '^\d+\.\d+\.\d+(?:[-+][A-Za-z0-9.-]+)?$') {
    throw "Invalid mod version"
}
$files = @(
    "mod.json",
    "README.md",
    "code/python/hooks.py",
    "code/main.js"

)
foreach ($name in $files) {
    if (-not (Test-Path -LiteralPath (Join-Path $root $name) -PathType Leaf)) {
        throw "Missing package file: $name"
    }
}
$dist = Join-Path $root "dist"
New-Item -Path $dist -ItemType Directory -Force | Out-Null
$output = Join-Path $dist ("TagFirstVote-" + $manifest.version + ".zip")
$temporary = $output + "." + [Guid]::NewGuid().ToString("N") + ".tmp"
$archive = [System.IO.Compression.ZipFile]::Open($temporary, [System.IO.Compression.ZipArchiveMode]::Create)
try {
    foreach ($name in $files) {
        [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile(
            $archive, (Join-Path $root $name), $name,
            [System.IO.Compression.CompressionLevel]::Optimal
        ) | Out-Null
    }
} finally {
    $archive.Dispose()
}
Move-Item -LiteralPath $temporary -Destination $output -Force
Write-Host "Created $output"
