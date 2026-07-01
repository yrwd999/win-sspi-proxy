# SSPI Proxy — Engineering Notes

## 快速上手（其他公司网络）

只需要改两个地方就能用在你自己的企业代理上：

### 方式 1: 环境变量（推荐，不用改代码）

```powershell
set SSPI_PROXY_HOST=你的公司代理域名
set SSPI_PROXY_PORT=你的公司代理端口
python scripts\sspi_proxy.py
```

### 方式 2: 修改脚本默认值

编辑 `scripts/sspi_proxy.py` 顶部的 `CORP_PROXY` 和 `CORP_PORT`。

### 前提条件

- Windows 系统（依赖 SSPI，仅 Windows）
- Python 3.10+
- pywin32（`pip install pywin32`）

---

## 技术架构

```
[目标应用]
    │ HTTPS Proxy: 127.0.0.1:3128
    ▼
┌──────────────────────────────┐
│  sspi_proxy.py               │
│  - HTTP CONNECT 代理          │
│  - SSPI Negotiate 认证        │
│  - TCP Keep-Alive 10s/5s     │
│  - 双向 TCP 字节流转发         │
└──────────────────────────────┘
    │ HTTPS Proxy: [你的公司代理:端口]
    ▼
[企业代理]
    │ 需要 Negotiate/NTLM 认证
    ▼
[公网目标]
```

## 核心原理

### 1. SSPI 认证

Windows 原生 SSPI 通过 `pywin32` 的 `sspi.ClientAuth` 模块调用，等价于 curl 的 `--proxy-negotiate`。

```python
ca = sspi.ClientAuth('Negotiate',
    targetspn=f'HTTP/{CORP_PROXY}',
    scflags=sspicon.ISC_REQ_MUTUAL_AUTH,
    datarep=sspicon.SECURITY_NETWORK_DREP)
sec_buffer = win32security.PySecBufferDescType()
err, auth = ca.authorize(sec_buffer)
token = base64.b64encode(auth[0].Buffer).decode('ASCII')
```

**不需要明文密码**——Windows 自动注入当前登录域账号凭据。

### 2. 企业代理超时

大部分企业代理对 CONNECT 隧道有空闲超时（本文环境实测 ~28 秒）。

**解决**：TCP Keep-Alive 设为 10 秒空闲后探测、每 5 秒一次：
```python
sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
tcp_keepalive = struct.pack('III', 1, 10000, 5000)  # onoff, time(ms), interval(ms)
sock.ioctl(socket.SIO_KEEPALIVE_VALS, tcp_keepalive)
```

### 3. 转发线程设计

使用 `settimeout(3)` 轮询代替阻塞 recv：
```python
while not alive.is_set():
    try:
        src.settimeout(3)
        d = src.recv(65536)
        if not d: break
        dst.sendall(d)
    except socket.timeout:
        continue  # 超时后继续，让 TCP Keep-Alive 保持连接
```

避免因为一端无数据而 `recv()` 永久阻塞。

## 依赖

| 包 | 版本 | 说明 |
|----|------|------|
| pywin32 | v312+ | Windows SSPI 绑定，支持 Python 3.14 |

## 已知限制

- 仅 Windows（依赖 SSPI）
- 仅 TCP/HTTPS CONNECT（不支持 UDP）
- 企业代理必须支持 Negotiate/NTLM 认证
