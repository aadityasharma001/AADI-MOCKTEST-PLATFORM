import io
from docx import Document
from flask import Flask, render_template, request, jsonify
import random
import datetime

app = Flask(__name__)
app.secret_key = "aadi_mocktest_secret_key"

# --- In-Memory Storage (Persists while server runs) ---
USER_HISTORY = {}
MARKING_SCHEME = {"correct": 4, "incorrect": -1}

SUBJECTS = ["DSA", "COA", "TOC", "AI", "DAA", "DBMS"]

# --- B.Tech CSE Syllabus Question Bank (30 Unique Questions per Subject) ---
def build_question_bank():
    syllabus = {
        "DSA": [
            "AVL Trees", "Hash Tables", "Doubly Linked Lists", "Stack Applications",
            "Circular Queues", "Binary Heaps", "Graph BFS/DFS", "Binary Search Trees",
            "Trie Data Structure", "Red-Black Trees"
        ],
        "COA": [
            "Instruction Pipelining", "Cache Mapping", "Addressing Modes", "ALU Architecture",
            "Microprogrammed Control", "DMA Controller", "RISC vs CISC", "Virtual Memory Paging",
            "Superscalar Execution", "Booth's Algorithm"
        ],
        "TOC": [
            "DFA and NFA", "Regular Expressions", "Context-Free Grammars", "Pushdown Automata",
            "Turing Machines", "Chomsky Normal Form", "Pumping Lemma", "Halting Problem",
            "Mealy & Moore Machines", "Closure Properties"
        ],
        "AI": [
            "A* Search Algorithm", "Minimax Algorithm", "Alpha-Beta Pruning", "Backpropagation",
            "Expert Systems", "Fuzzy Logic", "Genetic Algorithms", "Natural Language Processing",
            "Bayesian Belief Networks", "First-Order Logic"
        ],
        "DAA": [
            "Divide and Conquer", "Dynamic Programming", "Greedy Strategy", "NP-Completeness",
            "Backtracking", "Branch and Bound", "Master Theorem", "Graph Coloring",
            "0/1 Knapsack Problem", "Dijkstra's Algorithm"
        ],
        "DBMS": [
            "Relational Algebra", "SQL Joins & Views", "BCNF Normalization", "ACID Properties",
            "B+ Tree Indexing", "Concurrency Control", "Two-Phase Locking", "ER Modeling",
            "Query Optimization", "Deadlock Prevention"
        ]
    }

    mcq_templates = [
        "What is the primary operational advantage of using {topic} in {sub}?",
        "Which scenario best describes the worst-case performance of {topic}?",
        "Identify the core principle behind the implementation of {topic}.",
        "How does {topic} optimize system or algorithmic efficiency in {sub}?"
    ]

    nat_templates = [
        "Compute the standard boundary value for {topic} when input parameter N = {n} (Enter integer):",
        "In a {sub} system using {topic}, if the scaling factor is {n}, determine the exact output count:"
    ]

    bank = {}
    for sub in SUBJECTS:
        questions = []
        topics = syllabus[sub]
        q_id = 1
        for cycle in range(3):
            for idx, topic in enumerate(topics):
                is_nat = (q_id % 5 == 0)  # Every 5th question is Numerical Answer Type (6 NAT, 24 MCQ)
                if is_nat:
                    n_val = (cycle + 2) * 2
                    ans_val = str(n_val * 2)
                    q_text = nat_templates[cycle % len(nat_templates)].format(topic=topic, sub=sub, n=n_val)
                    questions.append({
                        "id": q_id,
                        "type": "NAT",
                        "q": q_text,
                        "options": [],
                        "ans": ans_val
                    })
                else:
                    q_text = mcq_templates[(q_id + cycle) % len(mcq_templates)].format(topic=topic, sub=sub)
                    correct_opt = f"Optimized {topic} Mechanism"
                    options = [
                        correct_opt,
                        f"Linear Fallback for {topic}",
                        f"Static {sub} Allocation",
                        "None of the above"
                    ]
                    random.Random(q_id * 17 + idx).shuffle(options)
                    questions.append({
                        "id": q_id,
                        "type": "MCQ",
                        "q": q_text,
                        "options": options,
                        "ans": correct_opt
                    })
                q_id += 1
        bank[sub] = questions
    return bank

