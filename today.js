(() => {
  const { dateRoute, epoch, publishedThrough, paradigms, paradigm } = document.documentElement.dataset;
  const dayInMs = 86_400_000;
  const datePattern = /^[0-9]{4}-[0-9]{2}-[0-9]{2}$/;
  const pathDate = location.pathname.match(/^\/([0-9]{4}-[0-9]{2}-[0-9]{2})\/?$/)?.[1];
  const requested = new URLSearchParams(location.search).get('date');

  function todayInDetroit() {
    const formatter = new Intl.DateTimeFormat('en-US', {
      timeZone: 'America/Detroit',
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
    });
    const parts = Object.fromEntries(formatter.formatToParts(new Date())
      .map(({ type, value }) => [type, value]));
    return `${parts.year.padStart(4, '0')}-${parts.month}-${parts.day}`;
  }

  function editionFor(dateText) {
    if (!datePattern.test(dateText)) return null;
    const day = new Date(`${dateText}T00:00:00Z`);
    if (!Number.isFinite(day.getTime()) || day.toISOString().slice(0, 10) !== dateText) return null;

    const slugs = paradigms.split(' ');
    const offset = (day - new Date(`${epoch}T00:00:00Z`)) / dayInMs;
    const index = ((offset % slugs.length) + slugs.length) % slugs.length;
    return { day, slug: slugs[index] };
  }

  function showInvalidDate() {
    document.querySelector('#status').textContent = 'There is no paradigm for this date.';
    document.querySelector('[data-paradigm-content]')?.setAttribute('hidden', '');
  }

  const dateText = dateRoute === 'fallback' ? pathDate : requested ?? todayInDetroit();
  const edition = editionFor(dateText);
  if (!edition) {
    showInvalidDate();
    return;
  }

  if (dateRoute === 'home' && dateText >= epoch && dateText <= publishedThrough) {
    location.replace(`/${dateText}/`);
    return;
  }

  if (dateRoute !== 'paradigm' || !requested || paradigm !== edition.slug) {
    location.replace(`/paradigm/${edition.slug}/?date=${dateText}`);
    return;
  }

  const label = new Intl.DateTimeFormat('en-US', {
    timeZone: 'UTC',
    year: 'numeric',
    month: 'long',
    day: 'numeric',
    era: dateText.startsWith('0000-') ? 'short' : undefined,
  });
  const stamp = document.querySelector('time');
  stamp.dateTime = dateText;
  stamp.textContent = label.format(edition.day);
})();
