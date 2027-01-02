(() => {
  const head = document.querySelector('.k-head');
  if (!head) return;
  const menu = head.querySelector('.k-menu'), search = head.querySelector('.k-search');
  const narrow = matchMedia('(max-width: 680px)');
  const close = () => { menu.open = false; search.open = !narrow.matches; };
  close();
  narrow.addEventListener('change', close);
  search.addEventListener('toggle', () => {
    if (narrow.matches && search.open) {
      menu.open = false;
      search.querySelector('input').focus();
    }
  });
  menu.addEventListener('toggle', () => {
    if (menu.open && narrow.matches) search.open = false;
  });
  document.addEventListener('click', e => {
    if (!e.target.closest('.k-tools')) close();
  });
  document.addEventListener('keydown', e => {
    if (e.key !== 'Escape') return;
    if (menu.open || (narrow.matches && search.open)) {
      (menu.open ? menu : search).querySelector('summary').focus();
      close();
    }
  });
  if (!document.body.classList.contains('k43')) return;
  function failure(img) {
    if (!(img instanceof HTMLImageElement) || !img.closest('main')) return;
    img.classList.add('k-failed');
    if (!img.alt) img.alt = '写真を読み込めません';
  }
  document.addEventListener('error', e => failure(e.target), true);
  for (const img of document.images) if (img.complete && !img.naturalWidth) failure(img);
  document.addEventListener('load', e => {
    if (e.target instanceof HTMLImageElement) e.target.classList.remove('k-failed');
  }, true);
  for (const panel of document.querySelectorAll('[data-season-panel]')) {
    const cards = Array.from(panel.querySelectorAll('.mushroom-card'));
    const months = cards.map(card => (card.querySelector('.season-card-meta span')?.textContent || '').match(/\d+月/g) || []);
    const available = [...new Set(months.flat())].sort((a,b) => parseInt(a)-parseInt(b));
    if (!available.length) continue;
    const filters = document.createElement('div'), count = document.createElement('output');
    filters.className = 'k-months';
    for (const label of ['すべて', ...available]) {
      const button = document.createElement('button');
      button.textContent = label;
      button.type = 'button';
      button.setAttribute('aria-pressed', String(label === 'すべて'));
      button.onclick = () => {
        for (const btn of filters.querySelectorAll('button')) btn.setAttribute('aria-pressed', String(btn === button));
        cards.forEach((card, i) => { card.hidden = label !== 'すべて' && !months[i].includes(label); });
        count.textContent = label === 'すべて' ? '' : cards.filter(c => !c.hidden).length + '種類';
      };
      filters.append(button);
    }
    filters.append(count);
    panel.querySelector('.mushroom-list').before(filters);
  }
  function keyboardTargets() {
    for (const target of document.querySelectorAll('.index-page-btn,.thumb-fav')) {
      target.setAttribute('role','button');
      target.tabIndex = target.classList.contains('disabled') ? -1 : 0;
      if (target.matches('.thumb-fav')) target.setAttribute('aria-label','お気に入り');
    }
  }
  keyboardTargets();
  const pages = document.querySelector('.index-pagination');
  if (pages) new MutationObserver(keyboardTargets).observe(pages,{childList:true});
  document.addEventListener('keydown', e => {
    if (e.target.matches('.index-page-btn:not(.disabled),.thumb-fav') && ['Enter',' '].includes(e.key)) {
      e.preventDefault(); e.target.click();
    }
  });
  // Keep the same details, comment form, thread key and anchor throughout.
  for (const article of document.querySelectorAll('#research-open-cases .research-case')) {
    const thread = article.querySelector('[data-research-thread]');
    if (!thread) continue;
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'k-more';
    button.setAttribute('aria-controls', thread.id);
    const sync = () => {
      article.classList.toggle('k-expanded', thread.open);
      button.textContent = thread.open ? '← 一覧に戻る' : 'この観察の詳細を見る　→';
      button.setAttribute('aria-expanded', String(thread.open));
    };
    thread.before(button);
    sync();
    thread.addEventListener('toggle', sync);
    button.addEventListener('click', () => {
      thread.open = !thread.open;
      sync();
      article.scrollIntoView({block:'start'});
    });
  }
})();
