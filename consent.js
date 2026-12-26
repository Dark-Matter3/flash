/**
 * Cookie consent and consent-gated measurement.
 *
 * Nothing from Google Analytics is loaded, stored or sent until the visitor
 * accepts analytics. Withdrawing removes its cookies and reloads the page, so
 * the tag is no longer running. Never pass personal data to track().
 */
(function () {
  const STORAGE_KEY = 'flash-consent';
  const VERSION = 1; // Raise when the purposes change: visitors are asked again.
  const GA_ID = 'G-M48DC2MH5L';
  const measured = document.documentElement.hasAttribute('data-measure');

  const TEXT = {
    en: {
      title: 'Your privacy', policy: 'privacy.html', policyLabel: 'Privacy Policy',
      body: 'With your permission we use Google Analytics to see how visitors find and use this site. The site works the same if you say no.',
      accept: 'Accept all', reject: 'Reject all', prefs: 'Preferences', save: 'Save choice',
      necessary: 'Necessary', necessaryText: 'Remembers this choice and your theme. Always on.',
      analytics: 'Analytics', analyticsText: 'Google Analytics cookies: visits, campaign and referrer, demo use, store and waitlist clicks.',
    },
    tr: {
      title: 'Gizliliğiniz', policy: 'privacy-tr.html', policyLabel: 'Gizlilik Politikası',
      body: 'İzin verirseniz, ziyaretçilerin siteyi nasıl bulduğunu ve kullandığını görmek için Google Analytics kullanırız. Reddetseniz de site aynı şekilde çalışır.',
      accept: 'Tümünü kabul et', reject: 'Tümünü reddet', prefs: 'Tercihler', save: 'Seçimi kaydet',
      necessary: 'Zorunlu', necessaryText: 'Bu seçiminizi ve temanızı hatırlar. Her zaman açık.',
      analytics: 'Analitik', analyticsText: 'Google Analytics çerezleri: ziyaretler, kampanya ve yönlendiren site, demo kullanımı, mağaza ve bekleme listesi tıklamaları.',
    },
    es: {
      title: 'Tu privacidad', policy: 'privacy-es.html', policyLabel: 'Política de privacidad',
      body: 'Con tu permiso usamos Google Analytics para saber cómo llegan los visitantes y cómo usan este sitio. Si lo rechazas, el sitio funciona igual.',
      accept: 'Aceptar todo', reject: 'Rechazar todo', prefs: 'Preferencias', save: 'Guardar elección',
      necessary: 'Necesarias', necessaryText: 'Recuerdan esta elección y tu tema. Siempre activas.',
      analytics: 'Analítica', analyticsText: 'Cookies de Google Analytics: visitas, campaña y sitio de origen, uso de la demo, clics a la tienda y a la lista de espera.',
    },
  };
  const pageLang = document.documentElement.lang;
  const wanted = pageLang === 'tr' || pageLang === 'es' ? pageLang : (navigator.language || 'en').slice(0, 2);
  const lang = TEXT[wanted] ? wanted : 'en';
  const t = TEXT[lang];

  let started = false;
  let memoryChoice = null; // Used when storage is blocked.
  let banner = null;

  function read() {
    try {
      const saved = JSON.parse(localStorage.getItem(STORAGE_KEY));
      return saved && saved.v === VERSION ? saved : null;
    } catch (error) {
      return memoryChoice;
    }
  }

  function write(analytics) {
    memoryChoice = { v: VERSION, analytics, at: new Date().toISOString() };
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(memoryChoice));
    } catch (error) { /* the choice then lasts for this page */ }
  }

  /** Remove analytics storage, including what earlier visits set without asking. */
  function clearAnalyticsStorage() {
    const host = location.hostname;
    const parent = host.split('.').slice(-2).join('.');
    const domains = ['', host, '.' + host, '.' + parent];
    document.cookie.split(';').forEach((entry) => {
      const name = entry.split('=')[0].trim();
      if (!/^_ga($|_)/.test(name)) return;
      domains.forEach((domain) => {
        document.cookie = name + '=; Max-Age=0; path=/' + (domain ? '; domain=' + domain : '');
      });
    });
    try {
      indexedDB.deleteDatabase('firebase-installations-database');
    } catch (error) { /* not supported */ }
  }

  function gtag() {
    window.dataLayer.push(arguments);
  }

  function startAnalytics() {
    if (started || !measured) return;
    started = true;
    window['ga-disable-' + GA_ID] = false;
    window.dataLayer = window.dataLayer || [];
    gtag('consent', 'default', {
      analytics_storage: 'granted',
      ad_storage: 'denied',
      ad_user_data: 'denied',
      ad_personalization: 'denied',
    });
    gtag('js', new Date());
    gtag('config', GA_ID, {
      allow_google_signals: false,
      allow_ad_personalization_signals: false,
      cookie_domain: 'none',
    });
    const tag = document.createElement('script');
    tag.async = true;
    tag.src = 'https://www.googletagmanager.com/gtag/js?id=' + GA_ID;
    document.head.appendChild(tag);
  }

  function track(name, params) {
    if (started && read()?.analytics) gtag('event', name, params || {});
  }

  function choose(analytics) {
    const wasStarted = started;
    write(analytics);
    close();
    if (analytics) {
      startAnalytics();
    } else {
      window['ga-disable-' + GA_ID] = true;
      clearAnalyticsStorage();
      if (wasStarted) location.reload();
    }
  }

  function close() {
    if (banner) banner.remove();
    banner = null;
  }

  function open(fromControl) {
    close();
    const current = read();
    banner = document.createElement('div');
    banner.className = 'consent';
    banner.lang = lang;
    banner.setAttribute('role', 'dialog');
    banner.setAttribute('aria-labelledby', 'consent-title');
    banner.innerHTML =
      '<h2 id="consent-title" class="consent__title">' + t.title + '</h2>' +
      '<p class="consent__body">' + t.body + ' <a href="' + t.policy + '">' + t.policyLabel + '</a></p>' +
      '<div class="consent__options" hidden>' +
      '<label><input type="checkbox" checked disabled> <span><strong>' + t.necessary + '</strong> ' + t.necessaryText + '</span></label>' +
      '<label><input type="checkbox" data-consent="analytics"> <span><strong>' + t.analytics + '</strong> ' + t.analyticsText + '</span></label>' +
      '<button type="button" class="consent__button" data-consent="save">' + t.save + '</button>' +
      '</div>' +
      '<div class="consent__actions">' +
      '<button type="button" class="consent__button" data-consent="accept">' + t.accept + '</button>' +
      '<button type="button" class="consent__button" data-consent="reject">' + t.reject + '</button>' +
      '<button type="button" class="consent__button consent__button--quiet" data-consent="prefs" aria-expanded="false">' + t.prefs + '</button>' +
      '</div>';
    const box = banner.querySelector('input[data-consent="analytics"]');
    box.checked = current?.analytics === true;
    const options = banner.querySelector('.consent__options');
    const prefs = banner.querySelector('[data-consent="prefs"]');
    banner.addEventListener('click', (event) => {
      const action = event.target.closest('button')?.dataset.consent;
      if (action === 'accept') choose(true);
      else if (action === 'reject') choose(false);
      else if (action === 'save') choose(box.checked);
      else if (action === 'prefs') {
        options.hidden = !options.hidden;
        prefs.setAttribute('aria-expanded', String(!options.hidden));
      }
    });
    banner.addEventListener('keydown', (event) => {
      if (event.key === 'Escape' && read()) close();
    });
    document.body.appendChild(banner);
    if (fromControl) banner.querySelector('[data-consent="accept"]').focus();
  }

  window.FlashConsent = { track, open: () => open(true) };

  document.addEventListener('click', (event) => {
    if (!event.target.closest('[data-consent-open]')) return;
    event.preventDefault();
    open(true);
  });
  // A choice withdrawn in another tab applies here too.
  window.addEventListener('storage', (event) => {
    if (event.key === STORAGE_KEY && started && !read()?.analytics) location.reload();
  });

  const choice = read();
  if (choice?.analytics) startAnalytics();
  else clearAnalyticsStorage();
  if (!choice) open(false);
})();
