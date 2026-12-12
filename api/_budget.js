// ---------------------------------------------------------------
// SPENDING GUARD (added 6 Oct 2026)
//
// Every call to Google or to the AI costs Michael money. This caps how many
// paid calls can happen per day, two ways:
//   - per visitor (by IP address), so one person can't run up the bill
//   - across the whole site, so even someone switching IP addresses hits a
//     hard daily ceiling
// Counters live in the `counters` table of the ps-ops D1 database (moved off
// Upstash Redis on 2 December 2026, see api/_counter.js for why) and reset on
// their own at midnight UTC because the key carries the date.
//
// OWNER BYPASS: IPs listed in the OWNER_IPS env var skip the per-visitor
// limit (same as the scan limiter) but still count toward the site-wide cap.
//
// If the store isn't configured, calls are allowed (same as the scan
// limiter) and a warning is logged. The hard stop for real money is the
// spending cap set in Google Cloud and in the Anthropic console.
// ---------------------------------------------------------------

// Daily limits. Change a number here to raise or lower a cap.
// 11 Oct 2026: scan 40 -> 80 and google 60 -> 200 for the Facebook push, with
// email alerts at 80% and at the cap (see _alert.js).
export const LIMITS = {
  // 12 Dec 2026: site-wide caps raised ahead of emailing all 63 members and
  // asking them to scan themselves. At the old numbers the AI check capped at
  // 60 against 63 members, so the last few would have got a report with the
  // check silently missing and no question step, and the better the response
  // the more people it would hit. Per-visitor caps are unchanged: those are
  // the ones that stop a single person running up the bill.
  google:  { perIp: 10,  site: 400, perBiz: 10 },  // business lookups (places, findplace, resolveplace); a real scan uses 1 to 3
  mapsrank:{ perIp: 6,   site: 60  },              // Google Maps rank check
  scan:    { perIp: 3,   site: 150, perBiz: 3  },  // full AI scans (the per-IP 3 matches the old limiter)
  advisor: { perIp: 25,  site: 450 },              // advisor chat messages (7 per visit) and the short search-phrase call
  // 12 Dec 2026: 3/30/3 raised to 6/60/6 for the question picker added under
  // the result. The automatic check spends 1, so at the old numbers a visitor
  // could click 2 of the 4 questions and the third would be refused. Each call
  // is one web search, $10 per 1,000 per Anthropic's docs, so the worst day at
  // the new site cap is about 60 cents.
  aicheck: { perIp: 6,   site: 150, perBiz: 6  },  // AI assistant check (1 web search each)
  sab:     { perIp: 4,   site: 30,  perBiz: 3  },  // second-chance lookup for hidden-address businesses (up to 2 Google searches each)
};

// ---------------------------------------------------------------
// PER-BUSINESS CAP (added 2 December 2026)
//
// The per-IP cap above is the easy one to walk around: a VPN or switching to
// cell data hands someone a fresh allowance every time. This one counts the
// BUSINESS being scanned instead, and changing networks does not change the
// name typed into the box, so it holds where the IP cap does not.
//
// It reads the name out of the request body rather than making every endpoint
// pass it in, because the name is already there under one of a few field
// names. places.js sends bizName, findplace.js sends name, resolveplace.js
// sends a placeId which identifies one business just as well, and index.html
// sends subject on a scan. So four of the five endpoints needed no change.
//
// perBiz is OPTIONAL. A bucket without it is not capped this way: mapsrank is
// cheap, and advisor is a chat about a business already scanned, so capping it
// per business would cut somebody off mid-conversation.
//
// What this does NOT stop: a bot walking through hundreds of DIFFERENT
// businesses. Each new name gets its own allowance. The site-wide cap is what
// catches that, and Vercel's Firewall is the thing that would keep a bot off
// the door rather than rationing it.
function subjectOf(req) {
  const b = req.body || {};
  const raw = b.bizName || b.name || b.subject || b.placeId || '';
  // Squashed to letters and digits so "Joe's Plumbing", "joes plumbing" and
  // "Joes  Plumbing!" all count as the same business.
  return String(raw).toLowerCase().replace(/[^a-z0-9]/g, '').slice(0, 60);
}

