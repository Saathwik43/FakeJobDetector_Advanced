document.addEventListener("DOMContentLoaded", function () {
  const analyzeBtn = document.getElementById("analyzeBtn");
  const analyzePageBtn = document.getElementById("analyzePageBtn");
  const jobDescriptionInput = document.getElementById("jobDescription");
  const resultDiv = document.getElementById("result");
  const trustScoreSpan = document.getElementById("trustScore");
  const verdictP = document.getElementById("verdict");
  const loadingDiv = document.getElementById("loading");
  const errorDiv = document.getElementById("error");

  analyzeBtn.addEventListener("click", function () {
    const text = jobDescriptionInput.value;
    if (text.trim().length > 0) {
      analyzeText(text);
    } else {
      showError("Please enter some text.");
    }
  });

  analyzePageBtn.addEventListener("click", async () => {
    // Get active tab
    let [tab] = await chrome.tabs.query({ active: true, currentWindow: true });

    // Helper function to extract text
    function getPageText() {
      return document.body.innerText;
    }

    // executeScript to get text
    chrome.scripting.executeScript(
      {
        target: { tabId: tab.id },
        function: getPageText,
      },
      (results) => {
        if (results && results[0] && results[0].result) {
          const text = results[0].result;
          // Just take first 5000 chars to avoid overwhelming
          const truncatedText = text.substring(0, 5000);
          jobDescriptionInput.value = truncatedText + "...";
          analyzeText(truncatedText);
        } else {
          showError("Could not extract text from page.");
        }
      },
    );
  });

  async function analyzeText(text) {
    showLoading();
    try {
      const response = await fetch("http://localhost:5000/analyze", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ text: text }),
      });

      if (!response.ok) {
        throw new Error("Network response was not ok");
      }

      const data = await response.json();
      displayResult(data);
    } catch (error) {
      showError("Error connecting to server. Is it running? " + error.message);
    }
  }

  function displayResult(data) {
    loadingDiv.classList.add("hidden");
    errorDiv.classList.add("hidden");
    resultDiv.classList.remove("hidden");

    trustScoreSpan.textContent = data.trust_score;

    resultDiv.className = ""; // perform reset

    // VERDICT
    if (data.is_fraud) {
      verdictP.textContent = "Warning: Likely Fraudulent";
      resultDiv.classList.add("suspicious");
    } else {
      verdictP.textContent = "Seems Legitimate";
      resultDiv.classList.add("safe");
    }

    // ANOMALY BANNER
    const anomalyBanner = document.getElementById("anomalyBanner");
    if (data.anomaly_flag) {
      anomalyBanner.classList.remove("hidden");
    } else {
      anomalyBanner.classList.add("hidden");
    }

    // LINGUISTIC FLAGS
    const flagsContainer = document.getElementById("linguisticFlags");
    flagsContainer.innerHTML = ""; // clear previous
    if (data.linguistic_flags && data.linguistic_flags.length > 0) {
      data.linguistic_flags.forEach((flag) => {
        const badge = document.createElement("span");
        badge.className = "badge";
        // Convert snake_case to Title Case
        const labelText = flag
          .split("_")
          .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
          .join(" ");
        badge.textContent = `⚠ ${labelText}`;
        flagsContainer.appendChild(badge);
      });
    }

    // EXPLANATION PANEL
    const explanationPanel = document.getElementById("explanationPanel");
    const explanationList = document.getElementById("explanationList");
    explanationList.innerHTML = "";

    if (data.is_fraud && data.explanations && data.explanations.length > 0) {
      explanationPanel.classList.remove("hidden");
      data.explanations.forEach((exp) => {
        const li = document.createElement("li");
        li.className = "explanation-item";

        const wordSpan = document.createElement("span");
        wordSpan.className = "lime-word";
        wordSpan.textContent = `"${exp.word}"`;

        const weightSpan = document.createElement("span");
        weightSpan.className = "lime-weight";
        weightSpan.textContent = `${Math.round(exp.contribution * 100)}% weight`;

        li.appendChild(wordSpan);
        li.appendChild(weightSpan);
        explanationList.appendChild(li);
      });
    } else {
      explanationPanel.classList.add("hidden");
    }
  }

  function showLoading() {
    resultDiv.classList.add("hidden");
    errorDiv.classList.add("hidden");
    loadingDiv.classList.remove("hidden");
  }

  function showError(msg) {
    loadingDiv.classList.add("hidden");
    resultDiv.classList.add("hidden");
    errorDiv.textContent = msg;
    errorDiv.classList.remove("hidden");
  }
});
