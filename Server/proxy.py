import http.server
import json
import os
import re
import socketserver
import urllib.request

BACKEND_URL = os.environ.get("BACKEND_URL", "http://kokoro-tts:8880")
DICT_PATH = "/config/pronunciations.json"

def clean_text(text: str) -> str:
    # 1. Strip any SSML/XML tags Calibre sends
    text = re.sub(r"<[^>]+>", " ", text)

    # 2. Normalize real Unicode curly quotes/dashes if present
    text = (
        text.replace("\u2019", "'")
        .replace("\u2018", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2014", ", ")
        .replace("\u2013", ", ")
    )

    # 3. Repair mangled Windows-1252 '?' inside contractions/possessives ("mother?s" -> "mother's")
    text = re.sub(r"(?<=[a-zA-Z])\?(?=(?:s|t|re|ve|ll|d|m)\b)", "'", text, flags=re.IGNORECASE)

    # 4. Repair mangled closing quotes after sentence punctuation ("highway.?" -> 'highway."')
    text = re.sub(r'([.!,;:])\?+(?=\s|$)', r'\1"', text)

    # 5. Repair mangled opening quotes before a capitalized word ('?At' or ' ?Hello' -> ' "Hello')
    text = re.sub(r'(^|\s)\?(?=[A-Z0-9])', r'\1"', text)

    # 6. Repair mangled em-dashes between words ("word?word" -> "word, word")
    text = re.sub(r'(?<=[a-zA-Z])\?(?=[a-zA-Z]{2,})', ', ', text)

    # 7. Collapse stray spaces around contractions/possessives
    text = re.sub(r"\s*'\s*(s|t|re|ve|ll|d|m)\b", r"'\1", text, flags=re.IGNORECASE)

    # 8. Apply live dictionary from pronunciations.json
    if os.path.exists(DICT_PATH):
        try:
            with open(DICT_PATH, "r", encoding="utf-8-sig") as f:
                rules = json.load(f)
            for word, replacement in rules.items():
                text = re.sub(rf"\b{re.escape(word)}\b", replacement, text, flags=re.IGNORECASE)
        except Exception as e:
            print(f"[proxy] Warning reading {DICT_PATH}: {e}", flush=True)
    return text



class TTSProxyHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass  # Silence routine 200 OK request spam

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(length)

        if self.path.rstrip("/") == "/v1/audio/speech":
            try:
                data = json.loads(raw_body.decode("utf-8"))
                if "input" in data and isinstance(data["input"], str):
                    data["input"] = clean_text(data["input"])
                raw_body = json.dumps(data).encode("utf-8")
            except Exception as e:
                print(f"[proxy] JSON parse skip: {e}", flush=True)

        req = urllib.request.Request(
            f"{BACKEND_URL}{self.path}",
            data=raw_body,
            headers={"Content-Type": self.headers.get("Content-Type", "application/json")},
            method="POST",
        )
        with urllib.request.urlopen(req) as resp:
            self.send_response(resp.status)
            for k, v in resp.headers.items():
                if k.lower() not in ("transfer-encoding", "content-length", "connection"):
                    self.send_header(k, v)
            self.end_headers()
            while chunk := resp.read(4096):
                self.wfile.write(chunk)

    def do_GET(self):
        with urllib.request.urlopen(f"{BACKEND_URL}{self.path}") as resp:
            self.send_response(resp.status)
            for k, v in resp.headers.items():
                if k.lower() not in ("transfer-encoding", "content-length", "connection"):
                    self.send_header(k, v)
            self.end_headers()
            self.wfile.write(resp.read())

class ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True

if __name__ == "__main__":
    print("Kokoro pronunciation proxy listening on :8880...", flush=True)
    ThreadingHTTPServer(("0.0.0.0", 8880), TTSProxyHandler).serve_forever()
