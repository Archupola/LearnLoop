"""Seed data for the 15 problems. Statements are original wording.
Add a problem by appending another P(...) call and re-running the app."""

PROBLEMS = []

LIST_NOTE = {
    "python": "# class ListNode: val, next\n",
    "java": "// class ListNode { int val; ListNode next; }\n",
    "cpp": "// struct ListNode { int val; ListNode* next; };\n",
    "javascript": "// class ListNode { val, next }\n",
}
TREE_NOTE = {
    "python": "# class TreeNode: val, left, right\n",
    "java": "// class TreeNode { int val; TreeNode left, right; }\n",
    "cpp": "// struct TreeNode { int val; TreeNode *left, *right; };\n",
    "javascript": "// class TreeNode { val, left, right }\n",
}


def _stub(signature):
    """A placeholder return so untouched Java/C++ starter code compiles."""
    kind = signature.split()[0]
    value = {"int": "0", "boolean": "false", "bool": "false"}.get(kind)
    if value is None:
        value = "{}" if kind.startswith("vector") else "null"
    return value


def P(slug, title, difficulty, category, tags, statement, io, examples, constraints,
      py, java, cpp, js, edges, approaches, optimizations, context, note=None):
    note = note or {}
    starter = {
        "python": f"{note.get('python', '')}class Solution:\n    def {py}:\n        # your code here\n        pass\n",
        "java": f"{note.get('java', 'import java.util.*;' + chr(10) * 2)}class Solution {{\n    public {java} {{\n        // your code here\n        return {_stub(java)};\n    }}\n}}\n",
        "cpp": f"#include <bits/stdc++.h>\nusing namespace std;\n{note.get('cpp', '')}\nclass Solution {{\npublic:\n    {cpp} {{\n        // your code here\n        return {'nullptr' if cpp.startswith('ListNode') else _stub(cpp)};\n    }}\n}};\n",
        "javascript": f"{note.get('javascript', '')}function {js} {{\n  // your code here\n}}\n",
    }
    PROBLEMS.append(dict(
        id=len(PROBLEMS) + 1, slug=slug, title=title, difficulty=difficulty, category=category,
        data=dict(tags=tags, statement=statement, io={"input": io[0], "output": io[1]},
                  examples=[dict(zip(("input", "output", "explanation"), e)) for e in examples],
                  constraints=constraints, starter=starter, edge_cases=edges,
                  approaches=[dict(zip(("name", "idea", "time", "space"), a)) for a in approaches],
                  optimizations=optimizations, ai_context=context)))


P("two-sum", "Two Sum", "Easy", "Arrays & Hashing", ["array", "hash map", "complement"],
  "You are given a list of integers `nums` and an integer `target`. Find the positions of two different elements whose values add up to `target`. Exactly one valid pair exists. The two positions may be returned in any order.",
  ("An integer array and a target integer.", "An array of two distinct indices."),
  [("nums = [2,7,11,15], target = 9", "[0,1]", "2 + 7 = 9"), ("nums = [3,3], target = 6", "[0,1]", "Equal values at different positions are allowed.")],
  ["2 <= len(nums) <= 10^4", "-10^9 <= nums[i], target <= 10^9", "Exactly one answer exists"],
  "two_sum(self, nums: list[int], target: int) -> list[int]", "int[] twoSum(int[] nums, int target)", "vector<int> twoSum(vector<int>& nums, int target)", "twoSum(nums, target)",
  ["Duplicate values such as [3,3]", "Negative numbers", "An element must not be paired with itself"],
  [("Brute force", "Check every pair with nested loops.", "O(n^2)", "O(1)"),
   ("Sort and two pointers", "Sort (value, index) pairs and move pointers inward.", "O(n log n)", "O(n)"),
   ("One-pass hash map", "For each value look up target - value among earlier values, then store the current one.", "O(n) average", "O(n)")],
  ["Look up the complement before inserting to avoid reusing an element", "Return as soon as the pair is found"],
  "Key insight: complement lookup. Probe why a map (value -> index) rather than a set, and the order of check and insert.")

