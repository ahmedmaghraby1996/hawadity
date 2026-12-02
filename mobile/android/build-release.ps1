# Builds the signed Google Play bundle (AAB). Run make-keystore.ps1 once before this.
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not (Test-Path (Join-Path $here 'keystore.properties'))) { Write-Host 'Run make-keystore.ps1 first.'; exit 1 }
$root = Split-Path -Parent (Split-Path -Parent $here)
Copy-Item (Join-Path $root 'index.html') (Join-Path $root 'mobile\www\index.html') -Force
# the voice clips and pictures change too, so copy them every time
foreach ($d in 'audio','art','fonts') { Copy-Item (Join-Path $root $d) (Join-Path $root 'mobile\www') -Recurse -Force }
Push-Location (Join-Path $root 'mobile'); npx cap copy android; Pop-Location
$env:JAVA_HOME = 'C:\Program Files\Android\Android Studio\jbr'
Push-Location $here; .\gradlew.bat bundleRelease; Pop-Location
$aab = Join-Path $here 'app\build\outputs\bundle\release\app-release.aab'
Copy-Item $aab (Join-Path $root 'play-store\hawadity-release.aab') -Force
Write-Host 'Done: play-store\hawadity-release.aab'
