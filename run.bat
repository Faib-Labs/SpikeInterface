@echo off
REM Double-click (or `run.bat report`) to launch the SpikeInterface menu via uv.
REM PYTHONUTF8=1 keeps the full-screen Unicode shield/box-drawing legible on
REM legacy cmd.exe; %~dp0 = this script's folder, so cwd does not matter.
REM On a machine with an NVIDIA GPU (nvidia-smi on PATH) the opt-in `gpu` group
REM (Kilosort4 + CUDA PyTorch, ~4 GB on disk) is added, so Kilosort4 is available
REM without anyone remembering a flag. Other machines never download it.
setlocal
set "PYTHONUTF8=1"
set "GPU_GROUP="
where nvidia-smi >nul 2>&1 && set "GPU_GROUP=--group gpu"
cd /d "%~dp0"
uv run %GPU_GROUP% python "%~dp0SpikeInterface_Menu.py" %*
endlocal
