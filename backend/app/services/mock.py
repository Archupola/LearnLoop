"""Offline demo replies. Keyword matching only: never presented as AI output."""
import re

MOCK_TAG = "**[MOCK MODE — not AI generated]**"

# name, pattern, beginner explanation
GLOSSARY = [
    ("Hash map", r"hash ?map|hash ?table|dictionary|\bdict\b", "stores key-value pairs so a key can be found almost instantly, like looking up a name in a contacts app."),
    ("Hash set", r"hash ?set|\bset\b(?= of| to| for)|\bseen set\b", "remembers which values you have met, so \"have I seen 4?\" is answered without rescanning."),
    ("Complement", r"complement", "the value still needed to reach a goal: with target 9 and current number 2, the complement is 7."),
    ("Brute force", r"brute|nested loop", "try every possibility. Simple and correct, but slow as the input grows."),
    ("Sorting", r"\bsort", "putting items in order first often makes matches or neighbours easy to find."),
    ("Two pointers", r"two[- ]pointer|left and right", "two positions that move through the data, for example inward from both ends of a sorted list."),
    ("Stack", r"\bstack\b", "last in, first out, like a pile of plates."),
    ("Binary search", r"binary search|halv", "check the middle of sorted data and discard the half that cannot contain the answer."),
    ("Recursion", r"recurs", "a function solves a smaller version of the same problem, and stops at a base case."),
    ("Pointer updates", r"\bprev\b|\bnext\b|pointers?\b", "references to positions or nodes; save the next one before changing a link so it is not lost."),
    ("Dummy node", r"dummy", "a placeholder first node that removes special handling for the head of a list."),
    ("Depth-first search", r"\bdfs\b|depth[- ]first", "follow one branch to the end before backing up to try another."),
    ("Breadth-first search", r"\bbfs\b|breadth[- ]first|level by level", "visit a tree one level at a time using a queue."),
    ("Prefix and suffix values", r"prefix|suffix", "running results from the left (prefix) and from the right (suffix), reused instead of recalculated."),
    ("Kadane / dynamic programming", r"kadane|dynamic programming|\bdp\b", "keep the best answer ending here and build the next one from it."),
    ("Bucket sort", r"bucket", "place items into slots indexed by a small number, such as how often they occur."),
    ("Heap", r"\bheap\b|priority queue", "a structure that always gives quick access to the smallest (or largest) item."),
    ("Frequency counting", r"\bcount|frequen", "tally how many times each item appears."),
    ("Running minimum", r"min(imum)? (price|so far)|running min|cheapest", "remember the smallest value seen so far while scanning once."),
]
BIG_O = re.compile(r"O\((?:[^()]|\([^()]*\))*\)", re.I)
GROWTH = {"o(1)": "constant: the cost stays the same however large the input is.",
          "o(logn)": "logarithmic: doubling the input adds about one step.",
          "o(n)": "linear: doubling the input roughly doubles the work.",
          "o(nlogn)": "a little more than linear; typical of good sorting.",
          "o(n^2)": "quadratic: doubling the input roughly quadruples the work."}
ASPECTS = [("Time complexity", r"time|O\("), ("Space complexity", r"space|memory"),
           ("Edge cases", r"edge|empty|duplicate|negative|single|overflow|zero"),
           ("Mistakes to avoid", r"mistake|bug|forgot|careful|avoid|wrong"),
           ("Alternatives or optimisation", r"brute|instead|optimi|faster|alternative|trade")]


def concepts(text):
    return [(name, explanation) for name, pattern, explanation in GLOSSARY if re.search(pattern, text, re.I)]


def big_o(text):
    return list(dict.fromkeys(m.group(0) for m in BIG_O.finditer(text)))


def summarize(problem, notes):
    found = [name for name, _ in concepts(notes)]
    costs = big_o(notes)
    covered = [label for label, pattern in ASPECTS if re.search(pattern, notes, re.I)]
    gaps = [label for label, _ in ASPECTS if label not in covered]
    if not found:
        gaps.insert(0, "A named approach or data structure")
    lines = [f"### Summary of your {problem.title} notes",
             f"**Concepts and approaches mentioned:** {', '.join(found) or 'none recognised'}",
             f"**Complexities written:** {', '.join(costs) or 'none'}",
             f"**Topics touched:** {', '.join(covered) or 'none recognised'}",
             "**Possible gaps:**", *[f"- {g}" for g in gaps or ["No obvious gaps by keyword check"]],
             "_Keyword matching only: it cannot tell whether what you wrote is correct._"]
    return "\n\n".join(lines[:4]) + "\n\n" + "\n".join(lines[4:-1]) + "\n\n" + lines[-1]


def explain(problem, notes):
    found = concepts(notes)
    example = problem.data["examples"][0]
    parts = [f"### Your notes, explained simply",
             f"**The problem:** for input `{example['input']}` the expected output is `{example['output']}`."]
    if found:
        parts.append("**Ideas you mention:**\n" + "\n".join(f"- **{n}**: {e}" for n, e in found))
    costs = big_o(notes)
    if costs:
        parts.append("**Complexity notation you wrote:**\n" + "\n".join(
            f"- `{c}`: {GROWTH.get(c.lower().replace(' ', '').replace('²', '^2'), 'describes how cost grows as the input grows.')}"
            for c in costs))
    if not found and not costs:
        parts.append("Mock mode recognised no technical terms in your notes, so there is nothing it can safely explain. "
                     "Name your approach or data structure, or configure Gemini.")
    parts.append("_This defines terms found in your notes; it does not check that your reasoning is correct._")
    return "\n\n".join(parts)


