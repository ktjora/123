import os
import secrets
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.cookies import SimpleCookie
from urllib.parse import urlparse, parse_qs
from src import db, public, staff, ui

SESSIONS = {}


def fields(raw):
    return {k: v[0] for k, v in parse_qs(raw, keep_blank_values=True).items()}


class Handler(BaseHTTPRequestHandler):
    def session(self):
        cookie = SimpleCookie(self.headers.get("Cookie", ""))
        item = cookie.get("sid")
        token = item.value if item else ""
        session = SESSIONS.get(token)
        if session and session[1] > time.time():
            return token, session[0]
        SESSIONS.pop(token, None)
        return "", None

    def send_page(self, body, status=200):
        raw = body.encode()
        self.send_response(status)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Content-Length",str(len(raw)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.end_headers()
        self.wfile.write(raw)

    def redirect(self, url, cookie=None):
        self.send_response(303)
        self.send_header("Location",url)
        if cookie:
            self.send_header("Set-Cookie",cookie)
        self.end_headers()

    def do_GET(self):
        target = urlparse(self.path)
        data = fields(target.query)
        token, employee = self.session()
        if target.path == "/staff":
            return self.send_page(staff.listing(data, token) if employee else staff.login())
        if target.path == "/detail":
            if not employee:
                return self.redirect("/staff")
            return self.send_page(staff.detail(data.get("code",""),token))
        body = public.get(target.path, data)
        if body is None:
            return self.send_page(ui.page("Страница не найдена",ui.btn("/","На главную")),404)
        self.send_page(body)

    def do_POST(self):
        length = int(self.headers.get("Content-Length","0"))
        if length > 16000:
            return self.send_page(ui.page("Ошибка",ui.error("Слишком большой запрос.")),413)
        data = fields(self.rfile.read(length).decode("utf-8",errors="replace"))
        token, employee = self.session()
        if self.path == "/request":
            code, body = public.submit(data)
            if code == 303:
                return self.redirect("/receipt?code="+body)
            return self.send_page(body, code)
        if self.path == "/login":
            emp = db.authenticate(data.get("login",""),data.get("password",""))
            if not emp:
                return self.send_page(staff.login("Неверный логин или пароль."),403)
            sid = secrets.token_urlsafe(32)
            SESSIONS[sid] = (emp,time.time()+3600)
            return self.redirect("/staff",f"sid={sid}; Path=/; HttpOnly; SameSite=Strict; Max-Age=3600")
        if not employee or not secrets.compare_digest(token,data.get("token","")):
            return self.send_page(ui.page("Доступ запрещён",ui.btn("/staff","Войти")),403)
        if self.path == "/logout":
            SESSIONS.pop(token,None)
            return self.redirect("/staff","sid=; Path=/; Max-Age=0; HttpOnly; SameSite=Strict")
        if self.path == "/change":
            code, status = data.get("code",""),data.get("status","")
            if status not in ("1","2","3","4") or not db.change(code,int(status),employee):
                return self.send_page(staff.detail(code,token,"Не удалось изменить статус."),400)
            return self.redirect("/detail?code="+code)
        self.send_page(ui.page("Страница не найдена",ui.btn("/","На главную")),404)


if __name__ == "__main__":
    db.init()
    port = int(os.environ.get("PORT","8000"))
    print(f"http://127.0.0.1:{port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1",port),Handler).serve_forever()
