# Rebuild the Blender models from the scripts: blender/<model>.blend, models/<model>.glb and
# blender/renders/<model>_*.png.   Usage:  .\blender\build.ps1            (all models)
#                                          .\blender\build.ps1 dc52 -NoRender
# Warning: this regenerates the .blend from the script, so edits made by hand in that .blend are lost.
# To keep hand edits, export the edited .blend instead:  blender -b blender\dc52.blend --python blender\export_glb.py
param([string[]]$Models = @(), [switch]$NoRender)
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$blender = if ($env:BLENDER) { $env:BLENDER } else { 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' }
if (-not (Test-Path $blender)) { throw "Blender not found at $blender (set `$env:BLENDER to blender.exe)" }
if (-not $Models.Count) { $Models = Get-ChildItem $here -Filter 'build_*.py' | ForEach-Object { $_.BaseName.Substring(6) } }
foreach ($m in $Models) {
  $a = @('-b', '--factory-startup', '--python-exit-code', '1', '--python', (Join-Path $here "build_$m.py"), '--')
  if ($NoRender) { $a += 'norender' }
  & $blender @a
  if ($LASTEXITCODE) { throw "build_$m.py failed" }
}
