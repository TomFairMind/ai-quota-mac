(() => {
  const request = /^#aiquota-mac-(\d{13})$/.exec(location.hash)?.[1];
  if (location.pathname !== '/usage' || !request || Math.abs(Date.now()-Number(request)) > 25000) return;
  // Ordinary usage tabs have no request tag. Preserve a tagged tab if the user takes it over.
  const here = () => location.origin === 'https://gemini.google.com' &&
    location.pathname === '/usage' && (!location.hash || location.hash === '#aiquota-mac-'+request);
  let touched = false;
  for (const type of ['pointerdown','keydown','wheel']) {
    addEventListener(type, () => { touched=true; }, {once:true,capture:true,passive:true});
  }
  chrome.runtime.onMessage.addListener((note, sender, reply) => {
    if (note.check === request) reply(here() && !touched);
  });
  const timer = setInterval(async () => {
    if (!here()) {clearInterval(timer); return;}
    const result = document.body && geminiReading(document,location,Intl.DateTimeFormat().resolvedOptions().timeZone);
    if (result === 'sign-in') {clearInterval(timer);return;}
    if (!result && Date.now() - Number(request) < 19000) return;
    clearInterval(timer);
    await chrome.runtime.sendMessage({request, result:result||null}).catch(()=>{});
  }, 350);
})();
