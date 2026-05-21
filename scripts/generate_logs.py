import random
import time
import json
import argparse
from datetime import datetime, timedelta

def generate_timestamp(base_time, format_type):
    if format_type == "iso":
        return base_time.strftime("%Y-%m-%dT%H:%M:%SZ")
    elif format_type == "slash":
        return base_time.strftime("%Y/%m/%d %H:%M:%S")
    elif format_type == "dash":
        return base_time.strftime("%d-%b-%Y %H:%M:%S")
    elif format_type == "epoch":
        return str(int(base_time.timestamp()))

def generate_ip():
    if random.random() < 0.2:
        return "192.168.1.42"
    elif random.random() < 0.2:
        return "10.0.0.7"
    return f"{random.randint(1, 255)}.{random.randint(1, 255)}.{random.randint(1, 255)}.{random.randint(1, 255)}"

def generate_method():
    return random.choices(["GET", "POST", "PUT", "DELETE", "PATCH"], weights=[70, 15, 5, 5, 5])[0]

def generate_path():
    paths = [
        "/api/users",
        "/api/login",
        "/api/users/12",
        "/api/products",
        "/api/orders",
        "/health",
        "/"
    ]
    return random.choice(paths)

def generate_status():
    return random.choices(["200", "201", "400", "401", "403", "404", "500", "502"], weights=[60, 10, 5, 5, 5, 10, 3, 2])[0]

def generate_response_time(format_type):
    ms = random.randint(10, 2000)
    if format_type == "ms":
        return f"{ms}ms"
    elif format_type == "s":
        return f"{ms/1000}s"
    elif format_type == "none":
        return f"{ms}"

def generate_log_line(base_time):
    rand = random.random()
    
    # 90% normal lines
    if rand > 0.1:
        ts = generate_timestamp(base_time, "iso")
        ip = generate_ip()
        method = generate_method()
        path = generate_path()
        status = generate_status()
        rt = generate_response_time("ms")
        return f"{ts} {ip} {method} {path} {status} {rt}"
        
    # 10% deviations
    deviation_type = random.random()
    
    if deviation_type < 0.2:
        # Different timestamp
        ts_fmt = random.choice(["slash", "dash", "epoch"])
        ts = generate_timestamp(base_time, ts_fmt)
        ip = generate_ip()
        method = generate_method()
        path = generate_path()
        status = generate_status()
        rt = generate_response_time("ms")
        return f"{ts} {ip} {method} {path} {status} {rt}"
        
    elif deviation_type < 0.4:
        # Different response time units
        ts = generate_timestamp(base_time, "iso")
        ip = generate_ip()
        method = generate_method()
        path = generate_path()
        status = generate_status()
        rt_fmt = random.choice(["s", "none"])
        rt = generate_response_time(rt_fmt)
        return f"{ts} {ip} {method} {path} {status} {rt}"
        
    elif deviation_type < 0.5:
        # Status code missing or '-'
        ts = generate_timestamp(base_time, "iso")
        ip = generate_ip()
        method = generate_method()
        path = generate_path()
        status = "-" if random.random() < 0.5 else ""
        rt = generate_response_time("ms")
        return f"{ts} {ip} {method} {path} {status} {rt}".replace("  ", " ")
        
    elif deviation_type < 0.7:
        # Extra fields appended
        ts = generate_timestamp(base_time, "iso")
        ip = generate_ip()
        method = generate_method()
        path = generate_path()
        status = generate_status()
        rt = generate_response_time("ms")
        ua = '"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"'
        return f"{ts} {ip} {method} {path} {status} {rt} {ua}"
        
    elif deviation_type < 0.8:
        # Malformed lines
        malformed = [
            "",
            "Exception in thread \"main\" java.lang.NullPointerException",
            "    at com.example.MyClass.method(MyClass.java:10)",
            "2024-03-15T14:23:01Z 192.168.1.42 GET /api", # partial write
            "Just some random text that got logged somehow"
        ]
        return random.choice(malformed)
        
    else:
        # JSON formatted line
        log_obj = {
            "time": generate_timestamp(base_time, "iso"),
            "ip": generate_ip(),
            "req": f"{generate_method()} {generate_path()} HTTP/1.1",
            "status": int(generate_status()),
            "latency_ms": random.randint(10, 2000)
        }
        return json.dumps(log_obj)

def main():
    parser = argparse.ArgumentParser(description="Generate sample log files")
    parser.add_argument("output_file", help="Path to output file")
    parser.add_argument("--lines", type=int, default=10000, help="Number of lines to generate")
    args = parser.parse_args()
    
    current_time = datetime(2024, 3, 15, 12, 0, 0)
    
    with open(args.output_file, 'w', encoding='utf-8') as f:
        for i in range(args.lines):
            line = generate_log_line(current_time)
            f.write(line + "\n")
            
            # advance time by 0.1 to 2 seconds
            current_time += timedelta(milliseconds=random.randint(100, 2000))
            
    print(f"Generated {args.lines} lines to {args.output_file}")

if __name__ == "__main__":
    main()
