const APP_URL = "https://briefready-eosin-xi.vercel.app/";

const messageEl = document.getElementById("message");
const statusEl = document.getElementById("status");
const grabBtn = document.getElementById("grab-btn");
const clearBtn = document.getElementById("clear-btn");
const openBtn = document.getElementById("open-btn");
const featureBtns = Array.from(document.querySelectorAll(".feature-btn"));

let selectedAction = "analyse_request";

chrome.storage.local.get(["capturedText", "selectedAction"], (data) => {
  if (data.capturedText) {
    messageEl.value = data.capturedText;
  }
  if (data.selectedAction) {
    selectedAction = data.selectedAction;
    featureBtns.forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.action === selectedAction);
    });
  }
});

featureBtns.forEach((btn) => {
  btn.addEventListener("click", () => {
    selectedAction = btn.dataset.action;
    featureBtns.forEach((b) => b.classList.toggle("active", b === btn));
    chrome.storage.local.set({ selectedAction });
  });
});

grabBtn.addEventListener("click", async () => {
  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (!tab?.id) return;
    const results = await chrome.scripting.executeScript({
      target: { tabId: tab.id },
      func: () => window.getSelection()?.toString() || ""
    });
    const text = (results?.[0]?.result || "").trim();
    if (text) {
      messageEl.value = text;
      chrome.storage.local.set({ capturedText: text });
      statusEl.textContent = "Grabbed selected text from this tab.";
    } else {
      statusEl.textContent = "No text selected on the page.";
    }
  } catch {
    statusEl.textContent = "Could not read selection from this tab.";
  }
});

clearBtn.addEventListener("click", () => {
  messageEl.value = "";
  chrome.storage.local.remove(["capturedText"]);
  statusEl.textContent = "Cleared.";
});

openBtn.addEventListener("click", async () => {
  const text = messageEl.value.trim();
  if (!text) {
    statusEl.textContent = "Paste or grab a client message first.";
    return;
  }
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    // Fallback if clipboard API is unavailable
  }
  chrome.storage.local.set({ capturedText: text, selectedAction });
  const targetUrl = `${APP_URL}?action=${encodeURIComponent(selectedAction)}`;
  chrome.tabs.create({ url: targetUrl });
  statusEl.textContent = "Copied message and opened BriefReady.";
});
