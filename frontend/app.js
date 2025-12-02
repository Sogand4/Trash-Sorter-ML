const API_URL = "https://4i61uya1dg.execute-api.ca-central-1.amazonaws.com/classify";

const imageInput = document.getElementById("imageInput");
const submitBtn = document.getElementById("submitBtn");
const statusEl = document.getElementById("status");
const resultEl = document.getElementById("result");

let selectedFile = null;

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
  statusEl.textContent = `Selected: ${selectedFile.name}`;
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

  try {
    submitBtn.disabled = true;
    statusEl.textContent = "Reading file and sending to API...";

    const base64Image = await fileToBase64(selectedFile);
    const cleanBase64 = stripDataUrlPrefix(base64Image);

    const payload = {
      image_base64: cleanBase64
    };

    const res = await fetch(API_URL, {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify(payload)
    });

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
          "",
          "Raw response:",
          JSON.stringify(data, null, 2)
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
          "",
          "Raw response:",
          JSON.stringify(data, null, 2)
        ];
        resultEl.textContent = lines.join("\n");
      }
    } catch (parseErr) {
      console.warn("Could not parse JSON response:", parseErr);
      resultEl.textContent = formatJsonSafe(text);
    }
  } catch (err) {
    console.error(err);
    statusEl.textContent = "Error calling API. See console for details.";
    resultEl.textContent = String(err);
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