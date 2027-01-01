// Français / anglais sans déplacement : les deux textes occupent la même case,
// et seul celui de la langue choisie est visible. La case garde la taille du plus long.
(function () {
  "use strict";
  const racine = document.documentElement;
  const memoire = { lire() { try { return localStorage.getItem("langue"); } catch { return null; } },
    ecrire(l) { try { localStorage.setItem("langue", l); } catch { /* navigation privée */ } } };
  const demandee = new URLSearchParams(location.search).get("lang") || memoire.lire();
  let langue = demandee === "en" ? "en" : "fr";

  const b = (fr, en) => (fr === en ? fr : `<span class="bi"><span lang="fr">${fr}</span><span lang="en">${en}</span></span>`);
  const echap = (t) => String(t).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  // Attributs traduits (aria-label, alt, src…) : valeur courante et couple gardé pour la bascule
  const attr = (nom, fr, en) => `${nom}="${echap(langue === "en" ? en : fr)}" data-tr-${nom}="${echap(JSON.stringify([fr, en]))}"`;

  function appliquer() {
    racine.lang = langue;
    document.querySelectorAll("*").forEach((e) => {
      for (const a of [...e.attributes]) {
        if (!a.name.startsWith("data-tr-")) continue;
        const nom = a.name.slice(8), texte = JSON.parse(a.value)[langue === "en" ? 1 : 0];
        if (nom === "texte") e.textContent = texte;
        else if (e.getAttribute(nom) !== texte) e.setAttribute(nom, texte);
      }
    });
    document.querySelectorAll("[data-langue]").forEach((x) => x.setAttribute("aria-pressed", String(x.dataset.langue === langue)));
  }
  function choisir(l) {
    if (l === langue) return;
    langue = l;
    memoire.ecrire(l);
    const url = new URL(location.href);
    l === "en" ? url.searchParams.set("lang", "en") : url.searchParams.delete("lang");
    history.replaceState(null, "", url);
    appliquer();
    document.dispatchEvent(new CustomEvent("langue", { detail: l }));
  }
  document.querySelectorAll("[data-en]").forEach((e) => { e.innerHTML = b(e.innerHTML, e.dataset.en); e.removeAttribute("data-en"); });
  document.addEventListener("click", (e) => {
    const x = e.target.closest("[data-langue]");
    if (x) choisir(x.dataset.langue);
  });
  appliquer();
  window.LANGUE = { b, attr, echap, appliquer, get code() { return langue; } };
})();
