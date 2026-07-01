# Win SSPI Proxy

Windows SSPI Negotiate 代理中继，用于绕过企业 Palo Alto 代理认证拦截。

## 功能

- 本地 HTTP CONNECT 代理 (`127.0.0.1:3128`)
- 使用 Windows SSPI 自动注入域凭据完成 Negotiate/NTLM 握手
- TCP Keep-Alive 防企业代理空闲切断
- 无需管理员权限、无需明文密码

## 适用场景

企业网络中任何需要 Negotiate/NTLM 认证但客户端不支持的软件：
- OpenClaw Windows Companion
- VS Code / npm / pip / git
- 任何支持 `HTTPS_PROXY` 环境变量或手动代理配置的应用

## 快速开始

### 依赖

```
Python 3.10+
pywin32 (pip install pywin32)
```

### 启动

```powershell
python sspi_proxy.py
```

### 使用

```powershell
$env:HTTPS_PROXY = "http://127.0.0.1:3128"
your_application.exe
```

## License

MIT
