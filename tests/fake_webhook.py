# 테스트용 가짜 웹훅 서버: 받은 POST의 경로·헤더·본문을 received.jsonl 에 저장
from http.server import BaseHTTPRequestHandler, HTTPServer
import json, sys
class H(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"])).decode()
        rec = {"path": self.path, "headers": {k: v for k, v in self.headers.items() if k in ("Content-Type", "Title", "Priority", "Tags")}, "body": body}
        with open("received.jsonl", "a") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        self.send_response(200); self.end_headers()
    def log_message(self, *a): pass
HTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
