"""Generic incremental fetcher: reads all prior batch files (batch1=leetcode_contest_tags.json,
batch2..N-1=leetcode_contest_tags_batchK.json), excludes their contest slugs, finds the oldest
start_time seen so far, and fetches the NEXT 50 Weekly/Biweekly contests older than that cutoff.
Usage: python3 fetch_leetcode_batch_n.py <N>   (N=3,4,5...)
"""
from curl_cffi import requests
import time, json, sys, os

HEADERS = {"Content-Type": "application/json", "Referer": "https://leetcode.com/contest/"}
BASE = "/private/tmp/claude-501/-Users-apple-Desktop-Projects/b18acaad-b651-40bc-9908-e01cc7339cd4/scratchpad"

PAST_CONTESTS_QUERY = """
query pastContests($pageNo: Int) {
  pastContests(pageNo: $pageNo) { pageNum currentPage totalNum data { title titleSlug startTime } }
}
"""
QUESTION_QUERY = "query questionData($titleSlug: String!) { question(titleSlug: $titleSlug) { questionId difficulty topicTags { name } } }"


def gql(query, variables):
    r = requests.post("https://leetcode.com/graphql/", json={"query": query, "variables": variables},
                       headers=HEADERS, impersonate="chrome", timeout=20)
    r.raise_for_status()
    return r.json()


def get_contest_info(slug):
    r = requests.get(f"https://leetcode.com/contest/api/info/{slug}/", headers=HEADERS, impersonate="chrome", timeout=20)
    r.raise_for_status()
    return r.json()


def get_question_data(title_slug):
    return gql(QUESTION_QUERY, {"titleSlug": title_slug}).get("data", {}).get("question")


def batch_path(n):
    return os.path.join(BASE, "leetcode_contest_tags.json" if n == 1 else f"leetcode_contest_tags_batch{n}.json")


def main():
    n = int(sys.argv[1])
    out_path = batch_path(n)

    used_slugs = set()
    oldest_start = None
    for k in range(1, n):
        p = batch_path(k)
        if not os.path.exists(p):
            continue
        d = json.load(open(p))
        for c in d["contests"]:
            used_slugs.add(c["contest_slug"])
            if oldest_start is None or c["start_time"] < oldest_start:
                oldest_start = c["start_time"]
    print(f"Excluding {len(used_slugs)} already-used contests; cutoff start_time={oldest_start}", file=sys.stderr)

    all_contests = []
    page = 1
    while len([c for c in all_contests if oldest_start is None or c["startTime"] < oldest_start]) < 55 and page <= 30:
        data = gql(PAST_CONTESTS_QUERY, {"pageNo": page})
        pc = data["data"]["pastContests"]
        for item in pc["data"]:
            title = item["title"]
            if ("Weekly Contest" in title or "Biweekly Contest" in title) and item["titleSlug"] not in used_slugs:
                all_contests.append(item)
        print(f"  page {page}: {len(all_contests)} candidates", file=sys.stderr)
        page += 1
        time.sleep(0.3)

    all_contests.sort(key=lambda c: c["startTime"], reverse=True)
    if oldest_start is not None:
        pool = [c for c in all_contests if c["startTime"] < oldest_start]
    else:
        pool = all_contests
    next50 = pool[:50]
    print(f"Got {len(next50)} contests: {next50[0]['title']} -> {next50[-1]['title']}", file=sys.stderr)

    contest_records, problem_tuples = [], []
    for i, c in enumerate(next50):
        slug, title = c["titleSlug"], c["title"]
        try:
            info = get_contest_info(slug)
        except Exception as e:
            print(f"[{i+1}/50] FAILED {slug}: {e}", file=sys.stderr)
            time.sleep(0.3)
            continue
        questions = info.get("questions", [])
        contest_records.append({"contest_slug": slug, "title": title, "start_time": c["startTime"], "num_questions": len(questions)})
        for idx, q in enumerate(questions):
            pos = q.get("order") if q.get("order") is not None else idx + 1
            problem_tuples.append({"contest_slug": slug, "contest_title": title, "position": pos,
                                    "problem_slug": q.get("title_slug"), "question_title": q.get("title")})
        print(f"[{i+1}/50] {title}: {len(questions)}q", file=sys.stderr)
        time.sleep(0.3)

    unique_slugs = sorted(set(p["problem_slug"] for p in problem_tuples if p["problem_slug"]))
    print(f"Unique slugs: {len(unique_slugs)}", file=sys.stderr)

    slug_info, failed = {}, []
    for i, slug in enumerate(unique_slugs):
        try:
            q = get_question_data(slug)
            if q is None:
                failed.append(slug)
            else:
                slug_info[slug] = {"questionId": q.get("questionId"), "difficulty": q.get("difficulty"),
                                    "topicTags": [t["name"] for t in q.get("topicTags", [])]}
        except Exception:
            failed.append(slug)
        if (i + 1) % 25 == 0:
            print(f"  ...{i+1}/{len(unique_slugs)} looked up", file=sys.stderr)
        time.sleep(0.3)

    result = {"contests": contest_records, "problem_tuples": problem_tuples, "slug_info": slug_info, "failed_slugs": failed}
    with open(out_path, "w") as f:
        json.dump(result, f, indent=2)
    n_dp_hard = sum(1 for p in problem_tuples if slug_info.get(p["problem_slug"], {}).get("difficulty") == "Hard"
                     and "Dynamic Programming" in slug_info.get(p["problem_slug"], {}).get("topicTags", []))
    print(f"Done -> {out_path}. Contests={len(contest_records)} slugs={len(unique_slugs)} failed={len(failed)} HardDP={n_dp_hard}", file=sys.stderr)


if __name__ == "__main__":
    main()
