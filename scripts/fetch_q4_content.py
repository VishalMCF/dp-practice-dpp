from curl_cffi import requests
import json, time, re, sys

HEADERS = {"Content-Type": "application/json", "Referer": "https://leetcode.com/contest/"}
QUERY = "query questionContent($titleSlug: String!) { question(titleSlug: $titleSlug) { content } }"

d = json.load(open("leetcode_contest_tags.json"))
tuples = d["problem_tuples"]
slug_info = d["slug_info"]

q4_dp_slugs = []
for t in tuples:
    if t["position"] == 4:
        info = slug_info.get(t["problem_slug"])
        if info and "Dynamic Programming" in info.get("topicTags", []):
            q4_dp_slugs.append(t["problem_slug"])

print(f"Fetching content for {len(q4_dp_slugs)} slugs", file=sys.stderr)
out = {}
for i, slug in enumerate(q4_dp_slugs):
    r = requests.post("https://leetcode.com/graphql/", json={"query": QUERY, "variables": {"titleSlug": slug}}, headers=HEADERS, impersonate="chrome", timeout=20)
    content = r.json().get("data", {}).get("question", {}).get("content", "") or ""
    # strip html tags roughly
    text = re.sub(r"<[^>]+>", " ", content)
    text = re.sub(r"\s+", " ", text).strip()
    out[slug] = text
    print(f"[{i+1}/{len(q4_dp_slugs)}] {slug}: {len(text)} chars", file=sys.stderr)
    time.sleep(0.4)

with open("q4_dp_content.json", "w") as f:
    json.dump(out, f, indent=2)
print("done", file=sys.stderr)
