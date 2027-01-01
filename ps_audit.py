#!/usr/bin/env python3
"""
PresenceScanner page audit, version 9.

Usage
    python3 ps_audit.py file1.html file2.html ...
    python3 ps_audit.py --dir public            audit every .html under a folder
    python3 ps_audit.py --live                  fetch every page from GitHub

Version 1 (18 Aug 2026) checked titles, descriptions, tag balance, analytics,
structured data and a short British-spelling list.

Version 2 (4 Oct 2026) adds the checks from Michael_Writing_Rules_MASTER.md
Part 5, after a sweep where a scripted em dash pass rewrote a customer's
quoted words and nobody noticed until a byte-level comparison was run:

    em dashes, with anything inside quote marks left alone
    the researched banned-word list
    British spellings, expanded
    internal links that point at a page that does not exist
    non-www links, which fight the www canonical
    links printed inside backticks
    Florida Home Value AI appearing on a PresenceScanner page

Version 3 (13 Oct 2026) stops the script crying wolf. A full run of all 53
pages came back clean except for 8 flags, and all 8 were known-fine: four on
Michael's private Who To Recommend copy and four on a dead duplicate of it.
An audit that reports the same known-fine problems every time is an audit
somebody stops reading, and then a real one gets missed. See PRIVATE_TOOLS.

    recommend-mp.html was deleted from the repo on 13 Oct, commit 45a7194,
    which removed half the noise on its own.

Version 4 (19 Oct 2026) adds SITE-WIDE checks, because every check above
reads one page on its own and that is not where the damage was happening. A
hand check of the live repo that day found all of this, none of it visible from
inside a single page, all of it reported clean by version 3:

    4 members on no town page at all
    14 of 33 members with no OG image, so their page shares as a grey box
    a directory heading reading "Twenty-nine" above 33 listings
    a file called "recommend-mp (1).html" live in public/
    the two Who To Recommend copies holding different member lists

Run with --dir to get them.

Version 5 (26 Oct 2026) reads the schema and the meta tags. Every spelling,
banned-word and banned-phrase check up to now ran on unquoted_text(), which
strips script blocks and anything in quote marks, so none of them had ever
looked at a JSON-LD value, a meta description or the title. A hand check that
day found "specialising" in the structured data of two live member pages,
both reported clean by every run since they went up. The description inside
JSON-LD is the text AI engines quote back, so it matters more than most
visible copy, not less. The em dash check already read both, which is the
only reason that one blind spot stayed small.

    schema_and_meta_text() pulls JSON-LD string values, meta content
    attributes and the title, and the spelling, banned-word and
    banned-phrase checks now run over it as well as the page text.
    Flags from it read "in schema or meta" so the fix is findable.
    The marketing-word cluster count stays on visible text only: a schema
    description is short and dense on purpose and would trip the limit on
    wording that is fine.

Also version 5: a site-wide check that one analytics event is spelled one way
everywhere. It found the license-lookup click arriving in GA4 under two names,
32 pages to 2, which means that number had been split in half since whichever
of those pages went up second. The 2 were changed to match the 32 rather than
the other way round: 2 files to deploy instead of 32, and no seam in the
history, at the cost of an event name nobody but Michael ever reads being
spelled the British way in his own dashboard. The writing rules govern what a
customer reads, and a customer never reads an event name.

Version 6 (27 Nov 2026) exists because of a question Michael asked about
handoffs between sessions, and the answer he landed on himself back on
21 Nov: a rule a script can check never gets broken, and a rule that lives
only in prose always does. No page title has shipped over 65 characters
since version 1 counted them. Nothing checked whether a member's Copy
button existed, so one member has had nothing to copy for weeks.

    the owner's share tools: a member page with the owner zone but no
    share textarea and no Copy button. simple-books-bookkeeping.html,
    1 of 52, and it had been flagged by hand on 26 Nov and left unruled
    the forever promise: "always free", "free forever", "free for life".
    Michael ruled on 20 Nov that the listing is free in the present tense
    only. 0 on the site today, so this one is purely a guard
    contractions INSIDE the share text, which is the member's own
    Facebook copy and the one place on the page in a casual register
    ItemList integrity, site-wide: positions 1 to N, numberOfItems
    agreeing, and the schema order matching the visible card order
    the "Tap to open" label, reported ONCE with a count, not 52 times

ONE CHECK WAS PROPOSED, MEASURED AND DROPPED, which is the part worth
reading. A contractions check across the whole member page body was going
to be check 4. Run before it was written, it flagged all 52 pages, and
52 of the 134 hits were one sentence: "Licenses and credentials are not
independently verified by PresenceScanner." That is a compliance line, it
appears on every page by design, and "aren't" reads wrong in it. Shipping
it would have put a permanent false flag on every page, which is exactly
what version 3 was written to stop. The contractions rule is about what
Michael SENDS and PRINTS, not about a legal disclaimer. It survives here
only inside the share text.

    A second near miss the same hour, recorded because it nearly shipped:
    the share-tools check first matched class="sh-msg" and reported all
    52 pages clean. That string is also in the stylesheet. Match the id
    and the Copy call, which exist only where the real box does.

Version 7 (2 Dec 2026) READS THE WORDS PRINTED ON THE SHARE CARDS. Every
version up to this one checked that a member page HAS a card and that the file
is in the folder. Not one of them ever read what the card says. 57 cards had
gone out unread.

What forced it: Englewood Fence's card shipped reading "Fencing - 9 years
years in the trade", because make_og.py appends " years in the trade" and that
build passed "9 years". Version 6 passed it, because the file existed and the
tag pointed at it. Michael found it by asking an unrelated question about the
photo on the card. The card is the image Facebook builds when a member pastes
their listing link, which is the single action every member is asked to take,
so a typo there sits on the one asset the whole operation depends on.

    a doubled word on any line of a card, three letters or more
    a card that reads as almost no text, which means it is a bare logo
    a card with no readable PresenceScanner wording anywhere on it,
    reported ONCE with a count, because rebuilding those is a decision

TWO FALSE POSITIVES WERE FOUND AND KILLED BEFORE THIS SHIPPED, and both are
the reason to trust the rest of it.

    A business-name check, reading the page's own <h1> and looking for it on
    the card, fired on 10 of 57 cards. Every one was wrong: the name IS on
    the card, inside the member's own logo artwork, in script or display type
    OCR cannot read. Izzy's Dirty Dogs is the clearest. Dropped, not tuned,
    because no amount of tuning reads a hand-lettered logo.

    The doubled-word check first ran on the card's text with the newlines
    collapsed, and flagged Cindy's Travel Escapes for "Disney Disney". Her
    card is correct: one line ends "... Europe - Disney" and the next opens
    "Disney Authorized Vacation & Cruise Planner". The card was opened and
    looked at before the check was trusted. It now reads line by line.

    What the sweep DID find, and it is real: Osorio Plumbing's card is his
    own logo stretched to 1200x630 with no PresenceScanner element on it at
    all, confirmed by eye. Four more carry no readable PresenceScanner
    wording either.

OCR needs tesseract. If it is missing this reports a note and carries on,
because an audit that will not run is worse than one that skips a check and
says which one. Adds about 15 seconds to a --dir run.

Version 8 (3 Dec 2026) TYPES WORDS INTO THE DIRECTORY SEARCH BOX AND READS
WHAT COMES BACK. Every version before this read the directory as a document
and never once used it.

What forced it: Michael typed "Plumber" into his own public directory and got
"Nothing matches that". The search was a plain substring match on the tile
text, the tiles say "Plumbing", and "plumber" is not inside "plumbing". The
same hole swallowed painter, cleaner, roofer, landscaper, maid and air
conditioning, which are the words a customer types. Nobody knows how long it
had been that way. The repo only goes back to 29 November and the Wayback
Machine has never archived that page, so it cannot be dated.

He found it by accident, the morning after watching the same fault on a
competitor's site. That is the whole argument for this check. His own ruling
on 21 November was that a rule a script can check never gets broken and a rule
that lives only in prose always does.

    about 25 trade words a real customer would type, each of which MUST
    return at least one business
    5 controls that MUST still return nothing, because a search that
    matches everything is the same defect wearing a different hat

Needs playwright and chromium. Missing either reports a note and carries on,
same as OCR. Adds about 4 seconds to a --dir run.

Version 9 (10 Dec 2026) READS IMAGE ALT TEXT. Every spelling and wording check
before this read visible text and the schema-and-meta text. An HTML attribute
sat in neither, because visible_text() strips whole tags, so alt text had never
been checked by anything.

What forced it: the MelloD Designs page shipped live with "two grey sofas" in
its alt text, and this script reported it clean, with "grey" on the BRITISH
list the whole time. Michael caught the same British word in his welcome letter
the same afternoon: "ticked is British and we don't speak that here and it
tells the receiver that it was written by AI." Alt text is published content.
Google reads it and a screen reader speaks it.

    a third haystack, alt, run through the British-spelling check and
    reported as "British spelling in image alt text"

MEASURED BEFORE IT WAS KEPT, per the version 3 rule: across all 88 pages it
reports 0 hits once that one page is fixed, and putting "grey" back makes it
fire. It flags nothing today and catches the next one.

    STILL UNCHECKED BY ANYTHING, not measured so not claimed as a gap:
    title attributes, aria-label, and any meta tag that
    schema_and_meta_text() does not pick up.

WHAT THIS SCRIPT CANNOT CHECK, and never will:
    whether a sentence is vague
    whether a quote is really what the person said
    whether a page is honest
    whether a page is thin on the business's own content
Those stay human. A clean run from this script means the mechanical rules
pass. It does not mean the page is good.

EXCLUDED FILES
    index.html      the scanner application, not a content page. Its em
                    dashes live in JavaScript comments and AI prompt
                    strings. Pass --include-app to audit it anyway.
    widgettest.html a live Google Places test page that should be deleted.
"""
import re, sys, os, json, html, glob, urllib.request, shutil, subprocess

