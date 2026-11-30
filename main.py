import http.server, socketserver, os, subprocess, json

U = os.environ.get("PROBE_URL", "https://download.unity3d.com/download_unity/530ae0ba3889/Windows64EditorInstaller/UnitySetup64-2022.3.25f1.exe")

def collect():
    out = {"url": U}
    for name, args in (("head", ["curl", "-sI", "--max-time", "25", U]),
                       ("ego", ["curl", "-s", "--max-time", "15", "https://api.ipify.org?format=json"])):
        try:
            r = subprocess.run(args, capture_output=True, text=True, timeout=40)
            out[name] = (r.stdout or "") + (r.stderr or "")
        except Exception as e:
            out[name] = "EXC: " + str(e)
    return json.dumps(out, ensure_ascii=False, indent=2).encode("utf-8")

BODY = collect()

class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(BODY)))
        self.end_headers()
        self.wfile.write(BODY)
    def log_message(self, *a):
        pass

port = int(os.environ.get("PORT", "10000"))
socketserver.TCPServer.allow_reuse_address = True
with socketserver.TCPServer(("0.0.0.0", port), H) as httpd:
    print("listening on", port, flush=True)
    httpd.serve_forever()
