// Paie RH, qualité et gouvernance · version web
// Règles de contrôle identiques à sql/01_detail.sql : la première condition vraie donne le code de la ligne.
(function () {
  "use strict";

  const D = window.DONNEES_RH;
  if (!D || !Array.isArray(D.departements)) {
    document.getElementById("contenu").innerHTML = '<p class="info">Les données n\'ont pas pu être chargées. '
      + "Rechargez la page ; si le problème persiste, le fichier data.js est absent ou incomplet.</p>";
    return;
  }
  const C = { accent: "#285aba", repere: "#006f66", violet: "#7552a4", clair: "#7094d7" };
  const T = D.totaux;
  const $ = (sel) => document.querySelector(sel);

  // ------------------------------------------------------------ formats français
  const espace = (t) => t.replace(/\u202f/g, "\u00a0");
  const nombre = (n) => new Intl.NumberFormat("fr-FR", { minimumFractionDigits: n, maximumFractionDigits: n });
  const entier = (v) => espace(nombre(0).format(v));
  const dec2 = (v) => espace(nombre(2).format(v));
  const million = (v) => dec2(v / 1e6) + "\u00a0M";
  const pct = (v) => dec2(v * 100) + "\u00a0%";
  const echap = (t) => String(t).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  // ------------------------------------------------------------ composants
  function kpi({ titre, valeur, repere = "", legende = "", style = "" }) {
    return `<div class="kpi ${style}">
      <p class="kpi__titre">${titre}</p>
      <div class="kpi__ligne"><span class="kpi__valeur">${valeur}</span>${repere ? `<span class="kpi__repere">${repere}</span>` : ""}</div>
      ${legende ? `<p class="kpi__legende">${legende}</p>` : ""}
    </div>`;
  }
  function barresH(id, points, format, choix) {
    const max = Math.max(...points.map((p) => p.valeur)) || 1;
    const larg = Math.min(15, Math.max(...points.map((p) => p.libelle.length)) * 0.55 + 1);
    document.getElementById(id).innerHTML = `<div class="barres-h" style="--larg-lib:${larg}em">${points.map((p) => {
      const estompe = choix && choix.size && !choix.has(p.index) ? " estompe" : "";
      const contenu = `<span class="barre-h__libelle">${echap(p.libelle)}</span>
        <span class="barre-h__piste"><span class="barre-h__barre${estompe}"
          style="width:${(p.valeur / max) * 70}%;background:${p.couleur}"></span><span class="barre-h__valeur">${format(p.valeur)}</span></span>`;
      return choix
        ? `<button type="button" class="barre-h cliquable" data-index="${p.index}" aria-pressed="${choix.has(p.index)}"
             aria-label="${echap(p.libelle)} : ${format(p.valeur)}. Filtrer sur ce département">${contenu}</button>`
        : `<div class="barre-h">${contenu}</div>`;
    }).join("")}</div>`;
  }
  function tableau(id, entetes, lignes) {
    document.getElementById(id).innerHTML = `<thead><tr>${entetes.map(([t, c = ""]) => `<th scope="col" class="${c}">${t}</th>`).join("")}</tr></thead>
      <tbody>${lignes.map((l) => `<tr>${l.map((v, i) => `<td class="${entetes[i][1] || ""}">${v}</td>`).join("")}</tr>`).join("")
        || `<tr><td colspan="${entetes.length}">Aucun champ ne contient ce texte. Vérifiez la saisie ou effacez la recherche.</td></tr>`}</tbody>`;
  }

  // ------------------------------------------------------------ 1. Synthèse
  const selection = new Set();
  function synthese() {
    const choisis = D.departements.filter((_, i) => selection.has(i));
    const tout = choisis.length === 0;
    const somme = (cle) => (tout ? T[cle] : choisis.reduce((t, d) => t + d[cle === "lignes" ? "effectif" : cle], 0));
    const lignes = somme("lignes"), brut = somme("brut");
    $("#kpis-synthese").innerHTML = [
      kpi({ titre: "Masse salariale brute", valeur: million(brut), repere: tout ? "UM" : pct(brut / T.brut),
        legende: tout ? "unités monétaires, devise non précisée" : "de la masse brute totale" }),
      kpi({ titre: "Lignes contrôlées", valeur: entier(lignes), repere: tout ? `${T.departements} départements` : pct(lignes / T.lignes),
        legende: tout ? "une ligne par enregistrement de paie" : `des ${entier(T.lignes)} lignes` }),
      kpi({ titre: "Conformité", valeur: pct(T.conformes / T.lignes), repere: "cible 99 %",
        legende: "règles DQ01 à DQ05, sur ce lot", style: "kpi--repere" }),
      kpi({ titre: "Écarts à corriger", valeur: entier(T.ecarts_absolus), repere: "UM",
        legende: "somme des écarts absolus (DQ05)", style: "kpi--repere" }),
    ].join("");
    const noms = choisis.map((d) => d.nom).join(", ");
    $("#bandeau-synthese").textContent = tout
      ? `${T.pareto_80} départements sur ${T.departements} concentrent 80 % de la masse brute. Aucune anomalie sur les ${entier(T.lignes)} lignes de ce lot fictif.`
      : `${noms} : ${pct(brut / T.brut)} de la masse brute, soit ${entier(brut)} UM pour ${entier(lignes)} lignes.`;
    $("#st-departements").textContent = `Masse brute des ${D.departements.length} premiers départements sur ${T.departements}, en millions d'UM`;
    barresH("g-departements", D.departements.map((d, index) => ({ libelle: d.nom, index, valeur: d.brut, couleur: index ? C.clair : C.accent })), million, selection);
    barresH("g-net", [["Brut", "brut", C.accent], ["Déductions", "deductions", C.violet], ["Net", "net", C.repere]]
      .map(([libelle, cle, couleur]) => ({ libelle, valeur: somme(cle), couleur })), entier);
    $("#liste-selection").innerHTML = [...selection].map((i) => `<li class="puce">Département : ${echap(D.departements[i].nom)}
      <button type="button" data-retirer="${i}" aria-label="Retirer ${echap(D.departements[i].nom)}">×</button></li>`).join("");
    $("#barre-selection").hidden = tout || pageOuverte !== "synthese";
  }
  function basculer(i) { selection.has(i) ? selection.delete(i) : selection.add(i); synthese(); }
  $("#g-departements").addEventListener("click", (e) => {
    const b = e.target.closest("[data-index]");
    if (!b) return;
    basculer(Number(b.dataset.index));
    $(`#g-departements [data-index="${b.dataset.index}"]`).focus({ preventScroll: true });
  });
  $("#liste-selection").addEventListener("click", (e) => {
    const b = e.target.closest("[data-retirer]");
    if (b) basculer(Number(b.dataset.retirer));
  });
  $("#tout-effacer").addEventListener("click", () => { selection.clear(); synthese(); });

  $("#leviers").innerHTML = [
    ["Direction RH", "Quels départements examiner en priorité ?", "volume d'anomalies, taux de conformité et montant des écarts"],
    ["Gestionnaire de paie", "Quelle donnée faut-il corriger ?", "code de contrôle, net attendu, net enregistré et fichier source"],
    ["Référent BI", "Peut-on diffuser les chiffres ?", "volumes rapprochés de la source et accès vérifiés"],
  ].map(([qui, question, preuve]) => `<article class="carte levier"><h3>${qui}</h3>
    <p class="levier__constat">${question}</p><p class="levier__action"><strong>Preuve :</strong> ${preuve}</p></article>`).join("");

  // ------------------------------------------------------------ 2. Captures
  const ECRANS = [
    ["01-executive-overview", "Executive Overview", 2953, 2654, "La masse brute par département, l'exposition aux anomalies et la courbe de Pareto : 51 départements sur 154 concentrent 80 % du total."],
    ["02-payroll-analytics", "Payroll Analytics", 2955, 3310, "Du brut au net : 316,84 M de brut, 96,18 M de déductions, 220,66 M de net. La répartition des salaires et la dispersion par poste complètent la lecture."],
    ["03-workforce-analytics", "Workforce Analytics", 2953, 3128, "Âge, ancienneté et cohortes d'embauche : 1 215 des 1 802 collaborateurs ont entre 25 et 34 ans."],
    ["04-data-quality", "Data Quality", 2953, 3400, "Les cinq règles de contrôle et leur résultat par département. Sur ce lot fictif, les 1 802 lignes sont conformes."],
    ["05-investigation", "Investigation", 2953, 1800, "La liste des dossiers à corriger et la fiche de paie associée. Elle est vide ici, car aucune ligne n'est en anomalie."],
    ["06-governance", "Governance", 2953, 2920, "Le chemin de la donnée, les règles, le catalogue des 13 champs et les accès ouverts."],
  ].map(([fichier, nom, l, h, legende], i) => ({ fichier, nom, l, h, legende, titre: `${i + 1}. ${nom}` }));
  const figure = (e, i, bande) => `<figure class="capture">
    <button type="button" class="capture__ouvrir" data-ecran="${i}" aria-label="Agrandir l'écran ${e.nom}">
      <img src="img/captures/${e.fichier}.webp" alt="${bande ? "" : `Écran ${e.nom} du tableau de bord QuickSight`}" width="${e.l}" height="${e.h}" decoding="async"${bande ? "" : ' loading="lazy"'}></button>
    <figcaption>${bande ? e.titre : `<h3>${e.titre}</h3><p>${e.legende}</p>`}</figcaption></figure>`;
  $("#bande").innerHTML = ECRANS.map((e, i) => figure(e, i, true)).join("");
  $("#galerie").innerHTML = ECRANS.map((e, i) => figure(e, i, false)).join("");

  const vue = $("#visionneuse"), zone = $("#v-zone");
  let courant = 0;
  function zoomer(actif) {
    zone.classList.toggle("zoom", actif);
    $("#v-zoom").setAttribute("aria-pressed", String(actif));
    $("#v-zoom").textContent = actif ? "Ajuster" : "Agrandir";
  }
  function montrer(i) {
    courant = (i + ECRANS.length) % ECRANS.length;
    const e = ECRANS[courant];
    const img = $("#v-image");
    img.src = `docs/dashboard/${e.fichier}.png`;
    img.width = e.l; img.height = e.h;
    img.alt = `Écran ${e.nom} du tableau de bord QuickSight, en pleine résolution`;
    $("#visionneuse-titre").textContent = `${e.titre} (${courant + 1} sur ${ECRANS.length})`;
    $("#visionneuse-legende").textContent = e.legende;
    zoomer(false);
    zone.scrollTo(0, 0);
  }
  document.addEventListener("click", (e) => {
    const b = e.target.closest("[data-ecran]");
    if (b) { montrer(Number(b.dataset.ecran)); vue.showModal(); }
  });
  $("#v-avant").addEventListener("click", () => montrer(courant - 1));
  $("#v-apres").addEventListener("click", () => montrer(courant + 1));
  $("#v-fermer").addEventListener("click", () => vue.close());
  $("#v-zoom").addEventListener("click", () => zoomer(!zone.classList.contains("zoom")));
  $("#v-image").addEventListener("click", (e) => {
    const r = e.target.getBoundingClientRect();
    const x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height;
    zoomer(!zone.classList.contains("zoom"));
    zone.scrollTo(x * e.target.offsetWidth - zone.clientWidth / 2, y * e.target.offsetHeight - zone.clientHeight / 2);
  });
  vue.addEventListener("click", (e) => { if (e.target === vue) vue.close(); });
  vue.addEventListener("keydown", (e) => {
    // En mode agrandi, les flèches font défiler l'image au lieu de changer d'écran.
    if (zone.classList.contains("zoom")) return;
    if (e.key === "ArrowRight") { e.preventDefault(); montrer(courant + 1); }
    if (e.key === "ArrowLeft") { e.preventDefault(); montrer(courant - 1); }
  });

  // ------------------------------------------------------------ 3. Contrôles
  const REGLES = {
    DQ01: ["Trois montants absents", "Brut, déductions et net sont vides"],
    DQ02: ["Brut manquant", "Le brut est vide"],
    DQ03: ["Déduction manquante", "Les déductions sont vides"],
    DQ04: ["Net manquant", "Le net est vide"],
    DQ05: ["Écart de paie", "Brut − déductions − net dépasse 0,01 UM, en plus ou en moins"],
    OK: ["Conforme", "Aucune règle ne s'applique"],
  };
  // Montants en centimes, comme les DECIMAL(18,2) de la vue SQL
  function controler(brut, deduction, net) {
    const [b, d, n] = [brut, deduction, net].map((v) => (v === null ? null : Math.round(v * 100)));
    if (b === null && d === null && n === null) return { code: "DQ01" };
    if (b === null) return { code: "DQ02" };
    if (d === null) return { code: "DQ03" };
    if (n === null) return { code: "DQ04" };
    const ecart = b - d - n;
    return { code: Math.abs(ecart) > 1 ? "DQ05" : "OK", attendu: (b - d) / 100, ecart: ecart / 100 };
  }
  const CHAMPS = ["#e-brut", "#e-deduction", "#e-net"].map($);
  const lire = (c) => {
    const t = c.value.replace(/[\s\u00a0\u202f]/g, "").replace(",", ".");
    return t === "" ? null : /^-?\d+(\.\d+)?$/.test(t) ? Number(t) : NaN;
  };
  function essayer() {
    const v = CHAMPS.map(lire);
    const zoneV = $("#verdict");
    const faux = v.findIndex(Number.isNaN);
    CHAMPS.forEach((c, i) => c.setAttribute("aria-invalid", String(Number.isNaN(v[i]))));
    if (faux >= 0) {
      zoneV.className = "verdict verdict--alerte";
      zoneV.innerHTML = "<strong>Montant illisible</strong>Saisissez un nombre, par exemple 1250,50.";
      afficherRegles(null);
      return;
    }
    const r = controler(...v);
    zoneV.className = "verdict" + (r.code === "OK" ? "" : " verdict--alerte");
    zoneV.innerHTML = `<strong>${r.code === "OK" ? "Ligne conforme" : `${r.code} : ${REGLES[r.code][0].toLowerCase()}`}</strong>`
      + (r.attendu === undefined ? "Un montant manque : l'écart ne peut pas être calculé."
        : `Net attendu ${dec2(r.attendu)}, écart ${dec2(r.ecart)}. La tolérance est de 0,01.`);
    afficherRegles(r.code);
  }
  function afficherRegles(code) {
    const codes = Object.keys(REGLES), rang = codes.indexOf(code);
    $("#regles").innerHTML = codes.map((c, i) => `<li class="${i < rang ? "passee" : c === code ? (c === "OK" ? "retenue--ok" : "retenue") : ""}">
      <strong>${c}</strong><span><strong>${REGLES[c][0]}</strong><br>${REGLES[c][1]}</span></li>`).join("");
  }
  CHAMPS.forEach((c) => c.addEventListener("input", essayer));
  const saisie = (v) => (v === null ? "" : String(v).replace(".", ","));
  $("#exemples").innerHTML = [["Écart de 0,02", 4], ["Écart de 0,01", 5], ["Ligne juste", 6], ["Brut absent", 1], ["Tout absent", 0]]
    .map(([t, i]) => `<button type="button" class="bouton-secondaire" data-exemple="${i}">${t}</button>`).join("");
  $("#exemples").addEventListener("click", (e) => {
    const b = e.target.closest("[data-exemple]");
    if (!b) return;
    D.jeu_test[Number(b.dataset.exemple)].slice(0, 3).forEach((v, i) => { CHAMPS[i].value = saisie(v); });
    essayer();
  });

  $("#kpis-controles").innerHTML = [
    kpi({ titre: "Règles appliquées à chaque ligne", valeur: "5", legende: "quatre de complétude, une de cohérence" }),
    kpi({ titre: "Lignes classées", valeur: entier(T.conformes + T.anomalies), repere: `sur ${entier(T.lignes)}`,
      legende: `${entier(T.conformes)} conformes, ${entier(T.anomalies)} anomalie`, style: "kpi--repere" }),
    kpi({ titre: "Tolérance d'arrondi", valeur: "0,01", repere: "UM", legende: "un écart de 0,02 déclenche DQ05", style: "kpi--repere" }),
  ].join("");
  const jeu = D.jeu_test.map(([b, d, n, attendu]) => ({ b, d, n, attendu, calcule: controler(b, d, n).code }));
  const montant = (v) => (v === null ? "vide" : dec2(v));
  tableau("t-jeu", [["Brut", "num"], ["Déductions", "num"], ["Net", "num"], ["Code attendu"], ["Code calculé"]],
    jeu.map((l) => [montant(l.b), montant(l.d), montant(l.n), l.attendu,
      `<span class="${l.calcule === l.attendu ? "conforme" : "alerte"}">${l.calcule}</span>`]));
  const ok = (l) => l.filter((x) => x.calcule === "OK").length / l.length;
  // Répartition de tests/test_lab.py : six lignes dans le département A, la dernière sans département
  barresH("g-taux", [
    { libelle: "Lignes conformes / lignes contrôlées", valeur: ok(jeu), couleur: C.repere },
    { libelle: "Moyenne simple des taux", valeur: (ok(jeu.slice(0, 6)) + ok(jeu.slice(6))) / 2, couleur: C.violet },
  ], pct);
  barresH("g-compense", [
    { libelle: "Écart total", valeur: 0, couleur: C.violet },
    { libelle: "Cumul des écarts absolus", valeur: 40, couleur: C.repere },
  ], entier);

  // ------------------------------------------------------------ 4. Gouvernance
  const restreints = D.champs.filter((c) => c[2] === "Restreint").length;
  const nbTests = D.suites.reduce((t, s) => t + s[1], 0);
  $("#kpis-gouvernance").innerHTML = [
    kpi({ titre: "Champs documentés", valeur: `${D.champs.length} / 13`, legende: "chacun avec une définition et une classification" }),
    kpi({ titre: "Champs restreints", valeur: entier(restreints), legende: `et ${D.champs.length - restreints} champs internes` }),
    kpi({ titre: "Dernier chargement SPICE", valeur: "31/12/2026", repere: "15:48 UTC", legende: "données figées pour cette version web", style: "kpi--repere kpi--date" }),
    kpi({ titre: "Tests hors ligne", valeur: entier(nbTests), legende: `répartis en ${D.suites.length} suites`, style: "kpi--repere" }),
  ].join("");
  tableau("t-datasets", [["Vue Athena"], ["Jeu SPICE"], ["Une ligne par"], ["Lignes chargées", "num"], ["Usage"]],
    D.datasets.map((d) => [echap(d.vue), echap(d.dataset), echap(d.grain), entier(d.lignes), echap(d.usage)]));
  tableau("t-acces", [["Ressource"], ["Personnes", "num"], ["Rôle"], ["Accès public"]], D.habilitations.map((l) => l.map(echap)));
  tableau("t-tests", [["Suite"], ["Tests", "num"]], D.suites.map(([n, t]) => [echap(n), entier(t)]).concat([["<strong>Total</strong>", `<strong>${entier(nbTests)}</strong>`]]));
  function champs() {
    const q = $("#recherche").value.trim().toLowerCase();
    const l = D.champs.filter((c) => c.join(" ").toLowerCase().includes(q));
    $("#compte-champs").textContent = `${l.length} champs affichés sur ${D.champs.length} · dictionnaire versionné dans le dépôt`;
    tableau("t-champs", [["Champ"], ["Définition", "large"], ["Type"], ["Classification"]],
      l.map(([n, t, c, d]) => [`<strong>${echap(n)}</strong>`, echap(d), echap(t), echap(c)]));
  }
  $("#recherche").addEventListener("input", champs);

  // ------------------------------------------------------------ onglets
  const PAGES = ["synthese", "ecrans", "controles", "gouvernance"];
  let pageOuverte = null;
  function ouvrirPage(page, focus) {
    if (!PAGES.includes(page)) page = "synthese";
    PAGES.forEach((p) => {
      const actif = p === page;
      const onglet = document.getElementById(`onglet-${p}`);
      onglet.setAttribute("aria-selected", String(actif));
      onglet.tabIndex = actif ? 0 : -1;
      const section = document.getElementById(`page-${p}`);
      if (actif && section.hidden) {
        section.hidden = false;
        // Fondu uniquement au changement d'onglet, pas au premier affichage
        section.classList.remove("entree");
        void section.offsetWidth;
        if (pageOuverte) section.classList.add("entree");
      } else if (!actif) section.hidden = true;
    });
    if (focus) document.getElementById(`onglet-${page}`).focus();
    pageOuverte = page;
    $("#barre-selection").hidden = selection.size === 0 || page !== "synthese";
  }
  document.querySelectorAll(".onglets button").forEach((b) => {
    b.addEventListener("click", () => { history.replaceState(null, "", `#${b.dataset.page}`); ouvrirPage(b.dataset.page); });
    b.addEventListener("keydown", (e) => {
      const i = PAGES.indexOf(b.dataset.page);
      const cible = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: PAGES.length - 1 }[e.key];
      if (cible === undefined) return;
      e.preventDefault();
      const page = PAGES[(cible + PAGES.length) % PAGES.length];
      history.replaceState(null, "", `#${page}`);
      ouvrirPage(page, true);
    });
  });
  window.addEventListener("hashchange", () => ouvrirPage(location.hash.slice(1)));

  // ------------------------------------------------------------ rendu
  barresH("g-tranches", D.tranches_brut.map(([libelle, valeur]) => ({ libelle, valeur, couleur: C.repere })), entier);
  essayer();
  champs();
  ouvrirPage(location.hash.slice(1));
  synthese();
})();
