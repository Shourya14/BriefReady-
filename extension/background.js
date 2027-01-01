chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({
    id: "briefready-capture",
    title: "Send selection to BriefReady",
    contexts: ["selection"]
  });
});

chrome.contextMenus.onClicked.addListener((info) => {
  if (info.menuItemId === "briefready-capture" && info.selectionText) {
    chrome.storage.local.set({
      capturedText: info.selectionText.trim(),
      capturedAt: new Date().toISOString()
    });
  }
});
