"""Check seeded examples against independent solutions, and that starter code compiles."""
import re
import shutil
import subprocess
from collections import Counter

import pytest

from app.problems import PROBLEMS

BY_SLUG = {p["slug"]: p["data"] for p in PROBLEMS}


def parse(text):
    return eval(text.replace("null", "None").replace("true", "True").replace("false", "False"), {"__builtins__": {}})


def args(text):
    return [parse(v) for v in re.split(r",\s*(?=[A-Za-z_]\w* =)", text) for v in [v.split("=", 1)[1].strip()]]


def two_sum(n, t):
    return next([i, j] for i in range(len(n)) for j in range(i + 1, len(n)) if n[i] + n[j] == t)


def groups(words):
    out = {}
    for w in words:
        out.setdefault("".join(sorted(w)), []).append(w)
    return list(out.values())


def longest(n):
    s, best = set(n), 0
    for x in s:
        k = 0
        while x + k in s:
            k += 1
        best = max(best, k)
    return best


def prod(values):
    r = 1
    for v in values:
        r *= v
    return r


def three(n):
    n = sorted(n)
    return sorted({(n[i], n[j], n[k]) for i in range(len(n)) for j in range(i + 1, len(n))
                   for k in range(j + 1, len(n)) if n[i] + n[j] + n[k] == 0})


def valid(s):
    previous = None
    while s != previous:
        previous, s = s, s.replace("()", "").replace("[]", "").replace("{}", "")
    return not s


def depth(level_order):
    if not level_order:
        return 0
    queue, rest, d = [level_order[0]], iter(level_order[1:]), 0
    while queue:
        d += 1
        queue = [c for _ in queue for c in (next(rest, None), next(rest, None)) if c is not None]
    return d


SOLUTIONS = {
    "two-sum": two_sum, "contains-duplicate": lambda n: len(set(n)) != len(n),
    "valid-anagram": lambda s, t: Counter(s) == Counter(t), "group-anagrams": groups,
    "top-k-frequent-elements": lambda n, k: [v for v, _ in Counter(n).most_common(k)],
    "product-of-array-except-self": lambda n: [prod(n[:i] + n[i + 1:]) for i in range(len(n))],
    "longest-consecutive-sequence": longest,
    "best-time-to-buy-and-sell-stock": lambda p: max([0] + [p[j] - p[i] for i in range(len(p)) for j in range(i + 1, len(p))]),
    "maximum-subarray": lambda n: max(sum(n[i:j]) for i in range(len(n)) for j in range(i + 1, len(n) + 1)),
    "3sum": three, "valid-parentheses": valid,
    "binary-search": lambda n, t: n.index(t) if t in n else -1,
    "reverse-linked-list": lambda h: h[::-1], "merge-two-sorted-lists": lambda a, b: sorted(a + b),
    "maximum-depth-of-binary-tree": depth,
}


def canonical(slug, value):
    if slug in ("group-anagrams", "3sum"):
        return sorted(sorted(g) for g in value)
    return sorted(value) if slug in ("two-sum", "top-k-frequent-elements") else value


@pytest.mark.parametrize("slug", BY_SLUG)
def test_examples_are_correct(slug):
    for e in BY_SLUG[slug]["examples"]:
        got = SOLUTIONS[slug](*args(e["input"]))
        assert canonical(slug, got) == canonical(slug, parse(e["output"])), e


def test_each_problem_has_its_own_context():
    for key in ("statement", "ai_context"):
        assert len({d[key] for d in BY_SLUG.values()}) == 15


def test_python_and_javascript_starters(tmp_path):
    for slug, d in BY_SLUG.items():
        compile(d["starter"]["python"], slug, "exec")
        if shutil.which("node"):
            (tmp_path / "s.js").write_text(d["starter"]["javascript"])
            subprocess.run(["node", "--check", str(tmp_path / "s.js")], check=True)


DEFS = {
    "cpp": "struct ListNode{int val;ListNode*next;};\nstruct TreeNode{int val;TreeNode*left,*right;};\n",
    "java": "\nclass ListNode { int val; ListNode next; }\nclass TreeNode { int val; TreeNode left, right; }\n",
}


@pytest.mark.skipif(not shutil.which("g++"), reason="g++ not installed")
def test_cpp_starters_compile(tmp_path):
    for slug, d in BY_SLUG.items():
        f = tmp_path / "s.cpp"
        f.write_text(DEFS["cpp"] + d["starter"]["cpp"])
        subprocess.run(["g++", "-std=c++17", "-fsyntax-only", "-Werror=return-type", str(f)], check=True)


@pytest.mark.skipif(not shutil.which("javac"), reason="javac not installed")
def test_java_starters_compile(tmp_path):
    for slug, d in BY_SLUG.items():
        (tmp_path / slug).mkdir()
        f = tmp_path / slug / "Solution.java"
        f.write_text(d["starter"]["java"] + DEFS["java"])
        subprocess.run(["javac", "-d", str(f.parent), str(f)], check=True)
