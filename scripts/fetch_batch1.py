from curl_cffi import requests
import time
import json
import sys

HEADERS = {
    "Content-Type": "application/json",
    "Referer": "https://leetcode.com/contest/",
}

OUT_PATH = "/private/tmp/claude-501/-Users-apple-Desktop-Projects/b18acaad-b651-40bc-9908-e01cc7339cd4/scratchpad/leetcode_contest_tags.json"

PAST_CONTESTS_QUERY = """
query pastContests($pageNo: Int) {
  pastContests(pageNo: $pageNo) {
    pageNum
    currentPage
    totalNum
    data {
      title
      titleSlug
      startTime
    }
  }
}
"""

QUESTION_QUERY = "query questionData($titleSlug: String!) { question(titleSlug: $titleSlug) { questionId difficulty topicTags { name } } }"


def gql(query, variables):
    r = requests.post(
        "https://leetcode.com/graphql/",
        json={"query": query, "variables": variables},
        headers=HEADERS,
        impersonate="chrome",
        timeout=20,
    )
    r.raise_for_status()
    return r.json()


def get_top50_contests():
    all_contests = []
    page = 1
    while len(all_contests) < 55 and page <= 10:
        data = gql(PAST_CONTESTS_QUERY, {"pageNo": page})
        pc = data["data"]["pastContests"]
        for item in pc["data"]:
            title = item["title"]
            if "Weekly Contest" in title or "Biweekly Contest" in title:
                all_contests.append(item)
        print(f"  page {page}: total so far {len(all_contests)} (pageNum={pc['pageNum']})", file=sys.stderr)
        page += 1
        time.sleep(0.35)
    all_contests.sort(key=lambda c: c["startTime"], reverse=True)
    return all_contests[:50]


def get_contest_info(slug):
    url = f"https://leetcode.com/contest/api/info/{slug}/"
    r = requests.get(url, headers=HEADERS, impersonate="chrome", timeout=20)
    r.raise_for_status()
    return r.json()


def get_question_data(title_slug):
    data = gql(QUESTION_QUERY, {"titleSlug": title_slug})
    return data.get("data", {}).get("question")


def main():
    # Reuse prior cache if present, to avoid re-hitting endpoints we already succeeded on.
    cache = {"contests": [], "problem_tuples": [], "slug_info": {}, "failed_slugs": []}
    try:
        with open(OUT_PATH) as f:
            cache = json.load(f)
        print(f"Loaded cache: {len(cache.get('contests', []))} contests, {len(cache.get('slug_info', {}))} slug infos", file=sys.stderr)
    except Exception:
        pass
    cached_contest_slugs = {c["contest_slug"] for c in cache.get("contests", [])}
    cached_tuples_by_contest = {}
    for t in cache.get("problem_tuples", []):
        cached_tuples_by_contest.setdefault(t["contest_slug"], []).append(t)

    print("Fetching top 50 contests via pastContests GraphQL...", file=sys.stderr)
    top50 = get_top50_contests()
    print(f"Got {len(top50)} contests (most recent: {top50[0]['title']}, oldest: {top50[-1]['title']})", file=sys.stderr)

    contest_records = []
    problem_tuples = []

    for i, c in enumerate(top50):
        slug = c["titleSlug"]
        title = c["title"]
        if slug in cached_contest_slugs:
            contest_records.append({
                "contest_slug": slug,
                "title": title,
                "start_time": c["startTime"],
                "num_questions": len(cached_tuples_by_contest.get(slug, [])),
            })
            problem_tuples.extend(cached_tuples_by_contest.get(slug, []))
            print(f"[{i+1}/50] {title}: CACHED ({len(cached_tuples_by_contest.get(slug, []))} questions)", file=sys.stderr)
            continue
        try:
            info = get_contest_info(slug)
        except Exception as e:
            print(f"[{i+1}/50] FAILED info for {slug}: {e}", file=sys.stderr)
            time.sleep(0.4)
            continue
        questions = info.get("questions", [])
        contest_records.append({
            "contest_slug": slug,
            "title": title,
            "start_time": c["startTime"],
            "num_questions": len(questions),
        })
        for idx, q in enumerate(questions):
            pos = q.get("order") if q.get("order") is not None else idx + 1
            problem_tuples.append({
                "contest_slug": slug,
                "contest_title": title,
                "position": pos,
                "problem_slug": q.get("title_slug"),
                "question_title": q.get("title"),
            })
        print(f"[{i+1}/50] {title}: {len(questions)} questions", file=sys.stderr)
        time.sleep(0.35)

    print(f"Total problem tuples: {len(problem_tuples)}", file=sys.stderr)

    unique_slugs = sorted(set(p["problem_slug"] for p in problem_tuples if p["problem_slug"]))
    print(f"Unique problem slugs: {len(unique_slugs)}", file=sys.stderr)

    slug_info = dict(cache.get("slug_info", {}))
    failed_slugs = []
    slugs_to_fetch = [s for s in unique_slugs if s not in slug_info]
    print(f"Already cached: {len(unique_slugs) - len(slugs_to_fetch)}, need to fetch: {len(slugs_to_fetch)}", file=sys.stderr)
    for i, slug in enumerate(slugs_to_fetch):
        try:
            q = get_question_data(slug)
            if q is None:
                failed_slugs.append(slug)
                print(f"[{i+1}/{len(unique_slugs)}] {slug}: NULL response", file=sys.stderr)
            else:
                slug_info[slug] = {
                    "questionId": q.get("questionId"),
                    "difficulty": q.get("difficulty"),
                    "topicTags": [t["name"] for t in q.get("topicTags", [])],
                }
                print(f"[{i+1}/{len(unique_slugs)}] {slug}: {q.get('difficulty')}, {len(q.get('topicTags', []))} tags", file=sys.stderr)
        except Exception as e:
            failed_slugs.append(slug)
            print(f"[{i+1}/{len(unique_slugs)}] {slug}: FAILED {e}", file=sys.stderr)
        time.sleep(0.4)

    result = {
        "contests": contest_records,
        "problem_tuples": problem_tuples,
        "slug_info": slug_info,
        "failed_slugs": failed_slugs,
    }

    with open(OUT_PATH, "w") as f:
        json.dump(result, f, indent=2)

    print(f"Done. Wrote {OUT_PATH}", file=sys.stderr)
    print(f"Contests fetched: {len(contest_records)}", file=sys.stderr)
    print(f"Unique slugs: {len(unique_slugs)}, succeeded: {len(slug_info)}, failed: {len(failed_slugs)}", file=sys.stderr)


if __name__ == "__main__":
    main()
