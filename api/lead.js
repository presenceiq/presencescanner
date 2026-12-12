// /api/lead  — PresenceScanner lead-capture email
// Fires AFTER a full scan completes (not on submit), so it carries the results.
// Emails a structured, consistent record to PresenceScanner@gmail.com via Resend,
// AND writes the same record as a row in the `scans` table of the ps-ops D1
// database (added 2 December 2026, see the long note beside that code below).
// The email is for reading one at a time. The table is for counting, sorting and
// seeing a business scan itself more than once. RESEND_API_KEY and CF_D1_TOKEN
// live in Vercel env vars, never in this file.

// EMAIL TYPO FLAG, added 12 Dec 2026. The scanner now blocks the obvious
// typos at the box, but this is the backstop: it prints a warning beside a
// suspect address on the lead email so Michael sees it without reading every
// lead closely. A member who typed "fixitprosfl@gmail.comf" scanned, asked
// for his report and got nothing, and only a careful read caught it.
//
// COSTS NOTHING. Two regex tests against a string already in memory, run
// before the single outbound call to Resend. No model call, no extra request.
//
// A BLOCKLIST, NOT AN ALLOWLIST, for the same reason as in the scanner:
// every string below is not a real top-level domain or a real mail host, so
// it cannot warn on a genuine address. It only catches what it names, so a
// valid address that simply isn't theirs still passes silently.
const BAD_TLD = /\.(comf|comm|comn|como|coma|comb|comc|cpm|copm|conm|con|cno|cmo|ocm|vom|xom|clm|cim|col|ner|nte|nett|ogr|orgg|rog|edi)$/i;
const BAD_MAILHOST = /@(gmial|gmai|gmil|gnail|gmaill|gamil|gmaul|hotmial|hotmai|hotmil|yaho|yahooo|yahool|outlok|outloo|comcat|comcas|aoll|icluod|iclod)\./i;

function emailWarning(a) {
  a = String(a || "").trim();
  if (!a) return "";
  if (!/^[^\s@]+@[^\s@]+\.[A-Za-z]{2,}$/.test(a)) return "   <-- CHECK THIS, it is not a complete address. The report did not reach them.";
  if (BAD_MAILHOST.test(a)) return "   <-- CHECK THIS, the provider name looks misspelled. The report did not reach them.";
  if (BAD_TLD.test(a)) return "   <-- CHECK THIS, the ending is not a real domain. The report did not reach them.";
  return "";
}

