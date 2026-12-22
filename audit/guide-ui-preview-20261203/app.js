(() => {
  'use strict';
  const data = JSON.parse(document.querySelector('#dataset').textContent);
  const select = document.querySelector('#species');
  const profile = document.querySelector('#profile');
  const dialog = document.querySelector('#lightbox');
  const enlarge = document.querySelector('#big-photo');
  const status = document.querySelector('#switch-status');
  const position = document.querySelector('#photo-position');
  const previousPhoto = document.querySelector('#prev-photo');
  const nextPhoto = document.querySelector('#next-photo');
  let entry, index = 0, opener;

  function make(tag, text, cls) {
    const el = document.createElement(tag);
    if (text) el.textContent = text;
    if (cls) el.className = cls;
    return el;
  }
  function link(title, url) {
    const a = make('a', title);
    if (typeof url === 'string' && /^https?:\/\//u.test(url)) {
      a.href = url;
      a.target = '_blank';
      a.rel = 'noopener noreferrer';
    }
    return a;
  }
  function sourceList(sources) {
    const list = make('ul');
    for (const s of sources) {
      const li = make('li');
      li.append(link(s.title, s.url));
      if (s.quality) li.append(document.createTextNode('（' + s.quality + '）'));
      list.append(li);
    }
    return list;
  }
  function photoLabel() {
    return entry.name + 'の掲載写真 ' + (index + 1) + ' / ' + entry.photos.length;
  }
  function setImage(image, photo) {
    image.src = photo.src;
    image.alt = photoLabel();
    image.width = photo.width;
    image.height = photo.height;
  }
  function turnPhoto(delta) {
    const next = index + delta;
    if (next >= 0 && next < entry.photos.length) setPhoto(next);
  }
  function setPhoto(next) {
    index = next;
    const p = entry.photos[index];
    setImage(document.querySelector('#main-photo'), p);
    setImage(enlarge, p);
    document.querySelector('#main-photo').dataset.observationId = p.id;
    const caption = document.querySelector('.photo-caption');
    caption.replaceChildren(make('span', (index + 1) + ' / ' + entry.photos.length), link(p.article, p.articleUrl));
    const actions = make('div', '', 'photo-actions');
    const open = make('button', '写真を拡大');
    open.type = 'button';
    open.addEventListener('click', openPhoto);
    actions.append(open);
    caption.append(actions);
    for (const el of profile.querySelectorAll('.thumb')) el.setAttribute('aria-pressed', String(Number(el.dataset.index) === index));
    position.textContent = (index + 1) + ' / ' + entry.photos.length;
    previousPhoto.disabled = index === 0;
    nextPhoto.disabled = index === entry.photos.length - 1;
  }
  function openPhoto(event) {
    opener = event.currentTarget;
    dialog.showModal();
  }
  function photoPanel() {
    const figure = make('figure');
    const open = make('button', '', 'photo-open');
    open.type = 'button';
    open.setAttribute('aria-label', '掲載写真を拡大');
    const main = make('img');
    main.id = 'main-photo';
    open.append(main);
    open.addEventListener('click', openPhoto);
    const surface = make('div', '', 'photo-surface');
    surface.append(open);
    figure.append(surface, make('figcaption', '', 'photo-caption'));
    if (entry.photos.length > 1) {
      const thumbs = make('div', '', 'thumbs');
      entry.photos.forEach((p, i) => {
        const button = make('button', '', 'thumb');
        button.type = 'button';
        button.dataset.index = String(i);
        button.setAttribute('aria-label', '写真 ' + (i + 1));
        const image = make('img');
        image.src = p.src;
        image.alt = '';
        button.append(image);
        button.addEventListener('click', () => setPhoto(i));
        thumbs.append(button);
      });
      figure.append(thumbs);
    }
    if (entry.photoScope) figure.append(make('p', entry.photoScope, 'photo-scope'));
    return figure;
  }
  function factsPanel() {
    const facts = make('section', '', 'facts');
    facts.append(make('h2', '基本情報'));
    const dl = make('dl');
    for (const row of entry.facts) {
      const item = make('div', '', 'fact');
      const value = make('dd', row.value);
      if (row.note) value.append(make('small', row.note));
      item.append(make('dt', row.label), value);
      dl.append(item);
    }
    facts.append(dl);
    if (entry.caution && !entry.warning) facts.append(make('p', entry.caution, 'plain-warning'));
    return facts;
  }
  function researchPanel() {
    const details = make('details', '', 'research');
    details.append(make('summary', '詳しい研究情報・出典'));
    const content = make('div');
    if (entry.sources.length && !entry.warning) {
      content.append(make('h3', '基本情報の出典'), sourceList(entry.sources));
    }
    for (const n of entry.notes) {
      content.append(make('h3', n.heading));
      content.append(make('p', n.research), make('p', n.location, 'scope'), sourceList(n.sources));
    }
    details.append(content);
    return details;
  }
  function render() {
    if (dialog.open) dialog.close();
    entry = data.entries[select.selectedIndex];
    const header = make('header', '', 'entry-header');
    header.append(make('p', 'キノコ図鑑', 'guide-label'), make('h1', entry.name));
    if (entry.scientific) header.append(make('p', entry.scientific, 'scientific'));
    if (entry.taxonomy) header.append(make('p', entry.taxonomy, 'taxonomy'));
    profile.replaceChildren(header);
    if (entry.warning) {
      const bar = make('aside', '', 'warning');
      bar.setAttribute('aria-label', '食毒情報と注意');
      bar.append(make('h2', '食毒情報'), make('strong', entry.warning), make('p', entry.caution));
      if (entry.sources.length) bar.append(sourceList(entry.sources));
      profile.append(bar);
    }
    const grid = make('div', '', 'columns');
    const reading = make('div');
    reading.append(factsPanel());
    if (entry.notes.length) {
      const notes = make('section', '', 'notes');
      notes.append(make('h2', 'このキノコの豆知識'));
      for (const n of entry.notes) {
        const topic = make('div', '', 'topic');
        topic.append(make('h3', n.heading), make('p', n.body), make('p', n.scope, 'scope'));
        notes.append(topic);
      }
      reading.append(notes);
    }
    if (entry.notes.length || (entry.sources.length && !entry.warning)) reading.append(researchPanel());
    grid.append(photoPanel(), reading);
    profile.append(grid);
    setPhoto(0);
    document.querySelector('#previous').disabled = select.selectedIndex === 0;
    document.querySelector('#next').disabled = select.selectedIndex === data.entries.length - 1;
    status.textContent = entry.name + 'を表示しました';
  }

  select.replaceChildren(...data.entries.map(e => make('option', e.name)));
  const mode = document.querySelector('#mode-label');
  const other = document.querySelector('#other-mode');
  if (data.mode === 'reader') {
    mode.textContent = '読者向け表示の試験';
    other.textContent = '未承認原稿の試作へ ↗';
    other.href = 'guide-preview.html';
  } else if (data.mode === 'fixture') {
    mode.textContent = '試験データ';
    other.hidden = true;
  } else {
    mode.textContent = '試作・未承認';
  }
  select.addEventListener('change', render);
  document.querySelector('#previous').addEventListener('click', () => { select.selectedIndex--; render(); });
  document.querySelector('#next').addEventListener('click', () => { select.selectedIndex++; render(); });
  document.querySelector('#close-photo').addEventListener('click', () => dialog.close());
  previousPhoto.addEventListener('click', () => turnPhoto(-1));
  nextPhoto.addEventListener('click', () => turnPhoto(1));
  dialog.addEventListener('click', e => { if (e.target === dialog) dialog.close(); });
  dialog.addEventListener('keydown', e => {
    if (e.key === 'ArrowLeft') { e.preventDefault(); turnPhoto(-1); }
    if (e.key === 'ArrowRight') { e.preventDefault(); turnPhoto(1); }
  });
  dialog.addEventListener('close', () => {
    if (opener?.isConnected) opener.focus();
    else if (profile.querySelector('.photo-open')) profile.querySelector('.photo-open').focus();
  });
  render();
})();
