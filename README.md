# Upcheck

A lightweight black-box HTTP monitoring tool built with Python. Upcheck checks websites and APIs at scheduled intervals and sends email alerts when endpoints become unavailable.

## Features

- Monitor multiple websites and API endpoints.
- Validate HTTP status codes and optional JSON responses.
- Configure request timeouts per endpoint.
- Retry failed checks before reporting an outage.
- Send a single email alert with details of failed endpoints.
- Run locally or automatically using GitHub Actions.

## Configuration

Add or modify monitored endpoints in `endpoints.json`:

```json
{
  "endpoints": [
    {
      "name": "Example API",
      "url": "https://example.com/api/health",
      "expected_status": 200,
      "timeout": 30,
      "expected_json": {
        "status": "ok"
      }
    }
  ]
}
```

The `timeout` and `expected_json` fields are optional.

For email notifications, copy `.env.example` to `.env` and configure your SMTP credentials. For GitHub Actions, configure the corresponding repository secrets.

## Run locally

Requires Python 3.12+.

```bash
# Load email configuration (Linux)
set -a
source .env
set +a

# Run monitoring
python monitor.py
```

Upcheck prints the result of each check and exits with code `0` when all endpoints are healthy or `1` when a check fails.

## Automation

GitHub Actions runs Upcheck twice daily at **08:00 and 20:00 UTC**. The workflow can also be triggered manually from the Actions tab.The workflow is defined in `.github/workflows/monitor.yaml`.

Failed endpoints are reported by email after retries. Healthy runs do not generate notifications.
