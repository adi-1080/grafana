import argparse
import concurrent.futures
import random
import string
import time
import requests

def hit(base: str):
    name = ''.join(random.choices(string.ascii_letters, k=5))
    try:
        r = requests.get(f"{base}/hello", params={"name": name}, timeout=3)
        return r.status_code
    except Exception:
        return -1

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://localhost:8000", help="Base URL of the FastAPI service")
    parser.add_argument("--rps", type=int, default=10, help="Approx requests per second")
    parser.add_argument("--seconds", type=int, default=60, help="How long to run")
    args = parser.parse_args()

    pool = concurrent.futures.ThreadPoolExecutor(max_workers=max(4, args.rps*2))
    end = time.time() + args.seconds
    sent = 0
    ok = 0
    while time.time() < end:
        start = time.time()
        futs = [pool.submit(hit, args.base) for _ in range(args.rps)]
        for f in concurrent.futures.as_completed(futs):
            code = f.result()
            sent += 1
            if code == 200:
                ok += 1
        # pace to 1 second loop
        elapsed = time.time() - start
        if elapsed < 1.0:
            time.sleep(1.0 - elapsed)
    print(f"Sent={sent} OK={ok} OK%={ok*100.0/max(sent,1):.2f}")

if __name__ == "__main__":
    main()
