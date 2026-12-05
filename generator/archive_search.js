// Search for the archive page. build_archive.py inlines this into index.html and swaps __DATA__ for the issues JSON.
const ISSUES = __DATA__;
const q = document.getElementById('q');
if (q && !q.disabled) {
  const grid = document.getElementById('issues');
  const results = document.getElementById('results');
  const noresults = document.getElementById('noresults');
  const MAX = 80;
  const CARDS = ISSUES.flatMap((i, idx) => i.cards.map(c => ({ idx, n: i.n, url: i.url, t: c.t, s: c.s })));
  // Every text node written below goes through esc(); hrefs are script-generated issue-N/ paths.
  const esc = s => s.replace(/[&<>"]/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[ch]));
  const render = () => {
    const raw = q.value.trim().toLowerCase();
    results.innerHTML = '';
    if (!raw) { grid.style.display = ''; noresults.style.display = 'none'; return; }
    // "issue 3" or "issue no. 3" pins the exact issue number; the other words search week and theme names
    const PIN = /\bissue\s*(?:no\.?\s*)?(\d+)\b/g;
    const pin = [...raw.matchAll(PIN)].map(m => +m[1]);
    const words = raw.replace(PIN, ' ').split(/\s+/).filter(Boolean);
    const has = hay => words.every(w => hay.includes(w));
    const inPin = n => pin.length ? pin.includes(n) : true;
    const issueHits = ISSUES.map((i, idx) => ({ i, idx, hay: (i.week + ' ' + i.themes.join(' ')).toLowerCase() }))
                            .filter(x => inPin(x.i.n) && has(x.hay));
    const cardHits = words.length ? CARDS.filter(r => has((r.t + ' ' + r.s).toLowerCase()) && inPin(r.n)) : [];
    grid.style.display = 'none';
    noresults.style.display = (issueHits.length || cardHits.length) ? 'none' : 'block';
    const rx = new RegExp('(' + words.map(w => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') + ')', 'ig');
    const hl = words.length ? s => s.split(rx).map((part, k) => k % 2 ? '<mark>' + esc(part) + '</mark>' : esc(part)).join('') : esc;
    const nI = issueHits.length, nC = cardHits.length;
    let out = '<p class="count">' + (nI ? nI + ' issue' + (nI === 1 ? '' : 's') : '') + (nI && nC ? ' and ' : '') +
              (nC ? nC + ' piece' + (nC === 1 ? '' : 's') : '') + '</p>';
    if (nI) {
      out += '<div class="issues">';
      issueHits.forEach(x => {
        const card = grid.children[x.idx].cloneNode(true);
        const line = x.i.themes.slice(0, 6).join(' · ') + (x.i.themes.length > 6 ? '…' : '');
        card.querySelector('.ithemes').innerHTML = hl(line);
        card.querySelector('.iweek').innerHTML = hl(x.i.week);
        if (pin.length) card.querySelector('.inum').innerHTML = card.querySelector('.inum').textContent.replace(/(\d+)/, '<mark>$1</mark>');
        out += card.outerHTML;
      });
      out += '</div>';
    }
    if (nC) {
      out += cardHits.slice(0, MAX).map(r =>
        '<a class="hit" href="' + r.url + '"><span class="hissue">Issue ' + r.n + '</span>' +
        '<span class="ht">' + hl(r.t) + '</span><span class="hs">' + hl(r.s) + '</span></a>').join('');
      if (nC > MAX) out += '<p class="count" style="margin-top:16px">Showing the first ' + MAX + '. Add a word to narrow it.</p>';
    }
    results.innerHTML = out;
  };
  q.addEventListener('input', render);
}
