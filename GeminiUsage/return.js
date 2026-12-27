chrome.runtime.onMessage.addListener((msg, sender, reply) => {
  if (sender.frameId !== 0 || !sender.tab || !sender.documentId ||
      sender.origin !== 'https://gemini.google.com' || new URL(sender.url).pathname !== '/usage' ||
      !/^\d{13}$/.test(msg.request) || Math.abs(Date.now()-Number(msg.request)) > 25000) return;
  (async () => {
    let ok = false;
    try {
      const receipt = await chrome.runtime.sendNativeMessage('org.aiquota.mac.gemini', msg);
      ok = receipt.ok === true;
    } catch (_) {}
    // Confirm ownership in the original document before closing its tab.
    const id = sender.tab.id;
    const owned = await chrome.tabs.sendMessage(id,{check:msg.request},{documentId:sender.documentId}).catch(()=>false);
    reply(ok);
    if (owned) await chrome.tabs.remove(id).catch(()=>{});
  })();
  return true;
});
