// ---------------------------------------------------------------
// POST-LINK CLICK COUNTER (added 1 January 2027)
//
// WHY THIS EXISTS. Michael asked a plain question: which Facebook post is
// working, so the good ones can be repeated. Nothing answered it. Every
// member page already fires GA4 events for phone, email and website taps,
// but GA4 is Google's and no session here can read it, so no number from it
// has ever been reported back to him. This writes the same kind of signal
// into his own D1, where it can be read and told to him without him opening
// anything.
//
// WHAT IT IS NOT. It counts a click on a link in a post. It does not count
// the person who reads the post, sees the member's phone number and calls
// them. By Michael's own account nine of ten callers say they never visited
// the site, so this is a FLOOR on interest, never a measure of it. Say that
// every time a number from here is quoted.
//
// THE SHAPE. A member page carries ?p=<tag> in the link used in a post. The
// page's own tracking script sees it and calls this endpoint once. Two rows
// go up per click, via the same bump() the scanner's spending guard uses:
//
//   click:<tag>:all          running total, never resets
//   click:<tag>:<UTC date>   that day only
//
// The tag is the posts table id, so row 176 is ?p=176 and the click rows are
// click:176:all and click:176:2027-01-01. That ties a click straight back to
// the group, the post type and the member it was about.
//
// WHY THE PARAMETER AND NOT A REDIRECT. A redirect link would have been less
// work, but Facebook builds the preview card by fetching the address in the
// post, and whether its crawler follows a redirect and keeps the right card
// was NOT verified. The real page address with a parameter on the end is the
// version that cannot break the card, and a query string does not change
// which og: tags Facebook reads.
//
// FAILS QUIET. A counter that throws must never break a member's page, so
// every path here returns 204 and the caller ignores the response.
// ---------------------------------------------------------------

import { bump } from './_counter.js';

// A tag is the posts table id, so digits only, and capped so a junk query
// string cannot write a huge key into the counters table.
const TAG = /^[0-9]{1,9}$/;

export default async function handler(req, res) {
  // No body is ever returned. 204 on every path, including the bad ones.
  const done = () => {
    res.setHeader('Cache-Control', 'no-store');
    res.status(204).end();
  };

  try {
    const tag = String((req.query && req.query.p) || '').trim();
    if (!TAG.test(tag)) return done();

    const day = new Date().toISOString().slice(0, 10);

    // Both writes are fire and forget. bump() already returns null rather
    // than throwing when D1 cannot be reached.
    await Promise.all([
      bump('click:' + tag + ':all'),
      bump('click:' + tag + ':' + day),
    ]);
  } catch (e) {
    // Swallowed on purpose. Nothing a visitor does should surface here.
    console.error('HIT ' + String(e).slice(0, 200));
  }

  return done();
}