# topic, keywords that show the learner already covered it, question
TOPICS = [
    ("understanding", r"given|return|find|problem|need to", "Can you explain what {title} is asking, in your own words?"),
    ("approach", r"\bi (use|used|solve|solved|store|keep|loop|sort)|approach|hash|stack|pointer|recurs", "Which approach did you choose, and why is it correct?"),
    ("choice", r"because|instead|brute|faster", "Why that technique instead of {brute}?"),
    ("time", r"time complexity|o\(n|o\(log|linear|quadratic", "What is the time complexity, and where does it come from?"),
    ("space", r"space|memory", "What is the space complexity?"),
    ("edge", r"edge|empty|duplicate|negative|single|zero", "How does your approach handle this case: {edge}?"),
    ("alternative", r"alternative|another way|could also|trade", "What is one alternative approach, and what is the trade-off?"),
    ("what_if", r"what if|would change", "What would change if this constraint were different: {constraint}?"),
]


def teaching(problem, messages):
    d = problem.data
    turns = [m["content"] for m in messages[1:] if m["role"] == "user"]  # [0] is the session intro
    asked = " ".join(m["content"] for m in messages if m["role"] == "assistant")
    said = " ".join(t for t in turns if not t.startswith("[request]"))
    fill = dict(title=problem.title, brute=d["approaches"][0]["name"].lower(),
                edge=d["edge_cases"][0], constraint=d["constraints"][0])
    last = turns[-1] if turns else ""
    if last.startswith("[request]"):
        low = last.lower()
        if "mistake" in low:
            return ("Mock mode cannot judge your explanations. Compare them with the reference approaches on the problem page, "
                    "then tell me one thing you would change.")
        if "harder" in low:
            return TOPICS[-1][2].format(**fill)
        if "approach" in low:
            return TOPICS[-2][2].format(**fill)
    questions = [q.format(**fill) for _, _, q in TOPICS]
    open_q = [q.format(**fill) for _, pattern, q in TOPICS
              if not re.search(pattern, said, re.I) and q.format(**fill) not in asked]
    question = (open_q or [q for q in questions if q not in asked]
                or [f"How would you test your {problem.title} solution on: {e}?" for e in d["edge_cases"]])[0]
    if last and not last.startswith("[request]"):
        snippet = " ".join(last.split()[:12])
        return f"You said “{snippet}…”. {question}" if len(last.split()) > 12 else f"You said “{snippet}”. {question}"
    return question


RECOMMENDED = {"binary-search": 1, "reverse-linked-list": 1, "merge-two-sorted-lists": 1, "maximum-depth-of-binary-tree": 0}


def reply(kind, problem, messages, extra):
    d = problem.data
    ap = d["approaches"]
    best = ap[RECOMMENDED.get(problem.slug, -1)]
    listing = "\n".join(f"- **{a['name']}**: {a['idea']} Time {a['time']}, space {a['space']}." for a in ap)
    example = d["examples"][0]
    if kind == "hint":
        body = {1: f"Think about this edge case and what it tells you: {d['edge_cases'][0]}.",
                2: f"Consider these ideas: {', '.join(d['tags'])}.",
                3: f"Approach outline: {best['idea']}"}[extra["level"]]
        body = f"Hint {extra['level']} of 3 for {problem.title}: {body}"
    elif kind == "teaching":
        body = teaching(problem, messages)
    elif kind == "summarize":
        body = summarize(problem, extra["notes"])
    elif kind == "explain" and "notes" in extra:
        body = explain(problem, extra["notes"])
    elif kind == "explain":
        body = f"{d['statement']}\n\nExample: `{example['input']}` gives `{example['output']}`."
    elif kind == "questions":
        body = (f"Revision questions for {problem.title}:\n1. Explain your approach from your notes.\n"
                f"2. What are its time and space complexity?\n3. How do you handle: {d['edge_cases'][0]}?\n"
                f"4. Compare it with {ap[0]['name'].lower()}.\n5. Where could it break?")
    elif kind == "quiz":
        body = (f"Sample quiz for {problem.title}:\n\n1. Which time complexity does the recommended approach have?\n\n"
                f"A) {best['time']}\n\nB) O(2^n)\n\nC) O(n!)\n\nD) O(n^4)\n\nMock mode cannot mark your answer.")
    elif kind == "edgecases":
        body = f"Edge cases for {problem.title}:\n" + "\n".join(f"- {e}" for e in d["edge_cases"])
    elif kind == "complexity":
        body = f"Reference complexities for {problem.title}:\n{listing}"
    elif kind == "test":
        body = f"Question: How does your approach to {problem.title} handle: {d['edge_cases'][0]}?"
    elif kind == "answer":
        body = (f"Mock mode cannot judge your answer. Compare it with this reference: {best['idea']} "
                f"Time {best['time']}.\n\nNext question: what is the space complexity?")
    elif kind == "analyze":
        body = (f"Mock mode cannot read your code. Check it yourself against these cases for {problem.title}:\n"
                + "\n".join(f"- {e}" for e in d["edge_cases"]))
    elif kind == "dryrun":
        body = f"Trace `{example['input']}` by hand using: {best['idea']} Expected output: `{example['output']}` ({example['explanation']})"
    else:
        body = f"Reference approaches for {problem.title}:\n{listing}"
    return f"{MOCK_TAG}\n\n{body}"
