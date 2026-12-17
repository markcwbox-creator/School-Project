# Rebuild the quarantined SUAVE environment (see docs/10_SUAVE_Environment_Test.md).
# Rule S4: this Python is for SUAVE only, offline use, never added to PATH.
$ErrorActionPreference = "Stop"
$root  = Split-Path -Parent $PSScriptRoot
$tools = Join-Path $root "tools"
$dl    = Join-Path $tools "downloads"
New-Item -ItemType Directory -Force "$dl\python37","$dl\suave","$dl\pykriging" | Out-Null

function Get-Checked($url, $path, $sha) {
    if (-not (Test-Path $path)) { Invoke-WebRequest -Uri $url -OutFile $path -UseBasicParsing }
    $h = (Get-FileHash $path -Algorithm SHA256).Hash.ToLower()
    if ($h -ne $sha) { throw "SHA-256 mismatch for $path" }
}
Get-Checked "https://www.python.org/ftp/python/3.7.9/python-3.7.9-amd64.exe" "$dl\python37\python-3.7.9-amd64.exe" "e69ed52afb5a722e5c56f6c21d594e85c17cb29f12f18bb69751cf1714e0f987"
Get-Checked "https://github.com/suavecode/SUAVE/archive/refs/tags/2.5.2.zip" "$dl\suave\SUAVE-2.5.2.zip" "4db9565e63d03f6ddecade955d79e33a6665274e51a46133a88cda84598748ee"
Get-Checked "https://files.pythonhosted.org/packages/b8/14/bfea5e80742d52ec832d19816b391a055a6cba02bc19da819462763184ac/pyKriging-0.2.0.tar.gz" "$dl\pykriging\pyKriging-0.2.0.tar.gz" "2c96b4cff8dd57d3c62935f805048e763011a863bf8709b0b7744f8725c64200"

$sig = Get-AuthenticodeSignature "$dl\python37\python-3.7.9-amd64.exe"
if ($sig.Status -ne "Valid" -or $sig.SignerCertificate.Subject -notmatch "Python Software Foundation") { throw "Installer signature not valid" }

$py = Join-Path $tools "python37_suave\python.exe"
if (-not (Test-Path $py)) {
    Start-Process "$dl\python37\python-3.7.9-amd64.exe" -Wait -ArgumentList "/quiet","InstallAllUsers=0","TargetDir=$tools\python37_suave","PrependPath=0","Include_launcher=0","InstallLauncherAllUsers=0","AssociateFiles=0","Shortcuts=0","Include_test=0","Include_doc=0"
}
if (-not (Test-Path "$tools\suave-2.5.2")) { Expand-Archive "$dl\suave\SUAVE-2.5.2.zip" "$tools\suave-2.5.2" }

& $py -m pip install --disable-pip-version-check --only-binary=:all: numpy==1.16.6 scipy==1.2.3 scikit-learn==0.19.2 matplotlib==3.0.3 plotly==4.14.3 dill==0.3.7 inspyred==1.0.2
& $py -m pip install --disable-pip-version-check --no-deps --no-build-isolation "$dl\pykriging\pyKriging-0.2.0.tar.gz"
& $py -I (Join-Path $root "scripts\suave_env\test_suave_su2_table.py")
