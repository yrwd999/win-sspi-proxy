# CHANGELOG

All notable changes to this project will be documented in this file.

## [v1.0.0] - 2026-07-01

### Added
- Initial release
- SSPI Negotiate authentication relay
- TCP Keep-Alive (10s/5s) to prevent corporate proxy timeout
- CONNECT tunnel proxy on `127.0.0.1:3128`
- Bidirectional TCP forwarding with 3s timeout polling

### Fixed
- Corporate Palo Alto proxy 28-second idle timeout bypass
