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
  const { b, attr, echap } = window.LANGUE;
  const C = { accent: "#285aba", repere: "#006f66", violet: "#7552a4", clair: "#7094d7" };
  const T = D.totaux;
  const $ = (sel) => document.querySelector(sel);

  // ------------------------------------------------------------ formats et textes dans les deux langues
  const fr = (v, n) => new Intl.NumberFormat("fr-FR", { minimumFractionDigits: n, maximumFractionDigits: n }).format(v).replace(/\u202f/g, "\u00a0");
  const en = (v, n) => new Intl.NumberFormat("en-US", { minimumFractionDigits: n, maximumFractionDigits: n }).format(v);
  // Chaque format rend [français, anglais]
  const entier = (v) => [fr(v, 0), en(v, 0)];
  const dec2 = (v) => [fr(v, 2), en(v, 2)];
  const million = (v) => [fr(v / 1e6, 2) + "\u00a0M", en(v / 1e6, 2) + "M"];
  const pct = (v) => [fr(v * 100, 2) + "\u00a0%", en(v * 100, 2) + "%"];
  const TR = {
    "Moins de 100 k": "Under 100k", "100 à 150 k": "100k to 150k", "150 à 200 k": "150k to 200k", "200 à 300 k": "200k to 300k", "300 k et plus": "300k and above",
    "Enregistrement de paie": "Payroll record", "Département": "Department", "Paie, effectifs, investigation": "Pay, staffing, investigation", "Synthèse et qualité": "Overview and quality",
    "Analyse": "Analysis", "Dashboard": "Dashboard", "Datasets": "Datasets", "Propriétaire": "Owner", "Non": "No", "Restreint": "Restricted", "Interne": "Internal",
    "Identifiant salarié conservé en texte": "Employee ID stored as text", "Nom du salarié": "Employee name", "Genre déclaré dans la source": "Gender reported in the source",
    "Date de naissance au format AAAA-MM-JJ": "Date of birth (YYYY-MM-DD)", "Âge fourni à la date de référence à confirmer": "Reported age, reference date to be confirmed",
    "Date d’entrée au format AAAA-MM-JJ": "Hire date (YYYY-MM-DD)", "Ancienneté en mois": "Tenure in months", "Montant brut avant déductions": "Gross pay before deductions",
    "Montant net enregistré": "Recorded net pay", "Déductions appliquées au brut": "Deductions from gross pay", "Pourcentage fourni par la source": "Percentage from the source",
    "Intitulé du poste": "Job title", "Département de rattachement": "Department",
    "Catalogue, SQL et gouvernance": "Catalog, SQL and governance", "Site et captures": "Site and screenshots", "Glue et dépendances": "Glue and lineage", "QuickSight SPICE": "QuickSight SPICE", "Sécurité de publication": "Publication security",
  };
  const traduire = (t) => (typeof t === "string" && TR[t]) || t;
  const mot = (t) => b(echap(t), echap(traduire(t)));
  // Un couple [fr, en] ou un texte commun aux deux langues
  const couple = (t) => (Array.isArray(t) ? t : [t, t]);
  const bi = (t) => b(...couple(t));

  // ------------------------------------------------------------ composants
  function kpi({ titre, valeur, repere = "", legende = "", style = "" }) {
    return `<div class="kpi ${style}">
      <p class="kpi__titre">${bi(titre)}</p>
      <div class="kpi__ligne"><span class="kpi__valeur">${bi(valeur)}</span>${repere ? `<span class="kpi__repere">${bi(repere)}</span>` : ""}</div>
      ${legende ? `<p class="kpi__legende">${bi(legende)}</p>` : ""}
    </div>`;
  }
  function barresH(id, points, format, choix) {
    const max = Math.max(...points.map((p) => p.valeur)) || 1;
    const larg = Math.min(15, Math.max(...points.flatMap((p) => couple(p.libelle).map((t) => t.length))) * 0.55 + 1);
    document.getElementById(id).innerHTML = `<div class="barres-h" style="--larg-lib:${larg}em">${points.map((p) => {
      const estompe = choix && choix.size && !choix.has(p.index) ? " estompe" : "";
      const nom = couple(p.libelle), val = format(p.valeur);
      const contenu = `<span class="barre-h__libelle">${b(...nom.map(echap))}</span>
        <span class="barre-h__piste"><span class="barre-h__barre${estompe}"
          style="width:${(p.valeur / max) * 70}%;background:${p.couleur}"></span><span class="barre-h__valeur">${bi(val)}</span></span>`;
      return choix
        ? `<button type="button" class="barre-h cliquable" data-index="${p.index}" aria-pressed="${choix.has(p.index)}"
             ${attr("aria-label", `${nom[0]} : ${val[0]}. Filtrer sur ce département`, `${nom[1]}: ${val[1]}. Filter on this department`)}>${contenu}</button>`
        : `<div class="barre-h">${contenu}</div>`;
    }).join("")}</div>`;
  }
  function tableau(id, entetes, lignes) {
    document.getElementById(id).innerHTML = `<thead><tr>${entetes.map(([t, c = ""]) => `<th scope="col" class="${c}">${bi(t)}</th>`).join("")}</tr></thead>
      <tbody>${lignes.map((l) => `<tr>${l.map((v, i) => `<td class="${entetes[i][1] || ""}">${v}</td>`).join("")}</tr>`).join("")
        || `<tr><td colspan="${entetes.length}">${b("Aucun champ ne contient ce texte. Vérifiez la saisie ou effacez la recherche.", "No field contains this text. Check the spelling or clear the search.")}</td></tr>`}</tbody>`;
  }

  // ------------------------------------------------------------ 1. Synthèse
  const selection = new Set();
  function synthese() {
    const choisis = D.departements.filter((_, i) => selection.has(i));
    const tout = choisis.length === 0;
    const somme = (cle) => (tout ? T[cle] : choisis.reduce((t, d) => t + d[cle === "lignes" ? "effectif" : cle], 0));
    const lignes = somme("lignes"), brut = somme("brut");
    $("#kpis-synthese").innerHTML = [
      kpi({ titre: ["Masse salariale brute", "Gross payroll"], valeur: million(brut), repere: tout ? ["UM", "CU"] : pct(brut / T.brut),
        legende: tout ? ["unités monétaires, devise non précisée", "currency units, currency unspecified"] : ["de la masse brute totale", "of total gross payroll"] }),
      kpi({ titre: ["Lignes contrôlées", "Records checked"], valeur: entier(lignes), repere: tout ? [`${T.departements} départements`, `${T.departements} departments`] : pct(lignes / T.lignes),
        legende: tout ? ["une ligne par enregistrement de paie", "one row per payroll record"] : [`des ${entier(T.lignes)[0]} lignes`, `of ${entier(T.lignes)[1]} records`] }),
      kpi({ titre: ["Conformité", "Pass rate"], valeur: pct(T.conformes / T.lignes), repere: ["cible 99\u00a0%", "target 99%"],
        legende: ["règles DQ01 à DQ05, sur ce lot", "rules DQ01 to DQ05, on this batch"], style: "kpi--repere" }),
      kpi({ titre: ["Écarts à corriger", "Differences to fix"], valeur: entier(T.ecarts_absolus), repere: ["UM", "CU"],
        legende: ["somme des écarts absolus (DQ05)", "sum of absolute differences (DQ05)"], style: "kpi--repere" }),
    ].join("");
    const noms = echap(choisis.map((d) => d.nom).join(", ")), part = pct(brut / T.brut), um = entier(brut), nl = entier(lignes), tl = entier(T.lignes);
    $("#bandeau-synthese").innerHTML = tout
      ? b(`${T.pareto_80} départements sur ${T.departements} concentrent 80\u00a0% de la masse brute. Aucune anomalie sur les ${tl[0]} lignes de ce lot fictif.`,
        `${T.pareto_80} of ${T.departements} departments account for 80% of gross payroll. No exceptions in the ${tl[1]} records of this fictional batch.`)
      : b(`${noms} : ${part[0]} de la masse brute, soit ${um[0]} UM pour ${nl[0]} lignes.`, `${noms}: ${part[1]} of gross payroll, or ${um[1]} CU across ${nl[1]} records.`);
    $("#st-departements").innerHTML = b(`Cliquez sur un département pour recalculer les indicateurs. Masse brute des ${D.departements.length} premiers sur ${T.departements}, en millions d'UM`,
      `Click a department to recalculate the metrics. Gross payroll of the top ${D.departements.length} out of ${T.departements}, in millions of CU`);
    barresH("g-departements", D.departements.map((d, index) => ({ libelle: d.nom, index, valeur: d.brut, couleur: index ? C.clair : C.accent })), million, selection);
    barresH("g-net", [[["Brut", "Gross pay"], "brut", C.accent], [["Déductions", "Deductions"], "deductions", C.violet], [["Net", "Net pay"], "net", C.repere]]
      .map(([libelle, cle, couleur]) => ({ libelle, valeur: somme(cle), couleur })), entier);
    $("#liste-selection").innerHTML = [...selection].map((i) => { const n = D.departements[i].nom;
      return `<li class="puce">${b(`Département : ${echap(n)}`, `Department: ${echap(n)}`)}
      <button type="button" data-retirer="${i}" ${attr("aria-label", `Retirer ${n}`, `Remove ${n}`)}>×</button></li>`; }).join("");
    $("#barre-selection").hidden = tout || pageOuverte !== "synthese";
  }
  function basculer(i) { selection.has(i) ? selection.delete(i) : selection.add(i); synthese(); }
  $("#g-departements").addEventListener("click", (e) => {
    const x = e.target.closest("[data-index]");
    if (!x) return;
    basculer(Number(x.dataset.index));
    $(`#g-departements [data-index="${x.dataset.index}"]`).focus({ preventScroll: true });
  });
  $("#liste-selection").addEventListener("click", (e) => {
    const x = e.target.closest("[data-retirer]");
    if (x) basculer(Number(x.dataset.retirer));
  });
  $("#tout-effacer").addEventListener("click", () => { selection.clear(); synthese(); });

  $("#leviers").innerHTML = [
    [["Direction RH", "HR management"], ["Quels départements examiner en priorité ?", "Which departments should be reviewed first?"],
      ["volume d'anomalies, taux de conformité et montant des écarts", "number of exceptions, pass rate and amount of differences"]],
    [["Gestionnaire de paie", "Payroll officer"], ["Quelle donnée faut-il corriger ?", "Which data needs correcting?"],
      ["code de contrôle, net attendu, net enregistré et fichier source", "check code, expected net pay, recorded net pay and source file"]],
    [["Référent BI", "BI lead"], ["Peut-on diffuser les chiffres ?", "Can the figures be released?"],
      ["volumes rapprochés de la source et accès vérifiés", "volumes reconciled with the source and access rights verified"]],
  ].map(([qui, question, preuve]) => `<article class="carte levier"><h3>${bi(qui)}</h3>
    <p class="levier__constat">${bi(question)}</p><p class="levier__action">${b(`<strong>Preuve :</strong> ${preuve[0]}`, `<strong>Evidence:</strong> ${preuve[1]}`)}</p></article>`).join("");

  // ------------------------------------------------------------ 2. Captures
  // Même fichier et mêmes dimensions dans docs/dashboard (français) et docs/dashboard/en (anglais)
  const ECRANS = [
    ["01-executive-overview", ["Vue d'ensemble", "Executive overview"], 2953, 2654,
      ["Où se concentre la masse salariale ? 51 départements sur 154 portent 80\u00a0% du brut, et aucun n'a d'anomalie.",
        "Where is payroll concentrated? 51 of 154 departments carry 80% of gross pay, and none has an exception."]],
    ["02-payroll-analytics", ["Structure de la paie", "Payroll breakdown"], 2955, 3310,
      ["Comment passe-t-on du brut au net ? 316,84 M de brut, 96,18 M de déductions, 220,66 M de net.",
        "How do we get from gross to net? 316.84M gross, 96.18M deductions, 220.66M net."]],
    ["03-workforce-analytics", ["Profil des effectifs", "Workforce profile"], 2953, 3128,
      ["Qui compose les équipes ? 1\u00a0215 des 1\u00a0802 collaborateurs ont entre 25 et 34 ans.",
        "Who makes up the teams? 1,215 of the 1,802 employees are aged 25 to 34."]],
    ["04-data-quality", ["Qualité des données", "Data quality"], 2953, 3400,
      ["Peut-on se fier aux chiffres ? Cinq règles contrôlent chaque ligne. Sur ce lot fictif, les 1\u00a0802 lignes sont conformes.",
        "Can the figures be trusted? Five rules check every row. In this fictional batch, all 1,802 records pass."]],
    ["05-investigation", ["Investigation des anomalies", "Payroll exceptions"], 2953, 1800,
      ["Quel dossier faut-il corriger ? La liste est vide ici, car aucune ligne n'est en anomalie.",
        "Which case needs correcting? The list is empty here because no record failed a check."]],
    ["06-governance", ["Gouvernance et traçabilité", "Governance and data lineage"], 2953, 2920,
      ["D'où viennent les chiffres ? Le chemin de la donnée, les règles, les 13 champs et les accès ouverts.",
        "Where do the figures come from? The data flow, the rules, the 13 fields and the access rights."]],
  ].map(([fichier, nom, l, h, legende], i) => ({ fichier, nom, l, h, legende, titre: nom.map((n) => `${i + 1}. ${n}`) }));
  // Les deux vignettes sont superposées : la bascule est immédiate et la case ne change pas de taille
  const vignette = (e, lg, bande) => `<img lang="${lg}" src="img/captures/${lg === "en" ? "en/" : ""}${e.fichier}.webp" width="${e.l}" height="${e.h}" decoding="async"${bande ? "" : ' loading="lazy"'}
      alt="${bande ? "" : lg === "en" ? `${e.nom[1]} screen of the QuickSight dashboard` : `Écran ${e.nom[0]} du tableau de bord QuickSight`}">`;
  const figure = (e, i, bande) => `<figure class="capture">
    <button type="button" class="capture__ouvrir" data-ecran="${i}" ${attr("aria-label", `Agrandir l'écran ${e.nom[0]}`, `Enlarge the ${e.nom[1]} screen`)}>
      <span class="bi">${vignette(e, "fr", bande)}${vignette(e, "en", bande)}</span></button>
    <figcaption>${bande ? bi(e.titre) : `<h3>${bi(e.titre)}</h3><p>${bi(e.legende)}</p>`}</figcaption></figure>`;
  $("#bande").innerHTML = ECRANS.map((e, i) => figure(e, i, true)).join("");
  $("#galerie").innerHTML = ECRANS.map((e, i) => figure(e, i, false)).join("");

  const vue = $("#visionneuse"), zone = $("#v-zone");
  let courant = 0;
  function zoomer(actif) {
    zone.classList.toggle("zoom", actif);
    $("#v-zoom").setAttribute("aria-pressed", String(actif));
  }
  const plein = (e, lg) => `docs/dashboard/${lg === "en" ? "en/" : ""}${e.fichier}.png`;
  function afficherImage() {
    const e = ECRANS[courant], lg = window.LANGUE.code, img = $("#v-image");
    img.src = plein(e, lg);
    img.width = e.l; img.height = e.h;
    img.alt = lg === "en" ? `${e.nom[1]} screen of the QuickSight dashboard, full resolution` : `Écran ${e.nom[0]} du tableau de bord QuickSight, en pleine résolution`;
  }
  function montrer(i) {
    courant = (i + ECRANS.length) % ECRANS.length;
    const e = ECRANS[courant];
    afficherImage();
    new Image().src = plein(e, window.LANGUE.code === "en" ? "fr" : "en"); // l'autre langue est prête avant le clic
    $("#visionneuse-titre").innerHTML = b(`${e.titre[0]} (${courant + 1} sur ${ECRANS.length})`, `${e.titre[1]} (${courant + 1} of ${ECRANS.length})`);
    $("#visionneuse-legende").innerHTML = bi(e.legende);
    zoomer(false);
    zone.scrollTo(0, 0);
  }
  document.addEventListener("click", (e) => {
    const x = e.target.closest("[data-ecran]");
    if (x) { montrer(Number(x.dataset.ecran)); vue.showModal(); }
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
    DQ01: [["Trois montants absents", "All three amounts missing"], ["Brut, déductions et net sont vides", "Gross pay, deductions and net pay are empty"]],
    DQ02: [["Brut manquant", "Gross pay missing"], ["Le brut est vide", "Gross pay is empty"]],
    DQ03: [["Déduction manquante", "Deduction missing"], ["Les déductions sont vides", "Deductions are empty"]],
    DQ04: [["Net manquant", "Net pay missing"], ["Le net est vide", "Net pay is empty"]],
    DQ05: [["Écart de paie", "Pay discrepancy"], ["Brut − déductions − net dépasse 0,01 UM, en plus ou en moins", "Gross − deductions − net is off by more than 0.01 CU, either way"]],
    OK: [["Conforme", "Compliant"], ["Aucune règle ne s'applique", "No rule applies"]],
  };
  // Montants en centimes, comme les DECIMAL(18,2) de la vue SQL
  function controler(brut, deduction, net) {
    const [g, d, n] = [brut, deduction, net].map((v) => (v === null ? null : Math.round(v * 100)));
    if (g === null && d === null && n === null) return { code: "DQ01" };
    if (g === null) return { code: "DQ02" };
    if (d === null) return { code: "DQ03" };
    if (n === null) return { code: "DQ04" };
    const ecart = g - d - n;
    return { code: Math.abs(ecart) > 1 ? "DQ05" : "OK", attendu: (g - d) / 100, ecart: ecart / 100 };
  }
  const CHAMPS = ["#e-brut", "#e-deduction", "#e-net"].map($);
  const lire = (c) => {
    let t = c.value.replace(/[\s\u00a0\u202f]/g, "");
    // 1,250.50 en anglais, 1250,50 en français
    t = window.LANGUE.code === "en" && /^-?\d{1,3}(,\d{3})+(\.\d+)?$/.test(t) ? t.replace(/,/g, "") : t.replace(",", ".");
    return t === "" ? null : /^-?\d+(\.\d+)?$/.test(t) ? Number(t) : NaN;
  };
  function essayer() {
    const v = CHAMPS.map(lire);
    const zoneV = $("#verdict");
    const faux = v.findIndex(Number.isNaN);
    CHAMPS.forEach((c, i) => c.setAttribute("aria-invalid", String(Number.isNaN(v[i]))));
    if (faux >= 0) {
      zoneV.className = "verdict verdict--alerte";
      zoneV.innerHTML = b("<strong>Montant illisible</strong>Saisissez un nombre, par exemple 1250,50.", "<strong>Unreadable amount</strong>Enter a number, for example 1250.50.");
      afficherRegles(null);
      return;
    }
    const r = controler(...v);
    zoneV.className = "verdict" + (r.code === "OK" ? "" : " verdict--alerte");
    const titre = r.code === "OK" ? ["Ligne conforme", "Compliant row"]
      : [`${r.code} : ${REGLES[r.code][0][0].toLowerCase()}`, `${r.code}: ${REGLES[r.code][0][1].toLowerCase()}`];
    const detail = r.attendu === undefined ? ["Un montant manque : l'écart ne peut pas être calculé.", "An amount is missing: the difference cannot be calculated."]
      : [`Net attendu ${dec2(r.attendu)[0]}, écart ${dec2(r.ecart)[0]}. La tolérance est de 0,01.`, `Expected net pay ${dec2(r.attendu)[1]}, difference ${dec2(r.ecart)[1]}. The tolerance is 0.01.`];
    zoneV.innerHTML = b(...[0, 1].map((k) => `<strong>${titre[k]}</strong>${detail[k]}`));
    afficherRegles(r.code);
  }
  function afficherRegles(code) {
    const codes = Object.keys(REGLES), rang = codes.indexOf(code);
    $("#regles").innerHTML = codes.map((c, i) => `<li class="${i < rang ? "passee" : c === code ? (c === "OK" ? "retenue--ok" : "retenue") : ""}">
      <strong>${c}</strong><span><strong>${bi(REGLES[c][0])}</strong>${bi(REGLES[c][1])}</span></li>`).join("");
  }
  CHAMPS.forEach((c) => c.addEventListener("input", essayer));
  const saisie = (v) => (v === null ? "" : window.LANGUE.code === "en" ? String(v) : String(v).replace(".", ","));
  // À la bascule, les montants saisis suivent l'écriture de la langue
  document.addEventListener("langue", (e) => {
    CHAMPS.forEach((c) => {
      const t = c.value.replace(/[\s\u00a0\u202f]/g, "");
      const v = e.detail === "en" ? t.replace(",", ".") : t.replace(/,/g, "").replace(".", ",");
      if (/^-?\d+([.,]\d+)?$/.test(v)) c.value = v;
    });
    essayer();
    if (vue.open) afficherImage();
  });
  // Un rechargement peut restaurer un montant écrit dans l'autre langue
  CHAMPS[2].value = window.LANGUE.code === "en" ? "79.98" : "79,98";
  $("#exemples").innerHTML = [[["Écart de 0,02", "Off by 0.02"], 4], [["Écart de 0,01", "Off by 0.01"], 5], [["Ligne juste", "Correct row"], 6], [["Brut absent", "No gross pay"], 1], [["Tout absent", "All missing"], 0]]
    .map(([t, i]) => `<button type="button" class="bouton-secondaire" data-exemple="${i}">${bi(t)}</button>`).join("");
  $("#exemples").addEventListener("click", (e) => {
    const x = e.target.closest("[data-exemple]");
    if (!x) return;
    D.jeu_test[Number(x.dataset.exemple)].slice(0, 3).forEach((v, i) => { CHAMPS[i].value = saisie(v); });
    essayer();
  });

  const lignesT = entier(T.lignes), conformesT = entier(T.conformes);
  $("#kpis-controles").innerHTML = [
    kpi({ titre: ["Règles appliquées à chaque ligne", "Rules applied to every row"], valeur: "5", legende: ["quatre de complétude, une de cohérence", "four for completeness, one for consistency"] }),
    kpi({ titre: ["Lignes classées", "Records classified"], valeur: entier(T.conformes + T.anomalies), repere: [`sur ${lignesT[0]}`, `of ${lignesT[1]}`],
      legende: [`${conformesT[0]} conformes, ${T.anomalies} anomalie`, `${conformesT[1]} compliant, ${T.anomalies} exceptions`], style: "kpi--repere" }),
    kpi({ titre: ["Tolérance d'arrondi", "Rounding tolerance"], valeur: ["0,01", "0.01"], repere: ["UM", "CU"], legende: ["un écart de 0,02 déclenche DQ05", "a difference of 0.02 triggers DQ05"], style: "kpi--repere" }),
  ].join("");
  const jeu = D.jeu_test.map(([g, d, n, attendu]) => ({ g, d, n, attendu, calcule: controler(g, d, n).code }));
  const montant = (v) => (v === null ? b("vide", "empty") : bi(dec2(v)));
  tableau("t-jeu", [[["Brut", "Gross"], "num"], [["Déductions", "Deductions"], "num"], [["Net", "Net"], "num"], [["Code attendu", "Expected code"]], [["Code calculé", "Computed code"]]],
    jeu.map((l) => [montant(l.g), montant(l.d), montant(l.n), l.attendu,
      `<span class="${l.calcule === l.attendu ? "conforme" : "alerte"}">${l.calcule}</span>`]));
  const ok = (l) => l.filter((x) => x.calcule === "OK").length / l.length;
  // Répartition de tests/test_lab.py : six lignes dans le département A, la dernière sans département
  barresH("g-taux", [
    { libelle: ["Lignes conformes / lignes contrôlées", "Compliant rows / checked rows"], valeur: ok(jeu), couleur: C.repere },
    { libelle: ["Moyenne simple des taux", "Simple average of rates"], valeur: (ok(jeu.slice(0, 6)) + ok(jeu.slice(6))) / 2, couleur: C.violet },
  ], pct);
  barresH("g-compense", [
    { libelle: ["Écart total", "Total difference"], valeur: 0, couleur: C.violet },
    { libelle: ["Cumul des écarts absolus", "Sum of absolute differences"], valeur: 40, couleur: C.repere },
  ], entier);

  // ------------------------------------------------------------ 4. Gouvernance
  const restreints = D.champs.filter((c) => c[2] === "Restreint").length;
  const nbTests = D.suites.reduce((t, s) => t + s[1], 0);
  $("#kpis-gouvernance").innerHTML = [
    kpi({ titre: ["Champs documentés", "Documented fields"], valeur: `${D.champs.length} / 13`, legende: ["chacun avec une définition et une classification", "each with a definition and a classification"] }),
    kpi({ titre: ["Champs restreints", "Restricted fields"], valeur: entier(restreints), legende: [`et ${D.champs.length - restreints} champs internes`, `and ${D.champs.length - restreints} internal fields`] }),
    kpi({ titre: ["Dernier chargement SPICE", "Last SPICE refresh"], valeur: ["31/12/2026", "31 Dec 2026"], repere: "15:48 UTC", legende: ["données figées pour cette version web", "data frozen for this web version"], style: "kpi--repere kpi--date" }),
    kpi({ titre: ["Tests hors ligne", "Offline tests"], valeur: entier(nbTests), legende: [`répartis en ${D.suites.length} suites`, `across ${D.suites.length} suites`], style: "kpi--repere" }),
  ].join("");
  tableau("t-datasets", [[["Vue Athena", "Athena view"]], [["Jeu SPICE", "SPICE dataset"]], [["Une ligne par", "One row per"]], [["Lignes chargées", "Rows loaded"], "num"], [["Usage", "Usage"]]],
    D.datasets.map((d) => [echap(d.vue), echap(d.dataset), mot(d.grain), bi(entier(d.lignes)), mot(d.usage)]));
  tableau("t-acces", [[["Ressource", "Resource"]], [["Personnes", "Users"], "num"], [["Rôle", "Role"]], [["Accès public", "Public access"]]], D.habilitations.map((l) => l.map(mot)));
  tableau("t-tests", [["Suite"], ["Tests", "num"]], D.suites.map(([n, t]) => [mot(n), entier(t)[0]]).concat([["<strong>Total</strong>", `<strong>${nbTests}</strong>`]]));
  function champs() {
    const q = $("#recherche").value.trim().toLowerCase();
    const l = D.champs.filter((c) => c.concat(c.map(traduire)).join(" ").toLowerCase().includes(q));
    $("#compte-champs").innerHTML = b(`${l.length} champs affichés sur ${D.champs.length} · dictionnaire versionné dans le dépôt`, `${l.length} of ${D.champs.length} fields shown · dictionary versioned in the repository`);
    tableau("t-champs", [[["Champ", "Field"]], [["Définition", "Definition"], "large"], ["Type"], ["Classification"]],
      l.map(([n, t, c, d]) => [`<strong>${echap(n)}</strong>`, mot(d), echap(t), mot(c)]));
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
  barresH("g-tranches", D.tranches_brut.map(([t, valeur]) => ({ libelle: [t, traduire(t)], valeur, couleur: C.repere })), entier);
  essayer();
  champs();
  ouvrirPage(location.hash.slice(1));
  synthese();
})();