P("contains-duplicate", "Contains Duplicate", "Easy", "Arrays & Hashing", ["array", "hash set", "sorting"],
  "Given an integer array `nums`, decide whether any value occurs more than once.",
  ("An integer array.", "true if some value repeats, otherwise false."),
  [("nums = [4,1,7,4]", "true", "4 appears twice."), ("nums = [1,2,3]", "false", "All values differ.")],
  ["1 <= len(nums) <= 10^5", "-10^9 <= nums[i] <= 10^9"],
  "contains_duplicate(self, nums: list[int]) -> bool", "boolean containsDuplicate(int[] nums)", "bool containsDuplicate(vector<int>& nums)", "containsDuplicate(nums)",
  ["Single element", "All elements equal", "Negative values"],
  [("Brute force", "Compare all pairs.", "O(n^2)", "O(1)"), ("Sorting", "Sort and compare neighbours.", "O(n log n)", "O(1) to O(n), sort dependent"),
   ("Hash set", "Stop when a value is already in the set.", "O(n) average", "O(n)")],
  ["Early exit on the first repeat", "Sorting trades time for lower extra memory"],
  "Probe the time/memory trade-off between sorting and hashing, and mutation of input.")

P("valid-anagram", "Valid Anagram", "Easy", "Strings & Hashing", ["string", "frequency count"],
  "Given two strings `s` and `t`, determine whether `t` can be formed by rearranging all the letters of `s`, using each exactly once.",
  ("Two strings.", "true if they are anagrams, otherwise false."),
  [('s = "listen", t = "silent"', "true", "Same letters, same counts."), ('s = "rat", t = "car"', "false", "Letters differ.")],
  ["1 <= len(s), len(t) <= 5*10^4", "s and t contain lowercase English letters"],
  "is_anagram(self, s: str, t: str) -> bool", "boolean isAnagram(String s, String t)", "bool isAnagram(string s, string t)", "isAnagram(s, t)",
  ["Different lengths", "Same letter set but different counts, e.g. aab and abb", "Unicode input (follow-up)"],
  [("Sorting", "Sort both strings and compare.", "O(n log n)", "O(n)"),
   ("Counting", "Increment counts for s and decrement for t using a 26-slot array or map.", "O(n)", "O(1) for a fixed alphabet; O(k) for k distinct characters")],
  ["Reject unequal lengths immediately", "Use an array instead of a map for a small alphabet"],
  "Probe why the space is O(1) for 26 letters and how Unicode changes it.")

P("group-anagrams", "Group Anagrams", "Medium", "Hashing", ["string", "hash map", "canonical key"],
  "You receive a list of words. Put words that are anagrams of one another into the same group and return all groups, in any order.",
  ("An array of strings.", "An array of groups (arrays of strings)."),
  [('strs = ["eat","tea","tan","ate","nat","bat"]', '[["eat","tea","ate"],["tan","nat"],["bat"]]', "Words sharing letters and counts are grouped."), ('strs = [""]', '[[""]]', "An empty string forms its own group.")],
  ["1 <= len(strs) <= 10^4", "0 <= len(strs[i]) <= 100", "Lowercase English letters only"],
  "group_anagrams(self, strs: list[str]) -> list[list[str]]", "List<List<String>> groupAnagrams(String[] strs)", "vector<vector<string>> groupAnagrams(vector<string>& strs)", "groupAnagrams(strs)",
  ["Empty strings", "Duplicate words", "All words in one group"],
  [("Pairwise comparison", "Compare each word with a representative of each group.", "O(n^2 * k)", "O(n * k)"),
   ("Sorted-word key", "Map sorted(word) to its group.", "O(n * k log k)", "O(n * k)"),
   ("Count-vector key", "Map a 26-count signature to its group.", "O(n * k)", "O(n * k)")],
  ["Count keys avoid sorting long words", "Use an unambiguous delimiter when building string keys"],
  "n words, k max length. Probe the design of the canonical key and key collisions.")

P("top-k-frequent-elements", "Top K Frequent Elements", "Medium", "Hashing", ["hash map", "heap", "bucket sort"],
  "Given an integer array `nums` and a number `k`, return the `k` values that occur most often. The answer set is guaranteed to be unique, and order does not matter.",
  ("An integer array and an integer k.", "An array of k values."),
  [("nums = [1,1,1,2,2,3], k = 2", "[1,2]", "1 occurs three times, 2 twice."), ("nums = [5], k = 1", "[5]", "Only one value.")],
  ["1 <= len(nums) <= 10^5", "1 <= k <= number of distinct values", "The top-k set is unique"],
  "top_k_frequent(self, nums: list[int], k: int) -> list[int]", "int[] topKFrequent(int[] nums, int k)", "vector<int> topKFrequent(vector<int>& nums, int k)", "topKFrequent(nums, k)",
  ["k equals the number of distinct values", "Negative values", "All values identical"],
  [("Count and sort", "Sort distinct values by frequency.", "O(n + u log u)", "O(u)"),
   ("Size-k min-heap", "Keep only the k most frequent in a heap.", "O(n + u log k)", "O(u + k)"),
   ("Bucket sort", "Index buckets by frequency (at most n) and read from the highest.", "O(n)", "O(n)")],
  ["Bucket sort beats comparison sorting because frequencies are bounded by n", "Heap suits streaming or small k"],
  "u = distinct values. Probe heap vs bucket trade-offs.")

