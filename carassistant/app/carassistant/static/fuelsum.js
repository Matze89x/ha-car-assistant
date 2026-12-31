// Only the fuel page loads this (templates/fuel_page.html).
// A fill-up (or a charge) has three numbers that belong together: amount x price = total. Two are given, the third is empty: it is worked out at once and
// framed like a value a photo filled in. What a person typed is never written over, and a worked-out number goes again when one of its two is taken away.
(function () {
  const NAMES = ["amount", "price_per_unit", "price_total"];
  const number = (field) => {
    let text = field.value.trim();
    if (field.name === "price_total" && /^[1-9]\d{0,2}([.,'\s]\d{3})+([.,]\d{1,2})?$/.test(text)) {  // thousands, as the server reads an amount of money
      text = text.replace(/[.,'\s](?=\d{3}(\D|$))/g, "");
    }
    return /^\d*[.,]?\d+[.,]?$/.test(text) ? Number(text.replace(",", ".")) : NaN;
  };
  const unmark = (field) => { delete field.dataset.calc; field.classList.remove("scan-hit"); };
  const fill = (form, typed) => {
    const fields = NAMES.map((n) => form.elements[n]);
    if (fields.some((f) => !f)) return;
    if (typed && typed.dataset.calc) unmark(typed);  // typed over: theirs now
    const target = fields.find((f) => f.dataset.calc) || fields.find((f) => f !== typed && !f.value.trim());
    if (!target || target === typed) return;
    const [amount, price, total] = fields.map((f) => (f === target ? null : number(f)));
    let value = NaN;
    if (target.name === "amount" && price > 0 && total > 0) value = total / price;
    if (target.name === "price_per_unit" && amount > 0 && total > 0) value = total / amount;
    if (target.name === "price_total" && amount > 0 && price > 0) value = amount * price;
    if (!Number.isFinite(value) || value <= 0) {
      if (target.dataset.calc) { target.value = ""; unmark(target); }
      return;
    }
    if (!typed && target.value.trim() && Math.abs(number(target) - value) <= (target.name === "price_total" ? 0.005 * price + 0.0005 * amount + 0.01 : 0.001 * value + 0.001)) return;
    target.value = value.toFixed(target.name === "price_per_unit" ? 3 : 2).replace(".", form.getAttribute("data-dec") || ".");
    target.dataset.calc = "1";
    target.classList.add("scan-hit");
  };
  document.addEventListener("input", (e) => {
    const field = e.target;
    if (field && field.form && field.form.classList.contains("fuel-form") && NAMES.includes(field.name)) fill(field.form, field);
  });
  document.querySelectorAll("form.fuel-form[data-calc-sent]").forEach((form) => {  // back after a refused save: still worked out
    const field = NAMES.includes(form.dataset.calcSent) && form.elements[form.dataset.calcSent];
    if (field) { field.dataset.calc = "1"; field.classList.add("scan-hit"); }
  });
  document.addEventListener("submit", (e) => {
    const form = e.target;
    if (!form.classList || !form.classList.contains("fuel-form")) return;
    let note = form.querySelector('input[name="calc"]');
    if (!note) { note = form.appendChild(document.createElement("input")); note.type = "hidden"; note.name = "calc"; }
    const field = NAMES.map((n) => form.elements[n]).find((f) => f && f.dataset.calc);
    note.value = field ? field.name : "";
  });
  document.addEventListener("ca:filled", (e) => { if (e.target.classList.contains("fuel-form")) fill(e.target, null); });  // a photo was read (receipt.js)
})();
