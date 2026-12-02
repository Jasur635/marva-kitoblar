// Marva Kitoblar — telefon menyusi, "Orqaga" tugmasi va telefonning orqaga tugmasi
(function () {
  "use strict";

  /* ---------- "← Orqaga" tugmasi ----------
     Foydalanuvchi shu saytdagi boshqa sahifadan kelgan bo'lsa — o'sha sahifaga qaytaradi
     (brauzer tarixi orqali, sahifa holati saqlanadi). Aks holda havoladagi manzilga
     (bir pog'ona yuqoriga) olib boradi. */
  document.querySelectorAll("[data-back]").forEach(function (link) {
    link.addEventListener("click", function (e) {
      if (link.hasAttribute("data-back-tour")) return; // 3D sayr o'zi boshqaradi
      try {
        if (!document.referrer || history.length < 2) return;
        var ref = new URL(document.referrer);
        if (ref.origin !== location.origin) return;
        if (ref.pathname === location.pathname) return; // izoh yozilgandan keyingi qayta yuklanish
        e.preventDefault();
        history.back();
      } catch (err) { /* oddiy havola sifatida ishlaydi */ }
    });
  });

  /* ---------- Katalog bo'limlari telefonda yig'ilgan holda ochiladi ---------- */
  if (window.matchMedia("(max-width: 600px)").matches) {
    document.querySelectorAll("[data-collapse-mobile]").forEach(function (d) { d.removeAttribute("open"); });
  }

  /* ---------- Telefon menyusi ---------- */
  var header = document.querySelector("[data-site-header]");
  var toggle = document.querySelector("[data-nav-toggle]");
  if (!header || !toggle) return;

  var pushed = false;      // menyu ochilganda tarixga yozuv qo'shilganmi
  var pendingHref = null;  // menyudagi havola bosilganda, menyu yopilgach o'tiladigan manzil

  function setOpen(open) {
    header.classList.toggle("is-open", open);
    toggle.setAttribute("aria-expanded", open ? "true" : "false");
  }

  toggle.addEventListener("click", function () {
    var open = !header.classList.contains("is-open");
    if (open) {
      setOpen(true);
      // Telefonning "orqaga" tugmasi avval menyuni yopsin
      try { history.pushState({ marvaMenu: true }, ""); pushed = true; } catch (err) { pushed = false; }
    } else if (pushed) {
      history.back(); // popstate menyuni yopadi
    } else {
      setOpen(false);
    }
  });

  window.addEventListener("popstate", function () {
    if (header.classList.contains("is-open")) setOpen(false);
    pushed = false;
    if (pendingHref) {
      var href = pendingHref;
      pendingHref = null;
      location.href = href;
    }
  });

  header.querySelectorAll(".main-nav a").forEach(function (link) {
    link.addEventListener("click", function (e) {
      if (!header.classList.contains("is-open")) return;
      if (pushed) {
        e.preventDefault();
        pendingHref = link.href;
        history.back(); // menyu yozuvini olib tashlab, keyin havolaga o'tamiz
      } else {
        setOpen(false);
      }
    });
  });
})();
