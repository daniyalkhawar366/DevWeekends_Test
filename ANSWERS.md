# Assessment Answers

### 1. How to run: Give the exact command(s) or steps to run your project on a fresh machine. If anything needs installing, list it.

**Prerequisites:** Python 3.7+ installed.

1. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Run the analyzer against your log file:
   ```bash
   python log_analyzer.py path/to/your/logfile.log
   ```
*(Optional)* If you don't have a log file yet, generate one with:
```bash
python scripts/generate_logs.py sample.log
python log_analyzer.py sample.log
```

### 2. Stack choice: Why did you pick this stack/language/framework for this task? What would have been a worse choice and why?

**Why Python & `rich` CLI:** I chose Python because of its excellent string processing capabilities, memory-efficient generators (`yield` and iterating over file objects), and rich ecosystem. I paired it with the `rich` library to create a visually stunning terminal interface. A CLI tool is the perfect fit for a log analyzer because DevOps engineers and on-call developers usually interact with logs directly from the terminal. 

**A worse choice:** Building a full-stack web application (e.g., Next.js + Node backend or React + Java). For a simple log ingestion and reporting tool, spinning up a web server, managing CORS, dealing with file uploads (which can timeout on huge files), and requiring the user to open a browser adds unnecessary friction and over-engineers the problem.

### 3. One real edge case: Describe one specific edge case your code handles correctly. Point to the file and line number. Explain what would happen without that handling.

**Edge Case:** Missing status codes where the next token is the response time (e.g., `192.168.1.42 GET /api/users 142ms`).
**Location:** `log_analyzer.py`, lines 92-106.
**How it's handled:** Instead of assuming the 4th token after the method is always the status code, the code explicitly checks if the token matches a standard 3-digit HTTP status code (`^[1-5]\d{2}$`) or a hyphen (`-`). If it doesn't match, the code infers that the status code is entirely missing and correctly interprets that token as the response time instead.
**Without this handling:** The parser would mistakenly ingest `142ms` as the status code. This would pollute the status code distribution metrics with invalid codes and break the latency calculations because the response time would be lost.

### 4. AI usage: List every place you used AI (which tool, what you asked, what it gave you). For at least one of these, describe something you changed about the AI output and why.

- **Tool:** Gemini 3.1 Pro (via Antigravity assistant)
- **Usage:**
  - **Regex structure brainstorming:** I asked for ideas on how to parse an irregularly formatted log line without a strict regex. The AI suggested anchoring around the HTTP method (since it's a small, predictable set of uppercase strings) and splitting the string into tokens before and after it.
  - **Mock Data Generator:** I used the AI to write the boilerplate for `generate_logs.py` to produce a mix of correct, malformed, and JSON lines based on the prompt's constraints.
- **What I changed:** The AI initially suggested using a monolithic regex `(?P<ip>\S+)\s+(?P<method>GET|POST|...)\s+(?P<path>\S+)...` to capture everything in one pass. I discarded this approach because it was too brittle for cases where status codes were entirely omitted or mixed with extra fields. Instead, I implemented a robust space-delimited tokenizing strategy anchored on the HTTP method index, falling back to regex only for validating standard HTTP status code formats.

### 5. Honest gap: What's one thing in your submission that isn't good enough, and what would you do to fix it with another day?

**Gap:** The memory footprint for endpoint latency aggregation could explode on genuinely massive files. Currently, I append every single parsed response time to a list in memory (`self.endpoints[path].append(rt_ms)`) to calculate the average and maximum times at the end. If a file has 500 million lines, this will consume a significant amount of RAM.
**How to fix it:** With another day, I would switch to a running aggregate algorithm (Welford's online algorithm) or keep track of just the `count`, `sum`, and `max` for each path in a dictionary. This would guarantee a constant memory overhead $O(U)$ where $U$ is the number of unique endpoints, regardless of how many millions of lines are processed.
