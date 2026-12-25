import datetime
import html
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

DESIGN_RE = re.compile(
    r"\b(founding designer|head of design|product design|product designer|ux designer|"
    r"ui designer|ui/ux|ux/ui|design system|brand designer|interaction designer|"
    r"visual designer|service designer|principal designer|staff designer|lead designer|"
    r"senior designer|production designer|design engineer|ux researcher|content designer)\b",
    re.I,
)

EXCLUDE_RE = re.compile(
    r"\b(intern|internship|praktikum|werkstudent|working student|apprentice|ausbildung)\b",
    re.I,
)

DACH_RE = re.compile(
    r"(germany|deutschland|berlin|munich|münchen|hamburg|düsseldorf|dusseldorf|cologne|köln|"
    r"frankfurt|stuttgart|austria|österreich|vienna|wien|switzerland|schweiz|zurich|zürich|basel|geneva)",
    re.I,
)

BENELUX_RE = re.compile(
    r"(netherlands|amsterdam|rotterdam|utrecht|eindhoven|belgium|brussels|bruxelles|antwerp|luxembourg)",
    re.I,
)

EUROPE_REMOTE_RE = re.compile(r"(europe|emea|cet|european union|\beu\b|worldwide)", re.I)

GREENHOUSE_BOARDS = {
    "adyen": "Adyen",
    "celonis": "Celonis",
    "flix": "Flix",
    "vinteden": "Vinted",
    "gitlab": "GitLab",
    "bitwarden": "Bitwarden",
    "staffbase": "Staffbase",
    "ketryx": "Ketryx",
    "teampicnic": "Picnic",
}

ASHBY_BOARDS = {
    "Linear": "Linear",
    "lovable": "Lovable",
    "elevenlabs": "ElevenLabs",
    "notion": "Notion",
    "openai": "OpenAI",
    "ramp": "Ramp",
    "almedia": "Almedia",
    "pennylane": "Pennylane",
    "reedsy": "Reedsy",
    "kyp": "KYP Holding B.V.",
}

LEVER_BOARDS = {
    "palantir": ("Palantir", False),
    "pnlfin": ("Finom", True),
}


def fetch_json(url: str):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "europe-design-jobs-bot/3.0 (+github-actions)",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def strip_html(text: str, max_len: int = 360) -> str:
    clean = re.sub(r"<[^>]+>", " ", text or "")
    clean = html.unescape(re.sub(r"\s+", " ", clean)).strip()
    return (clean[:max_len] + "…") if len(clean) > max_len else clean


def is_valid_design_title(title: str) -> bool:
    return bool(DESIGN_RE.search(title)) and not EXCLUDE_RE.search(title)


def classify_region(location: str, is_remote: bool) -> str | None:
    loc = location or ""
    if DACH_RE.search(loc):
        return "DACH"
    if BENELUX_RE.search(loc):
        return "Benelux"
    if is_remote and (not loc or EUROPE_REMOTE_RE.search(loc) or re.search(r"remote", loc, re.I)):
        return "Europe Remote"
    if EUROPE_REMOTE_RE.search(loc):
        return "Europe Remote"
    return None


def fetch_arbeitnow(max_pages: int = 4) -> list[dict]:
    results = []
    for page in range(1, max_pages + 1):
        data = fetch_json(f"https://www.arbeitnow.com/api/job-board-api?page={page}")
        for item in data.get("data", []):
            title = item.get("title", "")
            if not is_valid_design_title(title):
                continue
            location = item.get("location", "") or ""
            is_remote = bool(item.get("remote"))
            region = classify_region(location, is_remote)
            if not region:
                continue
            ts = item.get("created_at")
            posted = (
                datetime.datetime.fromtimestamp(ts, tz=datetime.timezone.utc).strftime("%Y-%m-%d")
                if isinstance(ts, (int, float))
                else ""
            )
            results.append(
                {
                    "id": f"arbeitnow:{item.get('slug')}",
                    "title": title,
                    "company": item.get("company_name", ""),
                    "location": location or ("Europe Remote" if is_remote else ""),
                    "region": region,
                    "work_mode": "Remote" if is_remote else "Hybrid/Onsite",
                    "tags": (item.get("tags") or [])[:4],
                    "posted_at": posted,
                    "summary": strip_html(item.get("description", "")),
                    "url": item.get("url", ""),
                    "source": "Arbeitnow",
                }
            )
        if not (data.get("links") or {}).get("next"):
            break
    return results


