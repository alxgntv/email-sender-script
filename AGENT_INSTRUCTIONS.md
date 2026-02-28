# Agent Instructions — Email Sending Playbook

You are about to send emails using `send_emails.py`.
Follow the steps below **exactly in order**. Never skip steps. Never send production emails without explicit user confirmation.

---

## Step 0 — Gather inputs from user

Before doing anything, you need these from the user:

| Input | Description | Example |
|---|---|---|
| **CSV file** | Path to CSV inside `csv_data/` folder. Must have an `email` column. All other columns become template variables. | `csv_data/2026-02-28.csv` |
| **Template file** | Path to `.txt` template inside `templates/` folder. Uses `{{column_name}}` placeholders. | `templates/welcome.txt` |
| **Subject line** | Email subject. Supports `{{placeholders}}` from CSV. | `"Hello {{name}}"` |
| **Test email(s)** | One or more email addresses to receive the test send. | `"user@gmail.com"` |

If the user has not provided any of these, **ask them before proceeding**.

---

## Step 1 — Install dependencies

Run this once if not already installed:

```bash
cd <path-to-emailscript-folder>
pip install -r requirements.txt
```

---

## Step 2 — Verify .env exists

Check that a `.env` file exists in the `emailscript/` directory with SMTP credentials.
If it doesn't exist, tell the user to create one based on `.env.example`:

```
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=...
SMTP_PASSWORD=...
SMTP_FROM_EMAIL=...
SMTP_FROM_NAME=...
SMTP_USE_TLS=true
```

**Do NOT proceed without a valid .env file.**

---

## Step 3 — Dry run

Run a dry run first. This sends nothing — it only logs what would be sent.

```bash
python send_emails.py \
  --csv <CSV_PATH> \
  --template <TEMPLATE_PATH> \
  --subject "<SUBJECT>" \
  --dry-run
```

**Check the output.** Verify:
- CSV loaded correctly (correct number of rows, expected columns)
- Template rendered correctly (placeholders replaced with real values)
- Subject line rendered correctly
- No errors in the log

**If there are errors — stop and fix them before continuing.**

---

## Step 4 — Test send

Send a real email, but ONLY to the user's test address(es).
The template is rendered using data from the first CSV row.

```bash
python send_emails.py \
  --csv <CSV_PATH> \
  --template <TEMPLATE_PATH> \
  --subject "<SUBJECT>" \
  --test-emails "<TEST_EMAIL_1>,<TEST_EMAIL_2>"
```

After running this command, **tell the user:**

> "Test email has been sent to <test addresses>. Please check your inbox (and spam folder) and confirm the email looks correct. Reply 'ok' to proceed with production send, or tell me what to fix."

---

## Step 5 — WAIT for user confirmation

**THIS IS MANDATORY. DO NOT SKIP THIS STEP.**

You must wait for the user to explicitly confirm that the test email looks good.

Acceptable confirmations: "ok", "good", "send", "go", "looks good", "confirmed", "proceed", "yes", or similar.

If the user says something needs to be fixed — go back to Step 3 after making the fix.

**NEVER proceed to Step 6 without explicit confirmation from the user.**

---

## Step 6 — Production send

Only after the user confirms, send to all recipients in the CSV:

```bash
python send_emails.py \
  --csv <CSV_PATH> \
  --template <TEMPLATE_PATH> \
  --subject "<SUBJECT>"
```

After completion, report the results to the user:
- How many emails were sent
- How many were skipped (empty email rows)
- How many errors occurred

---

## Quick reference — all flags

| Flag | Required | Description |
|---|---|---|
| `--csv` | Yes | Path to CSV file (must have `email` column) |
| `--template` | Yes | Path to plain-text template file (.txt) |
| `--subject` | Yes | Subject line (supports `{{placeholders}}`) |
| `--dry-run` | No | Log only, send nothing |
| `--test-emails` | No | Comma-separated test addresses (sends only to these) |
| `--delay` | No | Seconds between emails (default: 1.0) |

---

## Checklist summary

```
[ ] Step 0: All inputs gathered from user
[ ] Step 1: Dependencies installed
[ ] Step 2: .env file verified
[ ] Step 3: Dry run passed with no errors
[ ] Step 4: Test email sent to test addresses
[ ] Step 5: User confirmed test email looks good
[ ] Step 6: Production send executed
```
