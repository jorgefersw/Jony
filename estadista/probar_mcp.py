"""Comprueba que los servidores MCP del proyecto arrancan y responden.

Lee .mcp.json, arranca cada servidor por stdio, hace el handshake MCP, lista
las herramientas y (opcionalmente) ejecuta una llamada de prueba.

    python3 -m estadista.probar_mcp                 # todos, solo tools/list
    python3 -m estadista.probar_mcp eurostat oecd   # algunos
    python3 -m estadista.probar_mcp --llamada eurostat eurostat_search_datasets '{"query":"house price"}'
"""
from __future__ import annotations

import json
import os
import queue
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
TIMEOUT = 120


def _expandir(valor: str) -> str:
    # Soporta ${VAR} y ${VAR:-defecto} como .mcp.json
    def rep(m):
        nombre, _, defecto = m.group(1).partition(":-")
        return os.environ.get(nombre, defecto)

    return re.sub(r"\$\{([^}]+)\}", rep, valor)


class Cliente:
    def __init__(self, cfg: dict):
        env = {**os.environ, **{k: _expandir(v) for k, v in cfg.get("env", {}).items()}}
        cmd = [_expandir(cfg["command"])] + [_expandir(a) for a in cfg.get("args", [])]
        self.p = subprocess.Popen(cmd, cwd=RAIZ, env=env, stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.q: queue.Queue = queue.Queue()
        self.err: list[str] = []
        threading.Thread(target=self._leer, daemon=True).start()
        threading.Thread(target=lambda: self.err.extend(self.p.stderr), daemon=True).start()
        self.n = 0

    def _leer(self):
        for linea in self.p.stdout:
            try:
                self.q.put(json.loads(linea))
            except json.JSONDecodeError:
                pass

    def enviar(self, metodo, params=None, notificacion=False):
        msg = {"jsonrpc": "2.0", "method": metodo}
        if params is not None:
            msg["params"] = params
        if not notificacion:
            self.n += 1
            msg["id"] = self.n
        self.p.stdin.write(json.dumps(msg) + "\n")
        self.p.stdin.flush()
        if notificacion:
            return None
        fin = time.time() + TIMEOUT
        while time.time() < fin:
            if self.p.poll() is not None and self.q.empty():
                raise RuntimeError("el proceso terminó: " + "".join(self.err)[-800:])
            try:
                r = self.q.get(timeout=1)
            except queue.Empty:
                continue
            if r.get("id") == self.n:
                if "error" in r:
                    raise RuntimeError(r["error"])
                return r["result"]
        raise TimeoutError(f"{metodo}: sin respuesta en {TIMEOUT}s")

    def iniciar(self):
        self.enviar("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                   "clientInfo": {"name": "probar_mcp", "version": "1"}})
        self.enviar("notifications/initialized", notificacion=True)

    def cerrar(self):
        self.p.kill()


def servidores() -> dict:
    cfg = json.loads((RAIZ / ".mcp.json").read_text())["mcpServers"]
    return cfg


def probar(nombre: str, cfg: dict, llamada=None) -> bool:
    t0 = time.time()
    c = Cliente(cfg)
    try:
        c.iniciar()
        tools = c.enviar("tools/list", {})["tools"]
        print(f"✅ {nombre}: {len(tools)} herramientas ({time.time()-t0:.1f}s): "
              + ", ".join(t["name"] for t in tools))
        if llamada:
            herramienta, args = llamada
            r = c.enviar("tools/call", {"name": herramienta, "arguments": args})
            texto = " ".join(x.get("text", "") for x in r.get("content", []))
            estado = "❌ error" if r.get("isError") else "✅"
            print(f"   {estado} {herramienta}: {texto[:700]}")
            return not r.get("isError")
        return True
    except Exception as e:  # noqa: BLE001
        print(f"❌ {nombre}: {e}")
        return False
    finally:
        c.cerrar()


def main(argv: list[str]) -> int:
    cfg = servidores()
    if argv[:1] == ["--llamada"]:
        nombre, herramienta, args = argv[1], argv[2], json.loads(argv[3] if len(argv) > 3 else "{}")
        return 0 if probar(nombre, cfg[nombre], (herramienta, args)) else 1
    nombres = argv or list(cfg)
    ok = [probar(n, cfg[n]) for n in nombres]
    return 0 if all(ok) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
