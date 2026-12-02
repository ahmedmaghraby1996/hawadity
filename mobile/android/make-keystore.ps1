# Creates your Google Play UPLOAD key for Hawadity. Run it ONCE.
# It makes two files next to this script:  hawadity-upload.jks  and  keystore.properties
# BACK UP BOTH FILES (e.g. a USB stick + a private cloud folder). Without them you cannot publish updates.
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$keytool = 'C:\Program Files\Android\Android Studio\jbr\bin\keytool.exe'
$jks = Join-Path $here 'hawadity-upload.jks'
if (Test-Path $jks) { Write-Host 'The key already exists. Nothing to do.'; exit }

$pw1 = Read-Host 'Choose a password for the key (at least 8 characters)' -AsSecureString
$pw2 = Read-Host 'Type the same password again' -AsSecureString
$plain = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($pw1))
$check = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($pw2))
if ($plain -ne $check) { Write-Host 'The two passwords are different. Run the script again.'; exit 1 }
if ($plain.Length -lt 8) { Write-Host 'The password is too short. Run the script again.'; exit 1 }
$name = Read-Host 'Your name or company name (written inside the key, in English)'

& $keytool -genkeypair -keystore $jks -alias upload -keyalg RSA -keysize 2048 -validity 10000 `
  -storepass $plain -keypass $plain -dname "CN=$name, C=EG"

@"
storeFile=hawadity-upload.jks
storePassword=$plain
keyAlias=upload
keyPassword=$plain
"@ | Out-File -Encoding ascii (Join-Path $here 'keystore.properties')

Write-Host ''
Write-Host 'Done. Now back up hawadity-upload.jks and keystore.properties somewhere safe.'
