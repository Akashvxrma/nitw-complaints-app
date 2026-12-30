// Tokens are single-use and short-lived, so one is made at send time, never stored with a draft.
import { loadScript, TURNSTILE_SITE_KEY, TURNSTILE_SRC } from '../../auth/scripts';

export async function getTurnstileToken(): Promise<string | undefined> {
  const sitekey = TURNSTILE_SITE_KEY;
  if (!sitekey) return undefined;
  await loadScript(TURNSTILE_SRC);
  const turnstile = window.turnstile;
  if (!turnstile) throw new Error('The bot check did not load. Try again.');
  const holder = document.body.appendChild(Object.assign(document.createElement('div'), { className: 'turnstile-float' }));
  let widget: string | undefined;
  try {
    return await new Promise<string>((resolve, reject) => {
      const timer = setTimeout(() => reject(new Error('Bot check timed out')), 30_000);
      widget = turnstile.render(holder, {
        sitekey,
        theme: 'auto',
        callback: (token) => {
          clearTimeout(timer);
          resolve(token);
        },
        // Told at once instead of after 30 seconds. True means handled, so Cloudflare does not log it again.
        'error-callback': () => {
          clearTimeout(timer);
          reject(new Error('The bot check did not work. Check your connection and try again.'));
          return true;
        },
      });
    });
  } finally {
    if (widget) turnstile.remove(widget);
    holder.remove();
  }
}
