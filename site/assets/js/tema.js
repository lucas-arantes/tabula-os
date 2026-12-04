// Light and dark themes for the Tabula website.
//
// The site is light by default. The theme button in the header switches to
// dark, and the choice is kept in this browser's localStorage so the other
// pages open the same way. Nothing is sent anywhere. Without JavaScript the
// button stays hidden and the site stays light.
//
// Loaded in <head> without defer, so the saved theme applies before the
// page is drawn and a dark page never flashes light.
(function () {
  "use strict";
  var raiz = document.documentElement;
  var chave = "tabula-tema";

  function escuro() {
    return raiz.getAttribute("data-tema") === "escuro";
  }

  try {
    if (window.localStorage.getItem(chave) === "escuro") {
      raiz.setAttribute("data-tema", "escuro");
    }
  } catch (erro) {
    // Storage blocked (private mode, strict settings): stay light.
  }

  document.addEventListener("DOMContentLoaded", function () {
    var botao = document.querySelector("[data-alternar-tema]");
    if (!botao) {
      return;
    }
    botao.setAttribute("aria-pressed", String(escuro()));
    botao.hidden = false;
    botao.addEventListener("click", function () {
      if (escuro()) {
        raiz.removeAttribute("data-tema");
      } else {
        raiz.setAttribute("data-tema", "escuro");
      }
      botao.setAttribute("aria-pressed", String(escuro()));
      try {
        window.localStorage.setItem(chave, escuro() ? "escuro" : "claro");
      } catch (erro) {
        // Not saved; the theme still changes on this page.
      }
    });
  });
})();
