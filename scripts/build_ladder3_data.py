import json

BASE = "/private/tmp/claude-501/-Users-apple-Desktop-Projects/b18acaad-b651-40bc-9908-e01cc7339cd4/scratchpad"

# bucket id order matches ladder1/ladder2 taxonomy
BUCKET_ORDER = ["1d","knapsack","grid","multiseq","bitmask","digit","tree","dsopt","graph"]
BUCKET_TITLE = {
    "1d":"1D DP & State Machines",
    "knapsack":"Knapsack — 0/1, Unbounded, Choose-Exactly-K",
    "grid":"Grid & Matrix DP",
    "multiseq":"Multi-Sequence & String DP",
    "bitmask":"Bitmask & Subset-State DP",
    "digit":"Digit DP & Math-Driven Counting",
    "tree":"Tree DP",
    "dsopt":"DP + Data-Structure Optimization",
    "graph":"Graph-State DP",
}
ACCENT = {"1d":"--rung-1","knapsack":"--rung-2","grid":"--rung-3","multiseq":"--rung-4",
          "bitmask":"--rung-5","digit":"--rung-6","tree":"--rung-7","dsopt":"--rung-8","graph":"--rung-9"}

# slug -> bucket
ASSIGN = {
    # batch3
    "subtree-inversion-sum":"tree",
    "merge-operations-for-minimum-travel-time":"dsopt",
    "find-sum-of-array-product-of-magical-sequences":"bitmask",
    "concatenated-divisibility":"bitmask",
    "path-existence-queries-in-a-graph-ii":"graph",
    "maximum-profit-from-valid-topological-order-in-dag":"bitmask",
    "count-numbers-with-non-decreasing-digits":"digit",
    "maximum-product-of-subsequences-with-an-alternating-sum-equal-to-k":"knapsack",
    "longest-palindrome-after-substring-concatenation-ii":"multiseq",
    "minimum-operations-to-make-elements-within-k-subarrays-equal":"dsopt",
    "minimum-cost-to-divide-array-into-subarrays":"dsopt",
    "count-beautiful-numbers":"digit",
    "length-of-longest-v-shaped-diagonal-segment":"grid",
    "count-substrings-divisible-by-last-digit":"digit",
    "minimum-increments-for-target-multiples-in-an-array":"bitmask",
    "minimum-cost-good-caption":"multiseq",
    "maximum-score-of-non-overlapping-intervals":"1d",
    "maximize-subarray-sum-after-removing-all-occurrences-of-one-element":"dsopt",
    "minimum-operations-to-make-character-frequencies-equal":"multiseq",
    "maximize-sum-of-weights-after-edge-removals":"tree",
    "find-the-maximum-number-of-fruits-collected":"grid",
    "sum-of-good-subsequences":"1d",
    "count-k-reducible-numbers-less-than-n":"digit",
    "count-number-of-balanced-permutations":"digit",
    "find-the-number-of-subsequences-with-equal-gcd":"knapsack",
    "total-characters-in-string-after-transformations-ii":"dsopt",
    "find-the-original-typed-string-ii":"multiseq",
    "count-the-number-of-winning-sequences":"1d",
    "find-the-number-of-possible-ways-for-an-event":"digit",
    # batch4
    "minimum-number-of-valid-strings-to-form-target-ii":"dsopt",
    "find-the-maximum-sequence-value-of-array":"bitmask",
    "select-cells-in-grid-with-maximum-score":"bitmask",
    "maximum-xor-score-subarray-queries":"1d",
    "find-the-largest-palindrome-divisible-by-k":"digit",
    "maximum-value-sum-by-placing-three-rooks-i":"grid",
    "maximum-value-sum-by-placing-three-rooks-ii":"grid",
    "find-the-count-of-monotonic-pairs-i":"digit",
    "find-the-count-of-monotonic-pairs-ii":"digit",
    "time-taken-to-mark-all-nodes":"tree",
    "minimum-operations-to-make-array-equal-to-target":"dsopt",
    "maximum-score-from-grid-operations":"grid",
    "construct-string-with-minimum-cost":"multiseq",
    "count-the-number-of-inversions":"1d",
    "maximum-total-reward-using-operations-ii":"bitmask",
    "find-the-maximum-length-of-a-good-subsequence-ii":"1d",
    "maximum-sum-of-subsequence-with-non-adjacent-elements":"dsopt",
    "find-number-of-ways-to-reach-the-k-th-stair":"1d",
    "find-the-minimum-cost-array-permutation":"bitmask",
    "find-all-possible-stable-binary-arrays-ii":"1d",
    "minimum-sum-of-values-by-dividing-array":"dsopt",
    "find-the-sum-of-subsequence-powers":"knapsack",
    "find-the-sum-of-the-power-of-all-subsequences":"knapsack",
    "maximum-strength-of-k-disjoint-subarrays":"1d",
    "find-the-maximum-sum-of-node-values":"tree",
    "maximize-consecutive-elements-in-an-array-after-modification":"1d",
}

records = []
for fname in ["leetcode_contest_tags_batch3.json", "leetcode_contest_tags_batch4.json"]:
    d = json.load(open(f"{BASE}/{fname}"))
    slug_info = d["slug_info"]
    for t in d["problem_tuples"]:
        slug = t["problem_slug"]
        info = slug_info.get(slug)
        if not info or info.get("difficulty") != "Hard":
            continue
        if "Dynamic Programming" not in info.get("topicTags", []):
            continue
        if slug not in ASSIGN:
            print("MISSING ASSIGNMENT:", slug)
            continue
        records.append({
            "slug": slug, "title": t["question_title"], "pos": t["position"],
            "contest": t["contest_title"], "bucket": ASSIGN[slug],
        })

print(f"Total records: {len(records)}")
by_bucket = {}
for r in records:
    by_bucket.setdefault(r["bucket"], []).append(r)
for b in BUCKET_ORDER:
    print(b, len(by_bucket.get(b, [])))

# Emit JS DATA array
lines = ["const DATA = ["]
for b in BUCKET_ORDER:
    items = by_bucket.get(b, [])
    if not items:
        continue
    lines.append(f'  {{ id:"{b}", accent:"{ACCENT[b]}", title:"{BUCKET_TITLE[b]} ({len(items)})", items:[')
    for r in items:
        title = r["title"].replace('"', '\\"')
        contest = r["contest"].replace('"', '\\"')
        lines.append(f'    {{t:"{title}", s:"{r["slug"]}", meta:"Q{r["pos"]} \\u00b7 {contest}"}},')
    lines.append("  ]},")
lines.append("];")

with open(f"{BASE}/ladder3_data.js", "w") as f:
    f.write("\n".join(lines))
print("Wrote ladder3_data.js")
