const assert = require("node:assert/strict");
const { chromium } = require("playwright-core");
const origin = process.env.FINANCE_FRONTEND_URL || "http://127.0.0.1:5500";
const adminName = process.env.FINANCE_TEST_ADMIN;
const adminPassword = process.env.FINANCE_TEST_ADMIN_PASSWORD;
assert(adminName && adminPassword, "Задайте FINANCE_TEST_ADMIN и FINANCE_TEST_ADMIN_PASSWORD для тестовой среды");

(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.BROWSER_PATH,
    headless: true,
  });
  try {
    const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    page.on("dialog", dialog => dialog.accept());
    const username = "browser_" + Date.now();
    const password = "browser-test-password";
    await page.goto(origin);
    await page.getByRole("link", { name: "Зарегистрироваться" }).click();
    await page.getByRole("heading", {name:"Регистрация",exact:true}).waitFor();
    await page.getByLabel("Имя пользователя").fill(username);
    await page.getByLabel("Пароль").fill("я".repeat(37));
    await page.getByRole("button", { name: "Создать аккаунт" }).click();
    await page.getByText("Пароль: максимум 72 байта в UTF-8").waitFor();
    await page.getByLabel("Пароль").fill(password);
    assert.equal(await page.getByLabel("Имя пользователя").inputValue(),username);
    await page.getByRole("button", { name: "Создать аккаунт" }).click();
    await page.getByText("За выбранный период операций нет.").waitFor();
    await page.getByRole("link", { name: "Категории", exact: true }).click();
    await page.getByLabel("Название категории", { exact: true }).fill("Покупки");
    await page.getByRole("button", { name: "Добавить категорию" }).click();
    await page.getByText("Категорий: 7").waitFor();
    await page.getByLabel("Название категории", { exact: true }).fill("Покупки");
    await page.getByRole("button", { name: "Добавить категорию" }).click();
    await page.locator("section > .alert").filter({ hasText: "ограничения" }).waitFor();
    const category = page.locator(".category-list li").filter({ hasText: "Покупки" });
    await category.getByRole("button", { name: "Переименовать" }).click();
    await page.getByLabel("Новое название").fill("Книги");
    await page.getByRole("button", { name: "Сохранить" }).click();
    await page.getByText("Книги", { exact: true }).waitFor();

    await page.getByRole("link", { name: "Операции", exact: true }).click();
    await page.getByText("За выбранный период операций нет.").waitFor();
    await page.getByRole("button", { name: "Добавить операцию" }).click();
    const editor = page.locator("#operation-editor");
    await editor.getByLabel("Сумма, ₽").fill("0");
    await editor.getByRole("button", { name: "Сохранить" }).click();
    await editor.locator(".field-error").filter({ hasText: "диапазон" }).waitFor();
    await editor.getByRole("button", {name:"Отмена"}).click();
    await page.getByRole("button", {name:"Добавить операцию"}).click();
    assert.equal(await editor.locator('.field-error:not([hidden])').count(),0);
    await editor.getByLabel("Сумма, ₽").fill("120.25");
    await editor.getByLabel("Категория", { exact: true }).selectOption({ label: "Книги" });
    await editor.getByLabel("Комментарий").fill('<img src=x onerror="window.injected=true">');
    await editor.getByRole("button", { name: "Сохранить" }).click();
    await page.getByText("Всего операций: 1").waitFor();
    assert.equal(await page.locator("tbody img").count(), 0);
    await page.reload();
    await page.getByText("Всего операций: 1").waitFor();
    await page.getByRole("button", { name: "Изменить" }).click();
    await editor.getByLabel("Сумма, ₽").fill("100.50");
    await editor.getByRole("button", { name: "Сохранить" }).click();
    await page.locator("tbody").getByText(/100,50/).waitFor();
    const filters = page.locator("#operation-filters");
    await filters.getByLabel("С", { exact: true }).fill("2026-12-10");
    await filters.getByLabel("По", { exact: true }).fill("2026-12-01");
    await filters.getByRole("button", { name: "Применить" }).click();
    await page.getByText("Начало периода должно быть не позже окончания.").waitFor();
    await filters.getByRole("button", { name: "Текущий месяц" }).click();
    await page.locator("#totals").getByText(/−100,50/).waitFor();

    await page.getByRole("link", { name: "Статистика", exact: true }).click();
    await page.getByText("Итого: 100,50 ₽").waitFor();
    await page.locator("tbody").getByText("Книги", { exact: true }).waitFor();
    const pixels = await page.locator("canvas").evaluate(canvas =>
      Array.from(canvas.getContext("2d").getImageData(320, 320, 1, 1).data));
    assert.equal(pixels[3], 255);
    for (const width of [320, 390, 768, 1280]) {
      await page.setViewportSize({ width, height: 900 });
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true, width);
    }

    await page.getByRole("link", { name: "Категории", exact: true }).click();
    await page.locator(".category-list li").filter({ hasText: "Книги" }).getByRole("button", { name: "Удалить" }).click();
    await page.getByText("Категорий: 6").waitFor();
    await page.getByRole("link", { name: "Статистика", exact: true }).click();
    await page.getByText("Без категории", { exact: true }).waitFor();
    await page.locator("#statistics-filters").getByLabel("Тип", { exact: true }).selectOption("income");
    await page.getByRole("button", { name: "Показать" }).click();
    await page.getByText("За выбранный период операций нет.").waitFor();
    assert.equal(await page.locator("canvas").isVisible(), false);
    await page.getByRole("link", { name: "Операции", exact: true }).click();
    await page.getByText("Всего операций: 1").waitFor();
    await page.getByRole("button", { name: "Удалить", exact: true }).click();
    await page.getByText("За выбранный период операций нет.").waitFor();
    await page.getByRole("link", { name: "Выйти" }).click();
    await page.getByLabel("Имя пользователя").fill(adminName);
    await page.getByLabel("Пароль").fill(adminPassword);
    await page.getByRole("button", { name: "Войти", exact: true }).click();
    await page.getByRole("link", { name: "Администрирование" }).click();
    const user = page.locator("tbody tr").filter({ hasText: username });
    await user.getByRole("button", { name: "Сбросить пароль" }).click();
    await page.getByLabel("Новый пароль").fill("short");
    await page.getByRole("button", { name: "Сохранить" }).click();
    await page.getByText("Пароль: минимум 8 символов").waitFor();
    await page.getByLabel("Новый пароль").fill("browser-replacement-password");
    await page.getByRole("button", { name: "Сохранить" }).click();
    await page.getByText("Пароль обновлён.").waitFor();
    await page.getByRole("link", { name: "Выйти" }).click();
    await page.getByLabel("Имя пользователя").fill(username);
    await page.getByLabel("Пароль").fill("browser-replacement-password");
    await page.getByRole("button", { name: "Войти", exact: true }).click();
    await page.getByText("За выбранный период операций нет.").waitFor();
    assert.equal(await page.getByRole("link", { name: "Администрирование" }).isVisible(), false);

    for (const route of ["/operations", "/categories", "/statistics", "/admin"]) {
      await page.goto(origin + "/#" + route);
      await page.locator("h1").waitFor();
      for (const width of [320, 390, 768, 1280]) {
        await page.setViewportSize({ width, height: 900 });
        assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true, route + " " + width);
      }
    }
    await page.evaluate(() => localStorage.setItem("ft_access_token", "expired"));
    await page.goto(origin + "/#/operations");
    await page.getByRole("heading", { name: "Вход", exact: true }).waitFor();
    assert.equal(await page.evaluate(() => localStorage.getItem("ft_access_token")), null);
    assert.equal(await page.evaluate(() => window.injected), undefined);
    await page.getByLabel("Имя пользователя").fill(adminName);
    await page.getByLabel("Пароль").fill(adminPassword);
    await page.getByRole("button", { name: "Войти", exact: true }).click();
    await page.getByRole("link", { name: "Администрирование" }).click();
    await page.locator("tbody tr").filter({hasText:username}).getByRole("button",{name:"Удалить",exact:true}).click();
    await page.getByText("Пользователь удалён.").waitFor();
    assert.equal(await page.locator("tbody tr").filter({hasText:username}).count(),0);
    await page.getByRole("link", {name:"Выйти"}).click();
    await page.getByLabel("Имя пользователя").fill(username);
    await page.getByLabel("Пароль").fill("browser-replacement-password");
    await page.getByRole("button", {name:"Войти",exact:true}).click();
    await page.getByText("Неверное имя пользователя или пароль").waitFor();
    assert.deepEqual(errors, []);
    console.log("Passed: auth, field validation, session reload, operation CRUD, categories CRUD, duplicate errors, chart, empty state, deletion preservation, XSS, admin reset, expired session and four viewport widths.");
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