P("product-of-array-except-self", "Product of Array Except Self", "Medium", "Arrays", ["prefix product", "suffix product"],
  "Given an integer array `nums`, build an array `answer` where `answer[i]` is the product of every element except `nums[i]`. Solve it in linear time without using division.",
  ("An integer array.", "An array of the same length."),
  [("nums = [1,2,3,4]", "[24,12,8,6]", "Each entry omits its own element."), ("nums = [-1,1,0,-3,3]", "[0,0,9,0,0]", "Only the zero position is non-zero.")],
  ["2 <= len(nums) <= 10^5", "-30 <= nums[i] <= 30", "Every prefix and suffix product fits in a 32-bit integer"],
  "product_except_self(self, nums: list[int]) -> list[int]", "int[] productExceptSelf(int[] nums)", "vector<int> productExceptSelf(vector<int>& nums)", "productExceptSelf(nums)",
  ["Exactly one zero", "Two or more zeros", "Negative numbers"],
  [("Brute force", "Multiply all other elements for each index.", "O(n^2)", "O(1) extra"),
   ("Prefix and suffix arrays", "answer[i] = left[i] * right[i].", "O(n)", "O(n)"),
   ("Running suffix", "Store prefixes in the output, then sweep right to left with one variable.", "O(n)", "O(1) extra, excluding output")],
  ["Reuse the output array for prefix products"],
  "Probe why division fails with zeros and what counts as extra space.")

P("longest-consecutive-sequence", "Longest Consecutive Sequence", "Medium", "Arrays & Hashing", ["hash set", "sequence start"],
  "Given an unsorted integer array, find the length of the longest run of consecutive integers (such as 5, 6, 7) that can be formed from its values. Aim for linear time.",
  ("An integer array.", "An integer length."),
  [("nums = [100,4,200,1,3,2]", "4", "1,2,3,4"), ("nums = [1,2,2,3]", "3", "Duplicates do not extend a run.")],
  ["0 <= len(nums) <= 10^5", "-10^9 <= nums[i] <= 10^9"],
  "longest_consecutive(self, nums: list[int]) -> int", "int longestConsecutive(int[] nums)", "int longestConsecutive(vector<int>& nums)", "longestConsecutive(nums)",
  ["Empty array", "Duplicates", "Runs crossing zero"],
  [("Sorting", "Sort, skip duplicates and count runs.", "O(n log n)", "O(1) to O(n), sort dependent"),
   ("Hash set from run starts", "Only extend from x when x-1 is absent.", "O(n) average", "O(n)")],
  ["Iterate over the set, not the array, to avoid repeated work"],
  "Probe why the nested while loop is still linear (amortised).")

P("best-time-to-buy-and-sell-stock", "Best Time to Buy and Sell Stock", "Easy", "Arrays", ["running minimum", "greedy"],
  "`prices[i]` is the price of one share on day `i`. You may buy once and sell once on a later day. Return the largest profit possible, or 0 if no trade is profitable.",
  ("An array of daily prices.", "A non-negative integer."),
  [("prices = [7,1,5,3,6,4]", "5", "Buy at 1, sell at 6."), ("prices = [7,6,4,3,1]", "0", "Prices only fall.")],
  ["1 <= len(prices) <= 10^5", "0 <= prices[i] <= 10^4"],
  "max_profit(self, prices: list[int]) -> int", "int maxProfit(int[] prices)", "int maxProfit(vector<int>& prices)", "maxProfit(prices)",
  ["Single day", "Strictly decreasing prices", "Global minimum appears after the best sale"],
  [("Brute force", "Try every buy/sell pair.", "O(n^2)", "O(1)"), ("Running minimum", "Track the cheapest price so far and the best difference.", "O(n)", "O(1)")],
  ["One pass with two variables"],
  "Probe why buy must precede sell and why max minus min is wrong.")

