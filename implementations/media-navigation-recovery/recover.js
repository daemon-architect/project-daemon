(async () => {
  const status = document.getElementById('status');
  try {
    if ('serviceWorker' in navigator) {
      const registrations = await navigator.serviceWorker.getRegistrations();
      for (const registration of registrations) {
        const scope = new URL(registration.scope);
        const worker = registration.active || registration.waiting || registration.installing;
        if (scope.origin !== location.origin || scope.pathname !== '/' || !worker) continue;
        const script = new URL(worker.scriptURL);
        if (script.origin !== location.origin || script.pathname !== '/sw.js') continue;
        try { await registration.update(); } catch (_) { /* Unregister remains explicit. */ }
        await registration.unregister();
      }
    }
    status.textContent = 'Legacy offline handler removed. Opening Prowlarr…';
    location.replace('/prowlarr/');
  } catch (_) {
    status.textContent = 'Browser recovery could not finish. Open Prowlarr using the link below.';
  }
})();
