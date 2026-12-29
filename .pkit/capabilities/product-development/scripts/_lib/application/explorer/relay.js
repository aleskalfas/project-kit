/* Runs beside one view, in the frame the sketch explorer shows it in, whose page the explorer's own
   cannot reach. It carries a state over the frame's edge and does nothing else: the state the person
   picks on the explorer's page is named on the part, as the shipped script's own buttons name it,
   and the state the part comes to name, which the shipped script writes there when the view
   announces one, is told to that page. */
(() => {
  const part = document.querySelector('[data-part]');
  const tell = () => parent.postMessage({ state: part.dataset.state || '' }, '*');
  new MutationObserver(tell).observe(part, { attributes: true, attributeFilter: ['data-state'] });
  addEventListener('message', event => {
    if (event.source === parent && typeof event.data?.state === 'string') part.dataset.state = event.data.state;
  });
  tell();
})();
