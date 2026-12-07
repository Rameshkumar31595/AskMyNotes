import html
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

import os
from search_notes import fix_typos, search, ask_gemini, THRESHOLD, path as NOTES_PATH

HOST = "127.0.0.1"  # this computer only, nobody else on the network can open it
PORT = 5000

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AskMyNotes</title>
<style>
  * { box-sizing: border-box; }
  body { font-family: "Segoe UI", system-ui, -apple-system, Arial, sans-serif; margin: 0; min-height: 100vh; background: #f7f7f8; color: #1f2937; }
  .top { background: #0f172a; color: #fff; padding: 16px 24px; display: flex; align-items: baseline; gap: 14px; }
  .top h1 { margin: 0; font-size: 20px; font-weight: 600; letter-spacing: .2px; }
  .top .sub { color: #94a3b8; font-size: 14px; }
  .top .sub b { color: #fff; font-weight: 600; }
  .wrap { max-width: 760px; margin: 0 auto; padding: 36px 20px 40px; }
  .intro { font-size: 26px; font-weight: 600; color: #0f172a; margin: 0 0 6px; }
  .hint { color: #64748b; margin: 0 0 22px; }
  form { display: flex; gap: 10px; }
  input[type=text] { flex: 1; padding: 14px 16px; font-size: 16px; border: 1px solid #cbd5e1; border-radius: 10px; outline: none; background: #fff; color: #0f172a; }
  input[type=text]:focus { border-color: #2563eb; box-shadow: 0 0 0 3px rgba(37,99,235,.15); }
  button { padding: 0 26px; font-size: 16px; font-weight: 600; color: #fff; border: 0; border-radius: 10px; cursor: pointer; background: #2563eb; }
  button:hover { background: #1d4ed8; }
  button:disabled { background: #93b4f0; cursor: wait; }
  .card { background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 18px 20px; margin-top: 18px; }
  .label { font-size: 12px; font-weight: 600; text-transform: uppercase; letter-spacing: .08em; color: #64748b; margin-bottom: 8px; }
  .answer { white-space: pre-wrap; line-height: 1.65; font-size: 16px; color: #0f172a; }
  .err { color: #b91c1c; }
  .none { color: #475569; }
  .tag { display: inline-block; background: #eff6ff; color: #1d4ed8; border: 1px solid #bfdbfe; border-radius: 6px; padding: 3px 10px; margin: 2px 6px 2px 0; font-size: 14px; font-weight: 500; }
  .fixed { color: #475569; font-size: 14px; margin-top: 16px; }
  .fixed b { color: #0f172a; }
  .foot { text-align: center; color: #94a3b8; font-size: 13px; margin-top: 36px; }
</style>
</head>
<body>
<div class="top"><h1>AskMyNotes</h1><span class="sub">Searching in: <b>__FILE__</b></span></div>
<div class="wrap">
  <div class="intro">What do you want to look up?</div>
  <p class="hint">Type a question or a topic name from your notes.</p>
  <form id="f">
    <input type="text" id="q" placeholder="e.g. what is a stack" autofocus autocomplete="off">
    <button id="b" type="submit">Ask</button>
  </form>
  <div id="out"></div>
  <div class="foot">Runs only on this computer. Nothing is uploaded.</div>
</div>
<script>
const f = document.getElementById("f"), q = document.getElementById("q"),
      b = document.getElementById("b"), out = document.getElementById("out");
function esc(s) { const d = document.createElement("div"); d.textContent = s; return d.innerHTML; }
f.addEventListener("submit", async (e) => {
  e.preventDefault();
  const question = q.value.trim();
  if (!question) return;
  b.disabled = true; b.textContent = "Thinking...";
  try {
    const r = await fetch("/ask", { method: "POST", headers: {"Content-Type": "application/json"},
                                    body: JSON.stringify({question}) });
    const d = await r.json();
    let h = "";
    if (d.fixed && d.fixed.toLowerCase() !== question.toLowerCase())
      h += '<div class="fixed">Showing results for: <b>' + esc(d.fixed) + '</b></div>';
    if (!d.notes.length) {
      h += '<div class="card none">Not found in your notes</div>';
    } else {
      const bad = d.answer.startsWith("Error:"); const cls = bad ? "answer err" : "answer";
      h += '<div class="card' + (bad ? '' : '') + '"><div class="label">Answer</div><div class="' + cls + '">' + esc(d.answer) + '</div></div>';
      h += '<div class="card"><div class="label">Notes used</div>' +
           d.notes.map(n => '<span class="tag">' + esc(n) + '</span>').join("") + '</div>';
    }
    out.innerHTML = h;
  } catch (err) {
    out.innerHTML = '<div class="card err">Could not reach the local server.</div>';
  }
  b.disabled = false; b.textContent = "Ask";
});
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send(200, PAGE.replace("__FILE__", html.escape(os.path.basename(NOTES_PATH))), "text/html; charset=utf-8")
        else:
            self._send(404, "Not found", "text/plain")

    def do_POST(self):
        if self.path != "/ask":
            self._send(404, "Not found", "text/plain")
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            question = json.loads(self.rfile.read(length).decode("utf-8")).get("question", "").strip()
        except (ValueError, UnicodeDecodeError):
            self._send(400, json.dumps({"error": "bad request"}), "application/json")
            return
        if not question:
            self._send(400, json.dumps({"error": "empty question"}), "application/json")
            return

        fixed = fix_typos(question)
        good = [c for c, s in search(fixed, k=3) if s >= THRESHOLD]
        answer = ""
        if good:
            combined = "\n\n".join(c["title"] + ". " + c["text"] for c in good)
            answer = ask_gemini(fixed, combined)
        result = {"fixed": fixed, "notes": [c["title"] for c in good], "answer": answer}
        self._send(200, json.dumps(result), "application/json")

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    server = HTTPServer((HOST, PORT), Handler)
    print("AskMyNotes is running. Open http://localhost:%d in your browser. Press Ctrl+C to stop." % PORT)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