RAW = "https://raw.githubusercontent.com/presenceiq/presencescanner/main/public"
SITE = "https://www.presencescanner.ai"
PS_GA, FHV_GA = "G-WD4QS0XK2C", "G-6XW1DFSRC2"

EXCLUDE = {"index.html", "widgettest.html"}

# A plain US phone number as the member pages write it. Used only by the
# member description check. Deliberately narrow: no parentheses form, because
# every member page writes it as 941-555-1234 and a looser pattern starts
# matching licence numbers and dates.
MEMBER_PHONE = re.compile(r"\b\d{3}[-.\s]\d{3}[-.\s]\d{4}\b")

# ---------------------------------------------------------------------------
# PRIVATE TOOLS
#
# Added 13 Oct 2026. Michael's own Who To Recommend copy is a noindex page for
# an audience of one. It has no brand in the title, no meta description and no
# analytics tag ON PURPOSE, and this script reported all three as problems on
# every run. Four known-fine flags every time is how somebody learns to stop
# reading the audit, and then a real one gets missed.
#
# These files still get EVERY OTHER CHECK. Nothing is silenced except the three
# checks that are wrong for a private page, plus the one price exception below.
# Do not add a public page here.
# ---------------------------------------------------------------------------
PRIVATE_TOOLS = {"wtr-mp.html", "recommend-mp.html"}

# Uncontracted negations. Checked ONLY inside the share text, never on the page
# body. See the version 6 notes above for why the page-wide version was dropped.
UNCONTRACTED = ["will not", "would not", "should not", "could not", "do not",
                "does not", "did not", "is not", "are not", "was not",
                "were not", "has not", "have not", "must not"]

# Michael's ruling, 20 Nov 2026: "The free directory will remain free for
# current members. I cant speak for future members." Present tense only.
FOREVER = r"always\s+free|free\s+forever|forever\s+free|free\s+for\s+life"

# The one legitimate retired price on the site. The private tool carries a card
# titled "Price update" whose whole job is telling Michael to fix old Facebook
# posts that still show the old figure, so it has to name it, and the figure is
# in the card's search keywords on purpose. A retired price ANYWHERE ELSE in
# that file is still an error, which is the point: $199 survived in this exact
# tool for hours after the price changed on 5 Oct 2026.
PRICE_CARD_MARKER = "Price update"
PRICE_CARD_WINDOW = 600

# Regex patterns, not bare words. The old plain-word list used \bWORD\b, so
# "colour" never matched "coloured" and every inflected form walked straight
# through. Each entry below carries its own endings. Keep it that way.
BRITISH = [
    r"neighbour(s|ed|ing|hood|hoods|ly)?",
    r"colour(s|ed|ing|ful|fully|less|ist|ists)?",
    r"behaviour(s|al|ally)?",
    r"favour(s|ed|ing|able|ably|ite|ites)?",
    r"flavour(s|ed|ing|ful|less)?",
    r"odour(s|less)?",
    r"vapour(s|ised)?",
    r"harbour(s|ed)?",
    r"parlour(s)?",
    r"endeavour(s|ed|ing)?",
    r"labour(s|ed|ing|er|ers)?",
    r"humour(s|ed)?",
    r"rumour(s|ed)?",
    r"honour(s|ed)?",
    r"armour(s|ed|y)?",
    r"rigour(s)?", r"vigour", r"splendour", r"saviour",
    r"(?:kilo|centi|milli)?metre(s)?",
    r"centre(s|d|piece|pieces)?",
    r"theatre(s)?", r"litre(s)?", r"fibre(s)?", r"calibre(s)?",
    r"sombre", r"lustre", r"manoeuvre(s|d)?",
    r"whilst", r"amongst",
    r"realis(e|es|ed|ing|ation)",
    r"organis(e|es|ed|ing|ation|ations|er|ers)",
    r"recognis(e|es|ed|ing|able)",
    r"apologis(e|es|ed|ing)",
    r"specialis(e|es|ed|ing|ation)",
    r"prioritis(e|es|ed|ing)",
    r"customis(e|es|ed|ing|ation)",
    r"analys(e|ed|ing)",
    r"cancell(ed|ing)",
    r"travell(ed|ing|er|ers)",
    r"modell(ed|ing|er)",
    r"labell(ed|ing)",
    r"signall(ed|ing)",
    r"fuell(ed|ing)",
    r"totall(ed|ing)",
    r"levell(ed|ing)",
    r"diall(ed|ing)",
    r"counsell(or|ors|ing)",
    r"marvellous", r"skilful", r"woollen", r"woolly", r"jewellery",
    r"programme(s)?", r"enrolment(s)?", r"instalment(s)?",
    r"fulfil(s|ment)?(?!l)",
    r"instil(s|led|ling)?(?!l)",
    r"distil(s|led|ling)?(?!l)",
    r"appal(led|ling)",
    r"grey(ish|scale)?",
    r"practis(e|es|ed|ing)",
    r"defence(s|less)?", r"offence(s)?", r"pretence(s)?", r"licence(s|d)?",
    r"aeroplane(s)?", r"aluminium", r"cheque(s)?", r"storey(s)?",
    r"tyre(s)?", r"kerb(s|side)?", r"mould(s|ed|ing|y)?", r"draught(s|y)?",
    r"sceptic(al|ism|s)?", r"cosy", r"pyjamas", r"plough(s|ed|ing)?",
    r"specialit(y|ies)", r"catalogue(s|d)?",
    r"judgement(s)?", r"acknowledgement(s)?", r"ageing",
    r"learnt", r"spelt", r"kilogramme(s)?", r"encyclopaedia", r"gaol",
    r"moustache(s)?",
]