import { alertOnce } from './_alert.js';
import { bump } from './_counter.js';
// Who counts as Michael. Moved out of this file on 2 December 2026 so the
// emailed-report limits can use the same answer. See api/_owner.js for why the
// IP list was not enough.
import { isOwner, ipOf } from './_owner.js';

// What each cap blocks, for the alert email. Maps rank and the AI check are
// left out: when they hit their cap the report just skips that check.
const WHAT = {
  google:  'Business lookups. New visitors will see a "reached its limit for today" message instead of finding their business.',
  scan:    'Full scans. New visitors will see a "reached its limit for today" message.',
  advisor: 'Advisor chat replies.',
  sab:     'The second-chance lookup for businesses that hide their address. Those businesses may be told we could not find their listing.',
};

function today() { return new Date().toISOString().slice(0, 10); }

// One line now. The store, the atomic increment and the daily reset all live
// in api/_counter.js, shared with the alert lock.
const incr = bump;

// Returns { ok: true } or { ok: false, message }.
export async function spend(req, bucket) {
  const lim = LIMITS[bucket];
  if (!lim) return { ok: true };
  const ip = ipOf(req);
  // Worked out once. Michael scans the same business over and over on purpose,
  // so he skips the per-visitor AND the per-business cap. He still counts
  // toward the site-wide one.
  const owner = isOwner(req);
  try {
    // Per-visitor first, so one visitor who is over their limit can't also
    // use up the site-wide allowance for everyone else.
    if (!owner) {
      const mine = await incr('bg:' + bucket + ':ip:' + today() + ':' + ip);
      if (mine === null) {
        console.error('Spending guard: counter store unavailable, allowing ' + bucket);
        return { ok: true };
      }
      if (mine > lim.perIp) {
        return { ok: false, message: bucket === 'scan'
          ? "You've reached your daily limit of " + lim.perIp + ' free scans. Please come back tomorrow!'
          : "You've reached today's limit. Please come back tomorrow!" };
      }
    }
    // Per business, after the per-visitor check and before the site-wide one.
    // Owners skip it for the same reason they skip the per-visitor cap: this is
    // Michael's own tool and he scans the same business repeatedly on purpose.
    if (lim.perBiz && !owner) {
      const subj = subjectOf(req);
      if (subj) {
        const biz = await incr('bg:' + bucket + ':biz:' + today() + ':' + subj);
        if (biz !== null && biz > lim.perBiz) {
          console.error('Spending guard: per-business cap reached for ' + bucket + ' on ' + subj);
          return { ok: false, message: bucket === 'scan'
            ? 'This business has already been checked ' + lim.perBiz + ' times today. Please come back tomorrow!'
            : "You've reached today's limit for this business. Please come back tomorrow!" };
        }
      }
    }
    const site = await incr('bg:' + bucket + ':site:' + today());
    if (site !== null && WHAT[bucket]) {
      if (site === Math.ceil(lim.site * 0.8)) {
        await alertOnce('warn:' + bucket, 'PresenceScanner has used 80% of today\'s ' + bucket + ' limit',
          'Today ' + site + ' of ' + lim.site + ' ' + bucket + ' calls are used. When the limit is reached, this stops: ' + WHAT[bucket] +
          '\n\nThe limit resets at midnight UTC (8 PM Eastern). To raise it, change the number for ' + bucket + ' in api/_budget.js.');
      } else if (site === lim.site + 1) {
        await alertOnce('cap:' + bucket, 'PresenceScanner hit today\'s ' + bucket + ' limit',
          'All ' + lim.site + ' ' + bucket + ' calls for today are used. This is now stopped: ' + WHAT[bucket] +
          '\n\nThe limit resets at midnight UTC (8 PM Eastern). To raise it, change the number for ' + bucket + ' in api/_budget.js.');
      }
    }
    if (site !== null && site > lim.site) {
      console.error('Spending guard: site-wide daily cap reached for ' + bucket + ' (' + lim.site + ')');
      return { ok: false, message: 'PresenceScanner has reached its limit for today. Please try again tomorrow.' };
    }
    return { ok: true };
  } catch (e) {
    console.error('Spending guard error, allowing ' + bucket + ': ' + String(e).slice(0, 200));
    return { ok: true };
  }
}

export function refused(res, message) {
  return res.status(429).json({ rateLimited: true, error: message });
}
