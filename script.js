document.addEventListener("DOMContentLoaded", function () {

  let eventsData = [];

  var today = new Date();
  var yr = today.getFullYear();
  var mo = today.getMonth();

  var MONTHS = ['January', 'February', 'March', 'April', 'May', 'June',
    'July', 'August', 'September', 'October', 'November', 'December'];
  var DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];

  // 🔥 Fetch events from Flask
  fetch("/api/events")
    .then(res => res.json())
    .then(data => {
      eventsData = data.events;
      render(); // only render AFTER data loads
    });

  function render() {
    document.getElementById('label').textContent = MONTHS[mo] + ' ' + yr;

    var grid = document.getElementById('grid');
    grid.innerHTML = '';

    // Day labels
    for (var i = 0; i < 7; i++) {
      var lbl = document.createElement('div');
      lbl.className = 'day-label';
      lbl.textContent = DAYS[i];
      grid.appendChild(lbl);
    }

    var firstDay = new Date(yr, mo, 1).getDay();
    var totalDays = new Date(yr, mo + 1, 0).getDate();

    // Empty cells
    for (var e = 0; e < firstDay; e++) {
      var empty = document.createElement('div');
      empty.className = 'day empty';
      grid.appendChild(empty);
    }

    // Actual days
    for (var d = 1; d <= totalDays; d++) {
      var cell = document.createElement('div');
      cell.className = 'day';

      var isToday = d === today.getDate()
        && mo === today.getMonth()
        && yr === today.getFullYear();

      if (isToday) cell.classList.add('today');

      let dateStr = `${yr}-${String(mo + 1).padStart(2, '0')}-${String(d).padStart(2, '0')}`;

      // Day number
      cell.innerHTML = `<div>${d}</div>`;

      let dayEvents = eventsData.filter(e => e.date === dateStr);

      dayEvents.forEach(ev => {
        let evDiv = document.createElement("a");

        evDiv.className = "event-item";
        evDiv.textContent = ev.title;

        // clickable link
        evDiv.href = `/events/${ev.id}`;

        cell.appendChild(evDiv);
      });

      grid.appendChild(cell);
    }
  }

  function changeMonth(dir) {
    mo += dir;
    if (mo < 0) { mo = 11; yr--; }
    if (mo > 11) { mo = 0; yr++; }
    render();
  }

  // 🔥 Button listeners (IMPORTANT)
  document.getElementById("prev").addEventListener("click", function () {
    changeMonth(-1);
  });

  document.getElementById("next").addEventListener("click", function () {
    changeMonth(1);
  });

});


function applyFilters() {
    let from = document.getElementById("from-date").value;
    let to = document.getElementById("to-date").value;
    let year = document.getElementById("year-group").value;

    let rows = document.querySelectorAll("#event-body tr");

    let subtitleParts = [];

    rows.forEach(row => {
        let date = row.dataset.date;
        let rowYear = row.dataset.year;

        let show = true;

        if (from && date < from) show = false;
        if (to && date > to) show = false;
        if (year && rowYear != year) show = false;

        row.style.display = show ? "" : "none";
    });

    // 🔥 Build subtitle
    if (from || to) {
        subtitleParts.push(`Date: ${from || "..."} → ${to || "..."}`);
    }

    if (year) {
        subtitleParts.push(`Year ${year}`);
    }

    document.getElementById("subtitle").textContent =
        subtitleParts.length ? subtitleParts.join(" | ") : "All Events";
}

function printEvents() {
    window.print();
}