P("maximum-subarray", "Maximum Subarray", "Medium", "Arrays & Dynamic Programming", ["kadane", "dynamic programming"],
  "Given an integer array, find the contiguous non-empty segment with the largest sum and return that sum.",
  ("An integer array.", "An integer sum."),
  [("nums = [-2,1,-3,4,-1,2,1,-5,4]", "6", "[4,-1,2,1]"), ("nums = [-3,-1,-2]", "-1", "The segment must be non-empty.")],
  ["1 <= len(nums) <= 10^5", "-10^4 <= nums[i] <= 10^4"],
  "max_sub_array(self, nums: list[int]) -> int", "int maxSubArray(int[] nums)", "int maxSubArray(vector<int>& nums)", "maxSubArray(nums)",
  ["All negative values", "Single element", "Zeros"],
  [("All subarrays", "Extend a running sum from each start.", "O(n^2)", "O(1)"),
   ("Divide and conquer", "Best of left, right and crossing sums.", "O(n log n)", "O(log n)"),
   ("Kadane", "cur = max(x, cur + x); best = max(best, cur).", "O(n)", "O(1)")],
  ["Initialise with the first element, not 0"],
  "Probe the DP state meaning: best sum ending at i.")

P("3sum", "3Sum", "Medium", "Two Pointers", ["sorting", "two pointers", "deduplication"],
  "Find every unique triple of values from `nums`, taken from three different positions, that sums to zero. The result must not contain the same triple twice.",
  ("An integer array.", "An array of triples."),
  [("nums = [-1,0,1,2,-1,-4]", "[[-1,-1,2],[-1,0,1]]", "Two distinct triples."), ("nums = [0,0,0,0]", "[[0,0,0]]", "Reported once.")],
  ["3 <= len(nums) <= 3000", "-10^5 <= nums[i] <= 10^5"],
  "three_sum(self, nums: list[int]) -> list[list[int]]", "List<List<Integer>> threeSum(int[] nums)", "vector<vector<int>> threeSum(vector<int>& nums)", "threeSum(nums)",
  ["All zeros", "No valid triple", "Many duplicates"],
  [("Brute force", "Check all triples and deduplicate.", "O(n^3)", "O(t) for t results"),
   ("Hash set per anchor", "Run a two-sum for each first element.", "O(n^2)", "O(n + t)"),
   ("Sort and two pointers", "Fix one value and close in from both ends, skipping duplicates.", "O(n^2)", "O(1) to O(n) for sorting, excluding output")],
  ["Stop when the anchor becomes positive", "Skip repeated anchors and pointer values"],
  "Probe how duplicates are skipped and why pointer movement is safe after sorting.")

P("valid-parentheses", "Valid Parentheses", "Easy", "Stack", ["stack", "matching"],
  "A string contains only the characters ()[]{}. Decide whether every bracket is closed by the same type in the correct nesting order.",
  ("A string of brackets.", "true or false."),
  [('s = "([]{})"', "true", "Properly nested."), ('s = "(]"', "false", "Types do not match.")],
  ["1 <= len(s) <= 10^4", "s consists only of ()[]{}"],
  "is_valid(self, s: str) -> bool", "boolean isValid(String s)", "bool isValid(string s)", "isValid(s)",
  ["Starts with a closing bracket", "Unclosed openers left over", "Odd length"],
  [("Repeated pair removal", "Delete adjacent pairs until none remain.", "O(n^2)", "O(n)"), ("Stack", "Push openers; each closer must match the top.", "O(n)", "O(n)")],
  ["Return early for odd length", "Push the expected closer to simplify matching"],
  "Probe why a counter is insufficient with multiple bracket types.")

P("binary-search", "Binary Search", "Easy", "Binary Search", ["binary search", "sorted array"],
  "Given an array of distinct integers sorted in ascending order and a `target`, return the index of the target, or -1 if it is absent. Use logarithmic time.",
  ("A sorted array and a target.", "An index or -1."),
  [("nums = [-1,0,3,5,9,12], target = 9", "4", "9 is at index 4."), ("nums = [-1,0,3,5,9,12], target = 2", "-1", "Not present.")],
  ["1 <= len(nums) <= 10^4", "All values are distinct and ascending"],
  "search(self, nums: list[int], target: int) -> int", "int search(int[] nums, int target)", "int search(vector<int>& nums, int target)", "search(nums, target)",
  ["Target at either end", "Single element", "Target outside the value range"],
  [("Linear scan", "Check each element.", "O(n)", "O(1)"), ("Iterative binary search", "Halve the inclusive range [lo, hi].", "O(log n)", "O(1)"),
   ("Recursive binary search", "Same halving through recursion.", "O(log n)", "O(log n)")],
  ["Compute mid as lo + (hi - lo) // 2 to avoid overflow"],
  "Probe loop invariants: lo <= hi with mid+1 and mid-1.")

