(() => {
  // Extract Meta Ad Library results header + ad cards from the rendered DOM.
  // Returns a JSON string: {results_total, results_total_raw, lower_bound, cards:[...]}
  // Verified against facebook.com/ads/library (30 Nov 2026): cards have NO <a href> to the
  // landing page, so every field is parsed from innerText. 3 duplicate "Library ID" nodes
  // exist per card (responsive layouts) -> dedupe by id.
  const CTA = /^(Learn More|Shop Now|Shop now|Sign Up|Download|Get Offer|Book Now|Contact Us|Send Message|Apply Now|Subscribe|Watch More|Get Quote|Install Now|Play Game|Buy Now|Order Now|Más información|Comprar ahora|Registrarte|Descargar|Enviar mensaje|Reservar ahora)$/i;

  // "4,600 results" / "~4,600 results" / ">50,000 results"
  const bodyText = document.body.innerText || "";
  let resultsTotal = null;
  let resultsRaw = null;
  let lowerBound = false;
  const hm = bodyText.match(/(>|~)?\s*([\d.,]+)\s+results/i);
  if (hm) {
    lowerBound = hm[1] === '>' || hm[1] === '~';
    const parsed = parseInt(hm[2].replace(/[.,]/g, ''), 10);
    if (!Number.isNaN(parsed)) resultsTotal = parsed;
    resultsRaw = hm[0].trim();
  }

  const idEls = [...document.querySelectorAll('div')]
    .filter(d => /^Library ID: \d+$/.test((d.innerText || '').trim()));

  const seen = new Set();
  const out = [];

  for (const el of idEls) {
    // Walk up until we hit the card container (has advertiser + body text).
    let cur = el;
    for (let i = 0; i < 6 && cur; i++) {
      cur = cur.parentElement;
      if (cur && (cur.innerText || '').length > 150 && /Sponsored/.test(cur.innerText)) break;
    }
    if (!cur) continue;

    const t = cur.innerText || '';
    const id = (t.match(/Library ID: (\d+)/) || [])[1];
    if (!id || seen.has(id)) continue;
    seen.add(id);

    const lines = t.split('\n').map(s => s.trim()).filter(Boolean);
    const idIdx = lines.findIndex(l => /^Library ID:/.test(l));

    // Status = the line immediately before "Library ID:". Fallback to date-shape inference.
    let status = null;
    if (idIdx > 0 && /^(Active|Inactive)$/i.test(lines[idIdx - 1])) {
      status = /^Active$/i.test(lines[idIdx - 1]) ? 'Active' : 'Inactive';
    } else if (/Started running on/.test(t)) {
      status = 'Active';
    } else if (/\d{1,2} \w{3} \d{4} - \d{1,2} \w{3} \d{4}/.test(t)) {
      status = 'Inactive';
    }

    const startedM = t.match(/Started running on (\d{1,2} \w{3} \d{4})/);
    const rangeM = t.match(/(\d{1,2} \w{3} \d{4}) - (\d{1,2} \w{3} \d{4})/);

    // Link-preview domains render uppercase, e.g. "TRY.THERANECK-US.COM".
    const domains = lines.filter(l =>
      /^[A-Z0-9][A-Z0-9.\-]*\.[A-Z]{2,}$/.test(l) && !/^(FACEBOOK|INSTAGRAM|META)$/.test(l)
    ).map(d => d.toLowerCase());

    const urls = (t.match(/https?:\/\/[^\s"'<>]+/g) || []).map(u => u.replace(/[).,]+$/, ''));

    const spIdx = lines.findIndex(l => /^Sponsored$/i.test(l));
    const advertiser = spIdx > 0 ? lines[spIdx - 1] : null;

    out.push({
      library_id: id,
      status: status || 'Inactive',
      start: startedM ? startedM[1] : (rangeM ? rangeM[1] : null),
      end: rangeM ? rangeM[2] : null,
      domain: domains.length ? domains[domains.length - 1] : null,
      all_domains: domains,
      url: urls.length ? urls[0] : null,
      advertiser,
      cta: lines.find(l => CTA.test(l)) || null,
      versions: (t.match(/(\d+) ads? use this creative and text/) || [])[1] || null,
      body: t.slice(0, 900)
    });
  }

  return JSON.stringify({
    results_total: resultsTotal,
    results_total_raw: resultsRaw,
    lower_bound: lowerBound,
    cards: out
  });
})()