Q_BANK = build_question_bank()

# --- API Endpoints ---
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/login", methods=["POST"])
def api_login():
    data = request.json
    roll = data.get("roll", "").strip().upper()
    pwd = data.get("password", "")
    if pwd == "cmf2pro" and roll:
        if roll not in USER_HISTORY:
            USER_HISTORY[roll] = []
        return jsonify({"success": True, "roll": roll, "marking": MARKING_SCHEME})
    return jsonify({"success": False, "message": "Invalid Roll Number or Password!"})

@app.route("/api/questions/<subject>", methods=["GET"])
def api_questions(subject):
    custom = request.args.get("custom", "false") == "true"
    count = int(request.args.get("count", 30))
    if subject not in Q_BANK:
        return jsonify({"error": "Subject not found"}), 404
    qs = list(Q_BANK[subject])
    if custom:
        random.shuffle(qs)
    qs = qs[:min(count, 30)]
    # Strip answers before sending to client
    safe_qs = [{"id": i+1, "orig_id": q["id"], "type": q["type"], "q": q["q"], "options": q["options"]} for i, q in enumerate(qs)]
    return jsonify({"questions": safe_qs, "marking": MARKING_SCHEME})

@app.route("/api/settings", methods=["POST"])
def api_settings():
    data = request.json
    MARKING_SCHEME["correct"] = int(data.get("correct", 4))
    MARKING_SCHEME["incorrect"] = int(data.get("incorrect", -1))
    return jsonify({"success": True, "marking": MARKING_SCHEME})

@app.route("/api/submit", methods=["POST"])
def api_submit():
    data = request.json
    roll = data.get("roll", "STUDENT")
    subject = data.get("subject", "DSA")
    test_title = data.get("test_title", subject)
    answers = data.get("answers", {})
    reviews = data.get("reviews", {})
    times = data.get("times", {})
    orig_ids = data.get("orig_ids", [])

    bank_map = {q["id"]: q for q in Q_BANK[subject]}
    correct = incorrect = unattempted = marked = 0
    report = []

    for idx, oid in enumerate(orig_ids):
        q = bank_map[oid]
        u_ans = answers.get(str(idx))
        c_ans = q["ans"]
        is_rev = bool(reviews.get(str(idx), False))
        if is_rev:
            marked += 1

        sec = int(times.get(str(idx), 0))
        m, s = divmod(sec, 60)

        if u_ans is None or str(u_ans).strip() == "":
            unattempted += 1
            status = "Unattempted"
        elif str(u_ans).strip().lower() == str(c_ans).strip().lower():
            correct += 1
            status = "Correct"
        else:
            incorrect += 1
            status = "Incorrect"

        report.append({
            "q_no": idx + 1,
            "type": q["type"],
            "question": q["q"],
            "status": status,
            "time_str": f"{m:02d}m {s:02d}s",
            "user_ans": u_ans if u_ans else "-",
            "correct_ans": c_ans,
            "marked": "Yes" if is_rev else "No"
        })

    score = (correct * MARKING_SCHEME["correct"]) + (incorrect * MARKING_SCHEME["incorrect"])
    max_score = len(orig_ids) * MARKING_SCHEME["correct"]
    total_sec = sum(int(v) for v in times.values())

    record = {
        "date": datetime.datetime.now().strftime("%d %b %H:%M"),
        "subject": test_title,
        "score": score,
        "max_score": max_score,
        "correct": correct,
        "incorrect": incorrect,
        "unattempted": unattempted,
        "total_time": f"{total_sec // 60}m {total_sec % 60}s"
    }
    USER_HISTORY.setdefault(roll, []).append(record)

    return jsonify({
        "summary": {
            "score": score, "max_score": max_score, "correct": correct,
            "incorrect": incorrect, "unattempted": unattempted, "marked": marked,
            "total_time": record["total_time"]
        },
        "report": report
    })

