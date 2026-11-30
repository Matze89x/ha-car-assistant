// Vehicle form: the second energy depends on the first. Choosing another first energy puts the second one back to "none"; the options that the first does not allow
// are hidden by the style sheet (.for-<first> on every option of the second, entities.SECOND_OF). The server checks the combination again.
(function () {
  document.addEventListener("change", function (e) {
    var t = e.target;
    if (!t || t.name !== "fuel_type") { return; }
    var none = document.querySelector('input[name="fuel2_type"][value=""]');
    if (none) { none.checked = true; none.dispatchEvent(new Event("change", { bubbles: true })); }
  });
})();
