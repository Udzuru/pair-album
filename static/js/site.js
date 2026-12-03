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
