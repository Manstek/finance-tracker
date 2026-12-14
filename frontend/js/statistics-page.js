import { categoryStats } from "./api.js";
import { currentMonth, escapeHtml, formatMoney } from "./format.js";
import { prepareForm, showError, validateForm } from "./forms.js";

export async function statisticsPage(root) {
  root.innerHTML = `<section class="page"><h1>Статистика по категориям</h1>
    <form class="filters" id="statistics-filters">
      <label>С <input name="date_from" type="date"></label><label>По <input name="date_to" type="date"></label>
      <label>Тип <select name="type"><option value="expense">Расходы</option><option value="income">Доходы</option></select></label>
      <button class="btn primary">Показать</button><button class="btn" type="button">Текущий месяц</button>
    </form><p class="alert" role="alert" hidden></p><p role="status" id="statistics-status">Загрузка…</p>
    <div class="statistics-result" hidden><canvas width="640" height="640" role="img" aria-label="Распределение сумм по категориям. Значения приведены в таблице."></canvas>
      <div class="table-scroll"><table class="table"><caption>Распределение по категориям</caption>
        <thead><tr><th>Категория</th><th>Сумма</th><th>Доля</th></tr></thead><tbody></tbody></table></div></div></section>`;
  const section = root.firstElementChild;
  const form = section.querySelector("form");
  const result = section.querySelector(".statistics-result");
  const alert = section.querySelector(".alert");
  const status = section.querySelector("#statistics-status");
  const canvas = section.querySelector("canvas");
  prepareForm(form);
  let requestNumber = 0;
  function month() {
    for (const [name, value] of Object.entries(currentMonth())) form.elements[name].value = value;
  }
  async function load() {
    if (!validateForm(form)) return;
    const values = Object.fromEntries(new FormData(form));
    if (values.date_from && values.date_to && values.date_from > values.date_to) {
      showError(alert, new Error("Начало периода должно быть не позже окончания."));
      return;
    }
    const request = ++requestNumber;
    alert.hidden = true;
    result.hidden = true;
    status.textContent = "Загрузка…";
    try {
      const data = await categoryStats(values);
      if (request !== requestNumber || !section.isConnected) return;
      status.textContent = data.items.length ? `Итого: ${formatMoney(data.total)}` : "За выбранный период операций нет.";
      if (!data.items.length) return;
      result.hidden = false;
      const colors = data.items.map((_, index) => `hsl(${index * 137.5 % 360} 58% 42%)`);
      section.querySelector("tbody").innerHTML = data.items.map((item, index) => `<tr><td>
        <span class="legend-dot" style="background:${colors[index]}"></span>${escapeHtml(item.name)}</td>
        <td>${formatMoney(item.amount)}</td><td>${item.percent.toLocaleString("ru-RU")} %</td></tr>`).join("");
      const context = canvas.getContext("2d");
      context.clearRect(0, 0, canvas.width, canvas.height);
      let angle = -Math.PI / 2;
      data.items.forEach((item, index) => {
        const end = angle + Number(item.amount) / Number(data.total) * Math.PI * 2;
        context.beginPath();
        context.moveTo(320, 320);
        context.arc(320, 320, 290, angle, end);
        context.closePath();
        context.fillStyle = colors[index];
        context.fill();
        angle = end;
      });
    } catch (error) {
      if (request !== requestNumber) return;
      status.textContent = "";
      showError(alert, error);
    }
  }
  form.addEventListener("submit", (event) => { event.preventDefault(); load(); });
  form.querySelector('button[type="button"]').addEventListener("click", () => { month(); load(); });
  month();
  await load();
}
