document.addEventListener("DOMContentLoaded", () => {
  const csrfToken = () => document.cookie.split("; ").find(row => row.startsWith("csrftoken="))?.split("=")[1] || "";

  document.addEventListener("click", async event => {
    const button = event.target.closest("[data-add-product]");
    if (!button) return;
    event.preventDefault();
    button.disabled = true;
    try {
      const response = await fetch("/cart/add/", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": csrfToken()
        },
        body: JSON.stringify({
          product_id: button.dataset.addProduct,
          variant_id: button.dataset.variantSelect ? document.getElementById(button.dataset.variantSelect)?.value : null,
          quantity: 1,
        }),
      });
      if (response.redirected || response.status === 401 || response.status === 403) {
        window.location.href = `/accounts/login/?next=${encodeURIComponent(location.pathname)}`;
        return;
      }
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || "Unable to add this product.");
      const original = button.textContent;
      button.classList.add("added");
      button.textContent = "✓ Added";
      document.querySelectorAll("[data-cart-count]").forEach(item => item.textContent = result.cart_count);
      setTimeout(() => {
        button.classList.remove("added");
        button.textContent = original;
        button.disabled = false;
      }, 1200);
    } catch (error) {
      alert(error.message);
      button.disabled = false;
    }
  });

  document.querySelectorAll(".global-search input").forEach(input => {
    let timer;
    input.addEventListener("input", () => {
      clearTimeout(timer);
      timer = setTimeout(() => {
        if (input.value.trim().length > 1) {
          window.location.href = `/search/?q=${encodeURIComponent(input.value.trim())}`;
        }
      }, 500);
    });
  });
});
