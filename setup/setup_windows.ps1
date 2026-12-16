# setup_windows.ps1 - rebuilds the toolchain on a fresh Windows PC from official sources.
# Run from the repo root in PowerShell:   powershell -ExecutionPolicy Bypass -File setup\setup_windows.ps1
# Large binaries are NOT stored in git; this script downloads them into tools\ (git-ignored).
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$tools = Join-Path $root "tools"
New-Item -ItemType Directory -Force $tools | Out-Null

# 1. Python packages (Python 3.13 must already be installed from python.org)
python -m pip install --upgrade numpy scipy pandas matplotlib scikit-learn gmsh jsbsim om-pycycle

# 2. SU2 8.6.0 - OpenMP build (single PC, no MPI needed) and MPI build (needs Microsoft MPI)
$su2 = "https://github.com/su2code/SU2/releases/download/v8.6.0"
foreach ($pair in @(@("SU2_v8.6.0_win64-omp.zip", "SU2-omp"), @("SU2_v8.6.0_win64-mpi.zip", "SU2"))) {
    $zip = Join-Path $tools $pair[0]
    if (-not (Test-Path $zip)) { Invoke-WebRequest "$su2/$($pair[0])" -OutFile $zip }
    Expand-Archive $zip -DestinationPath (Join-Path $tools $pair[1]) -Force
}

# 3. OpenVSP 3.50.4 Python API - point this at your OpenVSP folder (download from openvsp.org)
$vsp = Join-Path (Split-Path -Parent $root) "OpenVSP-3.50.4-win64\python"
if (Test-Path $vsp) {
    foreach ($p in "openvsp_config", "utilities", "degen_geom") { python -m pip install (Join-Path $vsp $p) }
    python -m pip install -e (Join-Path $vsp "openvsp")    # editable install: needed so _vsp.pyd is found
} else { Write-Warning "OpenVSP folder not found at $vsp - install the OpenVSP Python API by hand" }

# 4. ONERA M6 validation case from the official SU2 tutorials
$m6 = Join-Path $root "validation\onera_m6\su2_tutorial_euler"
New-Item -ItemType Directory -Force $m6 | Out-Null
$tut = "https://raw.githubusercontent.com/su2code/Tutorials/master/compressible_flow/Inviscid_ONERAM6"
foreach ($f in "inv_ONERAM6.cfg", "mesh_ONERAM6_inv_ffd.su2") {
    if (-not (Test-Path (Join-Path $m6 $f))) { Invoke-WebRequest "$tut/$f" -OutFile (Join-Path $m6 $f) }
}

Write-Host ""
Write-Host "Done. Two programs have license agreements you accept yourself (run these in PowerShell):"
Write-Host "  winget install --id Microsoft.msmpi      (only needed for the MPI build of SU2)"
Write-Host "  winget install --id Kitware.ParaView"
Write-Host "Then check everything with:  python setup\check_install.py"
