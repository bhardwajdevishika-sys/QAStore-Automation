"""A deliberately small, deterministic QA sandbox. No production payment/auth."""
import json
import os
import re
import secrets
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

WEB = Path(__file__).parent / "web"
PRODUCTS = [
    {"id": "nb-01", "name": "Studio Notebook", "category": "Stationery", "price": 249, "stock": 10, "color": "sand", "description": "A ruled notebook for everyday ideas."},
    {"id": "bt-02", "name": "Everyday Bottle", "category": "Lifestyle", "price": 699, "stock": 5, "color": "sage", "description": "A reusable 500 ml insulated bottle."},
    {"id": "hp-03", "name": "Focus Headphones", "category": "Tech", "price": 1499, "stock": 3, "color": "slate", "description": "Comfortable wireless headphones."},
    {"id": "bg-04", "name": "Canvas Carryall", "category": "Lifestyle", "price": 499, "stock": 8, "color": "peach", "description": "A simple, sturdy everyday tote."},
    {"id": "ms-05", "name": "Wireless Mouse", "category": "Tech", "price": 899, "stock": 0, "color": "lavender", "description": "Compact, quiet-click wireless mouse."},
    {"id": "pn-06", "name": "Fineliner Set", "category": "Stationery", "price": 349, "stock": 12, "color": "sky", "description": "Six precision pens for notes and sketches."}
]
BY_ID = {p["id"]: p for p in PRODUCTS}
SESSIONS = set()
EMAIL = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")

class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB), **kwargs)

    def log_message(self, *_):
        pass

    def reply(self, status, payload):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/api/products":
            self.reply(200, {"products": PRODUCTS})
        elif path == "/api/health":
            self.reply(200, {"status": "ok"})
        elif path.startswith("/api/"):
            self.reply(404, {"error": "Endpoint not found"})
        else:
            super().do_GET()

    def do_POST(self):
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if size < 0 or size > 65536:
                self.reply(400, {"error": "Invalid request size"})
                return
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise ValueError()
        except (ValueError, UnicodeDecodeError):
            self.reply(400, {"error": "Invalid JSON"})
            return
        path = urlsplit(self.path).path
        if path == "/api/login":
            if data.get("email") == "tester@example.com" and data.get("password") == "TestPass123!":
                token = secrets.token_urlsafe(24)
                SESSIONS.add(token)
                self.reply(200, {"token": token, "name": "Demo Tester"})
            else:
                self.reply(401, {"error": "Invalid email or password."})
        elif path == "/api/logout":
            token = self.headers.get("Authorization", "").removeprefix("Bearer ")
            if token not in SESSIONS:
                return self.reply(401, {"error": "No active session."})
            SESSIONS.discard(token)
            self.reply(200, {"message": "Signed out"})
        elif path == "/api/checkout":
            self.checkout(data)
        else:
            self.reply(404, {"error": "Endpoint not found"})

    def checkout(self, data):
        token = self.headers.get("Authorization", "").removeprefix("Bearer ")
        if token not in SESSIONS:
            return self.reply(401, {"error": "Please sign in before checking out."})
        if not all(isinstance(data.get(k), str) and data[k].strip() for k in ("name", "email", "address")):
            return self.reply(400, {"error": "Name, email and delivery address are required."})
        if not EMAIL.fullmatch(data["email"]):
            return self.reply(400, {"error": "Enter a valid email address."})
        items = data.get("items")
        if not isinstance(items, list) or not items:
            return self.reply(400, {"error": "Your cart is empty."})
        total = 0
        seen = set()
        for item in items:
            if not isinstance(item, dict):
                return self.reply(400, {"error": "Invalid cart item."})
            pid, qty = item.get("id"), item.get("quantity")
            if not isinstance(pid, str) or pid not in BY_ID or pid in seen or type(qty) is not int or not 1 <= qty <= BY_ID[pid]["stock"]:
                return self.reply(400, {"error": "Invalid product or quantity."})
            seen.add(pid)
            total += BY_ID[pid]["price"] * qty
        self.reply(201, {"orderId": "QA-" + secrets.token_hex(3).upper(), "total": total, "currency": "INR"})

def make_server(host="127.0.0.1", port=8000):
    return ThreadingHTTPServer((host, port), Handler)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    with make_server(port=port) as server:
        print(f"QAStore running at http://127.0.0.1:{port}", flush=True)
        server.serve_forever()
