from src import db, ui


def login(message=""):
    return ui.page("Вход сотрудника", f'<section class="panel form">{ui.error(message)}<form method="post" action="/login"><label for="login">Логин</label><input id="login" name="login" required><label for="password">Пароль</label><input id="password" type="password" name="password" required><button>Войти</button></form></section>')


def listing(data, token):
    q, status = data.get("q","").strip(), data.get("status","")
    options = '<option value="">Все статусы</option>' + status_options(status)
    rows = db.listing(q, status)
    cells = "".join(f'<tr><td><a href="/detail?code={r["code"]}">{r["code"]}</a></td><td>{ui.e(r["name"])}</td><td>{ui.e(r["service"])}</td><td><span class="badge">{ui.e(r["status"])}</span></td></tr>' for r in rows)
    table = '<div class="scroll"><table><thead><tr><th>Номер</th><th>Клиент</th><th>Услуга</th><th>Статус</th></tr></thead><tbody>'+cells+'</tbody></table></div>' if rows else '<p class="muted">Заявок не найдено. Измените условия поиска.</p><a class="button ghost" href="/staff">Сбросить фильтры</a>'
    return ui.page("Список заявок", f'<section class="panel"><form class="filters"><div><label for="q">Поиск по номеру или имени</label><input id="q" name="q" value="{ui.e(q)}"></div><div><label for="status">Статус</label><select id="status" name="status">{options}</select></div><button>Найти</button></form>{table}<form method="post" action="/logout"><input type="hidden" name="token" value="{token}"><button class="ghost">Выйти</button></form></section>')


def status_options(selected):
    return "".join(f'<option value="{i}" {"selected" if str(i)==str(selected) else ""}>{title}</option>' for i,title in db.STATUSES)


def detail(code, token, message=""):
    row = db.find(code)
    if not row:
        return ui.page("Ошибка", ui.error("Заявка не найдена.") + ui.btn("/staff", "К списку"))
    return ui.page("Карточка заявки", f'<section class="panel"><h2>{ui.e(code)}</h2><p>Клиент: {ui.e(row["name"])}</p><p>Телефон: {ui.e(row["phone"])}</p><p>Услуга: {ui.e(row["service"])}</p><p>Описание: {ui.e(row["description"])}</p>{ui.error(message)}<form method="post" action="/change"><input type="hidden" name="code" value="{ui.e(code)}"><input type="hidden" name="token" value="{token}"><label for="status">Статус</label><select id="status" name="status">{status_options(row["status_id"])}</select><button>Сохранить</button> {ui.btn("/staff","К списку","ghost")}</form></section>')
