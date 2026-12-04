// Cookie-баннер и общие утилиты для всех страниц сайта

(function () {
  const KEY = "cookie_consent_v1";
  const banner = document.getElementById("cookie-banner");
  const acceptBtn = document.getElementById("cookie-accept");

  if (banner && !localStorage.getItem(KEY)) {
    banner.classList.remove("hidden");
  }

  if (acceptBtn) {
    acceptBtn.onclick = function () {
      localStorage.setItem(KEY, "accepted");
      if (banner) banner.classList.add("hidden");
      // TODO: здесь можно подключить Яндекс.Метрику / GA
    };
  }
})();
// Кнопка "Оформить Pro"
const proBtn = document.getElementById("pro-btn");
if (proBtn) {
  proBtn.onclick = async function () {
    const token = localStorage.getItem("token");
    if (!token) {
      window.location.href = "/app";
      return;
    }
    proBtn.disabled = true;
    proBtn.textContent = "Создаём платёж...";
    try {
      const res = await fetch("/api/v1/billing/subscribe", {
        method: "POST",
        headers: { Authorization: "Bearer " + token },
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        alert(err.detail || "Ошибка создания платежа");
        proBtn.disabled = false;
        proBtn.textContent = "Оформить Pro";
        return;
      }
      const data = await res.json();
      window.location.href = data.confirmation_url;
    } catch (e) {
      alert("Ошибка сети. Попробуйте ещё раз.");
      proBtn.disabled = false;
      proBtn.textContent = "Оформить Pro";
    }
  };
}
