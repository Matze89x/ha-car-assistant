// Vehicle form: the second energy depends on the first. Choosing another first energy takes the choice of the second one back - nothing is preselected, not even "none",
// so the second one has to be chosen again; the options that the first does not allow are hidden by the style sheet (.for-<first> on every option of the second,
// entities.SECOND_OF). The server checks the combination again (and that both were chosen). A locked car has disabled tiles: nothing here touches them.
(function () {
  document.addEventListener("change", function (e) {
    var t = e.target;
    if (!t || t.name !== "fuel_type" || t.disabled) { return; }
    document.querySelectorAll('input[name="fuel2_type"]:checked').forEach(function (i) {
      if (!i.disabled) { i.checked = false; }
    });
  });
})();
