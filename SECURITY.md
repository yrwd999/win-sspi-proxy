# Security Policy

## Reporting a Vulnerability

This project uses Windows SSPI for authentication — no credentials are stored in code or config.

If you find a security issue, please report it privately via GitHub Security Advisory:
https://github.com/yrwd999/win-sspi-proxy/security/advisories

## Design Decisions

- **No plaintext passwords**: Uses Windows SSPI `ClientAuth` to obtain tokens from the OS
- **No credential storage**: Tokens are ephemeral, scoped to the target SPN
- **Local-only**: Binds to `127.0.0.1`, not accessible from the network
- **No dependency on external auth libraries**: Only `pywin32` (standard Windows extension)
