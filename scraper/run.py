#!/usr/bin/env python3
"""Daily scrape of integrator job postings. Stdlib only.

Writes:
  data/scraped_postings.csv   one row per posting (key = source:id), first_seen/last_seen/status
  data/scrape_log.csv         one row per (run, source, query): hits / relevant / new / gone
  archive/YYYY-MM-DD/*.jsonl  raw records incl. description text (the archive that survives deletion)
Usage: python3 scraper/run.py [--date YYYY-MM-DD]
"""
import csv, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request, datetime as dt, html as htmlmod

sys.path.insert(0, os.path.dirname(__file__))
import config as C

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTINGS = os.path.join(ROOT, "data", "scraped_postings.csv")
LOG = os.path.join(ROOT, "data", "scrape_log.csv")
FIELDS = ["key", "source", "id", "company", "title", "location", "posted", "relevant",
          "first_seen", "last_seen", "status", "gone_date", "matched_query", "url"]
REL = re.compile(C.RELEVANT_TITLE, re.I)
FDE = re.compile(C.FDE_TITLE, re.I)


def get(url, as_json=True):
    req = urllib.request.Request(url, headers={"User-Agent": C.USER_AGENT, "Accept": "*/*"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                body = r.read().decode("utf-8", "replace")
            break
        except urllib.error.HTTPError as e:
            if e.code not in (429, 502, 503) or attempt == 4:
                raise
            time.sleep(int(e.headers.get("Retry-After") or 0) or 15 * 2 ** attempt)
    time.sleep(C.REQUEST_DELAY_S)
    return json.loads(body) if as_json else body


def strip_html(s):
    return re.sub(r"\s+", " ", htmlmod.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


# ---------------- sources: each yields (record_dict, raw_dict) ----------------

def jobindex(query):
    for page in range(1, C.JOBINDEX_MAX_PAGES + 1):
        url = "https://www.jobindex.dk/jobsoegning?" + urllib.parse.urlencode({"q": query, "page": page})
        s = get(url, as_json=False)
        i = s.find("var Stash = ")
        if i < 0:
            break
        stash, _ = json.JSONDecoder().raw_decode(s[i + len("var Stash = "):])
        resp = stash["jobsearch/result_app/list"]["storeData"]["searchResponse"]
        for x in resp.get("results", []):
            comp = (x.get("company") or {}).get("name") or x.get("companytext")
            yield ({"id": x["tid"], "company": comp, "title": x.get("headline"), "location": x.get("area"),
                    "posted": x.get("firstdate"), "url": x.get("share_url") or x.get("url")},
                   {"tid": x["tid"], "company": comp, "headline": x.get("headline"), "area": x.get("area"),
                    "firstdate": x.get("firstdate"), "lastdate": x.get("lastdate"), "url": x.get("url"),
                    "share_url": x.get("share_url"), "text": strip_html(x.get("html"))})
        if page >= resp.get("total_pages", 1):
            break


def thehub():
    page = 1
    while True:
        d = get(f"https://thehub.io/api/v2/jobs?page={page}")
        for x in d["docs"]:
            comp = (x.get("company") or {}).get("name")
            yield ({"id": x["id"], "company": comp, "title": x.get("title"), "location": "",
                    "posted": "", "url": f"https://thehub.io/jobs/{x['id']}"}, x)
        if page >= d.get("pages", 1):
            break
        page += 1


def ats(kind, token):
    if kind == "workable":
        d = get(f"https://apply.workable.com/api/v1/widget/accounts/{token}")
        for x in d["jobs"]:
            yield ({"id": x["shortcode"], "title": x["title"], "location": x.get("city"),
                    "posted": x.get("published_on"), "url": x["url"]}, x)
    elif kind == "greenhouse":
        d = get(f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true")
        for x in d["jobs"]:
            x["content"] = strip_html(htmlmod.unescape(x.get("content", "")))
            yield ({"id": x["id"], "title": x["title"], "location": (x.get("location") or {}).get("name"),
                    "posted": (x.get("first_published") or x.get("updated_at") or "")[:10],
                    "url": x["absolute_url"]}, x)
    elif kind == "ashby":
        d = get(f"https://api.ashbyhq.com/posting-api/job-board/{token}")
        for x in d["jobs"]:
            x.pop("descriptionHtml", None)
            yield ({"id": x["id"], "title": x["title"], "location": x.get("location"),
                    "posted": (x.get("publishedAt") or "")[:10], "url": x.get("jobUrl")}, x)
    elif kind == "lever":
        d = get(f"https://api.lever.co/v0/postings/{token}?mode=json")
        for x in d:
            x.pop("description", None); x.pop("lists", None)
            yield ({"id": x["id"], "title": x["text"], "location": (x.get("categories") or {}).get("location"),
                    "posted": dt.datetime.fromtimestamp(x["createdAt"] / 1000, dt.timezone.utc).date().isoformat(),
                    "url": x["hostedUrl"]}, x)


# ---------------- main ----------------

def main():
    today = sys.argv[sys.argv.index("--date") + 1] if "--date" in sys.argv else dt.date.today().isoformat()
    rows = {}
    if os.path.exists(POSTINGS):
        with open(POSTINGS, newline="") as f:
            rows = {r["key"]: r for r in csv.DictReader(f)}
    arch_dir = os.path.join(ROOT, "archive", today)
    os.makedirs(arch_dir, exist_ok=True)
    log = []

    def process(source, query, gen, company=None, keep_only_relevant=False, scope_gone=None):
        hits = rel = new = 0
        seen = set()
        try:
            with open(os.path.join(arch_dir, f"{source}.jsonl"), "a") as af:
                for rec, raw in gen:
                    if company:
                        rec["company"] = company
                    is_rel = bool(REL.search(rec.get("title") or ""))
                    hits += 1
                    if keep_only_relevant == "fde" and not FDE.search(rec.get("title") or ""):
                        continue
                    if keep_only_relevant is True and not is_rel:
                        continue
                    rel += is_rel
                    key = f"{source}:{rec['id']}"
                    seen.add(key)
                    af.write(json.dumps({"key": key, "query": query, "observed": today, **raw}, ensure_ascii=False) + "\n")
                    r = rows.get(key)
                    if r is None:
                        new += 1
                        r = rows[key] = {"key": key, "source": source, "first_seen": today, "matched_query": query}
                    elif query not in r["matched_query"].split(" | "):
                        r["matched_query"] += " | " + query
                    r.update({k: ("" if rec.get(k) is None else str(rec.get(k)))
                              for k in ("id", "company", "title", "location", "posted", "url")})
                    r.update({"relevant": int(is_rel), "last_seen": today, "status": "active"})
            gone = 0
            if scope_gone and hits:  # postings previously seen in this scope but missing now
                for k, r in rows.items():
                    if scope_gone(r) and k not in seen and r["status"] == "active" and r["last_seen"] != today:
                        r["status"] = "gone"; r["gone_date"] = today; gone += 1
            log.append([today, source, query, hits, rel, new, gone, ""])
        except Exception as e:  # never let one source kill the run
            log.append([today, source, query, hits, rel, new, 0, f"ERROR {type(e).__name__}: {e}"[:200]])
        print(f"{source:10} {query[:40]:40} hits={hits} relevant={rel} new={new} {log[-1][-1]}")

    for q in C.JOBINDEX_QUERIES:
        process("jobindex", q, jobindex(q))
    # jobindex 'gone' = a posting matched by any query earlier but absent from all queries today
    # (skipped if any jobindex query failed, so an outage is not mistaken for deletions)
    if not any(l[1] == "jobindex" and l[-1] for l in log):
        for k, r in rows.items():
            if r["source"] == "jobindex" and r["status"] == "active" and r["last_seen"] != today:
                r["status"] = "gone"; r["gone_date"] = today
    if C.THEHUB:
        process("thehub", "all", thehub(), keep_only_relevant=True,
                scope_gone=lambda r: r["source"] == "thehub")
    for company, kind, token, track in C.ATS_BOARDS:
        src = f"{kind}"
        process(src, token, ats(kind, token), company=company, keep_only_relevant={"relevant": True, "fde": "fde"}.get(track, False),
                scope_gone=lambda r, c=company, s=src: r["source"] == s and r["company"] == c)

    with open(POSTINGS, "w", newline="") as f:
        w = csv.DictWriter(f, FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in sorted(rows.values(), key=lambda r: (r["first_seen"], r["source"], r["company"] or "")):
            w.writerow(r)
    new_log = not os.path.exists(LOG)
    with open(LOG, "a", newline="") as f:
        w = csv.writer(f)
        if new_log:
            w.writerow(["run_date", "source", "query", "hits", "relevant", "new", "gone", "error"])
        w.writerows(log)
    act = [r for r in rows.values() if r["status"] == "active" and str(r["relevant"]) == "1"]
    print(f"\nTotal postings tracked: {len(rows)}; active & relevant: {len(act)}; "
          f"new today: {sum(1 for r in rows.values() if r['first_seen'] == today)}")


if __name__ == "__main__":
    main()
