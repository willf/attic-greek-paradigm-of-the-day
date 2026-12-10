(() => {
  const {dateRoute, epoch, timeZone, basePath, paradigms, paradigm} = document.documentElement.dataset;
  const dayInMs = 86_400_000;
  const relativePath = location.pathname.slice(basePath.length);
  const pathDate = relativePath.match(/^\/([0-9]{4}-[0-9]{2}-[0-9]{2})\/?$/)?.[1];
  const requested = new URLSearchParams(location.search).get('date');

  function today() {
    const formatter = new Intl.DateTimeFormat('en-US', {
      timeZone,
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
    });
    const parts = Object.fromEntries(
      formatter.formatToParts(new Date()).map(({type, value}) => [type, value]),
    );
    return `${parts.year.padStart(4, '0')}-${parts.month}-${parts.day}`;
  }

  const dateText = dateRoute === 'fallback' ? pathDate : requested ?? today();
  const day = new Date(`${dateText}T00:00:00Z`);
  if (!/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(dateText) ||
      !Number.isFinite(day.getTime()) || day.toISOString().slice(0, 10) !== dateText) {
    const status = document.querySelector('#status');
    status.textContent = 'There is no paradigm for this date.';
    status.hidden = false;
    document.querySelector('[data-paradigm-content]')?.setAttribute('hidden', '');
    return;
  }

  const slugs = paradigms.split(' ');
  const offset = (day - new Date(`${epoch}T00:00:00Z`)) / dayInMs;
  const index = ((offset % slugs.length) + slugs.length) % slugs.length;
  const slug = slugs[index];
  if (dateRoute !== 'paradigm' || !requested || paradigm !== slug) {
    location.replace(`${basePath}/paradigm/${slug}/?date=${dateText}`);
    return;
  }

  const stamp = document.querySelector('time');
  const label = new Intl.DateTimeFormat('en-US', {
    timeZone: 'UTC',
    year: 'numeric',
    month: 'long',
    day: 'numeric',
    era: dateText.startsWith('0000-') ? 'short' : undefined,
  });
  stamp.dateTime = dateText;
  stamp.textContent = label.format(day);
})();
