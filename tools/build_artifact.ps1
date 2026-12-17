<#
Build the files for the claude.ai artifact version of the game in .artifact/ (not committed).

The artifact host serves no .glb files and its pages can't fetch the Draco decoder from another
site, so each models/<name>.glb is exported again from blender/<name>.blend without Draco and
shipped as models/<name>_glb.json: { "format": "glb-base64", "data": "<the GLB as base64>" }.
index.html is wrapped in a full HTML document whose head maps the GLB paths to those files
(window.PSU_ASSETS), which the page reads in fetchGlb().

    powershell -ExecutionPolicy Bypass -File tools\build_artifact.ps1

Then publish .artifact/index.html, .artifact/models/*_glb.json and .artifact/models/studio_env.png.
#>
param([string]$Blender = $(if ($env:BLENDER) { $env:BLENDER } else { 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' }))
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$out = Join-Path $root '.artifact'
New-Item -ItemType Directory -Force (Join-Path $out 'models') | Out-Null

$assets = [ordered]@{}
foreach ($glb in Get-ChildItem (Join-Path $root 'models') -Filter *.glb) {
  $name = $glb.BaseName
  $blend = Join-Path $root "blender\$name.blend"
  if (-not (Test-Path $blend)) { throw "models\$name.glb has no blender\$name.blend to export from" }
  $tmp = Join-Path $out "models\$name.glb"
  & $Blender -b $blend --python-exit-code 1 --python (Join-Path $root 'blender\export_glb.py') -- $tmp nodraco 2>&1 |
    Select-String -Pattern '^exported|Error|Traceback' | ForEach-Object { $_.Line }
  if ($LASTEXITCODE) { throw "Blender export of $name failed" }
  $data = [Convert]::ToBase64String([IO.File]::ReadAllBytes($tmp))
  $json = Join-Path $out "models\${name}_glb.json"
  [IO.File]::WriteAllText($json, '{"format":"glb-base64","source":"blender/' + $name + '.blend, exported without Draco","data":"' + $data + '"}')
  Remove-Item $tmp
  $size = (Get-Item $json).Length
  $assets["models/$name.glb"] = [ordered]@{ url = "models/${name}_glb.json"; b64 = $true; size = $size }
  Write-Output ("models/{0}_glb.json  {1:N1} MB" -f $name, ($size / 1MB))
}
Copy-Item (Join-Path $root 'models\studio_env.png') (Join-Path $out 'models\studio_env.png') -Force

$map = ConvertTo-Json $assets -Compress
$html = [IO.File]::ReadAllText((Join-Path $root 'index.html'), [Text.Encoding]::UTF8)
$page = "<!DOCTYPE html>`n<html lang=`"zh-Hant`">`n<head>`n<meta charset=`"utf-8`">`n<meta name=`"viewport`" content=`"width=device-width, initial-scale=1`">`n" +
  "<script>window.PSU_ASSETS = $map;</script>`n</head>`n<body>`n$html`n</body>`n</html>`n"
[IO.File]::WriteAllText((Join-Path $out 'index.html'), $page)
Write-Output "wrote $out\index.html  (PSU_ASSETS = $map)"