# Correctly spelled the British way because they are real names. A hit that
# sits inside one of these is not a problem. Add to this list, never to an
# exception inside the loop, and say why.
BRITISH_PROPER = [
    r"Harbour\s+Heights",          # community in Charlotte County, FL
    r"grey\s*(?:hound|hounds)",    # the breed
    r"grey\s*water",               # plumbing term in common use
]

BANNED_WORDS = ["delve", "delves", "delving", "utilize", "utilizes", "utilized",
                "utilise", "facilitate", "facilitates", "tapestry", "synergy",
                "paradigm", "multifaceted", "showcasing", "showcases",
                "underscores", "underscore", "myriad", "plethora", "realm",
                "testament", "pivotal", "embark", "embarks", "foster",
                "fosters", "harness", "harnesses", "illuminate", "illuminates",
                "intricate", "nuanced", "profound", "resonate", "resonates",
                "cultivate", "cultivates", "commence", "commences",
                "endeavor", "endeavour", "ascertain", "procure", "bespoke",
                "curated", "holistic", "revolutionize", "revolutionise"]

CLUSTER_WORDS = ["robust", "seamless", "seamlessly", "innovative", "transformative",
                 "unprecedented", "game-changer", "game changer", "cutting-edge",
                 "cutting edge", "elevate", "elevates", "unlock", "unlocks",
                 "empower", "empowers", "streamline", "streamlines",
                 "comprehensive", "dynamic", "vibrant", "world-class",
                 "best-in-class", "state-of-the-art", "leverage", "leveraging"]
CLUSTER_LIMIT = 3

BANNED_PHRASES = ["in today's fast-paced", "rapidly evolving", "ever-changing",
                  "ever changing", "it's not just", "it is not just",
                  "it's important to note", "it is important to note",
                  "it's worth noting", "it is worth noting", "keep in mind that",
                  "at the end of the day", "when all is said and done",
                  "here's where it gets interesting", "but here's the thing",
                  "let's dive in", "let's break this down", "let's unpack",
                  "that's a great question", "i'll be honest", "let me be clear",
                  "to be fair", "studies have shown", "research suggests",
                  # 10 Dec 2026. Announcing the good part instead of just saying
                  # it. Already banned in prose in CORRECTIONS_2026-11-27.md and
                  # written here as a check only after it shipped twice in one
                  # day: onto a live member page, and into a review draft that a
                  # real customer posted in her own name. Michael, on the review:
                  # "'The part I didn't expect' screams of AI but I failed to
                  # catch that... I'm pretty sure it's already a rule."
                  # A SWEEP THE SAME HOUR FOUND IT ON 13 PAGES, all the same
                  # skeleton, which is the loudest tell of all: a person does not
                  # reuse one sentence shape across thirteen pages. All 13 were
                  # rewritten so the fact leads, and this list now measures 0.
                  # Checked against unquoted text, so a CUSTOMER may still write
                  # it in a review and it will not fire.
                  "the part i didn't expect", "the part i did not expect",
                  "the part you didn't expect", "the part worth",
                  "the detail worth", "is the part that",
                  "the thing that separates", "the step that decides",
                  "i hope this message finds you well", "in conclusion",
                  "to sum up", "in the ever", "navigate the", "a testament to",
                  "when it comes to", "not only that", "look no further"]

MICHAEL_BANNED = ["represents your business", "represent your business",
                  "this page's address", "the page's address", "your truck",
                  "the only thing i'll ever ask", "take it with a pinch of salt"]

PLACEHOLDERS = ["TODO", "FIXME", "Lorem ipsum", "XXXXXXXXXX", "555 5555",
                "INSERT", "your-name-here", "example.com", "PLACEHOLDER"]

PRICE_NOW = "$299"
PRICE_EXTRA = "$99"
RETIRED_PRICES = ["$149", "$199", "$249", "$349", "$399", "$499"]
PRICE_OK = {
    "$299", "$97", "$99",
    # $50, added 31 Dec 2026. The referral fee, live since 27 December and
    # printed on 97 pages. It was never added here, so every run since has
    # reported 97 money-figure problems for one missing entry.
    "$50",
    "$11", "$10", "$20",
    "$500", "$15,000", "$25,000",
    "$2,000",
    "$3", "$5", "$450,000", "$750,000",
    "$469",
}

VOID = {"br", "hr", "img", "input", "link", "meta", "source", "path", "circle",
        "rect", "rect/", "line", "polygon", "polyline", "ellipse", "use",
        "area", "col", "stop", "track", "wbr", "embed", "param"}

OTHER_VENTURES = ["Florida Home Value AI", "floridahomevalueai", "FloridaHomeValueAI"]

# THE ONE APPROVED RIVERS EXCEPTION, granted 20 December 2026 and recorded in
# claude/RULES_NOW.md: the "Search available homes" link on Michael's own
# Putnam Realty Group member page. His words: "it's not a river, it's my
# business." The rivers rule exists to stop the two SITES touching each
# other's pages. It was never meant to stop him linking to his own real
# estate business from his own member page.
#
# WRITTEN 31 DECEMBER 2026, AND THE REASON MATTERS. RULES_NOW.md and
# PS_START_HERE.md both state this allowance was added on 20 December and
# "tested four ways". IT WAS NEVER COMMITTED. git log -S over ps_audit.py
# shows no commit between 19 and 22 December and no version has ever held
# it, so every run since 20 December has reported a RIVERS BREACH on an
# approved link. A known-false flag on every run is the exact failure this
# script's own header warns about.
#
# Deliberately strict, so it still fails all three ways the record claims:
# a second mention anywhere on that page, the same href on any other page,
# and the rel attribute stripped off.
RIVERS_OK_PAGE = "venice/putnam-realty-group.html"
RIVERS_OK_HREF = ('<a href="https://floridahomevalueai.com/home-search?g=ps-prg" '
                  'target="_blank" rel="noopener nofollow">')
OWN_VENTURES = ["Venice FL Handyman", "CMP Cleaning", "CMPCleaning",
                "Putnam Realty Group"]

DASH = re.compile(r"&mdash;|&#8212;|\\u2014|\u2014")
QSPAN = re.compile(r'"[^"\n]{0,900}"|\u201c[^\u201d\n]{0,900}\u201d')
TOK = re.compile(r"(<script\b.*?</script>|<style\b.*?</style>|<!--.*?-->|<[^>]*>)",
                 re.S | re.I)


def text_runs(src):
    pos = 0
    for i, part in enumerate(TOK.split(src)):
        if i % 2 == 0 and part:
            yield pos, part
        pos += len(part)


def visible_text(src):
    return re.sub(r"\s+", " ", html.unescape(
        "".join(t for _, t in text_runs(src)))).strip()


def unquoted_text(src):
    out = []
    for _, run in text_runs(src):
        out.append(QSPAN.sub(" ", run))
    return re.sub(r"\s+", " ", html.unescape("".join(out))).strip()

