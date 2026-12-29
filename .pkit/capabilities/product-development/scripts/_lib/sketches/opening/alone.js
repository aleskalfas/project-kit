/* What the check asks of a page of its own that holds one view twice (product-development DEC-009
   point 6). It runs beside the views' scripts, in a world they cannot reach, and never goes into a
   sketch. It gives `alone`, whose functions name a state on the first copy's part, hide that copy
   from the picture, and tell what changed outside it. `sketch_alone` puts the page together. */
() => {
  const of = name => document.querySelector(`[data-alone="${name}"]`);
  const first = of('first'), second = of('second'), plain = of('plain');
  /* hides the copy and changes nothing in the page's markup, which its script may watch */
  const hiding = new CSSStyleSheet();
  hiding.replaceSync('[data-alone="first"] { opacity: 0 !important }');

  const place = element => {
    const steps = [];
    for (let e = element; e?.parentNode; e = e.parentNode) steps.unshift([...e.parentNode.childNodes].indexOf(e));
    return steps.join('.');
  };
  const nameOf = node => (node.nodeType === Node.ELEMENT_NODE ? node : node.parentElement)?.localName || 'page';
  const whose = node => (second.contains(node) ? 'the other copy' : first.contains(node) ? 'the part that holds it' : plain.contains(node) ? 'what stands beside it' : 'the page');
  function told({ type, target, attributeName }) {
    const what = { attributes: `the \`${attributeName}\` of a \`${nameOf(target)}\``, childList: `what a \`${nameOf(target)}\` holds`, characterData: `the words of a \`${nameOf(target)}\`` }[type];
    return { key: [place(target), type, attributeName].join(' '), what: `${what} in ${whose(target)}` };
  }
  let changes = [];
  /* a change in the first copy itself is its own to make; one of the part around it is not */
  const inside = node => node !== first && first.contains(node);
  const take = records => { changes.push(...records.filter(({ target }) => !inside(target)).map(told)); };
  const watcher = new MutationObserver(take);
  watcher.observe(document, { subtree: true, childList: true, attributes: true, characterData: true });

  function name(state) {
    take(watcher.takeRecords());
    first.dataset.state = state;
    watcher.takeRecords();
  }
  function changed() {
    take(watcher.takeRecords());
    const found = changes;
    changes = [];
    return found;
  }
  /* how each plain thing looks: every property its style comes to */
  function looks() {
    return [document.body, plain, ...plain.querySelectorAll('*')].map(element => {
      const style = getComputedStyle(element);
      return { tag: element.localName, style: Object.fromEntries([...style].map(each => [each, style.getPropertyValue(each)])) };
    });
  }
  /* the markup outside the two copies, as one text for each place a script could put more */
  function outside() {
    const tag = element => element.cloneNode(false).outerHTML;
    const beside = [...document.body.children].filter(each => !each.contains(first)).map(each => each.outerHTML);
    return { 'the `html`': tag(document.documentElement), 'the `head`': document.head.innerHTML, 'the `body`': [tag(document.body), ...beside].join('\n') };
  }
  function hide(now) {
    document.adoptedStyleSheets = [...[...document.adoptedStyleSheets].filter(each => each !== hiding), ...(now ? [hiding] : [])];
  }
  globalThis.alone = { name, changed, looks, outside, hide };
}
