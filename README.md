# Beautiful Log Analyzer

A robust, elegant, and blazingly fast CLI tool for analyzing server logs. Built in Python, it parses logs line-by-line using a memory-efficient generator and gracefully handles malformed lines, missing fields, different timestamp formats, and even mixed JSON log entries.

It uses the `rich` library to present the findings in a beautiful terminal dashboard.

## Features

- **Robust Parsing:** Anchors around HTTP methods to gracefully handle messy prefixes (like varying timestamp formats) and suffixes (like user-agent strings).
- **Graceful Degradation:** Malformed lines are counted, saved, and presented as anomalies instead of crashing the parser.
- **Beautiful Output:** Presents summary statistics, status code/method distributions, slowest endpoints, and most active IPs in beautiful, readable tables.
- **Mixed Formats:** Handles standard Nginx/Apache-style text logs and JSON-formatted logs seamlessly in the same file.

## How to Run

You need Python 3.7+ installed.

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the analyzer:**
   ```bash
   python log_analyzer.py path/to/your/logfile.log
   ```

## Generating Sample Data

Don't have a log file? No problem. A mock log generator is included to generate representative logs, complete with anomalies, malformed lines, and JSON deviations.

```bash
# Generate a default 10,000 line log file
python scripts/generate_logs.py sample.log

# Generate a massive 100,000 line log file
python scripts/generate_logs.py big_sample.log --lines 100000
```