def schema_and_meta_text(src):
    """Text an engine reads that unquoted_text() throws away.

    JSON-LD string values, meta content attributes and the title all sit
    either inside a script block or inside quotes, so the spelling checks
    never saw any of them. That is how "specialising" sat in the structured
    data of two member pages, reported clean every run, until a hand check
    on 26 Oct 2026 found it. The description inside JSON-LD is the exact
    text AI engines quote back, so it matters more than most visible copy,
    not less.
    """
    out = []
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>',
                         src, re.S | re.I):
        try:
            data = json.loads(m.group(1))
        except Exception:
            out.append(m.group(1))          # broken JSON still gets checked
            continue
        stack = [data]
        while stack:
            node = stack.pop()
            if isinstance(node, str):
                out.append(node)
            elif isinstance(node, dict):
                stack.extend(node.values())
            elif isinstance(node, list):
                stack.extend(node)
    for m in re.finditer(r'<meta[^>]+content="([^"]*)"', src, re.I):
        out.append(m.group(1))
    for m in re.finditer(r"<title>(.*?)</title>", src, re.S | re.I):
        out.append(m.group(1))
    return re.sub(r"\s+", " ", html.unescape(" ".join(out))).strip()


def tag_balance(src, tag):
    opens = len(re.findall(rf"<{tag}(?=[\s/>])", src, re.I))
    closes = len(re.findall(rf"</{tag}\s*>", src, re.I))
    return opens, closes


def audit(name, src, known_pages=None, expect_url=None):
    problems, notes = [], []
    vis = visible_text(src)
    unq = unquoted_text(src)
    sm  = schema_and_meta_text(src)
    # 10 Dec 2026: alt text was invisible to every check in this file. visible_text
    # strips whole tags, so an attribute never reached a haystack, and "two grey
    # sofas" shipped live on the MelloD Designs page. Michael caught the same British
    # word in a letter the same afternoon: "ticked is British and we don't speak that
    # here and it tells the receiver that it was written by AI." Alt text is published
    # content. Google reads it and a screen reader speaks it.
    # MEASURED BEFORE IT WAS KEPT, per the version 3 rule: across all 88 pages it
    # reports 0 hits once that one page is fixed, so it flags nothing forever and
    # would have caught the only real fault.
    alt = html.unescape(" ".join(re.findall(r'\balt="([^"]*)"', src)))
    low = unq.lower()
    private = os.path.basename(name) in PRIVATE_TOOLS

    m = re.search(r"<title>(.*?)</title>", src, re.S)
    title = html.unescape(re.sub(r"<[^>]*>", "", m.group(1))) if m else ""
    if not title:
        problems.append("no title")
    elif len(title) > 65:
        problems.append(f"title {len(title)} chars")
    if title and "PresenceScanner" not in title:
        if private:
            notes.append("no brand in the title, correct for a private tool")
        else:
            problems.append("brand missing from title")

    m = re.search(r'<meta name="description" content="(.*?)">', src, re.S)
    desc = m.group(1) if m else ""
    if not desc:
        if private:
            notes.append("no meta description, correct for a private tool")
        else:
            problems.append("no meta description")
    elif len(desc) > 165:
        problems.append(f"description {len(desc)} chars")

    # Added 31 Dec 2026. Michael's rule, and it is the one thing a member page
    # does that produces a call without a click. His words: "some people don't
    # click, many just call." He asks his own callers whether they have been on
    # his site and nine out of ten say no. Google prints roughly the first 160
    # characters of the description, so a number sitting past that is a number
    # nobody sees. 68 of 69 member pages already did this correctly. Simple
    # Books Bookkeeping had the phone on the page AND in the schema and nowhere
    # in the description, and nothing caught it for weeks, because every check
    # here read the description for length and spelling and never for content.
    # Member pages only. A town page or a trade page has no single phone to
    # carry, and flagging those is how an audit gets ignored.
    if desc and not private and "/venice/" in "/" + name.replace("\\", "/"):
        pm = MEMBER_PHONE.search(html.unescape(desc))
        if not pm:
            problems.append("no phone number in the description")
        elif pm.start() > 160:
            problems.append("phone number at char %d of the description, "
                            "past what Google prints" % pm.start())

    og_t = re.search(r'<meta property="og:title" content="(.*?)"', src, re.S)
    if og_t and title:
        if DASH.search(og_t.group(1)) and not DASH.search(title):
            problems.append("og:title still has an em dash, title does not")

    if PS_GA not in src:
        if private:
            notes.append("no analytics tag, correct for a private tool")
        else:
            problems.append("wrong or missing analytics tag")
    rsrc = src
    if (name.replace("\\", "/").endswith(RIVERS_OK_PAGE)
            and RIVERS_OK_HREF in rsrc):
        rsrc = rsrc.replace(RIVERS_OK_HREF, "", 1)
    if FHV_GA in rsrc:
        problems.append("RIVERS BREACH: Florida Home Value analytics tag")
    for v in OTHER_VENTURES:
        if v.lower() in rsrc.lower():
            problems.append(f"RIVERS BREACH: {v} referenced")
            break

    brand_zone = []
    if title:
        brand_zone.append(title)
    brand_zone.append(desc)
    for m in re.finditer(r'<meta property="og:(?:title|description|site_name)" content="([^"]*)"', src):
        brand_zone.append(m.group(1))
    if "<footer" in src:
        fs = src.rfind("<footer")
        fe = src.find("</footer>", fs)
        foot = src[fs:fe if fe > fs else len(src)]
        brand_zone.append(re.sub(r"<[^>]+>", " ", foot))
    zone = html.unescape(" ".join(brand_zone)).lower()
    slug = os.path.basename(name).replace(".html", "")
    OWN_SLUGS = {"Venice FL Handyman": "venice-fl-handyman",
                 "CMP Cleaning": "cmpcleaning-venice",
                 "CMPCleaning": "cmpcleaning-venice",
                 "Putnam Realty Group": "putnam-realty-group"}
    for v in OWN_VENTURES:
        if OWN_SLUGS.get(v) == slug:
            continue
        if v.lower() in zone:
            problems.append(f"RIVERS: {v} named in the branding of {slug}")

    for i, m in enumerate(re.finditer(
            r'<script type="application/ld\+json">(.*?)</script>', src, re.S)):
        try:
            json.loads(m.group(1))
        except Exception as e:
            problems.append(f"broken structured data block {i + 1}: {e}")
    for k in ('"aggregateRating"', '"ratingValue"', '"reviewRating"'):
        if k in src:
            problems.append("star rating markup present, not allowed")
            break

    can = re.search(r'<link rel="canonical" href="(.*?)"', src)
    og = re.search(r'<meta property="og:url" content="(.*?)"', src)
    if can and og and can.group(1) != og.group(1):
        problems.append("canonical and og:url disagree")
    if expect_url and can and can.group(1) != expect_url:
        problems.append(f"canonical points to {can.group(1)}")
    if can and can.group(1).startswith("https://presencescanner.ai"):
        problems.append("canonical uses non-www, the site canonical is www")

    dash_hits = []
    for off, run in text_runs(src):
        keep = [(m.start(), m.end()) for m in QSPAN.finditer(run)]
        for m in DASH.finditer(run):
            if any(a <= m.start() < b for a, b in keep):
                continue
            if "/*" in run[max(0, m.start() - 60):m.start()]:
                continue
            dash_hits.append(re.sub(r"\s+", " ", run[max(0, m.start() - 45):m.end() + 35]))
    for attr in re.findall(r'<meta[^>]*content="([^"]*)"', src):
        if DASH.search(attr):
            dash_hits.append("meta: " + re.sub(r"\s+", " ", attr[:70]))
    for blk in re.findall(r'<script type="application/ld\+json">(.*?)</script>', src, re.S):
        for m in re.finditer(r"\\u2014|\u2014|&mdash;", blk):
            a = max(0, m.start() - 45)
            dash_hits.append("schema: " + re.sub(r"\s+", " ", blk[a:m.end() + 35]))
    if dash_hits:
        problems.append(f"em dash x{len(dash_hits)}: {dash_hits[0][:70]}")
        for h in dash_hits[1:6]:
            notes.append(f"em dash also: {h[:70]}")

    # Report the word actually found, not the pattern, so "coloured" reads as
    # "coloured". The old "licence" exception for any page containing "Class B"
    # is gone: it suppressed every licence hit on updates.html for weeks, and
    # Florida spells it license anyway. Real proper nouns are allowed through
    # by position, so "Harbour Heights" passes but a loose "harbour" does not.
    for where, hay in (("", unq), (" in schema or meta", sm),
                       (" in image alt text", alt)):
        proper_spans = []
        for p in BRITISH_PROPER:
            for pm in re.finditer(p, hay, re.I):
                proper_spans.append((pm.start(), pm.end()))
        for pat in BRITISH:
            for m in re.finditer(rf"\b(?:{pat})\b", hay, re.I):
                if any(a <= m.start() < b for a, b in proper_spans):
                    continue
                problems.append(f"British spelling{where}: {m.group(0)}")
                break

    for where, hay in (("", unq), (" in schema or meta", sm)):
        for w in BANNED_WORDS:
            for m in re.finditer(rf"\b{re.escape(w)}\b", hay, re.I):
                hit = m.group(0)
                before = hay[max(0, m.start() - 30):m.start()]
                if hit[:1].isupper() and re.search(r"\b[A-Z][a-z]+\s+$", before):
                    continue
                problems.append(f"banned word{where}: {w}")
                break
    hits = [w for w in CLUSTER_WORDS if re.search(rf"\b{re.escape(w)}\b", low)]
    if len(hits) >= CLUSTER_LIMIT:
        problems.append(f"marketing word cluster ({len(hits)}): {', '.join(hits[:6])}")
    elif hits:
        notes.append(f"marketing word: {', '.join(hits)}")
    # Phrase checks run on the schema and meta text too. The cluster count
    # above does not, because a schema description is short and dense by
    # design and would trip the limit on wording that is fine on the page.
    sm_low = sm.lower()
    for where, hay in (("", low), (" in schema or meta", sm_low)):
        for p in BANNED_PHRASES:
            if p in hay:
                problems.append(f'banned phrase{where}: "{p}"')
        for p in MICHAEL_BANNED:
            if p in hay:
                problems.append(f'struck-out phrase{where}: "{p}"')

    if re.search(r"`https?://", src):
        problems.append("link inside backticks")
    nonwww = len(re.findall(r"https://presencescanner\.ai", src))
    if nonwww:
        problems.append(f"non-www link x{nonwww}")
    if known_pages is not None:
        for u in re.findall(r'href="https://www\.presencescanner\.ai/([^"#?]*)"', src):
            u = u.strip("/")
            if not u:
                continue
            if u not in known_pages and u + ".html" not in known_pages:
                problems.append(f"link to a page that does not exist: /{u}")
    for u in re.findall(r'href="(?!https?://|mailto:|tel:|#|/)([^"]+)"', src):
        notes.append(f"relative link, fragile on this host: {u}")

    for p in RETIRED_PRICES:
        hits = [m.start() for m in re.finditer(re.escape(p), src)]
        if not hits:
            continue
        if private:
            # Allow only the hits that sit inside the price-update card, the one
            # place on the site that has to name the old figure. Any hit outside
            # it is reported exactly as before.
            cards = [m.start() for m in re.finditer(re.escape(PRICE_CARD_MARKER), src)]
            stray = [h for h in hits
                     if not any(abs(h - c) <= PRICE_CARD_WINDOW for c in cards)]
            if not stray:
                notes.append(
                    f"retired price {p} appears {len(hits)}x, all inside the "
                    f"price-update card, which is correct")
                continue
            problems.append(
                f"retired price {p} found {len(stray)}x OUTSIDE the price-update "
                f"card, the offer is {PRICE_NOW}")
            continue
        problems.append(
            f"retired price {p} still on the page, the offer is {PRICE_NOW}")
    figures = set(re.findall(r"\$\d{1,3}(?:,\d{3})*", src))
    for f in sorted(figures - PRICE_OK - set(RETIRED_PRICES)):
        problems.append(
            f"money figure {f} is not on the approved list, check it or add it to PRICE_OK")
    if "venice/" in name.replace("\\", "/") and PRICE_NOW not in src:
        notes.append(
            f"member page does not mention {PRICE_NOW}, the other member pages do")

    for tag in ["div", "p", "ul", "li", "section", "script", "nav", "footer",
                "textarea", "button", "a", "span", "h1", "h2", "h3", "details"]:
        if tag in VOID:
            continue
        o, c = tag_balance(src, tag)
        if o != c:
            problems.append(f"<{tag}> unbalanced: {o} open, {c} close")

    for img in re.findall(r"<img[^>]*>", src):
        if "alt=" not in img:
            problems.append("image without alt text")
            break
    for w in PLACEHOLDERS:
        if w.lower() in vis.lower():
            problems.append(f"placeholder text: {w}")

    if "data:image" in src:
        notes.append("logo embedded in the page instead of a hosted file")
    kb = len(src) / 1024
    if kb > 40:
        notes.append(f"page is {kb:.0f}KB, heavier than it needs to be")
    if len(vis.split()) < 120 and "sitemap" not in name:
        notes.append(f"only {len(vis.split())} words of text")

    # -----------------------------------------------------------------------
    # VERSION 6 CHECKS
    # -----------------------------------------------------------------------
    member = "venice/" in name.replace("\\", "/")

    # The owner's share tools. The owner zone is collapsed, so every other
    # check in this script reads the page the way a customer does and never
    # looks inside it. That is how one member ended up with no Copy button.
    if member:
        for marker, what in (('id="shareMsg"', "share text box"),
                             ("copyShare()", "Copy button")):
            if marker not in src:
                problems.append(
                    f"owner zone has no {what}, so this member has nothing to copy")

    # The listing is free in the present tense. Never forever.
    m = re.search(FOREVER, src, re.I)
    if m:
        problems.append(f'forever promise about a free listing: "{m.group(0)}"')

    # The share text is the member's own Facebook copy, in their voice.
    for m in re.finditer(r'<textarea class="sh-msg"[^>]*>(.*?)</textarea>', src, re.S):
        for neg in UNCONTRACTED:
            if re.search(r"\b" + neg.replace(" ", r"\s+") + r"\b", m.group(1), re.I):
                problems.append(f'share text says "{neg}", use the contraction')

    return title, desc, len(vis.split()), problems, notes


