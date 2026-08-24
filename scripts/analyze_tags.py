import json
from collections import Counter

PATH = "/private/tmp/claude-501/-Users-apple-Desktop-Projects/b18acaad-b651-40bc-9908-e01cc7339cd4/scratchpad/leetcode_contest_tags.json"

d = json.load(open(PATH))
tuples = d["problem_tuples"]
slug_info = d["slug_info"]

print(f"Total contests: {len(d['contests'])}")
print(f"Total problem tuples: {len(tuples)}")
print(f"Slug info entries: {len(slug_info)}")
print(f"Failed slugs: {len(d['failed_slugs'])}")

overall_tags = Counter()
q12_tags = Counter()
q34_tags = Counter()
overall_diff = Counter()
q12_diff = Counter()
q34_diff = Counter()
by_pos_diff = {1: Counter(), 2: Counter(), 3: Counter(), 4: Counter()}
by_pos_tags = {1: Counter(), 2: Counter(), 3: Counter(), 4: Counter()}

n_total = 0
n_missing = 0
for t in tuples:
    slug = t["problem_slug"]
    pos = t["position"]
    info = slug_info.get(slug)
    if not info:
        n_missing += 1
        continue
    n_total += 1
    diff = info.get("difficulty")
    tags = info.get("topicTags", [])
    overall_diff[diff] += 1
    if pos in (1, 2):
        q12_diff[diff] += 1
    elif pos in (3, 4):
        q34_diff[diff] += 1
    if pos in by_pos_diff:
        by_pos_diff[pos][diff] += 1
    for tag in tags:
        overall_tags[tag] += 1
        if pos in (1, 2):
            q12_tags[tag] += 1
        elif pos in (3, 4):
            q34_tags[tag] += 1
        if pos in by_pos_tags:
            by_pos_tags[pos][tag] += 1

print(f"\nProblems with tag info: {n_total}, missing: {n_missing}")

print("\n=== OVERALL DIFFICULTY ===")
for k, v in overall_diff.most_common():
    print(f"{k}: {v} ({100*v/n_total:.1f}%)")

print("\n=== DIFFICULTY BY POSITION ===")
for pos in [1,2,3,4]:
    tot = sum(by_pos_diff[pos].values())
    print(f"Q{pos} (n={tot}): " + ", ".join(f"{k}={v}" for k,v in by_pos_diff[pos].most_common()))

print("\n=== Q1/Q2 vs Q3/Q4 DIFFICULTY ===")
print("Q1/Q2:", dict(q12_diff))
print("Q3/Q4:", dict(q34_diff))

print("\n=== OVERALL TOP 25 TAGS ===")
for tag, c in overall_tags.most_common(25):
    print(f"{tag}: {c} ({100*c/n_total:.1f}%)")

print("\n=== Q1/Q2 TOP 15 TAGS ===")
tot12 = sum(1 for t in tuples if t["position"] in (1,2) and slug_info.get(t["problem_slug"]))
for tag, c in q12_tags.most_common(15):
    print(f"{tag}: {c} ({100*c/tot12:.1f}%)")

print("\n=== Q3/Q4 TOP 20 TAGS ===")
tot34 = sum(1 for t in tuples if t["position"] in (3,4) and slug_info.get(t["problem_slug"]))
print(f"(n problems Q3/Q4 = {tot34})")
for tag, c in q34_tags.most_common(20):
    print(f"{tag}: {c} ({100*c/tot34:.1f}%)")

print("\n=== Q4 ONLY TOP 15 TAGS ===")
tot4 = sum(1 for t in tuples if t["position"]==4 and slug_info.get(t["problem_slug"]))
for tag, c in by_pos_tags[4].most_common(15):
    print(f"{tag}: {c} ({100*c/tot4:.1f}%)")

print("\n=== Q3 ONLY TOP 15 TAGS ===")
tot3 = sum(1 for t in tuples if t["position"]==3 and slug_info.get(t["problem_slug"]))
for tag, c in by_pos_tags[3].most_common(15):
    print(f"{tag}: {c} ({100*c/tot3:.1f}%)")
