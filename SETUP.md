# Setup Guide

## 快速安装

### 有外网访问

```powershell
pip install pywin32
```

### 公司代理环境下（代理需要 Negotiate 认证）

```powershell
# 1. 用 curl 通过 Negotiate 认证下载 pywin32 wheel
#    替换为你的公司代理地址
curl.exe --proxy http://YOUR_PROXY_HOST:PORT --proxy-negotiate --proxy-user : ^
  -O "https://files.pythonhosted.org/packages/.../pywin32-XXX-cpXXX-cpXXX-win_amd64.whl"

# 2. 离线安装
pip install --no-index pywin32-XXX-cpXXX-cpXXX-win_amd64.whl

# 3. 验证
python -c "import sspi; print('OK')"
```

> **找 wheel URL**: 访问 https://pypi.org/project/pywin32/#files，找到匹配你 Python 版本的 `win_amd64.whl`

## 启动

```powershell
# 设置公司代理地址（环境变量，不改代码）
set SSPI_PROXY_HOST=你的公司代理域名
set SSPI_PROXY_PORT=你的公司代理端口

# 启动
python scripts\sspi_proxy.py
```

## 使用

```powershell
$env:HTTPS_PROXY = "http://127.0.0.1:3128"
your_application.exe
```

## 故障排查

| 症状 | 原因 | 解决 |
|------|------|------|
| `import sspi` 失败 | pywin32 未安装 | 先安装 pywin32 |
| `SSPI init fail` | 域账号未登录 | 确保已加入公司域 |
| `连接代理失败` | 代理地址错误 | 检查 `SSPI_PROXY_HOST/PORT` |
| `读响应超时` | Keep-Alive 间隔 > 代理超时 | 调小 Keep-Alive 探测间隔 |

## 完整技术背景

见 [docs/](docs/) 目录。
