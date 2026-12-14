(function () {
  var data = JSON.parse(document.getElementById("chart-data").textContent);
  var css = getComputedStyle(document.documentElement);
  var v = function (n) { return css.getPropertyValue(n).trim() || "#888"; };
  var ink = v("--ink"), line = v("--line");
  Chart.defaults.color = ink;
  Chart.defaults.borderColor = line;
  Chart.defaults.font.family = "system-ui, sans-serif";

  function order(obj, keys) {
    var out = keys.filter(function (k) { return k in obj; });
    Object.keys(obj).forEach(function (k) { if (out.indexOf(k) < 0) out.push(k); });
    return out;
  }
  function bar(id, obj, keys, colors) {
    var labels = order(obj, keys);
    new Chart(document.getElementById(id), {
      type: "bar",
      data: { labels: labels, datasets: [{
        data: labels.map(function (k) { return obj[k]; }),
        backgroundColor: labels.map(function (k, i) { return colors[k] || colors._default[i % colors._default.length]; })
      }] },
      options: { plugins: { legend: { display: false } },
                 scales: { y: { beginAtZero: true, ticks: { precision: 0 } } } }
    });
  }
  var sev = { high: v("--high"), medium: v("--med"), low: v("--low") };
  sev._default = [v("--accent")];
  bar("c-sev", data.severity, ["high", "medium", "low"], sev);
  bar("c-cat", data.category, [], { _default: [v("--accent"), v("--med"), v("--high"), v("--low")] });
  bar("c-status", data.status, ["new", "investigating", "resolved"],
      { new: v("--high"), investigating: v("--med"), resolved: v("--low"), _default: [v("--accent")] });

  var t = data.timeline;
  new Chart(document.getElementById("c-time"), {
    type: "line",
    data: { labels: t.labels, datasets: [
      { label: "Events", data: t.events, borderColor: v("--accent"), tension: 0.25 },
      { label: "Events with alerts", data: t.alerts, borderColor: v("--high"), tension: 0.25 }
    ] },
    options: { scales: { y: { beginAtZero: true, ticks: { precision: 0 } } } }
  });
})();
