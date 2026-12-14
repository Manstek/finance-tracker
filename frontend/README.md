# Фронтенд финансового трекера

HTML/CSS/JavaScript с ES-модулями, без сборки. Страницы: регистрация и вход,
операции, категории, статистика и администрирование.
[Руководство пользователя](../docs/user-guide.md).

## Запуск

Весь продукт: `docker compose up -d --build --wait` из корня после генерации
`.env` (см. [README](../README.md)). Nginx отдаёт UI на http://localhost:8080
и проксирует `/api/v1` в API; запросы идут на тот же origin.

Для разработки запустить API на порту 8000, затем из `frontend`:

```sh
python -m http.server 5500 --bind 127.0.0.1
```

Открыть http://127.0.0.1:5500. На порту 5500 `js/config.js` выбирает API
того же хоста на порту 8000. Для других адресов изменить `API_BASE` и CORS
origins сервера. Через `file://` ES-модули не запускаются.

## Устройство

- `index.html`, `css/styles.css` — оболочка, стили, адаптивность от 320 px.
- `js/router.js`, `app.js` — hash-маршруты и проверка сессии.
- `js/api.js` — запросы, JWT и обработка ошибок.
- `js/forms.js`, `format.js` — валидация и форматирование, включая крупные суммы.
- `js/*-page.js` — экраны продукта; `mockups/` — исходные макеты.

Токен хранится в localStorage. При 401 текущая сессия очищается; запоздалый
401 старой сессии не удаляет новую. Пункт администрирования виден только
администратору; права дополнительно проверяет API. Пользовательский текст
и ошибки выводятся с экранированием, без выполнения HTML.

## Браузерные проверки

Нужны Node.js 20+ (CI использует Node.js 22) и отдельный тестовый стенд, на котором допустимо создавать
и удалять тестовые аккаунты. Node-зависимости используются только в проверках:

```sh
npm ci
npx playwright-core install chromium
```

На Linux при необходимости: `npx playwright-core install --with-deps chromium`.
Для установленного Edge вместо загрузки Chromium задать `BROWSER_PATH`.
Заранее создать тестового администратора через CLI сервера.

PowerShell:

```powershell
$env:FINANCE_FRONTEND_URL='http://127.0.0.1:8080'
$env:FINANCE_TEST_ADMIN='test_admin'
$env:FINANCE_TEST_ADMIN_PASSWORD='browser-test-password'
npm test
```

Linux:

```sh
FINANCE_FRONTEND_URL=http://127.0.0.1:8080 \
FINANCE_TEST_ADMIN=test_admin FINANCE_TEST_ADMIN_PASSWORD=browser-test-password npm test
```

`tests/regressions.cjs` проверяет точность сумм, длину Unicode-пароля,
сброс ошибок, запоздалые 401 и некорректный ответ upstream. `tests/flow.cjs`
проходит регистрацию, CRUD операций/категорий, фильтры/итоги, диаграмму,
восстановление доступа, права и четыре ширины экрана. В конце тестовый
пользователь удаляется администратором. Пароль администратора тест не меняет.
