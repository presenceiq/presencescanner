#!/usr/bin/env python3
"""
formgap.py  --  compares every intake form row against the member page built from it.

WHY THIS EXISTS
---------------
On 11 December 2026 fifteen members were emailed an offer to build them a website.
The list was built by reading the LIVE PAGES and treating "no website shown" as
"member has no website". Four of the fifteen had given a working domain on their
intake form. They were told to buy something they already owned.

The pages are built FROM the forms, so a page missing a value means one of two
things, and they are not the same thing:
    (a) the member gave nothing
    (b) the member gave something and the build dropped it
That script read (b) as (a). This one tells them apart.

The form is the record. The page is a derivative. Never read the derivative and
call it the record.

USAGE
-----
    cd /home/claude
    python3 -I build/formgap.py                 # every field, every member
    python3 -I build/formgap.py website         # one field
    python3 -I build/formgap.py --csv gaps.csv  # write a file as well

INPUTS
------
    intake/fresh/responses_1211.csv       the responses sheet exported as CSV
    presencescanner/public/venice/*.html  the live member pages

Refresh the CSV from the responses sheet before trusting a run:
    https://docs.google.com/spreadsheets/d/1iN8YELCNxsv-Kes3i8I-O3-mCSH8WNfPg1_S_nLZRmk/edit
Links.md records that read_file_content returns only the oldest ~11 rows, so the
export has to come through download_file_content as text/csv.

WHAT IT DOES NOT DO
-------------------
It does not know whether a value SHOULD be on a page. Michael deliberately leaves
some things off: a member's email is usually not published, Michael's own review
never goes on a member page, and a review link that only invites new reviews is
useless. So a hit here is a question to answer, not an error to fix. Read the
reason column.
"""

import csv
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CSV_IN = os.path.join(ROOT, "intake", "fresh", "responses_1211.csv")
PAGEDIR = os.path.join(ROOT, "presencescanner", "public", "venice")

# ---------------------------------------------------------------- column map
# Verified against the exported header 11 Dec 2026. The sheet has 28 columns.
# Columns get APPENDED when Michael adds a question, so positions of the early
# columns are stable but anything past 17 has moved before and will move again.
# Re-read the header before trusting these if the column count is not 28.
COL = {
    "timestamp": 0,
    "name": 1,
    "category": 2,
    "category_other": 3,
    "phone": 4,
    "towns": 5,
    "years_trade": 6,
    "what_you_do": 7,
    "different": 8,
    "website": 9,
    "gbp": 10,
    "review1": 11,
    "upload": 12,
    "facebook": 13,
    "email": 14,
    "confirm": 15,
    "signature": 16,
    "found_us": 17,
    "years_business": 18,
    "paying_for_site": 19,
    "socials": 20,
    "review1_name": 22,
    "review2": 23,
    "review2_name": 24,
    "category2": 25,
    "ask_in_return": 26,
    "based_in": 27,
}
EXPECTED_COLS = 28

# -------------------------------------------------------------- alias table
# Business name on the form -> page slug, where slugifying the name does not
# produce the filename. Each one was eyeballed against the page on 11 Dec 2026.
# A name that is NOT in here and does NOT slugify to a real page is reported as
# having no page, which is the correct answer for a non-member.
ALIAS = {
    "K&C Cabinet Refinishing & Painting": "kc-cabinet-refinishing",
    "Leo Namiot - FL Mortgage Lender": "leolends-mortgage",
    "Window Team USA of Fort Myers": "window-team-usa",
    "Honey Do Painting and Handyman Services LLC": "honey-do-painting",
    "Lemon & Lavender Cleaning LLC": "lemon-lavender-cleaning",
    "FIXIT PROS WINDOWS&DOORS": "fixit-pros",
    "Mean Green Carpet Clean & Tile Services": "mean-green-carpet-clean",
    "Red Star Mobile Notary, LLC.": "red-star-notary",
    "Top Priority Lawns & More": "top-priority-lawns",
    "Top Priority Cleaning Service": "top-priority-cleaning",
    "LeBel Plumbing and Gas LLC": "lebel-plumbing",
    "The Root & Bloom Co.": "root-and-bloom",
    "EM Garage Door Service, Inc.": "em-garage-door",
    "Burke Electric SWFL LLC": "burke-electric",
    "PB&J Kustom Kreationz LLC": "pbj-kustom-kreationz",
    "Maverick’s Pressure Washing Pros": "mavericks-pressure-washing",
    "Fleet force mobile service llc": "fleet-force-mobile",
}