# ---------------------------------------------------------------------------
# SITE-WIDE CHECKS
#
# Added 19 Oct 2026. Every check above reads one page on its own. These check
# that the pages AGREE WITH EACH OTHER, which is where the real damage has been
# happening and where nothing was looking.
#
# The member pages that exist under venice/ are treated as the source of truth.
# Everything else on the site is checked against them.
#
# Runs only in --dir mode, because it needs the whole folder.
# ---------------------------------------------------------------------------
MEMBER_LINK = re.compile(r"venice/([a-z0-9][a-z0-9-]*)")

COUNT_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
               "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11,
               "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
               "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
               "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50}

TOWN_PAGES = ["venice.html", "venice-fl.html", "nokomis.html",
              "north-port.html", "osprey.html", "sarasota.html"]
APP_PAGES = ["recommend.html", "wtr-mp.html"]


def _slugs_in(path):
    try:
        src = open(path, encoding="utf-8", errors="replace").read()
    except Exception:
        return set(), ""
    return set(MEMBER_LINK.findall(src)), src


def _count_to_int(tok):
    tok = tok.strip().lower().strip(".,")
    if tok.isdigit():
        return int(tok)
    if tok in COUNT_WORDS:
        return COUNT_WORDS[tok]
    if "-" in tok:
        a, _, b = tok.partition("-")
        if a in COUNT_WORDS and b in COUNT_WORDS:
            return COUNT_WORDS[a] + COUNT_WORDS[b]
    return None