P("reverse-linked-list", "Reverse Linked List", "Easy", "Linked Lists", ["linked list", "pointers", "recursion"],
  "Given the head of a singly linked list, reverse the direction of its links and return the new head.",
  ("The head node of a list.", "The head of the reversed list."),
  [("head = [1,2,3,4]", "[4,3,2,1]", "Each next pointer is flipped."), ("head = []", "[]", "An empty list stays empty.")],
  ["0 <= number of nodes <= 5000", "-5000 <= Node.val <= 5000"],
  "reverse_list(self, head)", "ListNode reverseList(ListNode head)", "ListNode* reverseList(ListNode* head)", "reverseList(head)",
  ["Empty list", "Single node", "Losing the rest of the list before saving next"],
  [("Copy values", "Store values and rewrite them in reverse.", "O(n)", "O(n)"), ("Iterative pointers", "Keep prev, cur and next.", "O(n)", "O(1)"),
   ("Recursive", "Reverse the tail, then attach the head.", "O(n)", "O(n) call stack")],
  ["Iteration avoids recursion depth limits"],
  "Probe pointer update order and the recursive base case.", LIST_NOTE)

P("merge-two-sorted-lists", "Merge Two Sorted Lists", "Easy", "Linked Lists", ["linked list", "merge", "dummy node"],
  "You are given the heads of two linked lists, each sorted in non-decreasing order. Splice their nodes into one sorted list and return its head.",
  ("Two sorted list heads.", "The head of the merged list."),
  [("list1 = [1,2,4], list2 = [1,3,4]", "[1,1,2,3,4,4]", "Take the smaller front node each time."), ("list1 = [], list2 = [0]", "[0]", "One list is empty.")],
  ["0 <= nodes in each list <= 50", "-100 <= Node.val <= 100"],
  "merge_two_lists(self, list1, list2)", "ListNode mergeTwoLists(ListNode list1, ListNode list2)", "ListNode* mergeTwoLists(ListNode* list1, ListNode* list2)", "mergeTwoLists(list1, list2)",
  ["Both lists empty", "One list much longer", "Equal values"],
  [("Collect and sort", "Gather values, sort and rebuild.", "O((m+n) log(m+n))", "O(m+n)"), ("Iterative merge", "Use a dummy head and attach the smaller node.", "O(m+n)", "O(1)"),
   ("Recursive merge", "Pick the smaller head and recurse.", "O(m+n)", "O(m+n) call stack")],
  ["Attach the remaining list in one step"],
  "Probe the purpose of the dummy node and reuse of nodes.", LIST_NOTE)

P("maximum-depth-of-binary-tree", "Maximum Depth of Binary Tree", "Easy", "Trees", ["tree", "DFS", "BFS"],
  "Given the root of a binary tree, return the number of nodes on the longest path from the root down to a leaf.",
  ("The root node of a binary tree.", "An integer depth."),
  [("root = [3,9,20,null,null,15,7]", "3", "Path 3 -> 20 -> 15."), ("root = [1,null,2]", "2", "A right child only.")],
  ["0 <= number of nodes <= 10^4", "-100 <= Node.val <= 100"],
  "max_depth(self, root) -> int", "int maxDepth(TreeNode root)", "int maxDepth(TreeNode* root)", "maxDepth(root)",
  ["Empty tree has depth 0", "Completely skewed tree", "Single node"],
  [("Recursive DFS", "1 + max(depth(left), depth(right)).", "O(n)", "O(h) for height h"), ("BFS by level", "Count levels with a queue.", "O(n)", "O(w) for width w"),
   ("Iterative DFS", "Stack of (node, depth).", "O(n)", "O(h)")],
  ["Use an iterative traversal for very deep trees"],
  "Probe the base case, and O(h) being O(n) for a skewed tree.", TREE_NOTE)
