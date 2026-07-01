# Contributing

## Setup

```powershell
pip install pywin32
python scripts/sspi_proxy.py
```

## Architecture

See [docs/README.md](docs/README.md) for technical details on SSPI Negotiate authentication and TCP Keep-Alive configuration.

## Issues

Before filing an issue, check:
1. Python version is 3.10+
2. `pywin32` is installed and importable
3. Corporate proxy hostname is correctly set in `sspi_proxy.py`