def site_checks(root):
    """Cross-file checks. Returns (problems, notes)."""
    problems, notes = [], []
    j = os.path.join

    member_files = sorted(glob.glob(j(root, "venice", "*.html")))
    members = {os.path.basename(f)[:-5] for f in member_files}
    if not members:
        return problems, ["no member pages under venice/, site checks skipped"]
    notes.append(f"{len(members)} member pages exist under venice/")

    # A browser download that got uploaded by mistake is served to the public
    # exactly like a real page.
    for f in glob.glob(j(root, "**", "*"), recursive=True):
        b = os.path.basename(f)
        if os.path.isfile(f) and re.search(r"[ ()\[\]]", b):
            problems.append(f"junk filename served live: {b}")

    # A member page copied into the site root is a stray. It happened on
    # 20 Oct 2026: honey-do-painting.html was uploaded to public/ instead of
    # public/venice/ because the handover instruction said so, and the award it
    # carried never appeared on the live page. Michael found it two days later.
    for sl in sorted(members):
        stray = j(root, sl + ".html")
        if os.path.exists(stray):
            problems.append(f"{sl}.html is a stray copy in the site root. "
                            f"The real page is venice/{sl}.html")

    # Every member page linked from the directory, and nothing linked that is gone.
    dir_slugs, dir_src = _slugs_in(j(root, "directory.html"))
    if not dir_src:
        problems.append("directory.html could not be read")
    else:
        for s in sorted(members - dir_slugs):
            problems.append(f"{s} has a page but is NOT on directory.html")
        for s in sorted(dir_slugs - members):
            problems.append(f"directory.html links {s}, which has no page")

        # The printed count has to match what is actually listed, and it has to
        # be a numeral. Both have been wrong on the live page.
        seen = set()
        for m in re.finditer(r"([A-Za-z-]+|\d+)\s+local businesses", dir_src):
            tok = m.group(1)
            if tok.lower() in ("of", "help", "the", "our", "these", "many", "more"):
                continue
            printed = _count_to_int(tok)
            if printed is None or tok in seen:
                continue
            seen.add(tok)
            if printed != len(dir_slugs):
                problems.append(f'directory.html says "{tok} local businesses" '
                                f"but links {len(dir_slugs)}")
            if not tok.isdigit():
                problems.append(f'directory.html spells the count out as '
                                f'"{tok}". Numerals, not words')

    # On at least one town page, or the town pages cannot surface them.
    town_slugs = set()
    for t in TOWN_PAGES:
        p = j(root, t)
        if os.path.exists(p):
            town_slugs |= _slugs_in(p)[0]
        else:
            notes.append(f"town page {t} not found")
    #
    # This is a NOTE, not a problem, and that is deliberate. A member who serves
    # only Port Charlotte, Punta Gorda, Arcadia and Fort Myers belongs on no town
    # page, because none of those have one. Calling that an error would be crying
    # wolf. Read the list and check each one's service area by hand.
    orphans = sorted(members - town_slugs)
    if orphans:
        notes.append(f"on no town page, check whether each serves a town that "
                     f"has one: {', '.join(orphans)}")

    # No OG image means the page shares to Facebook as a grey box, and sharing
    # is the whole mechanism.
    #
    # Read the tag the page actually carries. Do NOT guess the filename. The
    # first version of this check assumed og-<slug>.png and produced 17 false
    # positives in one run: the images exist, but some are .jpg and some use a
    # shorter name, og-mean-green.jpg for mean-green-carpet-clean.
    card_files = []
    for f in member_files:
        sl = os.path.basename(f)[:-5]
        src = open(f, encoding="utf-8", errors="replace").read()
        m = re.search(r'og:image" content="https://www\.presencescanner\.ai/([^"]+)"', src)
        if not m:
            problems.append(f"{sl} has no og:image tag at all")
            continue
        if not os.path.exists(j(root, m.group(1))):
            problems.append(f"{sl} points og:image at {m.group(1)}, "
                            f"which is not in the folder")
        else:
            # Capture the heading word HERE, while this member's own source is
            # in hand. Reading `src` inside the loop below would silently test
            # every card against the last page read by this loop.
            h1 = re.search(r"<h1>([^<]+)</h1>", src)
            word = ""
            if h1:
                words = re.findall(r"[A-Za-z]{4,}", h1.group(1))
                word = max(words, key=len) if words else ""
            card_files.append((sl, j(root, m.group(1)), word))

    # READ THE WORDS ON THE CARD, do not just check that the card exists.
    #
    # Added 2 Dec 2026, and the reason is the whole point of it. Englewood
    # Fence's card shipped reading "Fencing - 9 years years in the trade",
    # because make_og.py appends " years in the trade" and that build passed
    # "9 years". The check above passed it, because the file was there and the
    # tag pointed at it. 57 cards had gone out with nobody ever reading one.
    #
    # The card is the image Facebook builds when a member pastes their listing
    # link, which is the single action every member is asked to take, so a typo
    # here is a typo on the one asset the whole operation depends on.
    #
    # tesseract is installed in the sandbox. If it ever is not, this reports a
    # note rather than failing the run, because an audit that cannot run is
    # worse than one that skips a check and says so.
    unbranded = []
    if not shutil.which("tesseract"):
        notes.append("tesseract is not installed, so the words printed on the "
                     "share cards were NOT read this run. Only their existence "
                     "was checked. Install it and run again before shipping a "
                     "new member")
    else:
        for sl, path, head_word in card_files:
            try:
                out = subprocess.run(["tesseract", path, "-"], capture_output=True,
                                     text=True, timeout=30)
                lines = [" ".join(l.split()) for l in out.stdout.splitlines()
                         if l.strip()]
                card = " ".join(lines)
            except Exception as e:
                notes.append(f"could not read the card for {sl}: {e}")
                continue
            if len(card) < 20:
                problems.append(f"{sl}'s share card reads as almost no text, "
                                f"{len(card)} characters. Open it and look")
                continue
            # A doubled word is what actually shipped. Three letters or more, so
            # OCR splitting a short word in two does not fire this.
            #
            # Checked LINE BY LINE, never on the joined text. Cindy's Travel
            # Escapes ends one line "... Europe - Disney" and opens the next
            # "Disney Authorized Vacation & Cruise Planner". Both lines are
            # correct and joining them invents a doubled word. That false
            # positive showed up on the first run of this check and the card was
            # opened and looked at before the check was trusted.
            for ln in lines:
                dbl = re.search(r"\b([A-Za-z]{3,})\s+\1\b", ln, re.I)
                if dbl:
                    problems.append(f"{sl}'s share card says \"{dbl.group(0)}\", "
                                    f"a doubled word, on this line: {ln}")
                    break
            # The card is the ONE place PresenceScanner gets promoted in what a
            # member posts, so a card with no PresenceScanner wording on it is
            # the mechanism missing, not a cosmetic gap.
            #
            # A first version of this checked for the business name off the
            # page's <h1> instead. It was measured before it was kept and it
            # fired on 10 of 57 cards, every one of them a false positive: the
            # name is there, inside the member's own logo artwork, in script or
            # display type that OCR cannot read. Izzy's Dirty Dogs is the clear
            # case. That check was dropped rather than tuned, because no amount
            # of tuning reads a hand-lettered logo.
            if "presencescanner" not in card.replace(" ", "").lower():
                unbranded.append(sl)

    if unbranded:
        notes.append(f"{len(unbranded)} share card(s) carry no readable "
                     f"PresenceScanner wording, so a member pasting their link "
                     f"promotes only themselves: {', '.join(sorted(unbranded))}. "
                     f"Rebuilding one is a make_og.py run, not a page change")

    # Both Who To Recommend copies must hold the same members. On 19 Oct the
    # hosted copy was AHEAD of the artifact, which is the opposite of what the
    # build checklist assumes.
    app_sets = {}
    for a in APP_PAGES:
        p = j(root, a)
        if not os.path.exists(p):
            notes.append(f"{a} not found")
            continue
        app_sets[a] = _slugs_in(p)[0]
        for s in sorted(members - app_sets[a]):
            problems.append(f"{s} is missing from {a}")
    if len(app_sets) == 2:
        a, b = APP_PAGES
        for s in sorted(app_sets[a] - app_sets[b]):
            problems.append(f"DRIFT: {s} is in {a} but not {b}")
        for s in sorted(app_sets[b] - app_sets[a]):
            problems.append(f"DRIFT: {s} is in {b} but not {a}")

    # One analytics event, spelled one way, everywhere.
    #
    # Added 26 Oct 2026. GA4 keys on the exact event string, so the same click
    # sent as two names is two separate events and every report built on either
    # one is short the other's clicks. Found that day: 32 member pages send
    # 'licence_check' and 2 send 'license_check', so the license-lookup number
    # in Analytics had been split since whichever page went up second, with
    # nothing anywhere saying so.
    #
    # Only flags a name with a near-twin in use on other pages. An event that
    # appears on a few pages and nowhere else is normal: 'instagram' fires on
    # the 3 members who have an Instagram account, which is correct, not drift.
    events = {}
    for f in member_files + [j(root, a) for a in APP_PAGES if os.path.exists(j(root, a))]:
        src = open(f, encoding="utf-8", errors="replace").read()
        for name in set(re.findall(r"send\('([a-z0-9_]+)'", src)):
            events.setdefault(name, []).append(os.path.relpath(f, root))
    for a in sorted(events):
        for b in sorted(events):
            if a >= b:
                continue
            # Same event, one letter apart, is a spelling split, not two events.
            if abs(len(a) - len(b)) > 1:
                continue
            if sum(1 for x, y in zip(a, b) if x != y) > 1 and a not in b and b not in a:
                continue
            fewer, more = sorted((a, b), key=lambda n: len(events[n]))
            problems.append(
                f"analytics event split: '{more}' on {len(events[more])} pages, "
                f"'{fewer}' on {len(events[fewer])} ({', '.join(events[fewer][:4])}). "
                f"GA counts these separately")

    # Not in the sitemap means Google may never find the page.
    sm = j(root, "sitemap.xml")
    if os.path.exists(sm):
        smsrc = open(sm, encoding="utf-8", errors="replace").read()
        for s in sorted(members):
            if s not in smsrc:
                problems.append(f"{s} is not in sitemap.xml")
    else:
        notes.append("sitemap.xml not found")

    # -----------------------------------------------------------------------
    # VERSION 6 SITE-WIDE CHECKS
    # -----------------------------------------------------------------------

    # Cosmetic and known: the owner-zone summary reads "Tap to open" whether
    # the box is open or closed. Reported ONCE with a count. 52 identical
    # flags is how somebody learns to stop reading this script, which is the
    # same lesson version 3 was written for.
    tap = [os.path.basename(f) for f in member_files
           if "Tap to open" in open(f, encoding="utf-8", errors="replace").read()]
    if tap:
        notes.append(f'{len(tap)} of {len(member_files)} member pages still carry the '
                     f'static "Tap to open" label, which stays visible once the box '
                     f'is open. One line, cosmetic, do it next time those files are open')

    # The ItemList has to agree with the page it sits on. wire.py rebuilds
    # itemListElement from the visible card order as of 25 Nov 2026, so this
    # class of bug is closed at source. This is the check that proves it stays
    # closed. The 24 Nov bug put a new member at schema position 2 while her
    # card sat correctly much further down, and it passed a count check,
    # because the positions were contiguous and numberOfItems was right.
    for f in sorted(glob.glob(j(root, "*.html"))):
        if os.path.basename(f) in EXCLUDE:
            continue
        src = open(f, encoding="utf-8", errors="replace").read()
        b = os.path.basename(f)
        visible = []
        for sl in MEMBER_LINK.findall(re.sub(r"(?s)<script.*?</script>", " ", src)):
            if sl in members and sl not in visible:
                visible.append(sl)
        for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>',
                             src, re.S):
            try:
                data = json.loads(m.group(1))
            except Exception:
                continue
            stack = [data]
            while stack:
                node = stack.pop()
                if isinstance(node, dict):
                    if node.get("@type") == "ItemList":
                        els = [e for e in node.get("itemListElement", [])
                               if isinstance(e, dict)]
                        pos = [e.get("position") for e in els]
                        want = list(range(1, len(els) + 1))
                        if pos != want:
                            problems.append(
                                f"{b}: ItemList positions are not 1 to {len(els)}, "
                                f"they read {pos[:8]}")
                        n = node.get("numberOfItems")
                        if n is not None and n != len(els):
                            problems.append(
                                f"{b}: numberOfItems says {n}, the list holds {len(els)}")
                        order = []
                        for e in els:
                            u = e.get("url") or e.get("item", {}).get("url", "") \
                                if isinstance(e.get("item"), dict) else e.get("url", "")
                            hit = MEMBER_LINK.search(u or "")
                            if hit and hit.group(1) not in order:
                                order.append(hit.group(1))
                        if order and visible and order != [v for v in visible if v in order]:
                            first = next((i for i, (a2, b2) in enumerate(
                                zip(order, [v for v in visible if v in order])) if a2 != b2), 0)
                            problems.append(
                                f"{b}: schema order does not match the visible card "
                                f"order, first difference at position {first + 1}: schema "
                                f"has {order[first]}, the page has "
                                f"{[v for v in visible if v in order][first]}")
                    stack.extend(node.values())
                elif isinstance(node, list):
                    stack.extend(node)

    # -----------------------------------------------------------------------
    # VERSION 8: THE DIRECTORY SEARCH BOX
    # -----------------------------------------------------------------------
    p2, n2 = search_checks(root)
    problems.extend(p2)
    notes.extend(n2)

    p3, n3 = app_search_checks(root)
    problems.extend(p3)
    notes.extend(n3)

    return problems, notes


