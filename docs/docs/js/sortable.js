// SPDX-License-Identifier: MIT
// Click-to-sort for tables with class "sortable" (numbers sort numerically).
document.addEventListener('DOMContentLoaded', function () {
  document.querySelectorAll('table.sortable').forEach(function (t) {
    var dir = 1, last = -1;
    t.tHead.addEventListener('click', function (e) {
      var th = e.target.closest('th'); if (!th) return;
      var i = Array.prototype.indexOf.call(th.parentNode.children, th);
      dir = i === last ? -dir : 1; last = i;
      var rows = Array.prototype.slice.call(t.tBodies[0].rows);
      rows.sort(function (x, y) {
        var a = x.cells[i].textContent, b = y.cells[i].textContent, na = parseFloat(a), nb = parseFloat(b);
        return dir * (isNaN(na) || isNaN(nb) ? a.localeCompare(b) : na - nb);
      });
      rows.forEach(function (r) { t.tBodies[0].appendChild(r); });
    });
  });
});
