import http.server, socketserver, os, urllib.request, urllib.error

CHUNK = 8 * 1024 * 1024   # 每次最多吐 8MB
UPSTREAM_TIMEOUT = 120

def upstream(url, start, end):
    req = urllib.request.Request(url, headers={
        "Range": "bytes=%d-%d" % (start, end),
        "User-Agent": "Mozilla/5.0",
    })
    r = urllib.request.urlopen(req, timeout=UPSTREAM_TIMEOUT)
    return r

class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        from urllib.parse import urlparse, parse_qs
        q = parse_qs(urlparse(self.path).query)
        target = (q.get("u") or [""])[0]
        start = int((q.get("s") or ["0"])[0])
        end = int((q.get("e") or ["0"])[0])
        if not target or end <= start:
            self.send_error(400, "bad params")
            return
        end = min(end, start + CHUNK - 1)
        try:
            r = upstream(target, start, end)
            data = r.read()
        except urllib.error.HTTPError as e:
            self.send_error(502, "upstream %d" % e.code)
            return
        except Exception as e:
            self.send_error(502, "upstream exc %s" % e)
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Range-Start", str(start))
        self.end_headers()
        self.wfile.write(data)

    def do_HEAD(self):
        from urllib.parse import urlparse, parse_qs
        q = parse_qs(urlparse(self.path).query)
        target = (q.get("u") or [""])[0]
        if not target:
            self.send_error(400, "bad params")
            return
        try:
            req = urllib.request.Request(target, method="HEAD", headers={"User-Agent": "Mozilla/5.0"})
            r = urllib.request.urlopen(req, timeout=30)
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(("len=%s accept-ranges=%s" % (
                r.headers.get("Content-Length"), r.headers.get("Accept-Ranges"))).encode())
        except Exception as e:
            self.send_error(502, str(e))

    def log_message(self, *a):
        pass

port = int(os.environ.get("PORT", "10000"))
socketserver.TCPServer.allow_reuse_address = True
socketserver.ThreadingTCPServer.allow_reuse_address = True
class TS(socketserver.ThreadingTCPServer):
    daemon_threads = True
    allow_reuse_address = True
with TS(("0.0.0.0", port), H) as httpd:
    print("listening", port, flush=True)
    httpd.serve_forever()
