import json
import time
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import urlopen


DEFAULT_RETRIES = 2
DEFAULT_RETRY_DELAY = 5


def load_endpoints():
    config_path = Path(__file__).with_name("endpoints.json")
    with config_path.open(encoding="utf-8") as config_file:
        config = json.load(config_file)
    return config["endpoints"] if isinstance(config, dict) else config


def validate_json(response, expected_json, name):
    """Check expected key-value pairs, allowing additional response fields."""
    try:
        actual_json = json.load(response)
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        print(f"[FAIL] {name}: invalid JSON response: {error}")
        return False

    if not isinstance(actual_json, dict):
        print(f"[FAIL] {name}: expected a JSON object")
        return False

    for key, expected_value in expected_json.items():
        if key not in actual_json:
            print(f"[FAIL] {name}: missing JSON key {key!r}")
            return False
        if actual_json[key] != expected_value:
            print(
                f"[FAIL] {name}: JSON key {key!r}: "
                f"expected {expected_value!r}, got {actual_json[key]!r}"
            )
            return False

    return True


def check_once(endpoint):
    """Make one request, validate its response, and print the result."""
    name = endpoint["name"]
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
                print(
                    f"[FAIL] {name}: expected HTTP {expected_status}, "
                    f"got HTTP {status}"
                )
                return False

            if "expected_json" in endpoint:
                if not validate_json(response, endpoint["expected_json"], name):
                    return False
    except (URLError, OSError, ValueError, HTTPException) as error:
        # OSError also covers timeouts and connection failures.
        print(f"[FAIL] {name}: {error}")
        return False

    print(f"[OK] {name}: HTTP {status}")
    return True


def check_endpoint(endpoint):
    """Retry failed checks and return whether any attempt succeeds."""
    total_attempts = DEFAULT_RETRIES + 1
    name = endpoint["name"]

    for attempt in range(1, total_attempts + 1):
        if check_once(endpoint):
            return True

        print(f"[FAIL] {name}: attempt {attempt}/{total_attempts} failed")
        if attempt < total_attempts:
            time.sleep(DEFAULT_RETRY_DELAY)

    print(f"[FAIL] {name}: all {total_attempts} attempts failed")
    return False


def main():
    """Run all checks, print a summary, and return the process exit code."""
    try:
        endpoints = load_endpoints()
    except (OSError, ValueError) as error:
        print(f"[FAIL] Could not load endpoints.json: {error}")
        return 1

    successful = 0
    failed = 0
    for endpoint in endpoints:
        if check_endpoint(endpoint):
            successful += 1
        else:
            failed += 1

    print(f"\nSummary: {successful} successful, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
