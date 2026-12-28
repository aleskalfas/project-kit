/* ---- a part picked in a sketch's own outline, which leads to the page of the element it shows ---- */
const byNumber = new Map(Object.keys(elements).map(id => [short(id), id]));

/* Runs in the sketch's own page, after the script the save put there, and reads its outline by what
   that script gives it in every version. The outline is built anew each time it is shown and at each
   step of a storyboard, and shows what stands under a part's name only while the part is picked. */
const offerPages = numbers => {
  const outline = document.querySelector('.sketch-outline');
  if (!outline) return;
  const offer = () => {
    for (const row of outline.querySelectorAll('.sketch-outline-row')) {
      const number = row.querySelector('small').textContent.match(/^el-\d+/)?.[0];
      if (!numbers.includes(number)) continue;
      const opens = document.createElement('button');
      opens.className = 'sketch-outline-page';
      opens.textContent = 'Open its page';
      opens.onclick = () => parent.postMessage({ opens: number }, '*');
      row.nextSibling.append(opens);
    }
  };
  new MutationObserver(offer).observe(outline, { childList: true });
};
const PAGE_BUTTON = '.sketch-outline-page{display:block;min-height:44px;margin:4px 0;padding:6px 12px;font:14px -apple-system,"Segoe UI",Roboto,sans-serif;color:#2563eb;background:#fff;border:1px solid #2563eb;border-radius:6px;cursor:pointer}';
/* what a sketch's page is shown with, beside what its file holds; no id can close the script it stands in */
const OFFERS_PAGES = `<style>${PAGE_BUTTON}</style><script>(${offerPages})(${JSON.stringify([...byNumber.keys()]).replaceAll('<', '\\u003c')})<\/script>`;

/* opens what a sketch's frame told of, if that is an element held here, and says whether it was */
function openPicked(told) {
  const id = byNumber.get(told?.opens);
  if (id) goTo(id);
  return Boolean(id);
}
