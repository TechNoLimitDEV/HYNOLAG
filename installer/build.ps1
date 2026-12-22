$ErrorActionPreference = 'Stop'
Set-Location "$PSScriptRoot\.."
$env:QT_QPA_PLATFORM = 'offscreen'
$version = python -c "from version import VERSION;print(VERSION)"
if ($version -notmatch '^[0-9]+\.[0-9]+\.[0-9]+$') { throw 'Bad version' }
$fx = "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319"
$package="$PWD\dist\HYNOLAG"
$client="$package\app-$version"
if (Test-Path $package) {throw 'Use a clean dist folder'}
python -m PyInstaller --noconfirm --clean --windowed --onedir --name HYNOLAG-Client --icon assets/icon.ico --exclude-module PyQt5 --add-data 'assets:assets' launcher.py
if ($LASTEXITCODE) {throw 'Failed to freeze Qt launcher'}
New-Item $package -ItemType Directory | Out-Null
Move-Item dist/HYNOLAG-Client $client
python -m PyInstaller --noconfirm --clean --console --onefile --name HYNOLAG-CLI --icon assets/icon.ico routes.py
if ($LASTEXITCODE) {throw 'Failed to freeze CMD'}
Move-Item dist/HYNOLAG-CLI.exe $client
Copy-Item NOTICES.md $client
Copy-Item licenses "$client\licenses" -Recurse
$base = python -c "import sys; print(sys.base_prefix)"
if (Test-Path "$base\LICENSE.txt") {Copy-Item "$base\LICENSE.txt" "$client\licenses\Python.txt"}
New-Item "$client\verifier" -ItemType Directory | Out-Null
Copy-Item (Get-Command gh.exe).Source "$client\verifier\gh.exe"
$trust = gh attestation trusted-root
if ($LASTEXITCODE -or !$trust) {throw 'Missing trust roots'}
$trust | Set-Content "$client\verifier\trusted_root.jsonl" -Encoding utf8NoBOM
$version | Set-Content "$package\current.txt" -Encoding ascii
Add-Type -AssemblyName System.IO.Compression.FileSystem
[IO.Compression.ZipFile]::CreateFromDirectory($client,"$PWD\dist\HYNOLAG.update")
python tools/make_manifest.py
if ($LASTEXITCODE) {throw 'Invalid update package'}
& "$fx\csc.exe" /nologo /target:winexe /platform:x64 /optimize+ /codepage:65001 "/win32icon:$PWD\assets\icon.ico" "/out:$package\HYNOLAG.exe" /reference:System.Windows.Forms.dll "$PWD\installer\Bootstrap.cs"
if ($LASTEXITCODE) {throw 'Bootstrap compilation failed'}
& "$fx\csc.exe" /nologo /target:exe /define:CONSOLE /platform:x64 /optimize+ /codepage:65001 "/win32icon:$PWD\assets\icon.ico" "/out:$package\HYNOLAG-CMD.exe" /reference:System.Windows.Forms.dll "$PWD\installer\Bootstrap.cs"
if ($LASTEXITCODE) {throw 'Console bootstrap compilation failed'}
& "$package\HYNOLAG-CMD.exe" --smoke
if ($LASTEXITCODE) {throw 'Console smoke test failed'}
[IO.Compression.ZipFile]::CreateFromDirectory($package,"$PWD\build\payload.zip")
$src = Get-Content installer/Setup.cs -Raw -Encoding UTF8
[IO.File]::WriteAllText("$PWD\build\Setup.cs", $src, [Text.UTF8Encoding]::new($true))
$opts = @(
    '/nologo', '/target:winexe', '/platform:x64', '/optimize+',
    "/win32icon:$PWD\assets\icon.ico", "/out:$PWD\dist\HYNOLAG-Setup.exe",
    "/resource:$PWD\build\payload.zip,payload.zip",
    "/resource:$PWD\installer\Setup.xaml,Setup.xaml",
    "/resource:$PWD\assets\icon.png,icon.png",
    "/reference:$fx\WPF\PresentationFramework.dll",
    "/reference:$fx\WPF\WindowsBase.dll",
    "/reference:$fx\WPF\PresentationCore.dll",
    '/reference:System.Xaml.dll', '/reference:Microsoft.CSharp.dll',
    '/reference:System.Windows.Forms.dll', '/reference:System.IO.Compression.dll',
    '/reference:System.IO.Compression.FileSystem.dll', "$PWD\build\Setup.cs"
)
& "$fx\csc.exe" @opts
if ($LASTEXITCODE) {throw 'Installer compilation failed'}
$test = Start-Process dist/HYNOLAG-Setup.exe -ArgumentList '--smoke' -Wait -PassThru
if ($test.ExitCode) {
  if (Test-Path smoke-error.log) {Get-Content smoke-error.log}
  throw "Smoke test failed ($($test.ExitCode))"
}
Get-FileHash dist/HYNOLAG-Setup.exe
