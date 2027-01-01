const fields = Object.fromEntries(['search', 'category', 'status', 'fixer', 'district', 'origin'].map(k => [k, document.getElementById(k)]));
const cards = [...document.querySelectorAll('.card')], sections = [...document.querySelectorAll('section[data-group]')];
const subs = [...document.querySelectorAll('details.subgroup')];
const words = JSON.parse(document.getElementById('words').textContent);
function filter() {
  let n = 0;
  const narrowed = Object.values(fields).some(x => x.value), search = fields.search.value.toLowerCase();
  for (const card of cards) card.setAttribute('aria-pressed', String(card.dataset.group === fields.category.value));
  for (const section of sections) {
    let groupCount = 0;
    for (const sub of section.querySelectorAll('.subgroup')) {
      let m = 0, total = 0, done = 0;
      for (const row of sub.querySelectorAll('tbody tr,.counter-record')) {
        const d = row.dataset;
        const inScope = (!fields.category.value || section.dataset.group === fields.category.value)
          && (!search || d.search.includes(search))
          && (!fields.district.value || d.district === fields.district.value)
          && (!fields.fixer.value || d.fixer === fields.fixer.value)
          && (!fields.origin.value || d.origin === fields.origin.value);
        if (inScope) { total++; if (d.status === 'completed') done++; }
        const show = inScope && (!fields.status.value || d.status === fields.status.value);
        if (!row.classList.contains('counter-record')) row.hidden = !show;
        if (show) m++;
      }
      sub.hidden = m === 0;
      sub.querySelector('.ratio').textContent = done + ' / ' + total;
      if (narrowed && m && sub.tagName === 'DETAILS') sub.open = true;
      groupCount += m;
    }
    section.hidden = groupCount === 0;
    section.querySelector('.group-count').textContent = groupCount;
    n += groupCount;
  }
  document.querySelector('#visible').textContent = n + ' ' + words.entries;
}
for (const f of Object.values(fields)) f.addEventListener('input', filter);
for (const card of cards) card.addEventListener('click', () => {
  fields.category.value = fields.category.value === card.dataset.group ? '' : card.dataset.group;
  filter();
});
document.querySelector('#reset').addEventListener('click', () => { for (const f of Object.values(fields)) f.value = ''; filter(); });
document.querySelector('#expand').addEventListener('click', () => { for (const sub of subs) if (!sub.hidden) sub.open = true; });
document.querySelector('#collapse').addEventListener('click', () => { for (const sub of subs) sub.open = false; });
filter();

// A new save: the page loads again and looks as before
const storageKey = 'ncc.live.view', live = document.querySelector('#live-status');
try {
  const saved = JSON.parse(sessionStorage.getItem(storageKey) || 'null');
  if (saved) {
    for (const [key, value] of Object.entries(saved.fields || {})) if (fields[key]) fields[key].value = value;
    filter();
    for (const sub of subs) sub.open = (saved.open || []).includes(sub.dataset.key);
    requestAnimationFrame(() => window.scrollTo(0, saved.scroll || 0));
    sessionStorage.removeItem(storageKey);
  }
} catch (e) {}
let checking = false;
async function checkLive() {
  if (checking) return;
  checking = true;
  try {
    const response = await fetch('/status.json', {cache: 'no-store'});
    if (!response.ok) throw Error('not there');
    const data = await response.json();
    live.textContent = data.state === 'ready' ? words.ready : words.waiting;
    if (data.revision && data.revision !== words.revision) {
      try {
        sessionStorage.setItem(storageKey, JSON.stringify({
          fields: Object.fromEntries(Object.entries(fields).map(([k, v]) => [k, v.value])),
          open: subs.filter(x => x.open).map(x => x.dataset.key), scroll: window.scrollY}));
      } catch (e) {}
      location.reload();
    }
  } catch (e) {
    live.textContent = words.gone;
  } finally {
    checking = false;
  }
}
checkLive();
setInterval(checkLive, 2000);
