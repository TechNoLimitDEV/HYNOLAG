$ErrorActionPreference = 'Stop'
Set-Location "$PSScriptRoot\.."
$env:QT_QPA_PLATFORM = 'offscreen'
python -m PyInstaller --noconfirm --clean --windowed --onedir --name HYNOLAG --icon assets/icon.ico --exclude-module PyQt5 --add-data 'assets:assets' launcher.py
if ($LASTEXITCODE) {throw 'Failed to freeze Qt launcher'}
Copy-Item NOTICES.md dist/HYNOLAG/
Copy-Item licenses dist/HYNOLAG/ -Recurse
$base = python -c "import sys; print(sys.base_prefix)"
if (Test-Path "$base\LICENSE.txt") {Copy-Item "$base\LICENSE.txt" dist/HYNOLAG/licenses/Python.txt}
Add-Type -AssemblyName System.IO.Compression.FileSystem
[IO.Compression.ZipFile]::CreateFromDirectory("$PWD\dist\HYNOLAG","$PWD\build\payload.zip")
$fx = "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319"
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
  Get-WinEvent -FilterHashtable @{LogName='Application';ProviderName='.NET Runtime';StartTime=(Get-Date).AddMinutes(-4)} -MaxEvents 3 -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Message
  throw "Smoke test failed ($($test.ExitCode))"
}
Get-FileHash dist/HYNOLAG-Setup.exe
