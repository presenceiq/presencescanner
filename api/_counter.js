// ---------------------------------------------------------------
// SHARED DAILY COUNTER (added 2 December 2026)
//
// One place for every counter the scanner keeps: the spending guard's
// per-visitor and site-wide caps, and the lock that stops an alert email
// repeating. Both used to talk to Upstash Redis directly with INCR and
// EXPIRE, and both had their own copy of that code.
//
// WHY IT MOVED OFF UPSTASH. On 2 December the Vercel runtime logs showed
// "Spending guard error, allowing scan: TypeError: fetch failed" on three
// separate routes, and Vercel's own Storage page said why: "Archived due to
// inactivity. Your database has been archived due to inactivity." The free
// Upstash database had been put to sleep, so every counter call failed and
// the guard waved everything through. The caps had not been enforced for an
// unknown length of time.
//
// Restoring it was the obvious fix and it is the wrong one. A free Upstash
// database archives when it goes idle, and this scanner is idle by nature:
// roughly a dozen outside businesses used it in four months. It would go
// quiet and archive again. D1 does not archive for inactivity, the ps-ops
// database has run since October on almost no traffic, and the scanner
// already holds a D1 token for the scans table.
//
// NOTE ON THE ALERT STORM OF 29 NOVEMBER. That day one alert sent 12 emails
// in 3 minutes and it was diagnosed as a bad lock command and rewritten. The
// lock lives in this same store. Whether the database was already archived
// that day is NOT known and was not guessed at, but the two faults share one
// cause and this change removes it either way.
//
// The key carries the date, so a counter resets on its own at midnight UTC
// and yesterday's rows simply stop being read. Rows are a few bytes each and
// nothing deletes them, which is deliberate: a year of them is a few thousand
// rows against a free tier measured in millions. To tidy up one day:
//   DELETE FROM counters WHERE first_seen < date('now','-30 days');
//
// Returns the new count, or null when the store cannot be reached. null is
// what both callers treat as "unavailable", and both fail OPEN on purpose:
// the real stop on money is the spending cap set in Google Cloud and in the
// Anthropic console, not this.
// ---------------------------------------------------------------

// Neither of these is a secret, so they are hardcoded and the whole setup is
// one environment variable. Same as api/lead.js.
const CF_ACCOUNT = 'e6c4c9de441e803f1cd191a2950aab62';
const CF_DB = 'fec49279-0891-4473-ad63-4c5750467121';

export async function bump(key) {
  const token = process.env.CF_D1_TOKEN;
  if (!token) return null;
  const r = await fetch(
    'https://api.cloudflare.com/client/v4/accounts/' + CF_ACCOUNT +
      '/d1/database/' + CF_DB + '/query',
    {
      method: 'POST',
      headers: {
        Authorization: 'Bearer ' + token,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        // ON CONFLICT ... RETURNING is one atomic statement, so two visitors
        // hitting it at the same moment cannot both read the same number.
        sql:
          'INSERT INTO counters (k, n, first_seen) VALUES (?, 1, ?) ' +
          'ON CONFLICT(k) DO UPDATE SET n = counters.n + 1 RETURNING n',
        params: [key, new Date().toISOString()],
      }),
    }
  );
  if (!r.ok) {
    const t = await r.text().catch(() => '');
    console.error('COUNTER HTTP ' + r.status + ' ' + t.slice(0, 300));
    return null;
  }
  const d = await r.json();
  // D1's REST shape: { result: [ { results: [ { n: 3 } ] } ] }
  const n =
    d && d.result && d.result[0] && d.result[0].results && d.result[0].results[0]
      ? parseInt(d.result[0].results[0].n, 10)
      : NaN;
  return Number.isFinite(n) ? n : null;
}
