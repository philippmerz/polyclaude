"""Local SOCKS5 shim in front of wireproxy (Mullvad NL exit).

Why (12 Dec 2026): wireproxy's remote hostname resolution started failing for
Polymarket hosts ("host unreachable", SOCKS reply 4) while the same hosts work
through the tunnel when the client connects to their IPv4 address.  This shim
accepts socks5h on 127.0.0.1:18081, resolves the hostname to IPv4 via DNS-over-HTTPS
(dns.google, cached 5 min), and CONNECTs upstream to wireproxy (127.0.0.1:18080)
by IP.  TLS/SNI is untouched (end-to-end from the client), and the exit is still the
same Mullvad NL tunnel.  Usage: POLYCLAUDE_PROXY=socks5h://127.0.0.1:18081
"""
import asyncio, ipaddress, json, socket, struct, time, urllib.request

LISTEN = ("127.0.0.1", 18081)
UPSTREAM = ("127.0.0.1", 18080)
_cache: dict = {}

def _doh(name: str) -> str:
    hit = _cache.get(name)
    if hit and time.time() - hit[1] < 300:
        return hit[0]
    with urllib.request.urlopen("https://dns.google/resolve?type=A&name=" + name, timeout=8) as r:
        ans = [a["data"] for a in json.load(r).get("Answer", []) if a.get("type") == 1]
    if not ans:
        raise OSError("no A record for " + name)
    _cache[name] = (ans[0], time.time())
    return ans[0]

async def _pipe(r, w):
    try:
        while data := await r.read(65536):
            w.write(data); await w.drain()
    except Exception:
        pass
    finally:
        try: w.close()
        except Exception: pass

async def handle(cr, cw):
    try:
        ver, n = await cr.readexactly(2)
        await cr.readexactly(n)
        cw.write(b"\x05\x00"); await cw.drain()
        _, cmd, _, atyp = await cr.readexactly(4)
        if atyp == 1:
            host = socket.inet_ntoa(await cr.readexactly(4))
        elif atyp == 3:
            host = (await cr.readexactly((await cr.readexactly(1))[0])).decode()
        else:
            cw.write(b"\x05\x08\x00\x01" + b"\0" * 6); await cw.drain(); cw.close(); return
        port = struct.unpack(">H", await cr.readexactly(2))[0]
        if cmd != 1:
            cw.write(b"\x05\x07\x00\x01" + b"\0" * 6); await cw.drain(); cw.close(); return
        try:
            ipaddress.IPv4Address(host); ip = host
        except ValueError:
            ip = await asyncio.get_running_loop().run_in_executor(None, _doh, host)
        ur, uw = await asyncio.open_connection(*UPSTREAM)
        uw.write(b"\x05\x01\x00"); await uw.drain()
        if (await ur.readexactly(2))[1] != 0:
            raise OSError("upstream auth")
        uw.write(b"\x05\x01\x00\x01" + socket.inet_aton(ip) + struct.pack(">H", port)); await uw.drain()
        rep = await ur.readexactly(4)
        await ur.readexactly({1: 4, 4: 16}.get(rep[3], 0) + 2 if rep[3] != 3 else (await ur.readexactly(1))[0] + 2)
        cw.write(b"\x05" + bytes([rep[1]]) + b"\x00\x01" + b"\0" * 6); await cw.drain()
        if rep[1] != 0:
            cw.close(); uw.close(); return
        await asyncio.gather(_pipe(cr, uw), _pipe(ur, cw))
    except Exception:
        try:
            cw.write(b"\x05\x04\x00\x01" + b"\0" * 6); cw.close()
        except Exception:
            pass

async def main():
    srv = await asyncio.start_server(handle, *LISTEN)
    async with srv:
        await srv.serve_forever()

if __name__ == "__main__":
    asyncio.run(main())
