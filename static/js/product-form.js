document.addEventListener("DOMContentLoaded", () => {
  const form = document.querySelector("form[data-api]");
  const imageInput = form?.querySelector('[name="product_image"]');
  const preview = form?.querySelector(".image-preview");
  let previewUrl;

  function clearPreview() {
    preview?.querySelector("img")?.remove();
    preview?.classList.remove("has-image");
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    previewUrl = undefined;
  }

  imageInput?.addEventListener("change", () => {
    clearPreview();
    const file = imageInput.files[0];
    if (!file || !preview) return;
    const image = document.createElement("img");
    image.alt = `Preview of ${file.name}`;
    image.addEventListener("error", clearPreview, { once: true });
    previewUrl = URL.createObjectURL(file);
    image.src = previewUrl;
    preview.append(image);
    preview.classList.add("has-image");
  });
  form?.addEventListener("reset", clearPreview);
  window.addEventListener("pagehide", clearPreview);

  const addRow = form?.querySelector(".add-row");
  addRow?.addEventListener("click", () => {
    const rows = form.querySelectorAll(".variant-row");
    if (rows.length >= 50) return;
    const index = rows.length + 1;
    const row = rows[0].cloneNode(true);
    row.querySelector("strong").textContent = `Variant ${index}`;
    row.querySelectorAll("[name]").forEach((input) => {
      input.name = input.name.replace(/_\d+$/, `_${index}`);
      if (input.tagName === "INPUT") input.value = input.type === "number" ? "0" : "";
    });
    row.querySelectorAll(".visually-hidden").forEach((label) => {
      label.textContent = label.textContent.replace(/Variant \d+/, `Variant ${index}`);
    });
    addRow.before(row);
  });

  form?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const submitButton = form.querySelector('[type="submit"]');
    if (submitButton) submitButton.disabled = true;
    document.querySelector(".api-message")?.remove();

    try {
      const response = await fetch(form.dataset.api, {
        method: "POST",
        headers: {
          "X-CSRFToken": document.querySelector("[name=csrfmiddlewaretoken]")?.value || "",
          "X-Requested-With": "XMLHttpRequest"
        },
        body: new FormData(form),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || "Unable to save product.");
      showMessage(result.message, "success");
      form.reset();
    } catch (error) {
      showMessage(error.message, "error");
    } finally {
      if (submitButton) submitButton.disabled = false;
    }
  });

  function showMessage(message, type) {
    const element = document.createElement("div");
    element.className = `flash api-message ${type}`;
    element.setAttribute("role", "alert");
    element.textContent = message;
    form.before(element);
    element.scrollIntoView({
      behavior: "smooth",
      block: "center"
    });
  }
});
