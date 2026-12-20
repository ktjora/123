from html import escape

CSS = """
*{box-sizing:border-box}body{margin:0;background:#f3f6f7;color:#172d32;font:16px/1.5 Arial,sans-serif}
header{background:#fff;border-bottom:1px solid #d5e0e1;padding:18px 5%;display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
header a{color:#17665f;text-decoration:none}nav{display:flex;gap:20px;flex-wrap:wrap}.brand{font-size:23px;font-weight:bold}
main{max-width:1060px;margin:auto;padding:40px 24px}h1{font-size:36px;line-height:1.15;margin:0 0 16px}h2{font-size:22px}
.hero,.panel,.card{background:white;border:1px solid #d5e0e1;border-radius:12px;padding:24px}
.hero{padding:40px;background:#e1f3ef}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:16px;margin-top:24px}
.button,button{display:inline-block;background:#17665f;color:white;border:0;border-radius:8px;padding:12px 18px;font:inherit;text-decoration:none;cursor:pointer}
.button:hover,button:hover{background:#104c46}.button:active,button:active{transform:translateY(1px)}button:disabled{background:#869b9b;cursor:default}
.secondary{background:#e1f3ef;color:#17665f}.secondary:hover{background:#cee8e2;color:#104c46}
.ghost{background:transparent;color:#17665f;border:1px solid #17665f}.ghost:hover{background:#e1f3ef;color:#17665f}
label{display:block;font-weight:bold;margin:16px 0 5px}input,select,textarea{width:100%;padding:11px;border:1px solid #98aaaa;border-radius:7px;font:inherit;background:#fff;color:#172d32}
input:focus,select:focus,textarea:focus{outline:2px solid #17665f;outline-offset:1px}textarea{min-height:110px}
form button{margin-top:16px}.form{max-width:650px}.error{background:#fff0ee;color:#a52a21;border:1px solid #d78c81;padding:12px;border-radius:7px}
.success{background:#e1f3e5;color:#205d34;padding:12px;border-radius:7px}.muted{color:#53696c}.badge{display:inline-block;background:#e1f3ef;padding:4px 10px;border-radius:18px}
table{width:100%;border-collapse:collapse}th,td{text-align:left;padding:12px;border-bottom:1px solid #d5e0e1;overflow-wrap:anywhere}th{background:#e9efef}.scroll{overflow-x:auto}
.filters{display:grid;grid-template-columns:2fr 1fr auto;gap:12px;align-items:end}footer{padding:20px;text-align:center;color:#53696c}
@media(max-width:600px){main{padding:24px 16px}h1{font-size:28px}.hero,.panel,.card{padding:18px}.filters{grid-template-columns:1fr}nav{gap:12px}}
"""


def e(value):
    return escape(str(value), quote=True)


def page(title, body):
    return f"""<!doctype html><html lang="ru"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{e(title)} — Ремонт рядом</title><style>{CSS}</style></head>
    <body><header><a class="brand" href="/">Ремонт рядом</a><nav>
    <a href="/services">Услуги</a><a href="/request">Заявка</a>
    <a href="/track">Проверить статус</a><a href="/staff">Кабинет</a></nav></header>
    <main><h1>{e(title)}</h1>{body}</main><footer>Учебная система сервисного центра</footer></body></html>"""


def btn(url, label, style=""):
    return f'<a class="button {style}" href="{url}">{e(label)}</a>'


def error(message):
    return f'<p class="error" role="alert">{e(message)}</p>' if message else ""


def service_cards(rows):
    return '<div class="grid">' + "".join(
        f'<article class="card"><h2>{e(r["title"])}</h2><p class="muted">от {r["price"]} ₽</p>'
        + btn(f'/service?id={r["id"]}', "Подробнее", "secondary") + "</article>" for r in rows) + "</div>"


def request_form(rows, data=None, message=""):
    data = data or {}
    options = '<option value="">Выберите услугу</option>' + "".join(
        f'<option value="{r["id"]}" {"selected" if str(r["id"]) == data.get("service") else ""}>{e(r["title"])}</option>'
        for r in rows)
    return f"""<section class="panel form">{error(message)}
    <form method="post" action="/request">
    <label for="name">Имя</label><input id="name" name="name" value="{e(data.get('name',''))}" maxlength="80" required>
    <label for="phone">Телефон</label><input id="phone" name="phone" type="tel" value="{e(data.get('phone',''))}" required>
    <label for="service">Услуга</label><select id="service" name="service" required>{options}</select>
    <label for="description">Описание проблемы</label><textarea id="description" name="description" maxlength="500" required>{e(data.get('description',''))}</textarea>
    <button>Отправить заявку</button></form></section>"""
