# Egész python appot AI-al generáltattam, előadáson volt, hogy nem ez a lényeg

from flask.wrappers import Response
import logging
import os
import socket
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import requests
from flask import Flask, jsonify, request

APP_VERSION = os.environ.get("APP_VERSION", "1.0")
MAX_COMPUTE_SECONDS = 15.0
DEFAULT_COMPUTE_SECONDS = 5.0

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    stream=sys.stdout,
)
log = logging.getLogger("app")

app = Flask(__name__)


def get_hostname() -> str:
    # Kubernetesben ez a pod neve (a container hostname-je)
    return socket.gethostname()


def count_primes_for(duration: float) -> int:
    """Prímszámokat keres próbaosztással a megadott ideig (CPU-igényes)."""
    deadline = time.perf_counter() + duration
    count = 0
    n = 2
    while time.perf_counter() < deadline:
        is_prime = True
        i = 2
        while i * i <= n:
            if n % i == 0:
                is_prime = False
                break
            i += 1
        if is_prime:
            count += 1
        n += 1
    return count


@app.route("/api/message")
def message() -> Response:
    return jsonify(
        message="Frissítve 2.0-s verzióra",
        application="Kubernetes homework",
    )


@app.route("/api/info")
def info():
    return jsonify(hostname=get_hostname(), version=APP_VERSION)


@app.route("/api/compute")
def compute():
    raw = request.args.get("seconds", default=str(DEFAULT_COMPUTE_SECONDS))
    try:
        seconds = float(raw)
    except ValueError:
        return jsonify(error="'seconds' must be a number"), 400
    if seconds != seconds or seconds < 0:  # NaN vagy negatív
        return jsonify(error="'seconds' must be a non-negative number"), 400
    seconds = min(seconds, MAX_COMPUTE_SECONDS)

    start = time.perf_counter()
    result = count_primes_for(seconds)
    elapsed = time.perf_counter() - start

    return jsonify(
        hostname=get_hostname(),
        execution_time=round(elapsed, 2),
        calculation="prime numbers",
        result=result,
    )


@app.route("/health")
def health():
    return jsonify(status="ok"), 200


# --------------------------------------------------------------------------
# Load generator mód
# --------------------------------------------------------------------------
def send_request(url: str, duration: float, idx: int):
    try:
        resp = requests.get(
            f"{url}/api/compute",
            params={"seconds": duration},
            timeout=duration + 30,
        )
        if resp.status_code == 200:
            data = resp.json()
            log.info(
                "request #%d OK: status=%d backend=%s execution_time=%s result=%s",
                idx,
                resp.status_code,
                data.get("hostname"),
                data.get("execution_time"),
                data.get("result"),
            )
        else:
            log.warning("request #%d unexpected status=%d body=%s",
                        idx, resp.status_code, resp.text[:200])
    except requests.exceptions.RequestException as exc:
        log.error("request #%d failed: %s", idx, exc)
    except Exception as exc:  # pl. hibás JSON
        log.error("request #%d error: %s", idx, exc)


def run_load_generator():
    backend_url = os.environ.get("BACKEND_URL", "").rstrip("/")
    if not backend_url:
        log.error("BACKEND_URL is not set")
        sys.exit(1)
    try:
        interval = float(os.environ.get("REQUEST_INTERVAL", "1"))
        duration = float(os.environ.get("COMPUTE_DURATION", "5"))
        concurrency = int(os.environ.get("CONCURRENT_REQUESTS", "3"))
    except ValueError as exc:
        log.error("invalid configuration: %s", exc)
        sys.exit(1)

    log.info(
        "load generator started: backend=%s interval=%ss duration=%ss concurrency=%d",
        backend_url, interval, duration, concurrency,
    )

    batch = 0
    with ThreadPoolExecutor(max_workers=max(concurrency, 1)) as pool:
        while True:
            batch += 1
            log.info("batch #%d: sending %d request(s)", batch, concurrency)
            futures = [
                pool.submit(send_request, backend_url, duration, i + 1)
                for i in range(concurrency)
            ]
            for f in futures:
                f.result()  # megvárjuk a batch végét
            time.sleep(interval)


# --------------------------------------------------------------------------
def main():
    mode = os.environ.get("APP_MODE", "server").strip().lower()
    if mode == "load-generator":
        run_load_generator()
    elif mode == "server":
        port = int(os.environ.get("PORT", "5000"))
        log.info("starting server on port %d (version %s)", port, APP_VERSION)
        app.run(host="0.0.0.0", port=port, threaded=True)
    else:
        log.error("unknown APP_MODE: %s (use 'server' or 'load-generator')", mode)
        sys.exit(1)


if __name__ == "__main__":
    main()
