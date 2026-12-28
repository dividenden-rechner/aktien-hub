/* Szenarien für das Dividendenwachstum einer Einzelaktie (Schnellrechner und Dividenden-Rechner auf der Startseite).
   Eingabe: Eintrag aus assets/schnellsuche.json (g = 5 Jahre, g1 = 1 Jahr, g10 = 10 Jahre, in Prozent).
   Ein negatives Wachstum wird nie fortgeschrieben: Eine Kürzung ist meist ein Einzelereignis (Abspaltung, Krise),
   deshalb sinkt die Dividende in keinem Szenario unter den heutigen Wert. */
(function (root) {
  function pos(x) { return typeof x === "number" && x > 0 ? x : null; }
  function r1(x) { return Math.round(x * 10) / 10; }
  function szenarien(f) {
    if (!f || (f.g == null && f.g1 == null && f.g10 == null)) return null;
    var g1 = f.g1, g5 = f.g, g10 = f.g10;
    var gekuerzt = typeof g1 === "number" && g1 < 0;
    var historie = gekuerzt || (typeof g5 === "number" && g5 < 0) || (typeof g10 === "number" && g10 < 0);
    var basis = pos(g5) || pos(g10) || 0;
    var mit = gekuerzt ? 0 : Math.min(basis, 12);
    var opt = gekuerzt ? Math.min(basis, 12) : Math.min(Math.max(pos(g1) || 0, pos(g5) || 0, pos(g10) || 0, mit), 15);
    var pes = historie ? 0 : r1(mit / 2);
    var hinweis = "";
    if (gekuerzt) hinweis = "Die Dividende wurde zuletzt gekürzt (1 Jahr: " + String(r1(g1)).replace(".", ",") + " %). Ein Rückgang wird nicht fortgeschrieben: Mittel rechnet mit gleichbleibender Dividende, optimistisch mit dem früheren Wachstum.";
    else if (historie) hinweis = "In den letzten fünf oder zehn Jahren gab es Kürzungen. Ein Rückgang wird nicht fortgeschrieben, pessimistisch rechnet mit gleichbleibender Dividende.";
    return { opt: r1(opt), mit: r1(mit), pes: r1(pes), hinweis: hinweis };
  }
  root.HubSzen = { fuer: szenarien };

  /* Steuer auf die Jahresdividende (deutscher Steuersitz).
     Quellensteuer wird im Ausland sofort einbehalten, der Sparer-Pauschbetrag wirkt nur auf die deutsche Steuer.
     Angerechnet wird die ausländische Steuer bis höchstens 15 % der Dividende und höchstens bis zur deutschen Steuer. */
  var DE_SATZ = 0.26375;
  function steuer(brutto, satz, freibetrag, quelle) {
    var t = satz || 0, f = Math.max(0, freibetrag || 0), q = Math.max(0, quelle || 0);
    if (!(brutto > 0) || Math.abs(t - DE_SATZ) > 0.0001 || (!f && !q)) return { netto: brutto - brutto * t, steuer: brutto * t };
    var quellen = brutto * q, anr = Math.min(q, 0.15) * brutto;
    var de = Math.max(0, Math.max(0, brutto - f) * t - anr);
    return { netto: brutto - quellen - de, steuer: quellen + de };
  }
  /* Quellensteuer, die das Land bei Dividenden an deutsche Anleger üblicherweise einbehält (in %) */
  var QST = { DE: 0, US: 15, GB: 0, HK: 0, SG: 0, NL: 15, CH: 35, FR: 12.8, JP: 15.315, CA: 15, ES: 19, IT: 26, SE: 30, DK: 27, NO: 25, BE: 30, AT: 27.5, FI: 35, IE: 25 };
  root.HubSteuer = { netto: steuer, quellensteuer: function (land) { return land && QST.hasOwnProperty(land) ? QST[land] : null; } };
})(window);
