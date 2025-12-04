// Replace with your own API Gateway URL for /classify
const API_URL = "https://4i61uya1dg.execute-api.ca-central-1.amazonaws.com/classify";

const imageInput = document.getElementById("imageInput");
const submitBtn = document.getElementById("submitBtn");
const statusEl = document.getElementById("status");
const resultEl = document.getElementById("result");

const noStoreCheckbox = document.getElementById("noStoreCheckbox");

let selectedFile = null;

// Timeout in milliseconds for the classify request.
// If the API does not respond in this time, the app enters a "degraded mode".
// Can set this value to be lower for demos
const REQUEST_TIMEOUT_MS = 5000;

imageInput.addEventListener("change", () => {
  const files = imageInput.files;
  if (!files || files.length === 0) {
    selectedFile = null;
    submitBtn.disabled = true;
    statusEl.textContent = "No file selected.";
    resultEl.textContent = "";
    return;
  }

  selectedFile = files[0];
  submitBtn.disabled = false;

  const optOutText =
    noStoreCheckbox && noStoreCheckbox.checked
      ? " (image storage opt-out enabled)"
      : "";

  statusEl.textContent = `Selected: ${selectedFile.name}${optOutText}`;
  resultEl.textContent = "";
});

submitBtn.addEventListener("click", async () => {
  if (!selectedFile) {
    statusEl.textContent = "Please select a file first.";
    return;
  }

  if (!API_URL) {
    statusEl.textContent = "Please set API_URL in app.js.";
    return;
  }

  const noStore = !!(noStoreCheckbox && noStoreCheckbox.checked);

  try {
    submitBtn.disabled = true;

    statusEl.textContent = noStore
      ? "Reading file and sending to API (opt-out of image storage)..."
      : "Reading file and sending to API...";

    const base64Image = await fileToBase64(selectedFile);
    const cleanBase64 = stripDataUrlPrefix(base64Image);

    const payload = {
      image_base64: cleanBase64,
      no_store: noStore
    };

    const res = await fetchWithTimeout(
      API_URL,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify(payload)
      },
      REQUEST_TIMEOUT_MS
    );

    const text = await res.text();

    if (!res.ok) {
      statusEl.textContent = `Error from API: ${res.status} ${res.statusText}`;
      resultEl.textContent = text;
      return;
    }

    statusEl.textContent = "Success. See result below.";

    try {
      const data = JSON.parse(text);

      const confidencePct =
        typeof data.confidence === "number"
          ? (data.confidence * 100).toFixed(1)
          : null;

      if (data.flagged_low_conf) {
        const lines = [
          "We are not confident enough to recommend a bin for this item.",
          confidencePct !== null
            ? `Model confidence: ${confidencePct}%`
            : "Model confidence: (not available)",
          "Please check local signage or local waste guidelines.",
          ""
          // "Raw response (for debugging):",
          // JSON.stringify(data, null, 2)
        ];
        resultEl.textContent = lines.join("\n");
      } else {
        const lines = [
          data.label
            ? `Recommended bin: ${String(data.label)}`
            : "Recommended bin: (not available)",
          confidencePct !== null
            ? `Model confidence: ${confidencePct}%`
            : "Model confidence: (not available)",
          ""
          // "Raw response (for debugging):",
          // JSON.stringify(data, null, 2)
        ];
        resultEl.textContent = lines.join("\n");
      }
    } catch (parseErr) {
      console.warn("Could not parse JSON response:", parseErr);
      resultEl.textContent = formatJsonSafe(text);
    }
  } catch (err) {
    console.error(err);

    if (err && err.name === "AbortError") {
      statusEl.textContent =
        "The classification service is currently slow or unavailable (request timed out).";
      resultEl.textContent = [
        "Degraded mode:",
        "The cloud-based model did not respond within the configured timeout.",
        "To avoid giving unreliable or misleading guidance when the system is unhealthy,",
        "the app does not recommend a bin in this situation.",
        "",
        "Please check your local signage or waste guidelines instead,",
        "and try again later when the service is available."
      ].join("\n");
    } else {
      statusEl.textContent = "Error calling API. See console for details.";
      resultEl.textContent = String(err);
    }
  } finally {
    submitBtn.disabled = false;
  }
});

function fileToBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result));
    reader.onerror = reject;
    reader.readAsDataURL(file);
  });
}

function stripDataUrlPrefix(dataUrl) {
  const commaIndex = dataUrl.indexOf(",");
  if (commaIndex === -1) {
    return dataUrl;
  }
  return dataUrl.slice(commaIndex + 1);
}

function formatJsonSafe(text) {
  try {
    const parsed = JSON.parse(text);
    return JSON.stringify(parsed, null, 2);
  } catch (e) {
    return text;
  }
}

function fetchWithTimeout(url, options, timeoutMs) {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeoutMs);

  const wrappedOptions = {
    ...options,
    signal: controller.signal
  };

  return fetch(url, wrappedOptions).finally(() => {
    clearTimeout(timeoutId);
  });
}