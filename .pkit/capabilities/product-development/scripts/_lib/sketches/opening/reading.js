/* What the check asks of an open sketch (product-development DEC-009 points 4 and 5). The check runs
   it in a world of its own beside the page's scripts, which cannot reach it, and never puts it into
   a page. It gives `sketch`, whose functions name a state, hold the movement the browser lists, and
   read what the drawing shows. It judges nothing: `sketch_open_checks` does. */
() => {
  const HTML = 'http://www.w3.org/1999/xhtml';
  const drawing = () => document.querySelector('[data-drawing]');
  const all = (what, from) => (from ? [...from.querySelectorAll(what)] : []);
  const plain = text => text.replace(/\s+/g, ' ').trim();

  /* ---- states and movement ---- */

  const names = declares => (declares?.dataset.states || '').split(' ').filter(Boolean);
  const views = () => all('[data-view]', drawing());
  /* the part right around a view, which alone names its state */
  const partOf = view => (view.parentElement?.matches('[data-part]') ? view.parentElement : null);

  function declared() {
    return {
      page: names(drawing()),
      views: views().map((view, index) => ({ index, part: partOf(view) && cited(partOf(view)), states: names(view) })),
    };
  }
  /* name `state` on the part that holds the view at `index`, or, where it is null, on the drawing */
  function name(index, state) {
    const holder = index === null ? drawing() : views()[index] && partOf(views()[index]);
    if (holder) holder.dataset.state = state;
    return !!holder;
  }
  const painted = () => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => done(true))));
  /* when a movement begins anew: one started part of the way through, by a negative delay, does so only once its
     turns are whole, two by two, since every other may run backwards; a hair past it, so that no rounding falls short */
  function start({ delay, duration }) {
    const turns = 2 * duration;
    return delay >= 0 ? delay : delay + Math.ceil(-delay / turns) * turns + 0.001;
  }
  /* set each movement that ends to its end, and hold each that never does at its start; how many still moved */
  function hold() {
    const moving = document.getAnimations().filter(each => each.playState === 'running' && each.effect && each.timeline === document.timeline);
    for (const each of moving) {
      const timing = each.effect.getComputedTiming();
      if (timing.endTime !== Infinity && each.playbackRate !== 0) {
        each.finish();
      } else {
        each.pause();
        each.currentTime = start(timing);
      }
    }
    return moving.length;
  }

  /* ---- what is seen ---- */

  const APART = 'defs, symbol, clipPath, mask, pattern, marker, linearGradient, radialGradient, filter';
  const SHAPES = 'path, rect, circle, ellipse, line, polyline, polygon';
  const FILLED = 'img, canvas, video, input, textarea, select, button, meter, progress';
  const clear = paint => paint === 'none' || paint === 'transparent' || /^rgba\(.*,\s*0\)$|\/\s*0\)$/.test(paint);
  const own = element => plain([...element.childNodes].filter(each => each.nodeType === Node.TEXT_NODE).map(each => each.data).join(' '));

  /* whether it and all that holds it is displayed, not transparent, and in no `svg` without a size */
  const shows = new Map();
  function shown(element) {
    if (!element) return true;
    if (!shows.has(element)) {
      const style = getComputedStyle(element);
      const sized = !(element instanceof SVGSVGElement) || (element.width.baseVal.value > 0 && element.height.baseVal.value > 0);
      shows.set(element, style.display !== 'none' && Number(style.opacity) > 0 && sized && !element.matches(APART) && shown(element.parentElement));
    }
    return shows.get(element);
  }
  function visible(element) {
    const { width, height } = element.getBoundingClientRect();
    return (width > 0 || height > 0) && getComputedStyle(element).visibility === 'visible' && shown(element);
  }
  /* whether an SVG shape or text puts any ink down */
  function inked(element) {
    const style = getComputedStyle(element);
    const filled = !element.matches('line') && !clear(style.fill) && Number(style.fillOpacity) > 0;
    return filled || (!clear(style.stroke) && Number(style.strokeOpacity) > 0 && parseFloat(style.strokeWidth) > 0);
  }
  /* whether an HTML element puts anything down itself, beside what it holds */
  function boxed(element) {
    const style = getComputedStyle(element);
    const edged = ['Top', 'Right', 'Bottom', 'Left'].some(side => parseFloat(style[`border${side}Width`]) > 0 && !clear(style[`border${side}Color`]));
    return !!own(element) || element.matches(FILLED) || !clear(style.backgroundColor) || style.backgroundImage !== 'none' || edged || !!written(element) || styled(element).length > 0;
  }
  function drawn(element) {
    if (element.namespaceURI === HTML) return boxed(element) && visible(element);
    if (element.matches(SHAPES) || (element.matches('text, text *') && own(element))) return inked(element) && visible(element);
    return element.matches('image, use') && visible(element);
  }
  const seen = holder => drawn(holder) || all('*', holder).some(drawn);

  /* ---- how a thing is called ---- */

  const frameOf = element => {
    for (let e = element.closest('[data-frame]'); e; e = e.parentElement?.closest('[data-frame]')) if (!e.closest('[data-view]')) return e.dataset.frame;
    return null;
  };
  /* the names a part is cited by: its own, after that of each part whose view holds it; and its frame */
  function cited(part) {
    const names = [];
    for (let e = part; e; e = e.closest('[data-view]')?.closest('[data-part]')) names.unshift(e.dataset.part);
    return { names, frame: frameOf(part) };
  }
  const MARKS = ['part', 'annotation', 'note', 'label', 'title', 'caption'];
  /* the nearest mark around a thing, as its kind, what the mark says, and its words where it is a label */
  function markOf(element) {
    const holder = element.closest(MARKS.map(each => `[data-${each}]`).join(', '));
    const kind = MARKS.find(each => holder?.hasAttribute(`data-${each}`)) || null;
    if (kind === 'part') return { kind, ...cited(holder) };
    return { kind, names: [kind ? holder.dataset[kind] || plain(holder.textContent) : ''], frame: frameOf(element) };
  }

  /* ---- how large a thing stands ---- */

  const four = ({ a, b, c, d }) => [a, b, c, d];
  /* from the window's px to the drawing's units, or null where the drawing takes no room */
  function units() {
    const way = drawing()?.getScreenCTM?.();
    return way && way.a * way.d - way.b * way.c !== 0 ? way.inverse() : null;
  }
  /* how `element`'s own units stand in the drawing's, or null where it is not laid out */
  function stands(element) {
    const way = element.getScreenCTM?.();
    return way ? four(units().multiply(way)) : null;
  }

  /* how far a text told to fit a length squeezes its letters along the line, 1 where it does not */
  function squeezed(element) {
    const held = element.closest('[textLength][lengthAdjust="spacingAndGlyphs"]');
    if (!held) return 1;
    const pen = new OffscreenCanvas(1, 1).getContext('2d'), texts = document.createTreeWalker(held, NodeFilter.SHOW_TEXT);
    let natural = 0, before = ' ';
    for (let each = texts.nextNode(); each; each = texts.nextNode()) {
      const style = getComputedStyle(each.parentElement);
      let words = each.data.replace(/\s+/g, ' ');
      if (before.endsWith(' ')) words = words.replace(/^ /, '');
      pen.font = `${style.fontStyle} ${style.fontWeight} ${style.fontSize} ${style.fontFamily}`;
      if (style.letterSpacing !== 'normal') pen.letterSpacing = style.letterSpacing;
      natural += pen.measureText(words).width;
      before = words || before;
    }
    return natural > 0 ? held.getComputedTextLength() / natural : 1;
  }
  /* the box whose corners say how an HTML element stands: the nearest laid out as one, with both sides */
  function boxOf(element) {
    for (let e = element; e && e.namespaceURI === HTML; e = e.parentElement) {
      const style = getComputedStyle(e);
      if (/^(inline|contents)$/.test(style.display)) continue;
      const px = side => parseFloat(style[side]) || 0;
      const bordered = style.boxSizing === 'border-box';
      const edges = (...sides) => (bordered ? 0 : sides.reduce((sum, side) => sum + px(side), 0));
      const width = px('width') + edges('paddingLeft', 'paddingRight', 'borderLeftWidth', 'borderRightWidth');
      const height = px('height') + edges('paddingTop', 'paddingBottom', 'borderTopWidth', 'borderBottomWidth');
      /* a scroll bar takes room the computed size leaves out, and the laid-out size is a whole number */
      const laid = [Math.abs(width - e.offsetWidth) <= 1 ? width : e.offsetWidth, Math.abs(height - e.offsetHeight) <= 1 ? height : e.offsetHeight];
      if (laid[0] > 0 && laid[1] > 0) return { box: e, laid };
      if (style.transform !== 'none' || style.scale !== 'none' || style.rotate !== 'none') return null;
    }
    return { box: null, laid: null };
  }

  /* ---- lettering ---- */

  const UNTYPED = 'input:not([type=checkbox], [type=radio], [type=range], [type=color], [type=image], [type=file], [type=hidden])';
  /* the words of a field, which are none of its text */
  function written(element) {
    if (element.matches(`${UNTYPED}, textarea`)) return element.value || element.placeholder || '';
    return element.matches('select') ? element.selectedOptions[0]?.label || '' : '';
  }
  /* the words its style writes before and after it, each with the style they are set in */
  function styled(element) {
    return ['::before', '::after'].map(each => getComputedStyle(element, each))
      .filter(style => style.display !== 'none' && /^["']/.test(style.content))
      .map(style => ({ words: plain(style.content.slice(1, -1)), style })).filter(({ words }) => words);
  }
  /* each run of words in the drawing with what holds it, its words and the style they are set in */
  function runs() {
    const found = [];
    for (const element of all('text, text *, foreignObject *', drawing())) {
      if (element.matches('script, style, template, title, desc, option, optgroup')) continue;
      const html = element.namespaceURI === HTML;
      if (!html && !element.matches('text, text *')) continue;
      const words = (element.matches('textarea') ? '' : own(element)) || (html ? written(element) : '');
      if (words) found.push({ element, html, words, style: getComputedStyle(element) });
      for (const each of html ? styled(element) : []) found.push({ element, html, ...each });
    }
    return found.filter(({ element, html }) => visible(element) && (html || inked(element)));
  }
  let boxes = [];
  function lettering() {
    boxes = [];
    return runs().map(({ element, html, words, style }) => {
      const run = { mark: markOf(element), words: words.slice(0, 40), size: parseFloat(style.fontSize), stands: null, box: null, laid: null };
      const found = html ? boxOf(element) : null;
      if (!html) {
        const along = squeezed(element), [a, b, c, d] = stands(element.closest('text'));
        run.stands = style.writingMode.startsWith('vertical') ? [a, b, c * along, d * along] : [a * along, b * along, c, d];
      } else if (found?.box) {
        run.box = boxes.push(found.box) - 1;
        run.laid = found.laid;
      } else if (found) {
        run.stands = stands(element.closest('foreignObject'));
      }
      return { run, element };
    });
  }

  /* ---- the whole of it ---- */

  function read() {
    shows.clear();
    if (!units()) return null;
    const letters = lettering(), placed = views();
    return {
      units: four(units()),
      parts: all('[data-part]', drawing()).map(part => ({ part: cited(part), seen: seen(part) })),
      annotations: all('[data-annotation]', drawing()).filter(each => !each.closest('[data-view]')).map(each => ({ number: each.dataset.annotation, seen: seen(each) })),
      views: placed.map(view => ({
        part: view.parentElement.closest('[data-part]') && cited(view.parentElement.closest('[data-part]')),
        code: view.dataset.view,
        within: placed.indexOf(view.parentElement.closest('[data-view]')),
        stands: stands(view),
        flat: view.hasAttribute('data-flat'),
        far: !!view.closest('[data-part][data-far]'),
        lettered: letters.some(({ element }) => view.contains(element)),
        shown: shown(view.parentElement) && getComputedStyle(view.parentElement).visibility === 'visible',
        seen: seen(view),
        states: names(view),
        state: partOf(view)?.dataset.state || null,
      })),
      lettering: letters.map(({ run }) => run),
    };
  }

  globalThis.sketch = { declared, name, painted, hold, read, boxes: () => boxes };
}
