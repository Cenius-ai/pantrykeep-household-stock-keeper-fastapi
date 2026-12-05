/* Pantrykeep — progressive enhancement only.
   The app is fully server-rendered; this file adds busy states, delete
   confirmations and the show-password toggle. No inline script anywhere. */
(function () {
  "use strict";

  function setBusy(button, busy) {
    if (!button) {
      return;
    }
    if (busy) {
      if (!button.dataset.restingLabel) {
        button.dataset.restingLabel = button.textContent.trim();
      }
      button.textContent = button.dataset.busyLabel || "Working…";
      button.classList.add("is-busy");
      button.disabled = true;
    } else {
      button.classList.remove("is-busy");
      button.disabled = false;
      if (button.dataset.restingLabel) {
        button.textContent = button.dataset.restingLabel;
      }
    }
  }

  document.addEventListener("submit", function (event) {
    var form = event.target;
    if (!(form instanceof HTMLFormElement)) {
      return;
    }
    var message = form.dataset.confirm;
    if (message && !window.confirm(message)) {
      event.preventDefault();
      return;
    }
    if (form.dataset.busy === "true") {
      // Re-entrancy guard: a double click must not create two records.
      event.preventDefault();
      return;
    }
    form.dataset.busy = "true";
    setBusy(form.querySelector('button[type="submit"]'), true);
  });

  window.addEventListener("pageshow", function (event) {
    if (!event.persisted) {
      return;
    }
    document.querySelectorAll('form[data-busy="true"]').forEach(function (form) {
      form.dataset.busy = "false";
      setBusy(form.querySelector('button[type="submit"]'), false);
    });
  });

  document.addEventListener("click", function (event) {
    if (!(event.target instanceof Element)) {
      return;
    }
    var toggle = event.target.closest("[data-toggle-password]");
    if (!toggle) {
      return;
    }
    var input = document.getElementById(toggle.dataset.togglePassword);
    if (!input) {
      return;
    }
    var showing = input.type === "text";
    input.type = showing ? "password" : "text";
    toggle.textContent = showing ? "Show" : "Hide";
    toggle.setAttribute("aria-label", showing ? "Show password" : "Hide password");
  });
})();
