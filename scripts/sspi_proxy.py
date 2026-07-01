import socket, threading, base64, struct, time
import sspi, sspicon, win32security

import os

# ============ 配置区 ============
# 优先级: 环境变量 > 脚本硬编码
# 使用方法:
#   set SSPI_PROXY_HOST=paloalto.cncgc.aufn.vwgroup.com
#   set SSPI_PROXY_PORT=8080
#   python sspi_proxy.py
# =================================
CORP_PROXY = os.environ.get("SSPI_PROXY_HOST", "")
CORP_PORT = int(os.environ.get("SSPI_PROXY_PORT", "0"))

if not CORP_PROXY or CORP_PORT == 0:
    # 默认值保留但提示用户必须配置
    import sys
    print("ERROR: 设置环境变量 SSPI_PROXY_HOST 和 SSPI_PROXY_PORT")
    print("  例: set SSPI_PROXY_HOST=paloalto.cncgc.aufn.vwgroup.com")
    print("      set SSPI_PROXY_PORT=8080")
    sys.exit(1)

def set_keepalive(sock):
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
    try:
        # 10秒空闲后发探测, 每5秒一次
        tcp_keepalive = struct.pack('III', 1, 10000, 5000)
        sock.ioctl(socket.SIO_KEEPALIVE_VALS, tcp_keepalive)
    except:
        pass

def do_negotiate(target):
    ps = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    ps.settimeout(20)
    try:
        ps.connect((CORP_PROXY, CORP_PORT))
    except Exception as e:
        return f"connection_failed: {e}", None

    target_spn = f"HTTP/{CORP_PROXY}"
    ca = sspi.ClientAuth('Negotiate', targetspn=target_spn,
        scflags=sspicon.ISC_REQ_MUTUAL_AUTH,
        datarep=sspicon.SECURITY_NETWORK_DREP)
    sec_buffer = win32security.PySecBufferDescType()
    err, auth = ca.authorize(sec_buffer)
    tok1 = base64.b64encode(auth[0].Buffer).decode('ASCII')

    req = f"CONNECT {target} HTTP/1.1\r\nHost: {target}\r\nProxy-Authorization: Negotiate {tok1}\r\nProxy-Connection: Keep-Alive\r\n\r\n"
    ps.sendall(req.encode())

    ps.settimeout(15)
    data = b""
    try:
        while b"\r\n\r\n" not in data:
            chunk = ps.recv(4096)
            if not chunk: break
            data += chunk
    except socket.timeout:
        return "read_timeout", ps

    resp = data.decode("utf-8", errors="replace")
    if b"200" in data:
        return "OK", ps
    if b"407" in data:
        challenge = None
        for line in resp.split("\r\n"):
            if "Proxy-Authenticate: Negotiate" in line:
                challenge = line.split("Negotiate", 1)[1].strip(); break
        if not challenge:
            return "407_no_challenge", ps
        tokenbuf = win32security.PySecBufferType(ca._pkg_info['MaxToken'], sspicon.SECBUFFER_TOKEN)
        tokenbuf.Buffer = base64.b64decode(challenge)
        sec_buffer2 = win32security.PySecBufferDescType()
        sec_buffer2.append(tokenbuf)
        err2, auth2 = ca.authorize(sec_buffer2)
        tok2 = base64.b64encode(auth2[0].Buffer).decode('ASCII')
        req2 = f"CONNECT {target} HTTP/1.1\r\nHost: {target}\r\nProxy-Authorization: Negotiate {tok2}\r\nProxy-Connection: Keep-Alive\r\n\r\n"
        ps.sendall(req2.encode())
        data2 = b""
        try:
            while b"\r\n\r\n" not in data2:
                chunk = ps.recv(4096)
                if not chunk: break
                data2 += chunk
        except socket.timeout:
            return "cr_timeout", ps
        resp2 = data2.decode("utf-8", errors="replace")
        if b"200" in data2:
            return "OK(CR)", ps
        return "CR_failed", ps
    return "unknown_response", ps

def handle_client(cs):
    set_keepalive(cs)
    try:
        req = b""
        while b"\r\n\r\n" not in req:
            data = cs.recv(4096)
            if not data: return
            req += data
        req_str = req.decode("utf-8", errors="replace")
        if req_str.startswith("CONNECT"):
            target = req_str.split("\r\n")[0].split(" ")[1]
            result, ps = do_negotiate(target)
            if ps and "OK" in result:
                set_keepalive(ps)
                cs.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
                alive = threading.Event()

                def forward(src, dst, name):
                    try:
                        while not alive.is_set():
                            try:
                                src.settimeout(3)
                                d = src.recv(65536)
                                if not d: break
                                dst.sendall(d)
                            except socket.timeout:
                                continue
                    except: pass
                    finally:
                        alive.set()
                        try: src.close()
                        except: pass
                        try: dst.close()
                        except: pass

                t1 = threading.Thread(target=forward, args=(cs, ps, "C->P"))
                t2 = threading.Thread(target=forward, args=(ps, cs, "P->C"))
                t1.daemon = True; t2.daemon = True
                t1.start(); t2.start()
                t1.join(); t2.join()
            else:
                cs.sendall(b"HTTP/1.1 502 Bad Gateway\r\n\r\n")
                if ps: ps.close()
        else:
            cs.sendall(b"HTTP/1.1 501 Not Implemented\r\n\r\n")
    except Exception:
        pass
    finally:
        try: cs.close()
        except: pass

if __name__ == "__main__":
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("127.0.0.1", 3128)); s.listen(10)
    print("SSPI Proxy (Keep-Alive) 127.0.0.1:3128")
    while True:
        try:
            c, a = s.accept()
            t = threading.Thread(target=handle_client, args=(c,))
            t.daemon = True; t.start()
        except KeyboardInterrupt:
            break
