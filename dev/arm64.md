# Flapi development on Windows ARM64

Run these commands from the `ionbus_flapi` checkout. All options use
prebuilt packages. For native Windows and ARM64 Linux, use
[uv](https://docs.astral.sh/uv/getting-started/installation/) with the
[ARM64 dependency list](arm64.in) and keep `--only-binary :all:` enabled.

## Windows 11 x64 fallback

While native wheels are missing, Windows 11 on ARM can run the same
`win-64` Pixi environment as Intel Windows through
[Windows x64 emulation](https://learn.microsoft.com/en-us/windows/arm/apps-on-arm-x86-emulation).
Windows 10 on ARM lacks x64 emulation. Select the x64 target explicitly
for both installation and execution. Keep this interpreter and its packages
separate from any native ARM64 environment.

```powershell
pixi install --manifest-path dev/pixi.toml --platform win-64
pixi run --manifest-path dev/pixi.toml --platform win-64 python -c "import sysconfig, flask, fastapi, dash, robyn, pyarrow, ionbus_utils; print(sysconfig.get_platform(), robyn.__version__)"
```

Expect `win-amd64` and a Robyn 0.88.x version. The original dependency set
resolved with 0.88.0 for `win-64`.
Execution under Windows ARM64 emulation has not been tested.

## Native Windows ARM64

**Availability as of December 13, 2026.** Public PyPI alone cannot install
the complete environment. The missing Windows ARM64 wheels are
[Robyn 0.88.0](https://pypi.org/project/robyn/0.88.0/#files),
[watchdog 6.0.0](https://pypi.org/project/watchdog/6.0.0/#files) required
by Robyn, and [PyArrow 26.0.1](https://pypi.org/project/pyarrow/26.0.1/#files)
required by `ionbus-utils`. Skipping Robyn alone does not fix the install.

Check public wheel availability from PowerShell without creating an environment.

```powershell
uv pip compile --python-version 3.12 --python-platform aarch64-pc-windows-msvc --only-binary :all: dev/arm64.in
```

If your organization supplies compatible prebuilt wheels, put them in
`$HOME\flapi-wheels` and use the following PowerShell commands. Use a
fresh environment or an existing native ARM64 environment. If the public
check succeeds in the future, omit the `--find-links` argument and its path.

```powershell
$venv = "$HOME\uv_envs\arm64\flapi_312"
$python = "$venv\Scripts\python.exe"
if (!(Test-Path $python)) {
    uv venv --python cpython-3.12-windows-aarch64-none $venv
    if ($LASTEXITCODE) { throw "Could not create ARM64 environment" }
}
& $python -c "import sys, sysconfig; assert sys.version_info[:2] == (3,12) and sysconfig.get_platform() == 'win-arm64'; print(sys.executable)"
if ($LASTEXITCODE) { throw "Expected native Windows ARM64 Python 3.12" }
uv pip install --python $python --only-binary :all: --find-links "$HOME\flapi-wheels" -r dev/arm64.in
if ($LASTEXITCODE) { throw "Check the missing wheel reported by uv" }
uv pip check --python $python
& $python -c "import flask, fastapi, dash, robyn, pyarrow, ionbus_utils; print(robyn.__version__)"
```

## ARM64 Linux under WSL 2

This option uses an ARM64 Linux interpreter and Linux wheels. It is useful
when the Windows wheels are unavailable and running inside Linux is acceptable.
The full dependency list resolved with binary packages for Linux ARM64.

Use an [ARM64 Ubuntu distribution in WSL 2](https://learn.microsoft.com/en-us/windows/wsl/install)
and install uv inside Ubuntu. Run the following in the Linux shell from the
Flapi checkout. The architecture check should print `aarch64`.

```bash
uname -m
venv="$HOME/uv_envs/arm64/flapi_312"
uv venv --python cpython-3.12-linux-aarch64-gnu "$venv"
source "$venv/bin/activate"
python -c "import platform; assert platform.machine() == 'aarch64'"
uv pip install --only-binary :all: -r dev/arm64.in
uv pip check
python -c "import flask, fastapi, dash, robyn, pyarrow, ionbus_utils; print(robyn.__version__)"
```

For later sessions, activate the environment with
`source "$HOME/uv_envs/arm64/flapi_312/bin/activate"`. Run
`python -m pytest` from the example server root in the same shell.
