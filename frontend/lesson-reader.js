"use strict";

// Pages stay mounted: MathML, graph state and exercise drafts belong to their original nodes.
window.ReplayLessonReader = (() => {
  const instances = new WeakMap();
  const interactive = 'input, textarea, select, button, a, summary, iframe, svg, canvas, math, [contenteditable]:not([contenteditable="false"]), [role="slider"], [role="spinbutton"], [role="listbox"], [data-lesson-no-swipe]';
  const arrowKeyOwner = 'input, textarea, select, summary, iframe, svg, canvas, math, [contenteditable]:not([contenteditable="false"]), [role="slider"], [role="spinbutton"], [role="listbox"], [data-lesson-no-swipe]';

  function mount(container, options = {}) {
    instances.get(container)?.destroy();
    const pages = Array.from(container.querySelectorAll('[data-lesson-page]'));
    if (!pages.length) return {destroy() {}, goTo() {}, getPageIndex: () => 0};
    const lessonId = typeof options.lessonId === 'string' ? options.lessonId : '';
    const storageKey = `${typeof options.storageKey === 'string' ? options.storageKey : 'replay-lesson-page-v1'}:${encodeURIComponent(lessonId)}`;
    const originalHidden = pages.map(page => page.hidden);
    const hadClass = container.classList.contains('lesson-reader');
    const listeners = [];
    const modifiedHeadings = [];
    let pageIndex = 0, allPages = false, destroyed = false, touch = null;
    if (lessonId) {
      try {
        const saved = localStorage.getItem(storageKey);
        if (typeof saved === 'string' && /^\d{1,9}$/.test(saved)) pageIndex = Math.min(Number(saved), pages.length - 1);
      } catch {} // Private browsing or storage quotas must not block a lesson.
    }
    const titles = pages.map((page, index) => {
      const heading = page.querySelector('[data-lesson-page-title], h2, h3, h4');
      return page.getAttribute('data-lesson-page-title') || heading?.textContent?.trim() || `Шаг ${index + 1}`;
    });
    const headings = pages.map(page => {
      const target = page.querySelector('[data-lesson-page-title], h2, h3, h4') || page;
      if (!target.hasAttribute('tabindex')) {
        target.setAttribute('tabindex', '-1');
        modifiedHeadings.push(target);
      }
      return target;
    });
    const create = (tag, className, text) => {
      const node = document.createElement(tag);
      if (className) node.className = className;
      if (text !== undefined) node.textContent = text;
      return node;
    };
    const listen = (node, name, handler, settings) => {
      node.addEventListener(name, handler, settings);
      listeners.push(() => node.removeEventListener(name, handler, settings));
    };
    const button = (text, className, handler) => {
      const node = create('button', className, text);
      node.type = 'button';
      listen(node, 'click', handler);
      return node;
    };
    const header = create('div', 'lesson-reader-header');
    const status = create('p', 'lesson-reader-status');
    const toggle = button('Весь урок', 'btn plain compact lesson-reader-toggle', () => {
      allPages = !allPages;
      render(true);
    });
    toggle.setAttribute('aria-pressed', 'false');
    const progress = create('progress', 'lesson-reader-progress');
    progress.max = pages.length;
    progress.setAttribute('aria-label', 'Положение в уроке');
    header.append(status, toggle, progress);
    const footer = create('nav', 'lesson-reader-navigation');
    footer.setAttribute('aria-label', 'Шаги урока');
    const previous = button('← Назад', 'btn secondary lesson-reader-previous', () => goTo(pageIndex - 1));
    const next = button('Далее →', 'btn primary lesson-reader-next', () => goTo(pageIndex + 1));
    const pageList = create('div', 'lesson-reader-pages');
    const pageButtons = pages.map((page, index) => {
      const node = button(String(index + 1), 'lesson-reader-page-button', () => goTo(index));
      node.setAttribute('aria-label', `Шаг ${index + 1}: ${titles[index]}`);
      node.title = titles[index];
      pageList.append(node);
      return node;
    });
    footer.append(previous, pageList, next);
    const announcement = create('p', 'sr-only');
    announcement.setAttribute('role', 'status');
    announcement.setAttribute('aria-live', 'polite');
    announcement.setAttribute('aria-atomic', 'true');
    container.classList.add('lesson-reader');
    container.prepend(header);
    container.append(footer, announcement);

    function render(explicit) {
      pages.forEach((page, index) => { page.hidden = !allPages && index !== pageIndex; });
      const label = `Шаг ${pageIndex + 1} из ${pages.length}`;
      status.textContent = allPages ? 'Весь урок' : `${label} · ${titles[pageIndex]}`;
      progress.value = pageIndex + 1;
      progress.hidden = allPages;
      footer.hidden = allPages;
      toggle.textContent = allPages ? 'По шагам' : 'Весь урок';
      toggle.setAttribute('aria-pressed', String(allPages));
      previous.disabled = pageIndex === 0;
      next.disabled = pageIndex === pages.length - 1;
      pageButtons.forEach((node, index) => {
        if (index === pageIndex) node.setAttribute('aria-current', 'step');
        else node.removeAttribute('aria-current');
      });
      if (explicit) {
        announcement.textContent = allPages ? 'Все шаги урока показаны' : `${label}: ${titles[pageIndex]}`;
        if (!allPages) headings[pageIndex].focus({preventScroll: false});
      }
      container.dispatchEvent(new CustomEvent('replay:lesson-pagechange', {
        bubbles: true, detail: {lessonId, pageIndex, pageCount: pages.length, allPages},
      }));
    }
    function goTo(index) {
      if (destroyed || !Number.isInteger(index) || index < 0 || index >= pages.length) return;
      if (index === pageIndex && !allPages) return;
      pageIndex = index;
      allPages = false;
      if (lessonId) { try { localStorage.setItem(storageKey, String(pageIndex)); } catch {} }
      render(true);
    }
    listen(container, 'keydown', event => {
      if (allPages || event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
      // Native graph and editing controls own their arrow keys.
      if (event.target.closest(arrowKeyOwner)) return;
      const index = pageIndex + (event.key === 'ArrowRight' ? 1 : event.key === 'ArrowLeft' ? -1 : 0);
      if (index === pageIndex || index < 0 || index >= pages.length) return;
      event.preventDefault();
      goTo(index);
    });
    listen(container, 'touchstart', event => {
      touch = null;
      if (allPages || event.touches.length !== 1 || event.target.closest(interactive)) return;
      // A wide formula or table may be horizontally scrollable.
      for (let node = event.target; node && node !== container; node = node.parentElement) {
        if (node.scrollWidth > node.clientWidth + 2) return;
      }
      const point = event.touches[0];
      touch = {x: point.clientX, y: point.clientY, time: Date.now()};
    }, {passive: true});
    listen(container, 'touchmove', event => { if (event.touches.length !== 1) touch = null; }, {passive: true});
    listen(container, 'touchcancel', () => { touch = null; }, {passive: true});
    listen(container, 'touchend', event => {
      const start = touch;
      touch = null;
      if (!start || event.touches.length || event.changedTouches.length !== 1 || Date.now() - start.time > 1000) return;
      if (window.getSelection?.()?.toString()) return;
      const point = event.changedTouches[0], dx = point.clientX - start.x, dy = point.clientY - start.y;
      if (Math.abs(dx) >= 70 && Math.abs(dx) > Math.abs(dy) * 1.5) goTo(pageIndex + (dx < 0 ? 1 : -1));
    }, {passive: true});
    const api = {
      goTo,
      getPageIndex: () => pageIndex,
      destroy() {
        if (destroyed) return;
        destroyed = true;
        listeners.forEach(remove => remove());
        [header, footer, announcement].forEach(node => node.remove());
        pages.forEach((page, index) => { page.hidden = originalHidden[index]; });
        modifiedHeadings.forEach(node => node.removeAttribute('tabindex'));
        if (!hadClass) container.classList.remove('lesson-reader');
        instances.delete(container);
      },
    };
    instances.set(container, api);
    render(false);
    return api;
  }
  return {mount};
})();
