"""LeetCode integration.

Pick: random problem matching the user's difficulty/topic filters via
LeetCode's public GraphQL endpoint (no login).

Verify: poll recentAcSubmissionList for the user's public profile and look
for an Accepted submission of the chosen problem newer than the challenge
start time. This is real verification — merely opening the page does nothing.

Fallback: if the network/API is unavailable, a bundled list of classic free
problems is used for picking, and verification degrades to manual
confirmation (honor system — documented in the README).
"""

import json
import random
import time
import urllib.request

GRAPHQL = "https://leetcode.com/graphql"
HEADERS = {
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0 (SteamGate)",
    "Referer": "https://leetcode.com",
}

LIST_QUERY = """
query problemsetQuestionList($categorySlug: String, $limit: Int, $skip: Int,
                             $filters: QuestionListFilterInput) {
  problemsetQuestionList: questionList(categorySlug: $categorySlug,
      limit: $limit, skip: $skip, filters: $filters) {
    total: totalNum
    questions: data { title titleSlug difficulty paidOnly: isPaidOnly }
  }
}"""

RECENT_AC_QUERY = """
query recentAcSubmissions($username: String!, $limit: Int!) {
  recentAcSubmissionList(username: $username, limit: $limit) {
    titleSlug
    timestamp
  }
}"""

# Free classics used when the API is unreachable: (title, slug, difficulty, topics)
FALLBACK_PROBLEMS = [
    ("Two Sum", "two-sum", "Easy", ["array", "hash-table"]),
    ("Valid Parentheses", "valid-parentheses", "Easy", ["string", "stack"]),
    ("Merge Two Sorted Lists", "merge-two-sorted-lists", "Easy", ["linked-list"]),
    ("Best Time to Buy and Sell Stock", "best-time-to-buy-and-sell-stock", "Easy", ["array", "dynamic-programming"]),
    ("Valid Anagram", "valid-anagram", "Easy", ["string", "hash-table"]),
    ("Binary Search", "binary-search", "Easy", ["array", "binary-search"]),
    ("Invert Binary Tree", "invert-binary-tree", "Easy", ["tree", "binary-tree"]),
    ("Climbing Stairs", "climbing-stairs", "Easy", ["dynamic-programming"]),
    ("Linked List Cycle", "linked-list-cycle", "Easy", ["linked-list", "two-pointers"]),
    ("Maximum Depth of Binary Tree", "maximum-depth-of-binary-tree", "Easy", ["tree", "binary-tree"]),
    ("3Sum", "3sum", "Medium", ["array", "two-pointers"]),
    ("Longest Substring Without Repeating Characters", "longest-substring-without-repeating-characters", "Medium", ["string", "sliding-window"]),
    ("Container With Most Water", "container-with-most-water", "Medium", ["array", "two-pointers"]),
    ("Group Anagrams", "group-anagrams", "Medium", ["string", "hash-table"]),
    ("Product of Array Except Self", "product-of-array-except-self", "Medium", ["array", "prefix-sum"]),
    ("Coin Change", "coin-change", "Medium", ["dynamic-programming"]),
    ("Number of Islands", "number-of-islands", "Medium", ["graph", "breadth-first-search"]),
    ("Course Schedule", "course-schedule", "Medium", ["graph", "topological-sort"]),
    ("Validate Binary Search Tree", "validate-binary-search-tree", "Medium", ["tree", "binary-tree"]),
    ("Longest Palindromic Substring", "longest-palindromic-substring", "Medium", ["string", "dynamic-programming"]),
    ("Trapping Rain Water", "trapping-rain-water", "Hard", ["array", "two-pointers", "dynamic-programming"]),
    ("Merge k Sorted Lists", "merge-k-sorted-lists", "Hard", ["linked-list", "heap-priority-queue"]),
    ("Longest Increasing Path in a Matrix", "longest-increasing-path-in-a-matrix", "Hard", ["graph", "dynamic-programming"]),
    ("Edit Distance", "edit-distance", "Hard", ["string", "dynamic-programming"]),
    ("Word Ladder", "word-ladder", "Hard", ["graph", "breadth-first-search"]),
]


def _post(query, variables, timeout=12):
    payload = json.dumps({"query": query, "variables": variables}).encode()
    req = urllib.request.Request(GRAPHQL, data=payload, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def _fallback_pick(difficulties, topics):
    pool = [p for p in FALLBACK_PROBLEMS
            if p[2].upper() in difficulties
            and (not topics or any(t in p[3] for t in topics))]
    if not pool:
        pool = [p for p in FALLBACK_PROBLEMS if p[2].upper() in difficulties] \
               or list(FALLBACK_PROBLEMS)
    title, slug, diff, _ = random.choice(pool)
    return {"title": title, "slug": slug, "difficulty": diff,
            "url": f"https://leetcode.com/problems/{slug}/",
            "source": "fallback"}


def pick_problem(settings):
    """Returns a problem dict. Never raises; falls back to bundled list."""
    difficulties = [d.upper() for d in
                    (settings.get("lc_difficulty") or ["EASY", "MEDIUM"])]
    topics = settings.get("lc_topics") or []
    difficulty = random.choice(difficulties)
    filters = {"difficulty": difficulty}
    if topics:
        filters["tags"] = [random.choice(topics)]
    try:
        first = _post(LIST_QUERY, {"categorySlug": "", "limit": 1,
                                   "skip": 0, "filters": filters})
        total = first["data"]["problemsetQuestionList"]["total"]
        if not total:
            return _fallback_pick(difficulties, topics)
        skip = random.randint(0, max(0, total - 20))
        page = _post(LIST_QUERY, {"categorySlug": "", "limit": 20,
                                  "skip": skip, "filters": filters})
        questions = [q for q in
                     page["data"]["problemsetQuestionList"]["questions"]
                     if not q.get("paidOnly")]
        if not questions:
            return _fallback_pick(difficulties, topics)
        q = random.choice(questions)
        return {"title": q["title"], "slug": q["titleSlug"],
                "difficulty": q["difficulty"],
                "url": f"https://leetcode.com/problems/{q['titleSlug']}/",
                "source": "api"}
    except Exception:
        return _fallback_pick(difficulties, topics)


def check_accepted(username, slug, since_ts):
    """Returns (status, message).
    status: 'accepted' | 'pending' | 'error'
    """
    if not username:
        return "error", "No LeetCode username set (Settings → LeetCode)."
    try:
        data = _post(RECENT_AC_QUERY, {"username": username, "limit": 20})
        subs = (data.get("data") or {}).get("recentAcSubmissionList")
        if subs is None:
            return "error", ("Profile not found or submissions are private. "
                             "Check the username and profile privacy.")
        for sub in subs:
            if sub["titleSlug"] == slug and int(sub["timestamp"]) >= since_ts - 120:
                return "accepted", "Accepted submission verified. Nice work."
        return "pending", "No accepted submission yet — keep going."
    except Exception as e:
        return "error", f"Could not reach LeetCode: {e}"
