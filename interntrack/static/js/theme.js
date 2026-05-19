(function () {
  const STORAGE_KEY = 'it_theme';
  const ATTR        = 'data-theme';

  function resolvedTheme(preference) {
    if (preference === 'dark')  return 'dark';
    if (preference === 'light') return 'light';
    return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }

  function applyTheme(theme) {
    document.documentElement.setAttribute(ATTR, theme);
    document.documentElement.classList.remove('theme-dark', 'theme-light');
  }

  function syncButtons(preference) {
    document.querySelectorAll('[data-theme-btn]').forEach(btn => {
      btn.classList.toggle('active', btn.dataset.themeBtn === preference);
    });
  }

  function getCsrf() {
    // Read from <meta name="csrf-token"> — safe on both auth and public pages
    const meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.getAttribute('content') : '';
  }

  function persist(preference) {
    localStorage.setItem(STORAGE_KEY, preference);
    const endpoint = document.documentElement.dataset.themeEndpoint;
    if (!endpoint) return;
    fetch(endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCsrf() },
      body: JSON.stringify({ theme: preference }),
    }).catch(() => {});
  }

  function init() {
    const serverPref = document.documentElement.dataset.userTheme;
    const localPref  = localStorage.getItem(STORAGE_KEY);
    const preference = serverPref || localPref || 'system';

    applyTheme(resolvedTheme(preference));
    syncButtons(preference);

    document.querySelectorAll('[data-theme-btn]').forEach(btn => {
      btn.addEventListener('click', () => {
        const pref = btn.dataset.themeBtn;
        applyTheme(resolvedTheme(pref));
        syncButtons(pref);
        persist(pref);
      });
    });

    window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => {
      const cur = localStorage.getItem(STORAGE_KEY) || 'system';
      if (cur === 'system') applyTheme(resolvedTheme('system'));
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
