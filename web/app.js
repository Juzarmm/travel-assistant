const form = document.getElementById("trip-form");
const statusLine = document.getElementById("status");
const result = document.getElementById("result");
const button = document.getElementById("send");

const today = new Date();
document.getElementById("start_date").value = today.toISOString().slice(0, 10);

function readForm() {
  const data = new FormData(form);
  return {
    destination: String(data.get("destination") || "").trim(),
    start_date: String(data.get("start_date") || ""),
    days: Number(data.get("days") || 3),
    interests: data.getAll("interest").map(String),
  };
}

function escapeText(value) {
  const holder = document.createElement("div");
  holder.textContent = String(value);
  return holder.innerHTML;
}

function renderPlan(plan) {
  const place = plan.place.country
    ? `${plan.place.name}, ${plan.place.country}`
    : plan.place.name;

  const parts = [`<h2>${escapeText(place)}</h2>`, `<p class="meta">${plan.days.length} days · interests: ${plan.interests.join(", ")}</p>`];

  for (const [index, day] of plan.days.entries()) {
    const date = new Date(day.date + "T12:00:00Z").toLocaleDateString(undefined, {
      weekday: "long", day: "numeric", month: "short"
    });
    const slots = day.slots.map((slot) => (
      `<div class="slot"><b>${escapeText(slot.slot)}</b><span>${escapeText(slot.title)}</span></div>`
    )).join("");
    parts.push(`
      <article class="card">
        <h3>Day ${index + 1} · ${escapeText(date)}</h3>
        <p class="meta">${escapeText(day.weather.summary)} · ${Math.round(day.weather.temp_min)}–${Math.round(day.weather.temp_max)} °C · rain ${day.weather.rain_chance}%</p>
        ${slots}
      </article>
    `);
  }

  const download = document.createElement("a");
  download.className = "download";
  download.href = "#";
  download.textContent = "Download this plan (.md)";
  download.addEventListener("click", (event) => {
    event.preventDefault();
    downloadPlan();
  });

  result.innerHTML = parts.join("");
  result.appendChild(download);
  result.hidden = false;
}

async function buildPlan() {
  const payload = readForm();
  if (!payload.destination) {
    statusLine.textContent = "Enter a place first.";
    return;
  }
  button.disabled = true;
  statusLine.textContent = "Checking the weather…";
  result.hidden = true;
  try {
    const response = await fetch("/api/plan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const body = await response.json();
    if (!response.ok) {
      throw new Error(typeof body.detail === "string" ? body.detail : "The plan failed.");
    }
    renderPlan(body);
    statusLine.textContent = "Plan ready.";
  } catch (error) {
    statusLine.innerHTML = `<span class="error">${escapeText(error.message)}</span>`;
  } finally {
    button.disabled = false;
  }
}

async function downloadPlan() {
  const payload = readForm();
  statusLine.textContent = "Preparing the file…";
  try {
    const response = await fetch("/api/plan.md", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!response.ok) {
      throw new Error("The download failed.");
    }
    const text = await response.text();
    const blob = new Blob([text], { type: "text/markdown" });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = "trip-plan.md";
    link.click();
    URL.revokeObjectURL(link.href);
    statusLine.textContent = "File saved.";
  } catch (error) {
    statusLine.innerHTML = `<span class="error">${escapeText(error.message)}</span>`;
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  buildPlan();
});
