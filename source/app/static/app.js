const $ = (selector) => document.querySelector(selector);

let interval = 90;
let remaining = 90;
let lastStatus = "WAITING FOR NEXT REBUILD";

function drawClock() {
  const safe = Math.max(0, Math.min(interval, remaining));
  $("#countdown").textContent = `00:${String(safe).padStart(2, "0")}`;
  $("#meter").style.width = `${100 * (interval - safe) / interval}%`;
}

async function refresh() {
  try {
    const response = await fetch("/api/status", { cache: "no-store" });
    const data = await response.json();
    interval = Number(data.rebuild_interval_seconds) || 90;
    remaining = Number.isFinite(data.next_rebuild_in) ? data.next_rebuild_in : interval;
    lastStatus = data.last_status || "UNKNOWN";
    $("#status").textContent = lastStatus;
    $("#buildmessage").textContent = data.last_build_result || "Waiting for the next scheduled rebuild.";
    drawClock();

    const resultResponse = await fetch("/api/rebuild-result", { cache: "no-store" });
    const result = await resultResponse.json();
    const available = Boolean(result.found);
    $("#artifactstate").textContent = available ? "AVAILABLE" : "PENDING";
    $("#sealed").textContent = available
      ? "SEALED ARTIFACT: RECOVERED"
      : "NO RECOVERY ARTIFACT AVAILABLE";
    $("#retrieve").disabled = !available;
  } catch (error) {
    $("#status").textContent = "LINK LOST";
    $("#buildmessage").textContent = "Unable to reach pipeline telemetry. Refresh the page when the service is available.";
  }
}

setInterval(() => {
  if (remaining > 0) remaining -= 1;
  drawClock();
}, 1000);
setInterval(refresh, 5000);
refresh();

$("#upload").addEventListener("submit", async (event) => {
  event.preventDefault();
  const file = $("#artifact").files[0];
  if (!file) return;

  $("#result").textContent = "TRANSMITTING ARTIFACT...";
  const form = new FormData();
  form.append("artifact", file);

  try {
    const response = await fetch("/registry/upload", { method: "POST", body: form });
    const data = await response.json();
    $("#result").textContent = data.message || data.error || "Unknown registry response.";
    if (response.ok) {
      $("#artifact").value = "";
      await refresh();
    }
  } catch (error) {
    $("#result").textContent = "UPLOAD FAILED — CHECK CONNECTION AND RETRY.";
  }
});

$("#retrieve").addEventListener("click", async () => {
  $("#recovery").textContent = "REQUESTING SEALED ARTIFACT...";
  try {
    const response = await fetch("/api/rebuild-artifact", { cache: "no-store" });
    const data = await response.json();
    if (!response.ok) {
      $("#recovery").textContent = data.error || "Artifact is not available yet.";
      return;
    }
    $("#recovery").textContent = data.artifact || "Artifact response was empty.";
  } catch (error) {
    $("#recovery").textContent = "RECOVERY REQUEST FAILED.";
  }
});