def fetch_berlin_startup_rss() -> list[dict]:
    req = urllib.request.Request(
        "https://berlinstartupjobs.com/feed/",
        headers={"User-Agent": "europe-design-jobs-bot/3.0"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        root = ET.fromstring(resp.read())
    results = []
    for item in root.findall("./channel/item"):
        title = (item.findtext("title") or "").strip()
        if not is_valid_design_title(title):
            continue
        link = (item.findtext("link") or "").strip()
        results.append(
            {
                "id": f"bsj:{link}",
                "title": title,
                "company": "Berlin Startup Jobs",
                "location": "Berlin / Germany",
                "region": "DACH",
                "work_mode": "Hybrid/Onsite",
                "tags": ["Startup", "RSS"],
                "posted_at": (item.findtext("pubDate") or "")[:16],
                "summary": strip_html(item.findtext("description") or ""),
                "url": link,
                "source": "Berlin Startup Jobs",
            }
        )
    return results


def fetch_jobicy() -> list[dict]:
    data = fetch_json("https://jobicy.com/api/jobs?geo=europe&count=100")
    results = []
    for item in data.get("jobs", []):
        title = item.get("jobTitle", "")
        if not is_valid_design_title(title):
            continue
        results.append(
            {
                "id": f"jobicy:{item.get('id')}",
                "title": title,
                "company": item.get("companyName", ""),
                "location": item.get("jobGeo", "Europe"),
                "region": "Europe Remote",
                "work_mode": "Remote",
                "tags": [item.get("jobLevel") or "Remote"],
                "posted_at": (item.get("pubDate") or "")[:10],
                "summary": strip_html(item.get("jobExcerpt") or ""),
                "url": item.get("url", ""),
                "source": "Jobicy",
            }
        )
    return results


def fetch_remotive() -> list[dict]:
    data = fetch_json("https://remotive.com/api/remote-jobs?category=design")
    results = []
    for item in data.get("jobs", []):
        title = item.get("title", "")
        loc = item.get("candidate_required_location", "")
        if not is_valid_design_title(title):
            continue
        if not re.search(r"(worldwide|europe|emea|germany|netherlands|austria|switzerland|\beu\b)", loc, re.I):
            continue
        results.append(
            {
                "id": f"remotive:{item.get('id')}",
                "title": title,
                "company": item.get("company_name", ""),
                "location": loc,
                "region": "Europe Remote",
                "work_mode": "Remote",
                "tags": [item.get("salary")] if item.get("salary") else ["Remote"],
                "posted_at": (item.get("publication_date") or "")[:10],
                "summary": strip_html(item.get("description") or ""),
                "url": item.get("url", ""),
                "source": "Remotive",
            }
        )
    return results


def fetch_greenhouse(token: str, company_name: str) -> list[dict]:
    data = fetch_json(f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true")
    results = []
    for item in data.get("jobs", []):
        title = item.get("title", "")
        if not is_valid_design_title(title):
            continue
        location = (item.get("location") or {}).get("name", "")
        is_remote = bool(re.search(r"remote", location, re.I))
        region = classify_region(location, is_remote)
        if not region:
            continue
        updated = (item.get("updated_at") or "")[:10]
        depts = [d.get("name") for d in (item.get("departments") or []) if d.get("name")]
        results.append(
            {
                "id": f"greenhouse:{token}:{item.get('id')}",
                "title": title,
                "company": company_name,
                "location": location,
                "region": region,
                "work_mode": "Remote" if is_remote else "Hybrid/Onsite",
                "tags": depts[:2] or ["Greenhouse"],
                "posted_at": updated,
                "summary": strip_html(item.get("content", "")) or "点击下方按钮查看完整职位描述与投递要求。",
                "url": item.get("absolute_url", ""),
                "source": "Greenhouse",
            }
        )
    return results


def fetch_ashby(board: str, company_name: str) -> list[dict]:
    data = fetch_json(f"https://api.ashbyhq.com/posting-api/job-board/{board}?includeCompensation=true")
    results = []
    for item in data.get("jobs", []):
        if item.get("isListed") is False:
            continue
        title = item.get("title", "")
        if not is_valid_design_title(title):
            continue
        loc_parts = [item.get("location") or ""]
        for sec in item.get("secondaryLocations") or []:
            if isinstance(sec, dict) and sec.get("location"):
                loc_parts.append(sec["location"])
        location = "; ".join(p for p in loc_parts if p)
        is_remote = bool(item.get("isRemote")) or bool(re.search(r"remote", location, re.I))
        region = classify_region(location, is_remote)
        if not region:
            continue
        tags = []
        if item.get("department"):
            tags.append(item["department"])
        comp = item.get("compensation") or {}
        if isinstance(comp, dict) and comp.get("compensationTierSummary"):
            tags.append(comp["compensationTierSummary"])
        results.append(
            {
                "id": f"ashby:{board}:{item.get('id')}",
                "title": title,
                "company": company_name,
                "location": location or ("Europe Remote" if is_remote else ""),
                "region": region,
                "work_mode": "Remote" if is_remote else "Hybrid/Onsite",
                "tags": tags[:3] or ["Ashby"],
                "posted_at": (item.get("publishedAt") or "")[:10],
                "summary": strip_html(item.get("descriptionPlain") or item.get("descriptionHtml") or "")
                or "点击下方按钮查看完整职位描述与投递要求。",
                "url": item.get("jobUrl", ""),
                "source": "Ashby",
            }
        )
    return results


def fetch_lever(slug: str, company_name: str, is_eu: bool = False) -> list[dict]:
    base = "https://api.eu.lever.co/v0/postings" if is_eu else "https://api.lever.co/v0/postings"
    items = fetch_json(f"{base}/{slug}?mode=json")
    results = []
    if not isinstance(items, list):
        return results
    for item in items:
        title = item.get("text", "")
        if not is_valid_design_title(title):
            continue
        cats = item.get("categories") or {}
        location = cats.get("location") or ""
        workplace = (item.get("workplaceType") or "").lower()
        is_remote = workplace == "remote" or bool(re.search(r"remote", location, re.I))
        region = classify_region(location, is_remote)
        if not region:
            continue
        ts = item.get("createdAt")
        posted = (
            datetime.datetime.fromtimestamp(ts / 1000, tz=datetime.timezone.utc).strftime("%Y-%m-%d")
            if isinstance(ts, (int, float))
            else ""
        )
        tags = [t for t in [cats.get("team"), cats.get("commitment")] if t]
        results.append(
            {
                "id": f"lever:{slug}:{item.get('id')}",
                "title": title,
                "company": company_name,
                "location": location or ("Europe Remote" if is_remote else ""),
                "region": region,
                "work_mode": "Remote" if is_remote else "Hybrid/Onsite",
                "tags": tags[:3] or ["Lever"],
                "posted_at": posted,
                "summary": strip_html(item.get("descriptionPlain") or item.get("description") or "")
                or "点击下方按钮查看完整职位描述与投递要求。",
                "url": item.get("hostedUrl", ""),
                "source": "Lever",
            }
        )
    return results


def main() -> None:
    collected = []
    for label, fn in [
        ("Arbeitnow", lambda: fetch_arbeitnow(max_pages=4)),
        ("Berlin Startup Jobs RSS", fetch_berlin_startup_rss),
        ("Jobicy", fetch_jobicy),
        ("Remotive", fetch_remotive),
    ]:
        try:
            found = fn()
            print(f"[OK] {label}: {len(found)} design jobs")
            collected.extend(found)
        except Exception as exc:
            print(f"[WARN] {label} failed: {exc}")

    for token, name in GREENHOUSE_BOARDS.items():
        try:
            found = fetch_greenhouse(token, name)
            print(f"[OK] Greenhouse/{token}: {len(found)} design jobs")
            collected.extend(found)
        except Exception as exc:
            print(f"[WARN] Greenhouse/{token} failed: {exc}")

    for board, name in ASHBY_BOARDS.items():
        try:
            found = fetch_ashby(board, name)
            print(f"[OK] Ashby/{board}: {len(found)} design jobs")
            collected.extend(found)
        except Exception as exc:
            print(f"[WARN] Ashby/{board} failed: {exc}")

    for slug, (name, is_eu) in LEVER_BOARDS.items():
        try:
            found = fetch_lever(slug, name, is_eu=is_eu)
            print(f"[OK] Lever/{slug}: {len(found)} design jobs")
            collected.extend(found)
        except Exception as exc:
            print(f"[WARN] Lever/{slug} failed: {exc}")

    seen = set()
    unique_jobs = []
    for job in collected:
        key = (job["company"].lower(), job["title"].lower(), job["location"].lower())
        if not job["url"] or key in seen:
            continue
        seen.add(key)
        unique_jobs.append(job)

    unique_jobs.sort(key=lambda j: j.get("posted_at", ""), reverse=True)

    payload = {
        "updated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "jobs": unique_jobs,
    }
    Path("jobs.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(unique_jobs)} unique jobs to jobs.json")


if __name__ == "__main__":
    main()
