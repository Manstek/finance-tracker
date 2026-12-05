import { createCategory, deleteCategory, listCategories, renameCategory } from "./api.js";
import { escapeHtml } from "./format.js";
import { prepareForm, showError, validateForm } from "./forms.js";

export async function categoriesPage(root) {
  root.innerHTML = `<section class="page"><h1>Категории</h1>
    <form class="form" id="category-create"><label>Название категории
      <input name="name" required maxlength="100"></label><button class="btn primary">Добавить категорию</button></form>
    <p class="alert" role="alert" hidden></p><p role="status" id="category-status">Загрузка…</p>
    <ul class="category-list"></ul>
    <dialog id="category-editor"><h2>Переименовать категорию</h2><form class="form" id="category-rename">
      <label>Новое название <input name="name" required maxlength="100"></label>
      <p class="alert" role="alert" hidden></p><div class="row"><button class="btn primary">Сохранить</button>
      <button class="btn" type="button">Отмена</button></div></form></dialog></section>`;
  const section = root.firstElementChild;
  const create = section.querySelector("#category-create");
  const dialog = section.querySelector("dialog");
  const rename = dialog.querySelector("form");
  const list = section.querySelector("ul");
  const alert = section.querySelector(".alert");
  const status = section.querySelector("#category-status");
  prepareForm(create);
  prepareForm(rename);
  let editing;
  let pending = false;
  let categories = new Map();

  async function load() {
    const values = await listCategories();
    if (!section.isConnected) return;
    categories = new Map(values.map((item) => [item.id, item.name]));
    list.innerHTML = values.map(({ id, name }) => `<li><span>${escapeHtml(name)}</span><div class="row actions">
      <button class="btn" data-edit="${id}">Переименовать</button><button class="btn" data-delete="${id}">Удалить</button>
      </div></li>`).join("");
    status.textContent = values.length ? `Категорий: ${values.length}` : "Категорий пока нет.";
  }
  async function save(form, action) {
    if (pending || !validateForm(form)) return;
    pending = true;
    const button = form.querySelector(".primary");
    const errorBox = form.querySelector(".alert") || alert;
    button.disabled = true;
    errorBox.hidden = true;
    try {
      await action(form.elements.name.value.trim());
      form.reset();
      dialog.close();
      await load();
    } catch (error) {
      showError(errorBox, error);
    } finally {
      pending = false;
      button.disabled = false;
    }
  }
  create.addEventListener("submit", (event) => {
    event.preventDefault();
    save(create, createCategory);
  });
  rename.addEventListener("submit", (event) => {
    event.preventDefault();
    save(rename, (name) => renameCategory(editing, name));
  });
  rename.querySelector('button[type="button"]').addEventListener("click", () => { if (!pending) dialog.close(); });
  dialog.addEventListener("cancel", (event) => { if (pending) event.preventDefault(); });
  list.addEventListener("click", async (event) => {
    if (pending) return;
    const { edit, delete: remove } = event.target.dataset;
    if (edit) {
      editing = Number(edit);
      rename.reset();
      rename.elements.name.value = categories.get(editing);
      rename.querySelector(".alert").hidden = true;
      dialog.showModal();
    }
    if (!remove || !confirm("Удалить категорию? Операции сохранятся без категории.")) return;
    pending = true;
    alert.hidden = true;
    try {
      await deleteCategory(remove);
      await load();
    } catch (error) {
      showError(alert, error);
    } finally {
      pending = false;
    }
  });
  try { await load(); } catch (error) { showError(alert, error); status.textContent = ""; }
}
