// Times on the usage page are local. Keep the configured time zone with the reading.
function geminiReading(doc, loc, zone) {
  if (loc.origin !== "https://gemini.google.com" || loc.pathname !== "/usage" || !zone) return null;
  const list = doc.querySelector('ul[aria-label="用量周期"]') ||
    doc.querySelector('ul[aria-label="Usage periods" i],ul[aria-label="Usage windows" i],ul[aria-label="Usage limits" i]');
  if (!list) {
    const link = doc.querySelector('a[href^="https://accounts.google.com/ServiceLogin"],a[href^="https://accounts.google.com/signin"]');
    return link ? "sign-in" : null;
  }
  const area = list.closest('main') || list.closest('[role="main"]') || doc.body;
  const labels = area.innerText.split(/\n/).map(t => t.trim());
  if (!labels.some(t => /^(刚刚更新|updated just now|just updated)$/i.test(t)) ||
      !labels.some(t => /^(?:Google AI )?(?:PRO|ULTRA)$/i.test(t))) return null;
  const buttons = Array.from(area.querySelectorAll('button,[role="button"]'));
  const states = buttons.map(b => (b.innerText || '').replace(/\s/g,'')).filter(t => /^(额外用量|extrausage)/i.test(t));
  if (states.length !== 1 || !/^(额外用量已关闭|extrausageoff)(?:arrow_forward_ios|chevron_right)?$/i.test(states[0])) return null;

  const rows = Array.from(list.children, el => el.innerText.trim().replace(/\s+/g,' ').toLowerCase());
  const months = ['jan','feb','mar','apr','may','jun','jul','aug','sep','oct','nov','dec'];
  function windowRow(title, weekly) {
    const entries = rows.filter(t => title.test(t.replace(/ /g,'')));
    if (entries.length !== 1) return null;
    const row = entries[0];
    const used = [...row.matchAll(/(?:已使用|used:?) *(\d{1,3}(?:\.\d+)?) *%|(?:^| )(\d{1,3}(?:\.\d+)?) *% *used/g)];
    if (used.length !== 1 || row.split('%').length !== 2) return null;
    const percent = Number(used[0][1] ?? used[0][2]);
    if (percent > 100) return null;
    const text = row.replace(used[0][0], '').replace(/ /g, '');
    const times = [...text.matchAll(/(?:重置时间[：:]|resets?:?(?:on|at)?)(?:(\d{1,2})月(\d{1,2})日|([a-z]{3})(\d{1,2})(?:,|at|,at)|([0-3]?\d)([a-z]{3})(?:,|at|,at))?(\d{1,2}):(\d\d)(am|pm)?$/g)];
    if (times.length !== 1) return null;
    const [,m,d,mon,day,dayFirst,monLast,h,min,ampm] = times[0];
    let hour = Number(h);
    if (Number(min) > 59 || hour > 23 || (ampm && (hour > 12 || hour < 1))) return null;
    if (ampm) hour = hour % 12 + (ampm === 'pm' ? 12 : 0);
    const clock = hour + ':' + min;
    if (!m && !mon && !monLast) return weekly ? null : [percent, clock];
    const month = m ? Number(m) : months.indexOf(mon || monLast) + 1;
    const date = Number(d || day || dayFirst);
    if (month < 1 || month > 12 || date < 1 || date > 31) return null;
    return [percent, month + '月' + date + '日' + clock];
  }
  const short = windowRow(/^(当前用量|currentusage|currentsession)/, false);
  const week = windowRow(/^(每周限额|weeklylimit|weeklyusage)/, true);
  return short && week ? {short, week, zone} : null;
}
