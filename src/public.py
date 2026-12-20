from src import db, ui, validation


def get(path, data):
    if path == "/":
        return ui.page("Ремонт техники без звонков", '<section class="hero"><h2>Оформите заявку онлайн</h2><p>Выберите услугу, опишите проблему и следите за статусом ремонта.</p>'
                       + ui.btn("/services", "Посмотреть услуги") + " " + ui.btn("/track", "Проверить статус", "secondary") + "</section>" + ui.service_cards(db.services()))
    if path == "/services":
        return ui.page("Услуги", ui.service_cards(db.services()))
    if path == "/service":
        row = next((r for r in db.services() if str(r["id"]) == data.get("id")), None)
        if row:
            return ui.page("Карточка услуги", f'<section class="panel"><h2>{ui.e(row["title"])}</h2><p>Стоимость от {row["price"]} ₽. Точная стоимость после диагностики.</p>'
                           + ui.btn(f'/request?service={row["id"]}',"Оставить заявку") + " " + ui.btn("/services","Назад","ghost") + "</section>")
    if path == "/request":
        return ui.page("Новая заявка", ui.request_form(db.services(), data))
    if path == "/receipt":
        return receipt(data.get("code", ""))
    if path == "/track":
        code = data.get("code", "").strip().upper()
        result = ""
        if code:
            row = db.find(code)
            result = (f'<p class="success">Статус: {ui.e(row["status"])}</p>' if row else ui.error("Заявка не найдена. Проверьте номер."))
        return ui.page("Проверить статус", f'<section class="panel form"><form><label for="code">Номер заявки</label><input id="code" name="code" value="{ui.e(code)}" required><button>Проверить</button></form>{result}</section>')
    return None


def submit(data):
    problem = validation.validate(data)
    if problem:
        return 400, ui.page("Новая заявка", ui.request_form(db.services(), data, problem))
    code = db.create_request(data["name"].strip(), data["phone"], int(data["service"]), data["description"].strip())
    return 303, code


def receipt(code):
    if not db.find(code):
        return ui.page("Ошибка", ui.error("Заявка не найдена.") + ui.btn("/", "На главную"))
    return ui.page("Заявка принята", f'<section class="panel"><p class="success">Заявка сохранена.</p><h2>Номер: {code}</h2><p>Сохраните номер, чтобы проверять статус ремонта.</p>'
                        + ui.btn(f"/track?code={code}", "Проверить статус") + " " + ui.btn("/", "На главную", "ghost") + "</section>")
