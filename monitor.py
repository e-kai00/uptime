import json
import time
from datetime import datetime, timezone
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

from notify import send_email


DEFAULT_RETRIES = 2
DEFAULT_RETRY_DELAY = 5


def load_endpoints():
    config_path = Path(__file__).with_name("endpoints.json")
    with config_path.open(encoding="utf-8") as config_file:
        config = json.load(config_file)
    return config["endpoints"] if isinstance(config, dict) else config


def validate_json(response, expected_json):
    """Return a JSON failure reason, or None when expected fields match."""
    try:
        actual_json = json.load(response)
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        return f"invalid JSON response: {error}"

    if not isinstance(actual_json, dict):
        return "expected a JSON object"

    for key, expected_value in expected_json.items():
        if key not in actual_json:
            return f"missing JSON key {key!r}"
        if actual_json[key] != expected_value:
            return (
                f"JSON key {key!r}: "
                f"expected {expected_value!r}, got {actual_json[key]!r}"
            )

    return None


def check_once(endpoint):
    """Return (success, reason) for one request and response validation."""
    url = endpoint["url"]
    expected_status = endpoint["expected_status"]

    try:
        try:
            response = urlopen(url, timeout=endpoint.get("timeout", 10))
        except HTTPError as error:
            # HTTP errors still have a status and body that we can check.
            response = error

        with response:
            status = response.status
            if status != expected_status:
                return False, (
                    f"HTTP status mismatch: expected HTTP {expected_status}, "
                    f"got HTTP {status}"
                )

            if "expected_json" in endpoint:
                reason = validate_json(response, endpoint["expected_json"])
                if reason is not None:
                    return False, f"JSON validation failed: {reason}"
    except TimeoutError:
        return False, "Request timed out"
    except (OSError, ValueError, HTTPException) as error:
        # OSError also covers timeouts and connection failures.
        return False, f"Request failed: {error}"

    return True, f"HTTP {status}"


def check_endpoint(endpoint):
    """Return (success, final reason) after retrying failed checks."""
    total_attempts = DEFAULT_RETRIES + 1
    name = endpoint["name"]

    for attempt in range(1, total_attempts + 1):
        success, reason = check_once(endpoint)
        if success:
            print(f"[OK] {name}: {reason}")
            return True, reason

        print(f"[FAIL] {name}: attempt {attempt}/{total_attempts}: {reason}")
        if attempt < total_attempts:
            time.sleep(DEFAULT_RETRY_DELAY)

    print(f"[FAIL] {name}: all {total_attempts} attempts failed")
    return False, reason


def notify_failures(failures):
    """Send one email containing all endpoints that exhausted their retries."""
    lines = ["Upcheck detected failed endpoints after all retries:", ""]
    for failure in failures:
        lines.extend([
            f"Endpoint: {failure['name']}",
            f"URL: {failure['url']}",
            f"Failure reason: {failure['reason']}",
            f"Check timestamp (UTC): {failure['timestamp']}",
            "",
        ])

    if send_email(f"Upcheck alert: {len(failures)} endpoint(s) failed", "\n".join(lines)):
        print("[OK] Failure notification sent successfully.")
    else:
        print("[FAIL] Failure notification could not be sent.")


def main():
    """Run all checks, print a summary, and return the process exit code."""
    try:
        endpoints = load_endpoints()
    except (OSError, ValueError) as error:
        print(f"[FAIL] Could not load endpoints.json: {error}")
        return 1

    successful = 0
    failures = []
    for endpoint in endpoints:
        success, reason = check_endpoint(endpoint)
        if success:
            successful += 1
        else:
            failures.append({
                "name": endpoint["name"],
                "url": endpoint["url"],
                "reason": reason,
                "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
            })

    failed = len(failures)
    print(f"\nSummary: {successful} successful, {failed} failed")
    if failures:
        notify_failures(failures)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
