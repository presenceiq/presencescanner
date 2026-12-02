// ---------------------------------------------------------------
// ALERTS TO MICHAEL (added 11 Oct 2026)
//
// When something stops scans from working for visitors (a daily cap is
// reached, the AI account runs out of credit, Google refuses our lookups),
// email PresenceScanner@gmail.com so Michael hears about it before a member
// does. Each kind of alert goes out at most once a day, using the same shared
// counter as the spending guard to remember what was sent. That counter moved
// off Upstash Redis and into D1 on 2 December 2026; api/_counter.js says why.
//
// An alert never blocks or slows a visitor's scan by more than one email
// call, and if sending fails it is only logged.
// ---------------------------------------------------------------

import { bump } from './_counter.js';

function today() { return new Date().toISOString().slice(0, 10); }

// True the first time this key is claimed today, false after that.
//
// ★ REWRITTEN 29 NOVEMBER 2026, AFTER THIS SENT MICHAEL 12 EMAILS IN 3 MINUTES.
// It used a conditional SET with its arguments in the path:
//   /set/<key>/1/EX/86400/NX
// A store that does not parse that form does a plain SET instead, answers OK
// every single time, and every failing scan sends another email. That is
// exactly what 12 emails looks like, and it could not be tested from the
// build sandbox, which cannot reach the store.
//
// So this uses an atomic increment instead, and the first caller of the day is
// the only one that gets 1, which is all this needs. Do not reintroduce the
// conditional SET.
//
// ★★ AND ON 2 DECEMBER 2026 THE UNDERLYING STORE TURNED OUT TO BE ARCHIVED.
// The free Upstash database had been put to sleep for inactivity, so no lock
// command of any shape could have worked that day. Whether it was already
// asleep on 29 November is not known. The counter now lives in D1, which does
// not archive, so the cause is gone either way.
async function firstToday(key) {
  try {
    const n = await bump('alert:' + key + ':' + today());
    if (n === null) return null;            // null means the lock could not run
    return n === 1;
  } catch (e) {
    return null;
  }
}

export async function alertOnce(key, subject, text) {
  try {
    const first = await firstToday(key);
    if (first === false) return;
    // first === null means the store could not be reached. Send anyway, because
    // a missed alert is worse than a repeated one, but say so in the email so
    // the cause is visible from the inbox instead of needing a code read.
    const footer = first === null
      ? '\n\nThis alert could not reach the store that stops it repeating, so you may get this more than once. That is worth fixing.'
      : '\n\nThis alert is sent at most once a day for this problem.';
    if (!process.env.RESEND_API_KEY) {
      console.error('ALERT (no email key): ' + subject + ' | ' + text);
      return;
    }
    const resp = await fetch('https://api.resend.com/emails', {
      method: 'POST',
      headers: {
        'Authorization': 'Bearer ' + process.env.RESEND_API_KEY,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        from: 'leads@presencescanner.ai',
        to: ['PresenceScanner@gmail.com'],
        subject: '[ALERT] ' + subject,
        text: text + footer,
      }),
    });
    if (!resp.ok) console.error('ALERT EMAIL FAILED status=' + resp.status);
  } catch (e) {
    console.error('ALERT error: ' + String(e).slice(0, 200));
  }
}
