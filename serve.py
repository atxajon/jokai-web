#!/usr/bin/env python3
"""Servidor local de desarrollo para Jokai.

Como `python3 -m http.server`, pero:
  - sin caché (los cambios en .md, .js y .css se ven al recargar)
  - con soporte de peticiones Range (206), que Safari necesita para
    reproducir <video>; el servidor estándar de Python no lo implementa.
"""
import http.server, os, re

PORT = 8000

class Handler(http.server.SimpleHTTPRequestHandler):
    _range_remaining = None

    def end_headers(self):
        self.send_header("Cache-Control", "no-store, max-age=0")
        self.send_header("Accept-Ranges", "bytes")
        super().end_headers()

    def send_head(self):
        rng = self.headers.get("Range")
        path = self.translate_path(self.path)
        m = re.match(r"bytes=(\d*)-(\d*)$", (rng or "").strip())
        if not m or not os.path.isfile(path):
            return super().send_head()
        size = os.path.getsize(path)
        a, b = m.groups()
        if a == "" and b == "":
            return super().send_head()
        if a == "":                      # bytes=-N  (últimos N bytes)
            start, end = max(0, size - int(b)), size - 1
        else:
            start, end = int(a), (int(b) if b else size - 1)
        end = min(end, size - 1)
        if start > end or start >= size:
            self.send_response(416)
            self.send_header("Content-Range", f"bytes */{size}")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return None
        f = open(path, "rb")
        f.seek(start)
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(end - start + 1))
        self.end_headers()
        self._range_remaining = end - start + 1
        return f

    def copyfile(self, source, outputfile):
        try:
            if self._range_remaining is None:
                return super().copyfile(source, outputfile)
            left = self._range_remaining
            while left > 0:
                chunk = source.read(min(65536, left))
                if not chunk:
                    break
                outputfile.write(chunk)
                left -= len(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass  # el navegador cortó la descarga (normal con vídeo)

if __name__ == "__main__":
    srv = http.server.ThreadingHTTPServer(("", PORT), Handler)
    print(f"Jokai -> http://localhost:{PORT}  (Ctrl+C para parar)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
