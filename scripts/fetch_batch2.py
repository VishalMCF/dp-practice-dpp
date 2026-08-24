from curl_cffi import requests
import time
import json
import sys

HEADERS = {
    "Content-Type": "application/json",
    "Referer": "https://leetcode.com/contest/",
}

BATCH1_PATH = "/private/tmp/claude-501/-Users-apple-Desktop-Projects/b18acaad-b651-40bc-9908-e01cc7339cd4/scratchpad/leetcode_contest_tags.json"
OUT_PATH = "/private/tmp/claude-501/-Users-apple-Desktop-Projects/b18acaad-b651-40bc-9908-e01cc7339cd4/scratchpad/leetcode_contest_tags_batch2.json"

PAST_CONTESTS_QUERY = """
query pastContests($pageNo: Int) {
  pastContests(pageNo: $pageNo) {
    pageNum
    currentPage
    totalNum
    data { title titleSlug startTime }
  }
}
"""
QUESTION_QUERY = "query questionData($titleSlug: String!) { question(titleSlug: $titleSlug) { questionId difficulty topicTags { name } } }"


def gql(query, variables):
    r = requests.post("https://leetcode.com/graphql/", json={"query": query, "variables": variables},
                       headers=HEADERS, impersonate="chrome", timeout=20)
    r.raise_for_status()
    return r.json()


def get_contest_info(slug):
    url = f"https://leetcode.com/contest/api/info/{slug}/"
    r = requests.get(url, headers=HEADERS, impersonate="chrome", timeout=20)
    r.raise_for_status()
    return r.json()


def get_question_data(title_slug):
    data = gql(QUESTION_QUERY, {"titleSlug": title_slug})
    return data.get("data", {}).get("question")


def main():
    batch1 = json.load(open(BATCH1_PATH))
    already_used_slugs = {c["contest_slug"] for c in batch1["contests"]}
    print(f"Batch 1 had {len(already_used_slugs)} contests, oldest start_time will define our cutoff", file=sys.stderr)
    oldest_start = min(c["start_time"] for c in batch1["contests"])

    # Fetch enough pages to get the NEXT 50 Weekly/Biweekly contests strictly older than batch1's oldest
    all_contests = []
    page = 1
    while len([c for c in all_contests if c["startTime"] < oldest_start]) < 55 and page <= 20:
        data = gql(PAST_CONTESTS_QUERY, {"pageNo": page})
        pc = data["data"]["pastContests"]
        for item in pc["data"]:
            title = item["title"]
            if ("Weekly Contest" in title or "Biweekly Contest" in title) and item["titleSlug"] not in already_used_slugs:
                all_contests.append(item)
        print(f"  page {page}: collected {len(all_contests)} candidates so far", file=sys.stderr)
        page += 1
        time.sleep(0.35)

    all_contests.sort(key=lambda c: c["startTime"], reverse=True)
    next50 = [c for c in all_contests if c["startTime"] < oldest_start][:50]
    print(f"Got next {len(next50)} contests (most recent: {next50[0]['title']}, oldest: {next50[-1]['title']})", file=sys.stderr)

    contest_records = []
    problem_tuples = []

    for i, c in enumerate(next50):
        slug = c["titleSlug"]
        title = c["title"]
        try:
            info = get_contest_info(slug)
        except Exception as e:
            print(f"[{i+1}/50] FAILED info for {slug}: {e}", file=sys.stderr)
            time.sleep(0.4)
            continue
        questions = info.get("questions", [])
        contest_records.append({
            "contest_slug": slug, "title": title, "start_time": c["startTime"],
            "num_questions": len(questions),
        })
        for idx, q in enumerate(questions):
            pos = q.get("order") if q.get("order") is not None else idx + 1
            problem_tuples.append({
                "contest_slug": slug, "contest_title": title, "position": pos,
                "problem_slug": q.get("title_slug"), "question_title": q.get("title"),
            })
        print(f"[{i+1}/50] {title}: {len(questions)} questions", file=sys.stderr)
        time.sleep(0.35)

    print(f"Total problem tuples: {len(problem_tuples)}", file=sys.stderr)
    unique_slugs = sorted(set(p["problem_slug"] for p in problem_tuples if p["problem_slug"]))
    print(f"Unique problem slugs: {len(unique_slugs)}", file=sys.stderr)

    slug_info = {}
    failed_slugs = []
    for i, slug in enumerate(unique_slugs):
        try:
            q = get_question_data(slug)
            if q is None:
                failed_slugs.append(slug)
                print(f"[{i+1}/{len(unique_slugs)}] {slug}: NULL", file=sys.stderr)
            else:
                slug_info[slug] = {
                    "questionId": q.get("questionId"),
                    "difficulty": q.get("difficulty"),
                    "topicTags": [t["name"] for t in q.get("topicTags", [])],
                }
                if "Dynamic Programming" in slug_info[slug]["topicTags"]:
                    print(f"[{i+1}/{len(unique_slugs)}] {slug}: {q.get('difficulty')} *** DP ***", file=sys.stderr)
                else:
                    print(f"[{i+1}/{len(unique_slugs)}] {slug}: {q.get('difficulty')}", file=sys.stderr)
        except Exception as e:
            failed_slugs.append(slug)
            print(f"[{i+1}/{len(unique_slugs)}] {slug}: FAILED {e}", file=sys.stderr)
        time.sleep(0.35)

    result = {
        "contests": contest_records,
        "problem_tuples": problem_tuples,
        "slug_info": slug_info,
        "failed_slugs": failed_slugs,
    }
    with open(OUT_PATH, "w") as f:
        json.dump(result, f, indent=2)
    print(f"Done. Wrote {OUT_PATH}", file=sys.stderr)
    print(f"Contests: {len(contest_records)}, unique slugs: {len(unique_slugs)}, succeeded: {len(slug_info)}, failed: {len(failed_slugs)}", file=sys.stderr)


if __name__ == "__main__":
    main()
