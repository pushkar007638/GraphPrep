import re
from flask import Flask, render_template, request, jsonify
from pypdf import PdfReader

app = Flask(__name__)

# Hardcoded prerequisite DAG + 3-question diagnostic bank for demo speed.
# In the UI, users can paste any syllabus/past paper text or upload PDFs,
# and the engine scores how heavily each topic appears.
TOPIC_GRAPH = {
    "Recursion": {
        "keywords": ["recursion", "recursive", "base case", "call stack", "recurrence"],
        "prerequisites": [],
        "questions": [
            {
                "q": "What happens if a recursive function lacks a reachable base case?",
                "options": ["It returns 0 automatically", "Stack Overflow / RecursionError", "It converts into a for-loop"],
                "answer": 1
            },
            {
                "q": "Which data structure does the CPU/runtime use to manage recursive function calls?",
                "options": ["Queue", "Call Stack", "Hash Table"],
                "answer": 1
            },
            {
                "q": "What is the time complexity of a naive recursive Fibonacci function F(n)?",
                "options": ["O(n)", "O(n log n)", "O(2^n)"],
                "answer": 2
            }
        ]
    },
    "Sorting & Searching": {
        "keywords": ["sorting", "binary search", "merge sort", "quick sort", "time complexity", "heap"],
        "prerequisites": ["Recursion"],
        "questions": [
            {
                "q": "What is the worst-case time complexity of Merge Sort?",
                "options": ["O(n log n)", "O(n^2)", "O(log n)"],
                "answer": 0
            },
            {
                "q": "Binary Search requires the input array to be:",
                "options": ["Unique", "Sorted", "Even-length"],
                "answer": 1
            },
            {
                "q": "Which sorting algorithm has O(n^2) worst-case when the pivot is consistently the smallest element?",
                "options": ["Merge Sort", "Quick Sort", "Counting Sort"],
                "answer": 1
            }
        ]
    },
    "Trees & BST": {
        "keywords": ["tree", "bst", "binary search tree", "inorder", "preorder", "avl", "traversal"],
        "prerequisites": ["Recursion", "Sorting & Searching"],
        "questions": [
            {
                "q": "Which traversal of a Binary Search Tree yields keys in ascending sorted order?",
                "options": ["Preorder", "Inorder", "Postorder"],
                "answer": 1
            },
            {
                "q": "What is the search time complexity of a completely skewed BST with n nodes?",
                "options": ["O(log n)", "O(1)", "O(n)"],
                "answer": 2
            },
            {
                "q": "To verify a valid BST, checking only that left.val < root.val < right.val is:",
                "options": ["Sufficient", "Insufficient (must check full subtree bounds)", "Only true for AVL trees"],
                "answer": 1
            }
        ]
    },
    "Hashing": {
        "keywords": ["hashing", "hash table", "collision", "chaining", "open addressing", "load factor"],
        "prerequisites": [],
        "questions": [
            {
                "q": "What is the average-case lookup time in a well-sized hash table?",
                "options": ["O(1)", "O(log n)", "O(n)"],
                "answer": 0
            },
            {
                "q": "When two keys hash to the same index, it is called a:",
                "options": ["Deadlock", "Collision", "Overflow"],
                "answer": 1
            },
            {
                "q": "Which technique resolves collisions by storing a linked list at each bucket?",
                "options": ["Separate Chaining", "Linear Probing", "Rehashing"],
                "answer": 0
            }
        ]
    },
    "Dynamic Programming": {
        "keywords": ["dynamic programming", "dp", "memoization", "tabulation", "optimal substructure", "knapsack"],
        "prerequisites": ["Recursion", "Hashing"],
        "questions": [
            {
                "q": "What two properties must a problem have to apply Dynamic Programming?",
                "options": ["Greedy choice & sorting", "Optimal substructure & overlapping subproblems", "Base case & hashing"],
                "answer": 1
            },
            {
                "q": "Top-down DP with caching is known as:",
                "options": ["Tabulation", "Memoization", "Backtracking"],
                "answer": 1
            },
            {
                "q": "How does DP improve naive recursive Fibonacci?",
                "options": ["Drops time from O(2^n) to O(n)", "Drops space to O(0)", "Avoids base cases"],
                "answer": 0
            }
        ]
    }
}

def extract_text_from_file(file_storage):
    if not file_storage or file_storage.filename == "":
        return ""
    if file_storage.filename.lower().endswith(".pdf"):
        reader = PdfReader(file_storage)
        return " ".join(page.extract_text() or "" for page in reader.pages)
    return file_storage.read().decode("utf-8", errors="ignore")

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/analyze", methods=["POST"])
def analyze():
    syllabus_text = request.form.get("syllabus_text", "")
    papers_text = request.form.get("papers_text", "")

    if "syllabus_file" in request.files:
        syllabus_text += " " + extract_text_from_file(request.files["syllabus_file"])
    if "papers_file" in request.files:
        papers_text += " " + extract_text_from_file(request.files["papers_file"])

    combined_papers = papers_text.lower()
    combined_syllabus = syllabus_text.lower()

    results = []
    total_hits = 0

    for topic, data in TOPIC_GRAPH.items():
        # Count keyword frequency in past papers (heavy weight) + syllabus presence
        paper_hits = sum(len(re.findall(r"\b" + re.escape(kw) + r"\b", combined_papers)) for kw in data["keywords"])
        syllabus_hits = sum(len(re.findall(r"\b" + re.escape(kw) + r"\b", combined_syllabus)) for kw in data["keywords"])
        score = (paper_hits * 3) + syllabus_hits
        total_hits += score
        results.append({
            "topic": topic,
            "raw_score": score,
            "paper_hits": paper_hits,
            "prerequisites": data["prerequisites"],
            "questions": data["questions"]
        })

    # Normalize to percentages and sort by highest exam priority
    for r in results:
        r["weight_pct"] = round((r["raw_score"] / total_hits) * 100) if total_hits > 0 else 0
        if r["weight_pct"] >= 25:
            r["priority"] = "HIGH"
        elif r["weight_pct"] >= 10:
            r["priority"] = "MEDIUM"
        else:
            r["priority"] = "LOW"

    results.sort(key=lambda x: x["raw_score"], reverse=True)
    return jsonify({"topics": results, "total_hits": total_hits})

if __name__ == "__main__":
    app.run(debug=True, port=5000)