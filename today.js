(() => {
  const root = document.documentElement;
  const formatter = new Intl.DateTimeFormat('en-US', {
    timeZone: 'America/Detroit',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  });
  const parts = Object.fromEntries(formatter.formatToParts(new Date())
    .map(({type, value}) => [type, value]));
  const today = `${parts.year}-${parts.month}-${parts.day}`;

  if (today >= root.dataset.first && today <= root.dataset.last) {
    location.replace(`/${today}/`);
  } else {
    document.addEventListener('DOMContentLoaded', () => {
      document.querySelector('#status').textContent = 'There is no paradigm scheduled for today.';
    });
  }
})();