@app.route("/api/history/<roll>", methods=["GET"])
def api_history(roll):
    return jsonify({"history": USER_HISTORY.get(roll.upper(), []), "marking": MARKING_SCHEME})
@app.route("/api/upload_syllabus", methods=["POST"])
def api_upload_syllabus():
    if "file" not in request.files:
        return jsonify({"success": False, "message": "No file uploaded."}), 400

    file = request.files["file"]
    if not file.filename.lower().endswith(".docx"):
        return jsonify({"success": False, "message": "Please upload a valid Word (.docx) file."}), 400

    count = max(5, min(int(request.form.get("count", 15)), 30))
    mode = request.form.get("mode", "random")  # random, mcq, or nat

    # 1. Extract text from Word paragraphs and tables
    try:
        doc = Document(io.BytesIO(file.read()))
        parts = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        parts.append(cell.text.strip())
        full_text = "\n".join(parts)
    except Exception:
        return jsonify({"success": False, "message": "Could not read the Word (.docx) file."}), 400

    # 2. Extract syllabus topics/phrases
    raw_chunks = re.split(r"[,;\n•\-–:|]+", full_text)
    ignore = {"unit", "module", "chapter", "syllabus", "hours", "lecture", "credits", "b.tech", "course", "total"}
    topics = []
    for chunk in raw_chunks:
        clean = re.sub(r"\s+", " ", chunk).strip(" .()0123456789")
        if 4 <= len(clean) <= 55 and clean.lower() not in ignore and clean not in topics:
            topics.append(clean)

    if not topics:
        topics = ["Core Syllabus Concept", "System Architecture", "Algorithmic Analysis", "Data Modeling", "Optimization"]

    # 3. Generate random/custom questions from extracted topics
    mcq_templates = [
        "Which statement accurately describes the role of '{topic}' as covered in your syllabus?",
        "What is the primary advantage of applying '{topic}' in a practical scenario?",
        "Identify the key principle associated with '{topic}'.",
        "In the context of your syllabus, how does '{topic}' improve system performance?"
    ]
    nat_templates = [
        "Based on '{topic}', if the input scaling factor is N = {n}, compute the expected boundary value (integer):",
        "For a standard problem involving '{topic}' with parameter N = {n}, calculate the resulting value:"
    ]

    questions = []
    for q_id in range(1, count + 1):
        topic = random.choice(topics)
        if mode == "nat":
            is_nat = True
        elif mode == "mcq":
            is_nat = False
        else:
            is_nat = (q_id % 5 == 0)

        if is_nat:
            n_val = random.randint(2, 9)
            questions.append({
                "id": q_id,
                "type": "NAT",
                "q": random.choice(nat_templates).format(topic=topic, n=n_val),
                "options": [],
                "ans": str(n_val * 2)
            })
        else:
            correct_opt = f"Core mechanism of {topic}"
            options = [
                correct_opt,
                f"Unrelated fallback for {topic}",
                "Static manual override",
                "None of the above"
            ]
            random.shuffle(options)
            questions.append({
                "id": q_id,
                "type": "MCQ",
                "q": random.choice(mcq_templates).format(topic=topic),
                "options": options,
                "ans": correct_opt
            })

    Q_BANK["WORD_SYLLABUS"] = questions
    safe_qs = [{"id": q["id"], "orig_id": q["id"], "type": q["type"], "q": q["q"], "options": q["options"]} for q in questions]

    return jsonify({
        "success": True,
        "subject": "WORD_SYLLABUS",
        "title": f"Word Test: {file.filename}",
        "questions": safe_qs
    })
if __name__ == "__main__":
    app.run(debug=True, port=5000)