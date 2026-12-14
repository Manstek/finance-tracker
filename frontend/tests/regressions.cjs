const assert = require("node:assert/strict");
const { chromium } = require("playwright-core");
const origin = process.env.FINANCE_FRONTEND_URL || "http://127.0.0.1:5500";

(async () => {
  const browser = await chromium.launch({executablePath:process.env.BROWSER_PATH,headless:true});
  try {
    const page = await browser.newPage();
    await page.goto(origin);
    const result = await page.evaluate(async () => {
      const {formatMoney} = await import("./js/format.js");
      const {prepareForm,validateForm} = await import("./js/forms.js");
      const form = document.createElement("form");
      form.id = "regression-form";
      form.innerHTML = '<label>Пароль<input name="password" type="password" required minlength="8"></label>';
      document.body.append(form);
      prepareForm(form);
      form.elements.password.value = "😀".repeat(4);
      const emojiValid = validateForm(form,{password:true});
      const error = form.querySelector(".field-error").textContent;
      form.reset();
      const cleared = form.querySelector(".field-error").hidden && !form.elements.password.hasAttribute("aria-invalid");
      form.remove();
      return {large:formatMoney("900719925474099.93"),negative:formatMoney("-900719925474099.93"),emojiValid,error,cleared};
    });
    assert.equal(result.large.replaceAll("\u00a0"," "),"900 719 925 474 099,93 ₽");
    assert.equal(result.negative.replaceAll("\u00a0"," "),"−900 719 925 474 099,93 ₽");
    assert.equal(result.emojiValid,false);
    assert.match(result.error,/минимум 8/);
    assert.equal(result.cleared,true);

    let release, started;
    const held = new Promise(resolve => { release = resolve; });
    const requested = new Promise(resolve => { started = resolve; });
    await page.route("**/api/v1/categories", async route => {
      started();
      await held;
      await route.fulfill({status:401,contentType:"application/json",body:JSON.stringify({detail:"expired"})});
    });
    const pending = page.evaluate(async () => {
      const api = await import("./js/api.js");
      window.unauthorizedCalls = 0;
      api.setUnauthorizedHandler(() => window.unauthorizedCalls++);
      api.auth.setToken("previous-session");
      try { await api.listCategories(); } catch { /* expected 401 */ }
    });
    await requested;
    await page.evaluate(async () => (await import("./js/api.js")).auth.setToken("new-session"));
    release();
    await pending;
    assert.deepEqual(await page.evaluate(() => [localStorage.getItem("ft_access_token"),window.unauthorizedCalls]),["new-session",0]);
    await page.evaluate(async () => {try {await (await import("./js/api.js")).listCategories();}catch{}});
    assert.deepEqual(await page.evaluate(() => [localStorage.getItem("ft_access_token"),window.unauthorizedCalls]),[null,1]);
    await page.unroute("**/api/v1/categories");
    await page.route("**/api/v1/categories",route => route.fulfill({status:200,contentType:"text/html",body:"upstream failure"}));
    const message = await page.evaluate(async () => {try {await (await import("./js/api.js")).listCategories();}catch(error){return error.message;}});
    assert.match(message,/некорректный ответ/);
    console.log("Passed: exact large amounts, Unicode password length, reset errors, stale/current 401 and malformed upstream response.");
  } finally {await browser.close();}
})().catch(error => {console.error(error);process.exitCode=1;});
