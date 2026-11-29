"use strict";

const form = document.getElementById("form");
const errorBox = document.getElementById("form-error");
const results = document.getElementById("results");
const submitBtn = document.getElementById("submit");

function showError(message) {
  errorBox.textContent = message;
  errorBox.hidden = !message;
}

function readProfile() {
  const data = new FormData(form);
  return {
    city: String(data.get("city") || "").trim(),
    aqi: data.get("aqi"),
    commute: data.get("commute"),
    commute_km: data.get("commute_km") || 0,
    cooking: data.get("cooking"),
    heating: data.get("heating"),
    exercise: data.get("exercise"),
    household: data.getAll("household"),
  };
}

// Builds DOM with textContent only, so server or model text can never inject HTML.
function renderActions(actions) {
  const list = document.getElementById("actions");
  list.replaceChildren();
  for (const a of actions) {
    const li = document.createElement("li");
    const strong = document.createElement("strong");
    strong.textContent = a.title;
    const tag = document.createElement("span");
    tag.className = "tag";
    tag.textContent = a.category;
    const why = document.createElement("span");
    why.textContent = " " + a.why;
    const impact = document.createElement("span");
    impact.className = "impact";
    impact.textContent = "Impact: " + a.impact;
    li.append(strong, tag, document.createElement("br"), why, impact);
    list.append(li);
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  showError("");
  submitBtn.disabled = true;
  submitBtn.textContent = "Building your plan...";
  try {
    const res = await fetch("/api/advice", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(readProfile()),
    });
    const body = await res.json();
    if (!res.ok) throw new Error(body.error || "Something went wrong. Try again.");
    document.getElementById("summary").textContent = body.summary;
    renderActions(body.actions);
    results.hidden = false;
    results.focus();
  } catch (err) {
    showError(err.message);
    errorBox.scrollIntoView({ block: "nearest" });
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = "Get my plan";
  }
});
