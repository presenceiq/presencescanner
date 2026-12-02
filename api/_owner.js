// ---------------------------------------------------------------
// IS THIS MICHAEL? (added 2 December 2026)
//
// His standing instruction when the caps were built: "3 scans per day per user
// is the max, maybe even 2. except for me." The "except for me" was handled by
// an OWNER_IPS list, and on 2 December that failed him: the list was last
// edited on 26 May, his address had moved since, and he hit his own 3-scan cap
// mid-test. Proved off the data rather than guessed: the counter
// bg:scan:ip:2026-12-02:71.228.72.124 existed at all, and the guard only
// creates a per-visitor counter for somebody it does NOT treat as the owner.
//
// AN IP LIST WAS NEVER GOING TO HOLD. Comcast rotates his home address, and
// his phone on cell data is a different address again, so the list had to be
// re-pasted to keep working and silently stopped working in between.
//
// So the owner is now a KEY he holds, not an address he happens to have.
// He visits the scanner once with ?mine=<key> on the end. The page stores that
// value in a cookie for a year (see public/index.html), and every call the
// page makes after that carries the cookie on its own, which is why this
// needed no change at any of the seven endpoints that spend money.
//
// SETUP, ONE TIME: OWNER_KEY in Vercel on the presencescanner project, set to
// the same value he puts in the address. OWNER_IPS still works and is checked
// second, so nothing breaks while the key is being set up.
//
// The key is the secret, not the cookie. Anybody who learns the key can skip
// the caps, which is why it is a random string rather than something guessable,
// and why the real stop on money remains the spending cap set in Google Cloud
// and in the Anthropic console.
// ---------------------------------------------------------------

export function ipOf(req) {
  const xff = req.headers['x-forwarded-for'];
  if (xff) return String(xff).split(',')[0].trim();
  return String(req.headers['x-real-ip'] || 'unknown').trim();
}

export function isOwner(req) {
  // The key first, because it is the one that keeps working.
  const key = String(process.env.OWNER_KEY || '').trim();
  if (key) {
    const m = String(req.headers.cookie || '').match(/(?:^|;\s*)ps_owner=([^;]*)/);
    if (m) {
      let v = m[1];
      try { v = decodeURIComponent(v); } catch (e) { /* keep the raw value */ }
      if (v === key) return true;
    }
  }
  // The old address list, kept so nothing breaks before the key is set.
  const list = String(process.env.OWNER_IPS || '').split(',').map(function (s) { return s.trim(); }).filter(Boolean);
  return list.includes(ipOf(req));
}
