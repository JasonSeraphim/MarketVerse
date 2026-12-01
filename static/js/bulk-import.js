document.addEventListener("DOMContentLoaded", () => {
  const form = document.querySelector("form[data-import-api]");
  const input = form?.querySelector('input[type="file"]');
  const fileLabel = document.querySelector(".selected-file");
  const resultBox = document.querySelector(".import-result");

  input?.addEventListener("change", () => {
    fileLabel.textContent = input.files[0]?.name || "No workbook selected";
  });

  form?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const button = form.querySelector('[type="submit"]');
    const originalLabel = button.textContent;
    button.disabled = true;
    button.textContent = "Importing…";
    resultBox.hidden = true;

    try {
      const response = await fetch(form.dataset.importApi, {
        method: "POST",
        headers: {
          "X-CSRFToken": document.querySelector("[name=csrfmiddlewaretoken]")?.value || "",
          "X-Requested-With": "XMLHttpRequest"
        },
        body: new FormData(form),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || "Unable to process workbook.");
      const type = result.failed ? "warning" : "success";
      showResult(
        type,
        `${result.processed} rows processed: ${result.created} created, ${result.updated} updated, ${result.failed} failed.`,
        result.errors || []
      );
    } catch (error) {
      showResult("error", error.message, []);
    } finally {
      button.disabled = false;
      button.textContent = originalLabel;
    }
  });

  function showResult(type, message, errors) {
    resultBox.className = `import-result ${type}`;
    resultBox.innerHTML = "";
    const heading = document.createElement("h2");
    heading.textContent = type === "error" ? "Import failed" : "Import complete";
    const summary = document.createElement("p");
    summary.textContent = message;
    resultBox.append(heading, summary);
    if (errors.length) {
      const list = document.createElement("ul");
      errors.forEach((error) => {
        const item = document.createElement("li");
        item.textContent = `Row ${error.row}: ${error.message}`;
        list.append(item);
      });
      resultBox.append(list);
    }
    resultBox.hidden = false;
    resultBox.scrollIntoView({
      behavior: "smooth",
      block: "center"
    });
  }
});
