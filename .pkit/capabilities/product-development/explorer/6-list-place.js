/* ---- where the list of everything stands: open beside the page or, in a narrow window, folded away above it ---- */
const list = document.querySelector('.explorer-list'), listHeld = document.querySelector('.explorer-list-held');
const isWide = matchMedia('(min-width:900px)');                         // as in `page.css`
const listFold = block('fold-wide', { says: 'Find by name, or pick from the list', held: listHeld }), inFold = listHeld.parentElement;

const isUsed = () => listHeld.contains(document.activeElement);
/* The list is moved, never made again, so what was typed stays. In a wide window it stands in no
   fold, so none can hide it there. */
function placeList() {
  const at = isUsed() && document.activeElement, stood = listHeld.scrollTop;
  if (isWide.matches) list.replaceChildren(listHeld);
  else { inFold.append(listHeld); list.replaceChildren(listFold); }
  listHeld.scrollTop = stood;
  if (at) { listFold.open = true; at.focus({ preventScroll: true }); }        // whoever types there goes on typing
}
const closeList = () => { listFold.open = false; };

/* the page is put back at its place, which moved with the list, unless the person is using the list */
isWide.addEventListener('change', () => {
  placeList();
  if (isUsed() && !isWide.matches) listFold.scrollIntoView({ block: 'nearest' });
  else toPlace();
});
/* it opens at its search box, which its line names first, wherever the page shown now stands in it */
listFold.addEventListener('toggle', () => { if (listFold.open && !isUsed()) listHeld.scrollTop = 0; keepOnceResting(); });
/* a pick of the page shown now changes no address, so nothing else would close the list over it */
listHeld.addEventListener('click', event => {
  if (isWide.matches || event.target.closest('a')?.hash !== location.hash) return;
  closeList();
  scrollTo(0, 0);
  main.focus({ preventScroll: true });
});
placeList();