# Rows that are known not to be members, so "no page" is right and not a gap.
# Kept explicit so a NEW row with no page shows up loudly instead of blending in.
KNOWN_NO_PAGE = {
    "https://forms.gle/9yzjCMDn3gUoxBNf7",  # someone pasted the form link as the name
    "Surftvswfl",
    "Beyond Realty",                        # realtor, declined: only Michael
    "Script Master Labs LLC",
    "Richard E Bailey (Window Cleaning and Pressure Washing By Rick)",
    "Sarasota Water Heater Pros",
    "True Synergy Networks",
    "Little Es Studio - Custom Branded Merch",
    "Rank Local Web Design & SEO",
    "Ocala Pro AC Repair",                  # Ocala, outside the service area
    "Sunshine Maids | House Cleaning Service Port Charlotte",
    "Hargreaves Team",                      # realtor
}

# ------------------------------------------------------------- exceptions
# (slug, field) -> why the page deliberately does not carry what the form says.
# A gap only belongs here once somebody has actually checked it. The point of the
# list is that every gap the script prints is an OPEN question, so an unexplained
# one never hides among known ones. Date every entry.
EXCEPTIONS = {
    ("plantation-shutters", "website"):
        "11 Dec 2026: Michael opened plantationshutters.com, ERR_NAME_NOT_RESOLVED. "
        "The domain Hector gave does not exist, so leaving it off is correct.",
    ("paradise-inspections", "phone"):
        "11 Dec 2026: the PAGE is right and the FORM is wrong. Google Business "
        "Profile shows (941) 249-8120, matching the page. Mike typed 8130 on his "
        "own form. Checked against his live Google listing, 5.0 from 85 reviews.",
    ("bkdziti", "review1"):
        "11 Dec 2026: the form review reads 'nice balls, onigiri balls that is', "
        "which is not usable page copy. Michaela's review is on the page instead.",
    ("em-garage-door", "review1"):
        "11 Dec 2026: deliberate and better than what the form gave. Eran supplied "
        "general company reviews and said he could not confirm any as Cape Coral "
        "jobs. The page says so in those words and attributes each to its source.",
}

# Values people type into a box meaning "I have none of these".
EMPTY_ANSWERS = {
    "", "-", "--", "n/a", "na", "n.a.", "none", "no", "nope", "nothing",
    "not yet", "none yet", "no website", "no site", "dont have one",
    "don't have one", "do not have one", "i dont have one", "i don't have one",
    "none at this time", "no website yet", "working on it", "coming soon",
    "under construction", "in progress", "being built", "tbd", "pending",
    "0", "x", ".", "no thanks", "not applicable", "soon",
}

INFRA_HOSTS = (
    "presencescanner.ai", "google.com", "goo.gl", "facebook.com", "fb.com",
    "instagram.com", "tiktok.com", "linkedin.com", "youtube.com", "youtu.be",
    "share.google", "g.page", "bbb.org", "yelp.com", "nextdoor.com",
    "homeadvisor.com", "angi.com", "thumbtack.com", "bing.com", "maps.app",
    "schema.org", "fonts.googleapis.com", "fonts.gstatic.com", "w3.org",
    "mapquest.com", "manta.com", "alignable.com", "porch.com",
    # 12 Dec 2026: myfloridalicense.com is the DBPR licence lookup and it sits
    # on all 63 member pages, so counting it as a member's own domain made it
    # look as though every member had a website. Checked by counting hosts
    # across every page: these six are the only ones on more than half of them.
    "myfloridalicense.com", "support.google.com",
)


def is_empty_answer(v):
    s = (v or "").strip().lower().rstrip(".!")
    return s in EMPTY_ANSWERS or len(s) < 2


def slugify(name):
    n = name.lower().strip().replace("&", " and ")
    n = re.sub(r"['‘’`]", "", n)
    n = re.sub(r"\b(llc|inc|l\.l\.c\.|co|corp|ltd)\b", "", n)
    return re.sub(r"[^a-z0-9]+", "-", n).strip("-")


def domains_in(text):
    """Every hostname in a blob of text, lowercased, www stripped."""
    out = set()
    for m in re.finditer(r"(?:https?://)?(?:www\.)?([a-z0-9][a-z0-9.\-]*\.[a-z]{2,})",
                         (text or "").lower()):
        d = m.group(1).rstrip(".")
        if d.count(".") >= 1:
            out.add(d)
    return out


