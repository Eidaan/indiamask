// Let the content script (but not the page) read the per-site vault kept in session storage.
// Session storage lives in memory only and is cleared when the browser closes.
const allowContentScripts = (): void => {
  void chrome.storage.session.setAccessLevel({ accessLevel: "TRUSTED_AND_UNTRUSTED_CONTEXTS" });
};
chrome.runtime.onInstalled.addListener(allowContentScripts);
chrome.runtime.onStartup.addListener(allowContentScripts);
allowContentScripts();
