# Eneba-Tracker

Eneba-Tracker runs a local ChangeDetection.io instance to watch Eneba UK pages and a companion FastAPI webhook service that refetches the changed URL, parses iTunes gift card deals, computes discounts, de-dupes alerts, and only notifies when the discount meets a threshold.

## How it works

1. ChangeDetection.io watches one or more Eneba UK pages.
2. On a detected change, ChangeDetection sends an Apprise JSON webhook to the deal-detector service.
3. The deal-detector extracts `WATCH_URL`, refetches it, parses the latest gift card deal, computes the discount, de-dupes alerts, and sends notifications when the discount is high enough.

## Setup

1. Copy the environment file and edit as needed.

   ```bash
   cp .env.example .env
   ```

2. Start the stack.

   ```bash
   docker compose up -d
   ```

3. Open ChangeDetection.io at <http://127.0.0.1:5000>.

4. Add a notification target in ChangeDetection.io:

   - **Notification URL**: `json://deal-detector:8080/cd-webhook`
   - **Notification body**:

     ```
     WATCH_URL={{watch_url}}
     ```

5. Add Eneba UK iTunes/Apple gift card pages to watch.

## Recommended polling intervals

Use conservative polling intervals (for example, 30–60 minutes) to avoid hammering Eneba. Respect the site terms, rate limits, and acceptable use policies.

## Notes

- The deal-detector only alerts when the discount meets or exceeds `DEAL_THRESHOLD` and the title matches the keywords in `KEYWORDS`.
- Notifications are sent via Apprise URLs listed in `NOTIFY_URLS`.

## Health and manual scan

- `GET /healthz` returns `ok`.
- `POST /scan` accepts `{ "url": "https://www.eneba.com/gb/..." }` and returns parsed deal data and whether it triggered an alert.
