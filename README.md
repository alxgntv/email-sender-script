# Email Sender Script

Send plain-text templated emails to a list of recipients from a CSV file via SMTP.

## Setup

```bash
pip install python-dotenv
cp .env.example .env
# edit .env with your real SMTP credentials
```

## Project Structure

```
emailscript/
├── send_emails.py          # main script (all commands documented inside)
├── .env                    # SMTP credentials (git-ignored)
├── .env.example            # example credentials
├── requirements.txt
├── templates/
│   └── welcome.txt         # plain-text email template with {{placeholders}}
└── csv_data/
    └── 2026-02-28.csv      # recipients CSV (one file per batch)
```

## CSV Format

Must have an `email` column. All other columns become `{{column_name}}` placeholders.

```csv
email,name,company,details
john@example.com,John Doe,Acme Inc,Premium plan activated
```

## Commands

### 1. Dry Run (no emails sent, just logs)

```bash
python send_emails.py \
  --csv csv_data/2026-02-28.csv \
  --template templates/welcome.txt \
  --subject "Hello {{name}}" \
  --dry-run
```

### 2. Test Run (send only to your test addresses)

```bash
python send_emails.py \
  --csv csv_data/2026-02-28.csv \
  --template templates/welcome.txt \
  --subject "Hello {{name}}" \
  --test-emails "your-test@gmail.com"
```

### 3. Production Send (send to all CSV recipients)

```bash
python send_emails.py \
  --csv csv_data/2026-02-28.csv \
  --template templates/welcome.txt \
  --subject "Hello {{name}}"
```

### Optional: Custom Delay

```bash
--delay 2.5   # seconds between emails (default: 1.0)
```

## SMTP Configuration (.env)

| Variable          | Description                     | Example               |
|-------------------|---------------------------------|-----------------------|
| `SMTP_HOST`       | SMTP server hostname            | `smtp.gmail.com`      |
| `SMTP_PORT`       | SMTP server port                | `587`                 |
| `SMTP_USER`       | Login username                  | `you@gmail.com`       |
| `SMTP_PASSWORD`   | Login password / app password   | `abcd efgh ijkl mnop` |
| `SMTP_FROM_EMAIL` | Sender email address            | `you@gmail.com`       |
| `SMTP_FROM_NAME`  | Sender display name (optional)  | `Your Company`        |
| `SMTP_USE_TLS`    | Enable STARTTLS (default: true) | `true`                |

> **Gmail**: use an [App Password](https://myaccount.google.com/apppasswords), not your account password.
