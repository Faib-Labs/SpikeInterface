# Copyright (c) 2026 Benjamin Faibussowitsch. Author: Benjamin Faibussowitsch. See LICENSE and AUTHORS.md.
# Launch the SpikeInterface menu via uv (PowerShell).
#   .\run.ps1            # interactive menu
#   .\run.ps1 report     # run one action directly
# On a machine with an NVIDIA GPU (nvidia-smi on PATH) the opt-in `gpu` group
# (Kilosort4 + CUDA PyTorch, ~4 GB on disk) is added, so Kilosort4 is available without
# anyone remembering a flag. Other machines never download it.
$env:PYTHONUTF8 = "1"
Set-Location -Path $PSScriptRoot
$uvGroups = @()
if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) { $uvGroups = @("--group", "gpu") }
uv run @uvGroups python (Join-Path $PSScriptRoot "SpikeInterface_Menu.py") @args
