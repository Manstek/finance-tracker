const fieldNames = {
  username: "Имя пользователя", password: "Пароль", new_password: "Новый пароль",
  email: "Email", amount: "Сумма", date: "Дата", date_from: "Начало периода",
  date_to: "Окончание периода", name: "Название категории", comment: "Комментарий",
};

export function showError(target, error) {
  target.textContent = Array.isArray(error.detail)
    ? error.detail.map(({ msg }) => msg).join(". ")
    : error.message;
  target.hidden = false;
}

export function prepareForm(form) {
  form.noValidate = true;
  form.addEventListener("reset", () => {
    for (const field of form.querySelectorAll("input, select, textarea")) field.removeAttribute("aria-invalid");
    for (const message of form.querySelectorAll(".field-error")) {
      message.textContent = "";
      message.hidden = true;
    }
  });
  for (const field of form.querySelectorAll("input, select, textarea")) {
    const message = document.createElement("span");
    message.className = "field-error";
    message.id = `error-${form.id || form.closest("dialog")?.id || "form"}-${field.name}`;
    message.hidden = true;
    const label = field.closest("label");
    if (label) field.setAttribute("aria-label", label.firstChild.textContent.trim());
    field.after(message);
    field.setAttribute("aria-describedby", message.id);
    field.addEventListener("input", () => {
      message.hidden = true;
      field.removeAttribute("aria-invalid");
    });
  }
}

export function validateForm(form, { password = false } = {}) {
  let firstInvalid;
  for (const field of form.querySelectorAll("input, select, textarea")) {
    let message = "";
    const label = fieldNames[field.name] || "Поле";
    if (field.validity.valueMissing) message = `${label}: заполните поле`;
    else if (field.validity.typeMismatch) message = `${label}: проверьте формат`;
    else if (field.validity.patternMismatch) message = `${label}: допустимы латиница, цифры, _ и -`;
    else if (field.validity.tooShort) message = `${label}: минимум ${field.minLength} символов`;
    else if (field.validity.tooLong) message = `${label}: максимум ${field.maxLength} символов`;
    else if (!field.validity.valid) message = `${label}: проверьте значение и допустимый диапазон`;
    if (password && field.type === "password") {
      if ([...field.value].length < 8) message = "Пароль: минимум 8 символов";
      else if (new TextEncoder().encode(field.value).length > 72) message = "Пароль: максимум 72 байта в UTF-8";
      else if (field.value.includes("\0")) message = "Пароль не должен содержать нулевой символ";
    }
    if (field.name === "name" && !field.value.trim()) message = "Введите название категории";
    const output = field.nextElementSibling;
    output.textContent = message;
    output.hidden = !message;
    if (message) field.setAttribute("aria-invalid", "true");
    else field.removeAttribute("aria-invalid");
    if (message && !firstInvalid) firstInvalid = field;
  }
  firstInvalid?.focus();
  return !firstInvalid;
}
