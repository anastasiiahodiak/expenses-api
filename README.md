# Expenses API

Курсова робота з дисципліни «Мережні інформаційні технології».
Автор: Годяк Анастасія, група КІСК-12.

**Трекер витрат з курсами валют НБУ.** API дозволяє вести категорії та витрати,
отримувати поточні курси валют з відкритого API Національного банку України
і рахувати статистику витрат в обраній валюті.

- API: https://api.anastasiia-hodiak.politechlinux.webuniverseua.com
- Сайт: https://anastasiia-hodiak.politechlinux.webuniverseua.com

## Технології

- Python 3, FastAPI, Uvicorn
- SQLite
- Nginx (reverse proxy, HTTPS — Let's Encrypt)

## Статус

Проєкт у розробці. Готово: каркас застосунку, службові ендпоінти, база даних, CRUD категорій і витрат, автентифікація ключем API, курси НБУ і статистика, rate limit, логування запитів.

## Запуск локально

```
python -m venv .venv
.venv\Scripts\activate          # Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Документація (карта ендпоінтів): http://127.0.0.1:8000/docs

## Службові ендпоінти (без ключа)

| Метод | Шлях | Що робить |
|---|---|---|
| GET | `/health` | чи працює сервіс |
| GET | `/version` | версія застосунку і git-хеш коміту (визначається автоматично) |
| GET | `/docs` | Swagger UI — карта всіх ендпоінтів |

## Ключі API

Усі основні ендпоінти потребують ключа в заголовку `X-API-Key`.
Без ключа або з неправильним ключем сервер повертає `401`.
Службові ендпоінти (`/health`, `/version`, `/docs`) працюють без ключа.

У базі зберігається лише SHA-256 хеш ключа, сам ключ показується один раз при створенні.

```
python manage_keys.py create "Ім'я"     # створити ключ
python manage_keys.py list              # список ключів
python manage_keys.py revoke 3          # вимкнути ключ з id 3
```

Приклад запиту:

```
curl -H "X-API-Key: <ключ>" https://api.anastasiia-hodiak.politechlinux.webuniverseua.com/categories
```

## Основні ендпоінти (потрібен ключ)

| Метод | Шлях | Що робить |
|---|---|---|
| GET | `/categories` | список категорій |
| POST | `/categories` | створити категорію `{"name": "...", "description": "..."}` |
| PUT | `/categories/{id}` | змінити категорію |
| DELETE | `/categories/{id}` | видалити категорію (якщо в ній немає витрат) |
| GET | `/expenses` | список витрат, фільтри `category_id`, `date_from`, `date_to` |
| GET | `/expenses/{id}` | одна витрата |
| POST | `/expenses` | додати витрату `{"amount": 250.5, "description": "...", "category_id": 1, "spent_on": "2026-12-11"}` |
| PUT | `/expenses/{id}` | змінити витрату |
| DELETE | `/expenses/{id}` | видалити витрату |
| GET | `/rates?currencies=USD,EUR` | офіційні курси НБУ |
| GET | `/stats/summary?currency=USD` | сума витрат за категоріями в обраній валюті, фільтри `date_from`, `date_to` |
| GET | `/stats/monthly?currency=EUR` | витрати по місяцях в обраній валюті |
| GET | `/logs?limit=20` | останні запити, зроблені поточним ключем |

## Обмеження частоти запитів

Кожен ключ може зробити не більше 30 запитів за хвилину (змінюється змінною середовища `RATE_LIMIT`).
Понад ліміт сервер відповідає `429 Too Many Requests` із заголовком `Retry-After` (через скільки секунд можна повторити).

## Логування запитів

Кожен запит записується в таблицю `request_log`: ключ (id і назва), метод, шлях, код відповіді,
час обробки, IP клієнта (з заголовка `X-Real-IP`, який додає Nginx) і час запиту.

## Зовнішнє джерело даних

Курси валют беруться з відкритого API Національного банку України:
`https://bank.gov.ua/NBU_Exchange/exchange?json`.

- Курси кешуються в пам'яті на 1 годину, щоб не звертатися до НБУ на кожен запит.
- Якщо НБУ недоступний, повертаються останні збережені курси з позначкою `"stale": true`.
- Якщо збережених курсів ще немає, сервер відповідає `503 Service Unavailable`.
