import re


def validate(data):
    name = data.get("name", "").strip()
    phone = re.sub(r"[\s()+-]", "", data.get("phone", ""))
    description = data.get("description", "").strip()
    service = data.get("service", "")
    if not 2 <= len(name) <= 80:
        return "Укажите имя (2–80 символов)."
    if not re.fullmatch(r"[0-9]{10,11}", phone):
        return "Укажите телефон: 10–11 цифр."
    if service not in ("1", "2", "3"):
        return "Выберите услугу."
    if not 5 <= len(description) <= 500:
        return "Опишите проблему (5–500 символов)."
    return ""
