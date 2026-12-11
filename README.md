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

## Можливості

- 13 основних ендпоінтів: CRUD категорій і витрат, курси НБУ, статистика, журнал запитів
- автентифікація ключем API (`X-API-Key`), ключі зберігаються у вигляді SHA-256 хешу
- зовнішнє джерело даних — відкрите API НБУ, з кешем і обробкою недоступності
- обмеження частоти запитів для кожного ключа (`429`)
- логування всіх запитів
- вебінтерфейс на основному домені

## Як проходить запит

```
Браузер / curl
   │  HTTPS (порт 443), сертифікат Let's Encrypt
   ▼
Nginx на сервері ── api.anastasiia-hodiak...  → proxy_pass http://127.0.0.1:8001
   │                anastasiia-hodiak...      → статичні файли сайту з /var/www/html
   ▼
Uvicorn + FastAPI (служба systemd expenses.service)
   │  логування → перевірка ключа → rate limit → ендпоінт
   ▼
SQLite (expenses.db)        API НБУ (bank.gov.ua) — для курсів валют
```

## Структура проєкту

```
app/
  main.py          створення застосунку, підключення маршрутів, CORS, службові ендпоінти
  version.py       версія застосунку і git-хеш коміту
  db.py            SQLite: схема таблиць, з'єднання на кожен запит
  schemas.py       моделі даних і перевірка вхідного JSON
  auth.py          перевірка ключа API
  ratelimit.py     обмеження частоти запитів
  logging_mw.py    логування запитів
  nbu.py           отримання курсів з API НБУ, кеш
  routers/         ендпоінти: categories, expenses, rates, stats, logs
web/               вебінтерфейс (HTML, CSS, JavaScript)
deploy/            конфіги для сервера: служба systemd і сайт Nginx
manage_keys.py     створення, перегляд і вимкнення ключів API
```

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

| # | Метод | Шлях | Що робить |
|---|---|---|---|
| 1 | GET | `/categories` | список категорій |
| 2 | POST | `/categories` | створити категорію `{"name": "...", "description": "..."}` |
| 3 | PUT | `/categories/{id}` | змінити категорію |
| 4 | DELETE | `/categories/{id}` | видалити категорію (якщо в ній немає витрат) |
| 5 | GET | `/expenses` | список витрат, фільтри `category_id`, `date_from`, `date_to` |
| 6 | GET | `/expenses/{id}` | одна витрата |
| 7 | POST | `/expenses` | додати витрату `{"amount": 250.5, "description": "...", "category_id": 1, "spent_on": "2026-12-11"}` |
| 8 | PUT | `/expenses/{id}` | змінити витрату |
| 9 | DELETE | `/expenses/{id}` | видалити витрату |
| 10 | GET | `/rates?currencies=USD,EUR` | офіційні курси НБУ |
| 11 | GET | `/stats/summary?currency=USD` | сума витрат за категоріями в обраній валюті, фільтри `date_from`, `date_to` |
| 12 | GET | `/stats/monthly?currency=EUR` | витрати по місяцях в обраній валюті |
| 13 | GET | `/logs?limit=20` | останні запити, зроблені поточним ключем |

## Обмеження частоти запитів

Кожен ключ може зробити не більше 60 запитів за хвилину (змінюється змінною середовища `RATE_LIMIT`).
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

## Вебінтерфейс

Папка `web/` — статичний сайт (HTML, CSS, JavaScript без фреймворків), який працює з API через `fetch`:
вхід за ключем API, курси НБУ, додавання / зміна / видалення витрат і категорій, фільтри, статистика в обраній валюті.

Сайт розміщується на основному домені, API — на піддомені `api.`, тому в API увімкнено CORS
для адреси сайту (список адрес задається змінною `CORS_ORIGINS`).

Локальна перевірка:

```
uvicorn app.main:app --port 8000
python -m http.server 8080 --directory web
```

і відкрити http://localhost:8080

## Коди відповідей

| Код | Коли |
|---|---|
| `200` / `201` / `204` | успішно (дані / створено / видалено) |
| `401` | немає ключа або ключ неправильний |
| `404` | запис не знайдено |
| `409` | конфлікт: категорія з такою назвою вже є або в категорії є витрати |
| `422` | неправильні дані (порожня назва, сума ≤ 0, невідома валюта) |
| `429` | перевищено ліміт запитів |
| `503` | API НБУ недоступне і збережених курсів немає |

## Розгортання на сервері (Ubuntu)

```
sudo apt install -y git python3-venv
git clone https://github.com/anastasiiahodiak/expenses-api.git
cd expenses-api
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python manage_keys.py create "Ім'я"

sudo cp deploy/expenses.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now expenses

sudo cp deploy/nginx-api.conf /etc/nginx/sites-available/api.anastasiia-hodiak.politechlinux.webuniverseua.com.conf
sudo nginx -t && sudo systemctl reload nginx
sudo cp web/* /var/www/html/
```

Оновлення: `git pull && sudo systemctl restart expenses`.