# ---------------------------------------------------------------------------
# The directory search, tested the way a customer uses it
# ---------------------------------------------------------------------------

# Words a real person types when they want somebody to come and do a job.
# Every one of these MUST bring back at least one business, or a visitor is
# being told the directory has nobody when it does.
SEARCH_MUST_FIND = [
    "plumber", "plumbers", "Plumber", "plumbing", "septic", "clogged drain",
    "water heater", "painter", "painters", "house painter", "cleaner", "maid",
    "house cleaner", "roofer", "electrician", "electrical", "landscaper",
    "lawn mowing", "air conditioning", "pool guy", "tree trimming", "gutter",
    "fence", "handyman", "pressure washing", "carpet cleaning",
    "home inspector", "mortgage", "notary", "plumber near me",
    "looking for a good plumber",
]

# Trades nobody on the directory covers. These MUST still come back empty.
# A search that answers everything is as broken as one that answers nothing,
# and it is the failure mode a synonym table invites. Pest control is the
# live example: matching descriptions returned three lawn companies off the
# words "weed control", and there is no pest controller on the directory.
SEARCH_MUST_MISS = ["pest control", "locksmith", "dentist", "limousine", "scuba"]


# The two Who To Recommend copies run their own ranking engine, not the
# directory's. On 3 December both were handing out a clean "1 match" for
# locksmith (Fixit Pros, off the word "locks") and "2 matches" for pest
# control (two lawn companies, off "weed control"). Worse than the directory
# fault of 2 December, because these apps produce a ready-to-paste Facebook
# comment with Michael's name on it. Fixed with a strict pass; this check is
# what stops it coming back.
APPS = ["recommend.html", "wtr-mp.html"]
APPS_MUST_FIND = ["plumber", "painter", "cleaner", "roofer", "electrician",
                  "handyman", "coffee", "fence", "gutter", "notary", "mortgage",
                  "air conditioning", "house cleaner", "tree trimming"]
