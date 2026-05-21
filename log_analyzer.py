import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from statistics import mean, median

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.layout import Layout
from rich.progress import track
from rich import box

class LogAnalyzer:
    def __init__(self):
        self.total_lines = 0
        self.malformed_lines = 0
        self.json_lines = 0
        self.methods = Counter()
        self.statuses = Counter()
        self.endpoints = defaultdict(list)
        self.ips = Counter()
        self.anomalies = []

    def parse_rt(self, str_val):
        if str_val.endswith('ms'):
            return float(str_val[:-2])
        elif str_val.endswith('s'):
            return float(str_val[:-1]) * 1000
        else:
            return float(str_val)

    def analyze_file(self, filepath):
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                # We do a quick pass to count lines for the progress bar
                total_file_lines = sum(1 for _ in f)
        except Exception as e:
            print(f"Error opening file: {e}")
            sys.exit(1)

        with open(filepath, 'r', encoding='utf-8') as f:
            for line in track(f, total=total_file_lines, description="[cyan]Parsing logs..."):
                self.analyze_line(line)

    def analyze_line(self, line):
        self.total_lines += 1
        line = line.strip()
        if not line:
            self.malformed_lines += 1
            return

        # 1. Try to parse JSON format logs
        if line.startswith('{') and line.endswith('}'):
            try:
                data = json.loads(line)
                self.json_lines += 1
                
                if 'req' in data:
                    req_parts = data['req'].split()
                    if len(req_parts) >= 2:
                        method, path = req_parts[0], req_parts[1]
                        self.methods[method] += 1
                        if 'latency_ms' in data:
                            self.endpoints[path].append(float(data['latency_ms']))
                if 'status' in data:
                    self.statuses[str(data['status'])] += 1
                if 'ip' in data:
                    self.ips[data['ip']] += 1
                return
            except json.JSONDecodeError:
                pass # Fall through to normal parsing

        # 2. Token-based parsing anchored on the HTTP method
        tokens = line.split()
        methods = {"GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS", "HEAD"}
        
        method_idx = -1
        for i, token in enumerate(tokens):
            if token in methods:
                method_idx = i
                break
                
        if method_idx == -1 or method_idx + 1 >= len(tokens):
            self.malformed_lines += 1
            if len(self.anomalies) < 5:
                self.anomalies.append(line)
            return
            
        method = tokens[method_idx]
        path = tokens[method_idx + 1]
        ip = tokens[method_idx - 1] if method_idx > 0 else "unknown"
        
        remaining = tokens[method_idx + 2:]
        status = None
        rt_str = None
        
        if remaining:
            tok1 = remaining[0]
            if tok1 == '-':
                status = '-'
                if len(remaining) > 1:
                    rt_str = remaining[1]
            elif re.match(r'^[1-5]\d{2}$', tok1):
                status = tok1
                if len(remaining) > 1:
                    rt_str = remaining[1]
            else:
                # Missing status code, first token might be response time
                rt_str = tok1

        # Populate metrics
        self.ips[ip] += 1
        self.methods[method] += 1
        if status and status != '-':
            self.statuses[status] += 1
            
        if rt_str:
            try:
                rt_ms = self.parse_rt(rt_str)
                self.endpoints[path].append(rt_ms)
            except ValueError:
                # If we fail to parse response time, it was probably something else
                pass

    def generate_report(self):
        console = Console()
        
        # === SUMMARY PANEL ===
        summary_text = (
            f"[bold cyan]Total Lines Processed:[/bold cyan] {self.total_lines}\n"
            f"[bold green]Valid JSON Lines:[/bold green] {self.json_lines}\n"
            f"[bold red]Malformed/Skipped Lines:[/bold red] {self.malformed_lines} "
            f"({(self.malformed_lines/max(self.total_lines, 1))*100:.2f}%)\n"
            f"[bold magenta]Unique Endpoints:[/bold magenta] {len(self.endpoints)}\n"
            f"[bold yellow]Unique IPs:[/bold yellow] {len(self.ips)}"
        )
        console.print(Panel(summary_text, title="[bold]Log Analysis Summary[/bold]", border_style="cyan"))

        # === STATUS CODES & METHODS TABLE ===
        table_layout = Table.grid(padding=4)
        
        status_table = Table(title="[bold]Status Codes[/bold]", box=box.ROUNDED, style="blue")
        status_table.add_column("Code", justify="center", style="cyan")
        status_table.add_column("Count", justify="right", style="magenta")
        for code, count in self.statuses.most_common():
            color = "green" if code.startswith("2") else "yellow" if code.startswith("3") else "red"
            status_table.add_row(f"[{color}]{code}[/{color}]", str(count))

        method_table = Table(title="[bold]HTTP Methods[/bold]", box=box.ROUNDED, style="blue")
        method_table.add_column("Method", justify="center", style="cyan")
        method_table.add_column("Count", justify="right", style="magenta")
        for method, count in self.methods.most_common():
            method_table.add_row(method, str(count))
            
        table_layout.add_row(status_table, method_table)
        console.print(table_layout)
        console.print("\n")

        # === SLOWEST ENDPOINTS TABLE ===
        endpoint_table = Table(title="[bold]Top 10 Slowest Endpoints (by Average Latency)[/bold]", box=box.ROUNDED, border_style="red")
        endpoint_table.add_column("Path", style="cyan")
        endpoint_table.add_column("Calls", justify="right", style="magenta")
        endpoint_table.add_column("Avg (ms)", justify="right", style="yellow")
        endpoint_table.add_column("Max (ms)", justify="right", style="red")

        # Calculate averages
        endpoint_stats = []
        for path, times in self.endpoints.items():
            if not times: continue
            endpoint_stats.append({
                'path': path,
                'calls': len(times),
                'avg': mean(times),
                'max': max(times)
            })
            
        # Sort by average time descending
        endpoint_stats.sort(key=lambda x: x['avg'], reverse=True)
        
        for stat in endpoint_stats[:10]:
            endpoint_table.add_row(
                stat['path'],
                str(stat['calls']),
                f"{stat['avg']:.2f}",
                f"{stat['max']:.2f}"
            )
        console.print(endpoint_table)
        console.print("\n")

        # === TOP IPs TABLE ===
        ip_table = Table(title="[bold]Top 10 Most Active IPs[/bold]", box=box.ROUNDED, border_style="green")
        ip_table.add_column("IP Address", style="cyan")
        ip_table.add_column("Requests", justify="right", style="magenta")
        
        for ip, count in self.ips.most_common(10):
            ip_table.add_row(ip, str(count))
        console.print(ip_table)

        # === ANOMALIES PANEL ===
        if self.anomalies:
            console.print("\n")
            anomalies_text = "\n".join(f"- {a}" for a in self.anomalies)
            console.print(Panel(anomalies_text, title="[bold red]Sample Malformed Lines (Top 5)[/bold red]", border_style="red"))

def main():
    parser = argparse.ArgumentParser(description="A beautiful and robust server log analyzer.")
    parser.add_argument("log_file", help="Path to the log file to analyze")
    args = parser.parse_args()

    analyzer = LogAnalyzer()
    analyzer.analyze_file(args.log_file)
    analyzer.generate_report()

if __name__ == "__main__":
    main()
