# 工程决策记录 (ADR)

## ADR-001: Windows 企业代理绕过方案选型

**日期**: 2026-07-01  
**状态**: 已实施  
**上下文**: OpenClaw Windows Companion 无法通过企业 Palo Alto 代理连接公网 Gateway

### 问题描述

企业网络环境：
- 代理: `paloalto.cncgc.aufn.vwgroup.com:8080`
- 认证: HTTP 407, 要求 Negotiate (Kerberos/NTLM)
- CONNECT 隧道空闲超时: ~28 秒
- 用户无管理员权限，不能安装 Tailscale/WireGuard
- PAC 文件: `https://pac.audi-faw-nev.com.cn/proxy.pac`（不可修改）

Windows Companion (.NET HttpClient) 不支持自动注入 Negotiate 凭据，而浏览器 (WinINET) 可以。

### 已尝试方案（全部失败）

| 方案 | 失败原因 |
|------|----------|
| **CNTLM (Cygwin v0.92.3)** | FAST_CWD 指针不兼容，在 Win10/11 上直接崩溃 |
| **.NET/PowerShell Relay** | PS 5.1 缺少 HttpClientHandler/WebProxy 类型，无法配置 UseDefaultCredentials |
| **Python requests-ntlm2 / winkerberos** | pip install 被代理拦截，无法下载第三方包 |
| **环境变量 HTTPS_PROXY** | .NET HttpClient 不读取，且无 NTLM 凭据注入 |
| **系统代理注册表 (HKCU)** | Companion 不读注册表，仍需显式凭据 |
| **socat / ssh 转发** | 公司电脑未安装这些工具 |
| **Cloudflare 代理** | 域名通过 DNSPod 管理，不在 Cloudflare |
| **proxychains-windows** | 仅支持 SOCKS5，不适用 HTTP CONNECT |

### 最终方案：Python SSPI 本地代理

**核心思路**：用 `pywin32` 的 `sspi.ClientAuth` 调用 Windows 原生 SSPI，等价于 curl 的 `--proxy-negotiate`。

**前置依赖**：
- Python 3.10+ (公司环境: 3.14.4)
- pywin32 v312+ (支持 Python 3.14，需离线安装 AMD64 wheel)
- requests + requests-negotiate-sspi (如需要 HTTP 库级别集成)

**离线安装命令**：
```powershell
# 通过 curl + 代理协商下载 wheel
curl.exe --proxy http://paloalto.cncgc.aufn.vwgroup.com:8080 --proxy-negotiate --proxy-user : -s -O "https://files.pythonhosted.org/packages/.../pywin32-312-cp314-cp314-win_amd64.whl"
pip install --no-index pywin32-312-cp314-cp314-win_amd64.whl
```

**关键配置**：
- TCP Keep-Alive: 10 秒空闲后探测，每 5 秒一次（必须低于 28 秒超时阈值）
- 转发线程 settimeout(3) 轮询，避免 recv() 死锁

### 适用性

此方案适用于 **任何** 企业网络环境，只需修改 `sspi_proxy.py` 中的：
- `CORP_PROXY` — 公司代理域名
- `CORP_PORT` — 公司代理端口

SSPI 是 Windows 原生机制，不依赖公司代理品牌（PA、BlueCoat、Zscaler 均适用）。

### 替代方案（如果 SSPI 不可用）

1. **IT 白名单** — 向 IT 部门申请将目标域名加入代理白名单
2. **浏览器 Web UI** — 直接通过浏览器访问 OpenClaw Control UI
3. **手机热点** — 完全绕过企业代理（仅适合临时调试）