# Nobody on the directory covers these. They may still SHOW a closest guess,
# but the count must say so rather than calling it a match.
APPS_MUST_MISS = ["locksmith", "pest control", "dentist", "limousine", "scuba"]


def app_search_checks(root):
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return [], ["playwright is not installed, so the Who To Recommend apps "
                    "were NOT tested"]
    probe = """(q) => {
        const box = document.querySelector('input');
        if (!box) return null;
        box.value = q;
        box.dispatchEvent(new Event('input', {bubbles:true}));
        const c = document.querySelector('#count');
        return {txt: c ? c.textContent.trim() : '',
                n: [...document.querySelectorAll('.card')]
                     .filter(e => e.offsetParent !== null).length};
    }"""
    problems, notes = [], []
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            for app in APPS:
                path = os.path.join(root, app)
                if not os.path.exists(path):
                    notes.append("%s not found, app search check skipped" % app)
                    continue
                pg = br.new_page()
                pg.goto("file://" + os.path.abspath(path), wait_until="load")
                missed, bad = [], []
                for q in APPS_MUST_FIND:
                    r = pg.evaluate(probe, q)
                    if r is None or r["n"] == 0:
                        missed.append(q)
                for q in APPS_MUST_MISS:
                    r = pg.evaluate(probe, q)
                    if r and r["n"] > 0 and "no exact match" not in r["txt"].lower() \
                       and "nothing matched" not in r["txt"].lower():
                        bad.append('"%s" -> %s' % (q, r["txt"][:50]))
                pg.close()
                if missed:
                    problems.append("%s returns nothing for %d word(s) a customer "
                                    "would type: %s" % (app, len(missed),
                                                        ", ".join(missed)))
                if bad:
                    problems.append("%s presents a CLEAN MATCH for %d trade(s) the "
                                    "directory does not cover: %s. This is the "
                                    "3 December fault and it puts a wrong business "
                                    "into a Facebook comment"
                                    % (app, len(bad), "; ".join(bad)))
                if not missed and not bad:
                    notes.append("%s: all %d customer words return a business, all %d "
                                 "uncovered trades are labeled rather than matched"
                                 % (app, len(APPS_MUST_FIND), len(APPS_MUST_MISS)))
            br.close()
    except Exception as e:
        return [], ["the Who To Recommend search check could not run: %s" % str(e)[:120]]
    return problems, notes


def search_checks(root):
    path = os.path.join(root, "directory.html")
    if not os.path.exists(path):
        return [], ["directory.html not found, the search check was skipped"]
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return [], ["playwright is not installed, so the directory search was "
                    "NOT tested. Everything else still ran"]

    probe = '''() => {
        const box = document.getElementById('fsearch');
        if (!box) return -1;
        box.value = Q;
        box.dispatchEvent(new Event('input', {bubbles:true}));
        return [...document.querySelectorAll('.tile')]
                 .filter(t => t.style.display !== 'none').length;
    }'''

    problems, notes = [], []
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            pg = br.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto("file://" + os.path.abspath(path), wait_until="load")

            def hits(q):
                return pg.evaluate(probe.replace("Q", json.dumps(q)))

            if hits("") == -1:
                br.close()
                return ([], ["the directory has no search box with id fsearch, "
                             "so the search check found nothing to test"])

            missed = [q for q in SEARCH_MUST_FIND if hits(q) == 0]
            matched = [q for q in SEARCH_MUST_MISS if hits(q) > 0]
            br.close()
    except Exception as e:
        return [], ["the directory search check could not run: %s"
                    % str(e)[:120]]

    if missed:
        problems.append(
            "directory search returns NOTHING for %d word(s) a customer would "
            "type: %s. This is the 3 December fault: the tiles say Plumbing and "
            "nobody types that" % (len(missed), ", ".join('"%s"' % m for m in missed)))
    if matched:
        problems.append(
            "directory search now answers %d control word(s) it should not: %s. "
            "The synonym table or the widen step has gone too loose, and a wrong "
            "business is worse than no business"
            % (len(matched), ", ".join('"%s"' % m for m in matched)))
    if errs:
        problems.append("directory page threw a script error: %s" % errs[0][:120])
    if not missed and not matched:
        notes.append("directory search: all %d customer words return a business, "
                     "all %d controls still return nothing"
                     % (len(SEARCH_MUST_FIND), len(SEARCH_MUST_MISS)))
    return problems, notes


def main():
    args = sys.argv[1:]
    include_app = "--include-app" in args
    args = [a for a in args if a != "--include-app"]

    targets, known = [], None
    root = None
    fetch = False
    if args and args[0] == "--live":
        slugs = ("as-star-roofing cmpcleaning-venice kc-cabinet-refinishing "
                 "legacy-paintworks leolends-mortgage lundstrom-home-inspections "
                 "putnam-realty-group simple-books-bookkeeping usa-concrete-services "
                 "venice-fl-handyman zephyr-air window-team-usa code-blue-security").split()
        targets = [(s, f"{RAW}/venice/{s}.html", f"{SITE}/venice/{s}") for s in slugs]
        targets += [(p, f"{RAW}/{p}.html", f"{SITE}/{p}")
                    for p in ["directory", "get-found", "blog", "updates", "reviews",
                              "does-schema-markup-help-ai-search"]]
        fetch = True
    elif args and args[0] == "--dir":
        root = args[1] if len(args) > 1 else "public"
        files = sorted(glob.glob(os.path.join(root, "**", "*.html"), recursive=True))
        known = {os.path.relpath(f, root) for f in files}
        known |= {k[:-5] for k in known}
        targets = [(os.path.relpath(f, root), f, None) for f in files]
    else:
        targets = [(f, f, None) for f in args]

    if not targets:
        print(__doc__)
        return 1

    total, skipped = 0, []
    for name, ref, expect in targets:
        if os.path.basename(name) in EXCLUDE and not include_app:
            skipped.append(name)
            continue
        try:
            if fetch:
                req = urllib.request.Request(ref, headers={"Cache-Control": "no-cache"})
                src = urllib.request.urlopen(req).read().decode("utf-8", "ignore")
            else:
                src = open(ref, encoding="utf-8", errors="replace").read()
        except Exception as e:
            print(f"{name:40} COULD NOT READ: {e}")
            total += 1
            continue
        title, desc, words, problems, notes = audit(name, src, known, expect)
        total += len(problems)
        status = "OK" if not problems else "; ".join(problems)
        print(f"{name:40} t{len(title):<3} d{len(desc):<3} w{words:<5} {status}")
        for n in notes:
            print(f"{'':40} note: {n}")

    if root is not None:
        sp, sn = site_checks(root)
        print()
        print("=" * 74)
        print("SITE-WIDE CHECKS: do the pages agree with each other")
        print("=" * 74)
        for n in sn:
            print(f"  note: {n}")
        if not sp:
            print("  all cross-file checks pass")
        else:
            for pr in sp:
                print(f"  {pr}")
        total += len(sp)

    print()
    for s in skipped:
        print(f"SKIPPED {s}  (use --include-app to audit it)")
    print("NO PROBLEMS FOUND" if total == 0 else f"{total} problem(s) found")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