export default async function handler(req, res) {
  if (req.method !== "POST") {
    return res.status(405).json({ error: "Method not allowed" });
  }

  try {
    if (!process.env.RESEND_API_KEY) {
      console.error("RESEND_API_KEY is MISSING from environment");
      return res.status(500).json({ error: "no api key in environment" });
    }

    const b = req.body || {};

    // ------------------------------------------------------------------
    // FOLLOW-UP QUESTIONS. Added 12 December 2026, after Michael asked:
    // "when I click on the other questions that you asked me to, shouldn't
    // they also trigger an updated email to me as well?"
    //
    // They should, and they didn't. The four questions under the result
    // called /api/aicheck directly and nothing else. The answers showed on
    // the owner's screen and vanished: no email, and the `scans` row kept
    // only the FIRST question. Four scans of VoltWave on 12 December left
    // one row holding one question, which is how a day of real evidence
    // about what the AI names nearly got thrown away.
    //
    // DELIBERATELY NOT A NEW ROW. One scan is one row. A follow-up appends
    // to the row that is already there, same reasoning as emailLater below,
    // so counting scans off this table stays honest.
    // ------------------------------------------------------------------
    if (b.followUp === true) {
      const fBiz  = (b.bizName  || "").toString().trim();
      const fCity = (b.city     || "").toString().trim();
      const fQ    = (b.question || "").toString().trim().slice(0, 300);
      const fLine = (b.result   || "").toString().trim().slice(0, 900);
      const fNamed = b.named === true;
      if (!fBiz || !fQ) return res.status(400).json({ error: "missing business or question" });

      const fSubject = (b.mine === true ? "[MY SCAN] " : "")
        + "Follow-up question — " + fBiz + (fCity ? ", " + fCity : "")
        + (fNamed ? " — NAMED" : " — not named");
      const fBody = [
        "DATE       " + new Date().toISOString().slice(0, 10),
        "BUSINESS   " + fBiz,
        "CITY       " + (fCity || "(not provided)"),
        "",
        "They clicked a follow-up question under their result.",
        "",
        "QUESTION   " + fQ,
        "ANSWER     " + (fLine || "(no readable answer)"),
        "",
        "This is a follow-up on a scan already emailed to you earlier.",
        "It is appended to that scan's row, not counted as a new scan."
      ].join("\n");

      // Append to the scan row. Its own try/catch: a database problem must
      // never stop the email, which is the part Michael actually reads.
      try {
        if (process.env.CF_D1_TOKEN) {
          const stamp = "\n[" + new Date().toISOString() + "] "
            + (fNamed ? "NAMED" : "not named") + " for \"" + fQ + "\" :: " + fLine;
          const upf = await fetch(
            "https://api.cloudflare.com/client/v4/accounts/e6c4c9de441e803f1cd191a2950aab62"
              + "/d1/database/fec49279-0891-4473-ad63-4c5750467121/query",
            { method: "POST",
              headers: { "Authorization": "Bearer " + process.env.CF_D1_TOKEN, "Content-Type": "application/json" },
              body: JSON.stringify({
                sql: "UPDATE scans SET follow_ups = COALESCE(follow_ups,'') || ?"
                   + " WHERE id = (SELECT MAX(id) FROM scans WHERE biz_name = ?)",
                params: [stamp, fBiz]
              }) }
          );
          if (!upf.ok) {
            const ut = await upf.text().catch(() => "");
            console.error("D1 FOLLOWUP APPEND FAILED status=" + upf.status + " body=" + ut.slice(0, 400));
          }
        }
      } catch (fErr) {
        console.error("D1 FOLLOWUP APPEND ERROR " + String(fErr).slice(0, 300));
      }

      const fResp = await fetch("https://api.resend.com/emails", {
        method: "POST",
        headers: { "Authorization": "Bearer " + process.env.RESEND_API_KEY, "Content-Type": "application/json" },
        body: JSON.stringify({
          from: "PresenceScanner <leads@presencescanner.ai>",
          to: ["PresenceScanner@gmail.com"],
          subject: fSubject,
          text: fBody
        })
      });
      if (!fResp.ok) {
        const ft = await fResp.text().catch(() => "");
        console.error("FOLLOWUP EMAIL FAILED status=" + fResp.status + " body=" + ft.slice(0, 400));
        return res.status(502).json({ error: "send failed" });
      }
      return res.status(200).json({ ok: true, followUp: true });
    }

    const bizName = (b.bizName || "").toString().trim();
    const website = (b.website || "").toString().trim();
    const phone   = (b.phone   || "").toString().trim();
    // The phone on the matched Google listing, sent from 2 December 2026. Most
    // people type a business name and a city and nothing else, so `phone` is
    // usually empty while Google's number sits on their results screen unused.
    const gbpPhone = (b.gbpPhone || "").toString().trim();
    const city    = (b.city    || "").toString().trim();
    const matchedAddress = (b.matchedAddress || "").toString().trim();
    // How the Google profile was (or wasn't) found. Lets the MATCHED line say
    // what our LOOKUP did, never what exists — an empty lookup is not proof a
    // business has no Google listing (service-area businesses are often missed).
    //   "owner-says-listed" = owner says they have a listing we couldn't find
    //   "owner-says-none"   = owner chose "I don't have a Google Business Profile yet"
    //   anything else       = lookup found nothing; owner typed details by hand
    const gbpStatus = (b.gbpStatus || "").toString().trim();
    const listingUrl = (b.listingUrl || "").toString().trim();
    // Direct link to the Google listing our lookup matched (built from its
    // Google ID). Lets Michael see photos, reviews and what the listing says
    // before he calls. Only sent when Google itself returned the listing.
    const googleListing = (b.googleListing || "").toString().trim();
    const mapsRank = (b.mapsRank || "").toString().trim().slice(0, 200);
    const aiCheck = (b.aiCheck || "").toString().trim().slice(0, 900);
    const websiteScan = (b.websiteScan || "").toString().trim();
    const builder = (b.builder || "").toString().trim().slice(0, 60);
    const email   = (b.email   || "").toString().trim();
    const overallScore = (b.overallScore === 0 || b.overallScore) ? b.overallScore : null;
    const overallGrade = (b.overallGrade || "").toString().trim();
    const components = (b.components && typeof b.components === "object") ? b.components : {};
    const topIssues = Array.isArray(b.topIssues) ? b.topIssues : [];
    const isMine = b.mine === true;
    // True when the person skipped the email on the form, saw the results, and
    // then asked for the report by email (added 7 Oct 2026). Same record as the
    // first lead email, now with their email address.
    const emailLater = b.emailLater === true;
    const hasDirPage = (b.hasDirPage || "").toString().trim(); // "yes" / "no" / ""
    // "2 of 5" when too few sections were scored for the customer to be shown an
    // overall number. Michael still sees the internal number, clearly marked.
    const partial = (b.partial || "").toString().trim().slice(0, 20);
    const basis = (b.basis || "").toString().trim().slice(0, 200);
    // How the visitor arrived, sent from 2 December 2026. `referrer` is the page
    // they came from and `landingPage` is the scanner address they hit, which
    // carries any ?utm_source= from a tagged link. An empty referrer is an
    // answer rather than a gap: typed, bookmarked, or sent by something that
    // strips it, and AI assistants strip it. Before this the lead record could
    // not say which post, group or page produced a scan.
    const referrer = (b.referrer || "").toString().trim().slice(0, 400);
    const landingPage = (b.landingPage || "").toString().trim().slice(0, 400);

    if (!bizName && !city && !website) {
      return res.status(200).json({ ok: false, skipped: "no identifying info" });
    }

    // Date in Eastern time (America/New_York) — Michael schedules follow-ups
    // off this, so it must be his local date, not UTC. en-CA gives YYYY-MM-DD.
    const dateStr = new Date().toLocaleDateString("en-CA", { timeZone: "America/New_York" });

    // Subject: useful data up front. Michael's own scans are tagged so his 25
    // member scans don't look like real inbound leads.
    let subject = (isMine ? "[MY SCAN] " : "") + (emailLater ? "Email added after results — " : (isMine ? "" : "New scan — ")) + (bizName || "Unknown business");
    if (city) subject += ", " + city;
    if (partial) subject += " — partial check (" + partial + ")";
    else if (overallScore !== null) subject += " — " + overallScore + "/100";
    // Put it in the subject too. The body line only helps on a lead he opens;
    // this one is readable from the inbox list across a day of scans.
    if (emailWarning(email)) subject += " [BAD EMAIL]";

    // Body = a clean, consistently-structured record (same fields, same order,
    // every time) so it reads well AND any future database can ingest it.
    const lines = [];
    lines.push("DATE       " + dateStr);
    lines.push("BUSINESS   " + (bizName || "(not given)"));
    if (city)    lines.push("CITY       " + city);
    let matchedLine;
    if (matchedAddress) {
      matchedLine = matchedAddress;
    } else if (gbpStatus === "owner-says-listed") {
      matchedLine = "Our Google lookup found no matching listing. The owner says one exists"
        + (listingUrl ? ". Their link: " + listingUrl : " (no link given).");
    } else if (gbpStatus === "owner-says-none") {
      matchedLine = "Our Google lookup found no matching listing, and the owner chose \"I don't have a Google Business Profile yet.\" Check Google Maps before relying on that.";
    } else {
      matchedLine = "Our Google lookup found no matching listing. Check Google Maps before telling them they don't have one.";
    }
    lines.push("MATCHED    " + matchedLine);
    // Links sit bare at the END of their line, with nothing after them. Gmail
    // was treating the old closing ">" as part of the link, which made a 404.
    if (googleListing) lines.push("LISTING    " + googleListing);
    if (mapsRank) lines.push("MAPS RANK  " + mapsRank);
    if (aiCheck) lines.push("AI CHECK   " + aiCheck);
    if (phone) lines.push("PHONE      " + phone);
    else if (gbpPhone) lines.push("PHONE      " + gbpPhone
      + "   (from their Google listing, not typed on the form)");
    lines.push("EMAIL      " + (email || "(not provided)") + emailWarning(email));
    if (website) lines.push("WEBSITE    " + website);
    if (builder) lines.push("BUILT WITH " + builder);
    if (websiteScan) lines.push("WEBSITE SCAN  " + (/^page built by code/.test(websiteScan) ? websiteScan : "could not reach site (" + websiteScan + ")"));
    lines.push("DIR MEMBER " + (hasDirPage === "yes" ? "Yes" : hasDirPage === "no" ? "No" : "(not provided)"));
    // Arrival. The explanation for an empty referrer goes on the line that has
    // no link on it, so nothing ever sits after a URL. Gmail turns trailing
    // characters into part of the link, which is what made a 404 once before.
    if (referrer) lines.push("CAME FROM  " + referrer);
    else lines.push("CAME FROM  the browser sent nothing, which means typed, bookmarked, or a link that strips it. AI assistants strip it.");
    if (landingPage) lines.push("LANDED ON  " + landingPage);
    lines.push("");
    if (partial) {
      lines.push("OVERALL    PARTIAL CHECK: only " + partial + " sections scored. No overall score was shown to the customer.");
      if (overallScore !== null) lines.push("           (internal average of the scored sections: " + overallScore + " / 100)");
    } else {
      lines.push("OVERALL    " + (overallScore !== null ? (overallScore + " / 100") : "(not available)") + (overallGrade ? ("  (" + overallGrade + ")") : ""));
    }
    if (basis) lines.push("BASIS      " + basis);

    // Component scores — one per line, labeled, consistent.
    const compKeys = Object.keys(components);
    if (compKeys.length) {
      lines.push("");
      lines.push("COMPONENTS");
      compKeys.forEach(function (k) {
        lines.push("  " + k + ": " + components[k]);
      });
    }

    // Top issues — up to 3.
    if (topIssues.length) {
      lines.push("");
      lines.push("TOP ISSUES");
      topIssues.slice(0, 3).forEach(function (t, i) {
        lines.push("  " + (i + 1) + ". " + t);
      });
    }

    if (isMine) {
      lines.push("");
      lines.push("(This is one of your own member scans — tagged via ?mine=1.)");
    }

    // ------------------------------------------------------------------
    // WRITE THE RECORD TO D1 AS WELL AS THE INBOX. Added 2 December 2026.
    //
    // Why: for months this endpoint's only output was an email, one per scan,
    // sitting in a personal Gmail account. 85 of them by 2 December, nothing
    // able to sort, count or group them, and Michael's own estimate is that
    // 85% were his own testing. The comment at the top of this file has said
    // "database-ready if ever imported" since it was written. This is that.
    //
    // It writes to `scans` in the ps-ops D1 database, one row per scan, so a
    // repeat scanner shows up as several rows and a rising score is visible.
    // MAK Services went 64, 71, 75, 82 across four scans and nobody could see
    // it, because that meant reading four separate emails.
    //
    // The account id and the database id are NOT secrets and are hardcoded on
    // purpose, so the whole setup is one environment variable instead of three.
    // Michael has to create a Cloudflare API token with D1 Edit permission and
    // paste it into Vercel as CF_D1_TOKEN.
    //
    // THIS MUST NEVER BREAK THE EMAIL. Its own try/catch, and a missing token
    // is a silent skip rather than an error, so the endpoint behaves exactly
    // as it did before until the token exists.
    // ------------------------------------------------------------------
    // ONE ROW PER SCAN, NOT ONE PER EMAIL. Added 2 December 2026, hours after
    // the table went in, because Michael asked for the report by email on a
    // test scan and it wrote the same scan twice.
    //
    // The "email me this report" button re-posts the SAME lead body with
    // emailLater set, which is correct for the email and wrong for the table:
    // rows 4 and 5 were one scan of CMPCleaning Venice, identical score and
    // identical landing page, differing only in the email address. Any count
    // off this table would have been inflated by however many people asked for
    // the report.
    //
    // So emailLater updates the email on the row that is already there rather
    // than inserting. If no row matches, nothing happens and the email still
    // sends, same as every other failure path here.
    // ------------------------------------------------------------------
    try {
      if (process.env.CF_D1_TOKEN && emailLater) {
        const CF_ACCOUNT = "e6c4c9de441e803f1cd191a2950aab62";
        const CF_DB = "fec49279-0891-4473-ad63-4c5750467121";
        const up = await fetch(
          "https://api.cloudflare.com/client/v4/accounts/" + CF_ACCOUNT
            + "/d1/database/" + CF_DB + "/query",
          {
            method: "POST",
            headers: {
              "Authorization": "Bearer " + process.env.CF_D1_TOKEN,
              "Content-Type": "application/json"
            },
            body: JSON.stringify({
              sql: "UPDATE scans SET email = ? WHERE id = ("
                + " SELECT MAX(id) FROM scans WHERE biz_name = ?)",
              params: [email || null, bizName || null]
            })
          }
        );
        if (!up.ok) {
          const ut = await up.text().catch(() => "");
          console.error("D1 EMAIL UPDATE FAILED status=" + up.status + " body=" + ut.slice(0, 400));
        }
      }
    } catch (upErr) {
      console.error("D1 EMAIL UPDATE ERROR " + String(upErr).slice(0, 300));
    }

    try {
      if (process.env.CF_D1_TOKEN && !emailLater) {
        const CF_ACCOUNT = "e6c4c9de441e803f1cd191a2950aab62";
        const CF_DB = "fec49279-0891-4473-ad63-4c5750467121";
        const sql = "INSERT INTO scans (scanned_at, biz_name, phone, city, website, email,"
          + " overall_score, partial, gbp_status, google_listing, matched_address,"
          + " maps_rank, ai_check, website_scan, builder, is_owner, referrer,"
          + " landing_page, raw)"
          + " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)";
        const d1 = await fetch(
          "https://api.cloudflare.com/client/v4/accounts/" + CF_ACCOUNT
            + "/d1/database/" + CF_DB + "/query",
          {
            method: "POST",
            headers: {
              "Authorization": "Bearer " + process.env.CF_D1_TOKEN,
              "Content-Type": "application/json"
            },
            body: JSON.stringify({
              sql: sql,
              params: [
                new Date().toISOString(),
                bizName || null,
                // Digits only, so "941-218-3356" and "(941) 218-3356" group as
                // one business. The formatted version survives in `raw`.
                // Whatever they typed, else Google's listing number. Without
                // the fallback this column is empty on almost every scan, and a
                // lead list with no phone number is a list Michael cannot work.
                (phone || gbpPhone) ? (phone || gbpPhone).replace(/\D/g, "") : null,
                city || null,
                website || null,
                email || null,
                overallScore,
                partial || null,
                gbpStatus || null,
                googleListing || null,
                matchedAddress || null,
                mapsRank || null,
                aiCheck || null,
                websiteScan || null,
                builder || null,
                isMine ? 1 : 0,
                referrer || null,
                landingPage || null,
                JSON.stringify(b).slice(0, 20000)
              ]
            })
          }
        );
        if (!d1.ok) {
          const dt = await d1.text().catch(() => "");
          console.error("D1 WRITE FAILED status=" + d1.status + " body=" + dt.slice(0, 400));
        }
      }
    } catch (d1err) {
      console.error("D1 WRITE ERROR " + String(d1err).slice(0, 300));
    }

    const resp = await fetch("https://api.resend.com/emails", {
      method: "POST",
      headers: {
        "Authorization": "Bearer " + process.env.RESEND_API_KEY,
        "Content-Type": "application/json"
      },
      body: JSON.stringify({
        from: "leads@presencescanner.ai",
        to: ["PresenceScanner@gmail.com"],
        subject: subject,
        text: lines.join("\n")
      })
    });

    if (!resp.ok) {
      const t = await resp.text().catch(() => "");
      console.error("RESEND FAILED status=" + resp.status + " body=" + t.slice(0, 500));
      return res.status(502).json({ error: "notify failed", status: resp.status });
    }

    return res.status(200).json({ ok: true });
  } catch (e) {
    console.error("LEAD ERROR " + String(e).slice(0, 300));
    return res.status(500).json({ error: String(e).slice(0, 200) });
  }
}