def own_domains(text):
    """Hostnames that are the business's own, not a platform or our own site."""
    return {d for d in domains_in(text)
            if not any(d == h or d.endswith("." + h) for h in INFRA_HOSTS)}


def digits(s):
    return re.sub(r"\D", "", s or "")


def page_text(html):
    """Visible-ish text: tags dropped, entities for & and nbsp normalized."""
    s = re.sub(r"<script\b.*?</script>", " ", html, flags=re.S | re.I)
    s = re.sub(r"<style\b.*?</style>", " ", s, flags=re.S | re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = s.replace("&amp;", "&").replace("&nbsp;", " ").replace("&#39;", "'")
    s = s.replace("&rsquo;", "’").replace("&quot;", '"')
    return re.sub(r"\s+", " ", s)


def norm_words(s):
    return re.sub(r"[^a-z0-9 ]", " ", (s or "").lower())


# ------------------------------------------------------------------- checks
# Each check returns (status, detail).
#   "gap"  the form holds a value the page does not carry anywhere
#   "ok"   the page carries it
#   "skip" the member gave nothing, or nothing checkable

def check_website(row, html, txt):
    raw = row[COL["website"]]
    if is_empty_answer(raw):
        return "skip", "member gave no website"
    doms = own_domains(raw)
    if not doms:
        # They wrote something, but it is a platform page, not a site of their own.
        plat = domains_in(raw)
        if plat:
            return "skip", "gave a platform page, not a domain: " + ", ".join(sorted(plat))
        return "skip", "unparseable: " + raw.strip()[:60]
    low = html.lower()
    have = [d for d in doms if d in low]
    if have:
        return "ok", ", ".join(sorted(have))
    return "gap", "form has " + ", ".join(sorted(doms)) + ", page links none of them"


def check_gbp(row, html, txt):
    raw = row[COL["gbp"]]
    if is_empty_answer(raw):
        return "skip", "member gave no Google link"
    if not re.search(r"(google\.com|goo\.gl|g\.page|share\.google|maps\.app)", raw.lower()):
        return "skip", "not a Google link: " + raw.strip()[:60]
    low = html.lower()
    if re.search(r"(google\.com/maps|maps\.app\.goo\.gl|share\.google|g\.page|google\.com/search\?)", low):
        return "ok", "page carries a Google link"
    return "gap", "form has a Google Business Profile link, page carries none"


def check_facebook(row, html, txt):
    raw = row[COL["facebook"]]
    if is_empty_answer(raw):
        return "skip", "member gave no Facebook"
    if "facebook.com" not in raw.lower() and "fb.com" not in raw.lower():
        return "skip", "not a Facebook link: " + raw.strip()[:60]
    if "facebook.com" in html.lower() or "fb.com" in html.lower():
        return "ok", "page carries a Facebook link"
    return "gap", "form has a Facebook link, page carries none"


def check_socials(row, html, txt):
    raw = row[COL["socials"]]
    if is_empty_answer(raw):
        return "skip", "member gave no other socials"
    low = html.lower()
    nets = {"instagram": "instagram.com", "tiktok": "tiktok.com",
            "linkedin": "linkedin.com", "youtube": "youtube.com"}
    given = [k for k, h in nets.items() if h in raw.lower()]
    if not given:
        return "skip", "no recognizable network in: " + raw.strip()[:60]
    missing = [k for k in given if nets[k] not in low]
    if not missing:
        return "ok", "page carries " + ", ".join(given)
    return "gap", "form has " + ", ".join(missing) + ", page carries none of those"


def check_phone(row, html, txt):
    raw = row[COL["phone"]]
    d = digits(raw)
    if len(d) < 10:
        return "skip", "no usable phone on the form: " + raw.strip()[:40]
    d = d[-10:]
    if d in digits(html):
        return "ok", d
    return "gap", "form phone " + d[:3] + "-" + d[3:6] + "-" + d[6:] + " appears nowhere on the page"


# Words that show up in the towns box but are not places. The box is free text
# and people write "all 5 SWFL counties", "Florida - mobile service", "surrounding
# areas". A first version of this check split on commas and flagged every one of
# those as a missing town: 19 hits, almost all noise. It now asks a much narrower
# question -- does ANY place the member named appear anywhere on the page -- which
# is the only shape of this that means the build dropped the service area.
NOT_A_PLACE = {
    "all", "and", "the", "area", "areas", "surrounding", "county", "counties",
    "fl", "florida", "swfl", "southwest", "south", "west", "north", "east",
    "mobile", "service", "services", "walk", "in", "local", "store", "no",
    "international", "etc", "more", "plus", "within", "miles", "radius",
    "anywhere", "statewide", "state", "wide", "of", "surround", "surrounds",
}


def check_towns(row, html, txt):
    raw = row[COL["towns"]]
    if is_empty_answer(raw):
        return "skip", "member gave no towns"
    # Candidate place words from the form: tokens of 4+ letters that are not
    # filler. Checked against the WHOLE page, schema included, because a service
    # area often lives in areaServed rather than visible copy.
    toks = [t for t in re.split(r"[^A-Za-z]+", raw)
            if len(t) > 3 and t.lower() not in NOT_A_PLACE]
    if not toks:
        return "skip", "towns box holds no place names: " + raw.strip()[:60]
    low = html.lower()
    found = [t for t in toks if t.lower() in low]
    if found:
        return "ok", "%d of %d place words appear" % (len(found), len(toks))
    return "gap", "none of the places given appear anywhere on the page: %s" % (
        ", ".join(toks[:8]))


URLISH = re.compile(r"(https?://|www\.|\.com|\.net|\.org|goo\.gl|share\.google|g\.page)", re.I)
NO_REVIEWS = re.compile(r"^\s*(no|none|n/?a|not any|don'?t have)\b.{0,25}review", re.I)


def _review_check(row, html, txt, key, label):
    """
    The review boxes usually hold a LINK, not review text, and a link cannot be
    matched against the page. A first version compared word runs and flagged 8
    members; 7 were members who pasted links that Michael had already resolved
    by pulling reviews off their real Google listing. Links.md documents each.

    So: if the member pasted text, look for it. If the member pasted a link, the
    only answerable question is whether the page ended up with any reviews at all.
    """
    raw = (row[COL[key]] or "").strip()
    if is_empty_answer(raw) or len(raw) < 25:
        return "skip", "no " + label + " on the form"
    if NO_REVIEWS.match(raw):
        return "skip", "member said they have no reviews"

    # Review markup is not uniform across the pages, so look for several shapes
    # before concluding a page carries none. Burke Electric's page really does
    # carry none, which is how this check earned its keep.
    has_reviews = bool(
        re.search(r'class="[^"]*(review|quote|testimonial)', html, re.I)
        or '"Review"' in html
        or '"reviewBody"' in html
        or re.search(r"<blockquote", html, re.I)
    )

    if URLISH.search(raw):
        if has_reviews:
            return "ok", label + " was a link, page carries reviews"
        return "gap", ("%s was a link and the page carries no reviews at all, "
                       "so the link was never resolved" % label)

    pt = norm_words(txt)
    words = norm_words(raw).split()
    for i in range(0, max(1, len(words) - 5)):
        if " ".join(words[i:i + 6]) in pt:
            return "ok", label + " appears on the page"
    if not has_reviews:
        return "gap", "%s is text on the form and the page carries no reviews at all" % label
    return "gap", ("%s is text on the form, the page carries different reviews "
                   "instead (check this was deliberate)" % label)


def check_review1(row, html, txt):
    return _review_check(row, html, txt, "review1", "review 1")


def check_review2(row, html, txt):
    return _review_check(row, html, txt, "review2", "review 2")


CHECKS = [
    ("website", check_website),
    ("google", check_gbp),
    ("facebook", check_facebook),
    ("socials", check_socials),
    ("phone", check_phone),
    ("towns", check_towns),
    ("review1", check_review1),
    ("review2", check_review2),
]

# email is deliberately NOT checked: Michael publishes a member's email only
# sometimes, and a dead address on a live page is worse than no address.
# Steve at USA Concrete gave an address that has bounced since August and it is
# correctly absent from his page.


def main():
    args = [a for a in sys.argv[1:]]
    csv_out = None
    if "--csv" in args:
        i = args.index("--csv")
        csv_out = args[i + 1]
        del args[i:i + 2]
    only = set(args) if args else None
    if only:
        bad = only - {n for n, _ in CHECKS}
        if bad:
            sys.exit("unknown field(s): %s\nknown: %s"
                     % (", ".join(sorted(bad)), ", ".join(n for n, _ in CHECKS)))

    if not os.path.exists(CSV_IN):
        sys.exit("no intake CSV at %s\nexport the responses sheet first" % CSV_IN)

    with open(CSV_IN, newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    header, data = rows[0], rows[1:]
    if len(header) != EXPECTED_COLS:
        print("!! the sheet has %d columns, this script was written for %d."
              % (len(header), EXPECTED_COLS))
        print("!! re-check the column map at the top of %s before trusting this run.\n"
              % os.path.basename(__file__))

    pages = {os.path.basename(p)[:-5]: p for p in glob.glob(os.path.join(PAGEDIR, "*.html"))}
    cache = {}

    findings = []
    explained = []
    nopage_new = []

    # Group rows by the page they belong to. A business can submit more than once:
    # Experienced Tree Service submitted on 25 Nov and again on 4 Dec, and the
    # second row has a typo'd domain and the word "Yes" in the phone box. Checking
    # rows independently flagged that typo as a missing website. A member passes a
    # check if ANY of their rows passes it, and every duplicate is reported so the
    # rows can be reconciled by hand.
    by_slug = {}
    for row in data:
        row = row + [""] * (EXPECTED_COLS - len(row))
        name = row[COL["name"]].strip()
        slug = ALIAS.get(name) or ALIAS.get(row[COL["name"]]) or slugify(name)
        if slug not in pages:
            if name not in KNOWN_NO_PAGE:
                nopage_new.append((name, slug, row[COL["timestamp"]]))
            continue
        by_slug.setdefault(slug, []).append(row)

    matched = sum(len(v) for v in by_slug.values())
    seen_slugs = set(by_slug)
    dupes = {s: v for s, v in by_slug.items() if len(v) > 1}

    for slug, rws in sorted(by_slug.items()):
        html = open(pages[slug], encoding="utf-8").read()
        txt = page_text(html)
        cache[slug] = (html, txt)
        name = rws[-1][COL["name"]].strip()
        for field, fn in CHECKS:
            if only and field not in only:
                continue
            results = [fn(r, html, txt) for r in rws]
            if any(st == "ok" for st, _ in results):
                continue
            gaps = [d for st, d in results if st == "gap"]
            if gaps:
                if (slug, field) in EXCEPTIONS:
                    explained.append((slug, field, EXCEPTIONS[(slug, field)]))
                    continue
                # Report the gap from the row that gave the most to go on.
                findings.append((slug, name, field, gaps[0], rws[-1][COL["timestamp"]]))

    # ------------------------------------------------------------- reporting
    print("formgap  --  %d form rows, %d matched to a page, %d member pages on disk"
          % (len(data), matched, len(pages)))
    print("checked: %s" % ", ".join(f for f, _ in CHECKS if not only or f in only))
    print()

    if nopage_new:
        print("NEW ROWS WITH NO PAGE  (%d)  -- either a page is owed or the row belongs in KNOWN_NO_PAGE"
              % len(nopage_new))
        for name, slug, ts in nopage_new:
            print("   %-44s  %-34s  %s" % (name[:44], slug[:34], ts))
        print()

    if dupes:
        print("MEMBERS WHO SUBMITTED MORE THAN ONCE  (%d)  -- reconcile which row is current"
              % len(dupes))
        for slug, rws in sorted(dupes.items()):
            stamps = ", ".join(r[COL["timestamp"]] for r in rws)
            print("   %-30s %d rows: %s" % (slug[:30], len(rws), stamps))
        print()

    orphan = sorted(set(pages) - seen_slugs)
    if orphan:
        print("PAGES WITH NO FORM ROW  (%d)  -- built from something other than the form"
              % len(orphan))
        for p in orphan:
            print("   %s" % p)
        print()

    if not findings:
        print("NO GAPS FOUND")
    else:
        by_field = {}
        for f in findings:
            by_field.setdefault(f[2], []).append(f)
        print("GAPS  (%d across %d members)" % (len(findings), len({f[0] for f in findings})))
        print()
        for field, _ in CHECKS:
            if field not in by_field:
                continue
            group = by_field[field]
            print("  %s  (%d)" % (field.upper(), len(group)))
            for slug, name, _f, detail, ts in sorted(group):
                print("     %-30s %s" % (slug[:30], detail))
            print()

    if explained:
        print("ALREADY EXPLAINED  (%d)  -- checked before, deliberately left as it is" % len(explained))
        for slug, field, why in sorted(explained):
            print("   %-30s %-9s %s" % (slug[:30], field, why))
        print()

    if csv_out:
        with open(csv_out, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["slug", "business_name", "field", "detail", "form_timestamp"])
            w.writerows(sorted(findings))
        print("wrote %s" % csv_out)

    return 0


if __name__ == "__main__":
    sys.exit(main())
