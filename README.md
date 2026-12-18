# Inbox & Receipts Organizer — Shani's first sellable agent

**What it is:** an agent that takes a month of Gmail, sorts every message,
extracts every receipt/invoice (vendor, invoice number, amount), flags
client leads, and returns a tidy monthly bookkeeping summary.

## Files in this folder
| File | What it is |
|---|---|
| `agent.py` | The agent. Python, stdlib only — no installs, no API key needed. |
| `sample_emails.json` | 12 realistic sample emails (receipts, leads, newsletters, admin). |
| `monthly_summary.md` | Output: the monthly summary the client/bookkeeper receives. |
| `receipts.csv` | Output: one row per receipt, ready for a spreadsheet. |
| `summary.json` | Output: machine-readable result. |
| `demo.html` | Standalone interactive demo — open in a browser, click "Run the agent". |
| `demo_script.md` | 2-minute demo script for a sales call. |
| `workflow-n8n.md` | The same agent rebuilt in n8n / Zapier for a client's own account. |
| `listing.md` | Hebrew sales pitch, prices, and publish-ready Hailmind + Botpool listings. |

## Run it (2 minutes)
```bash
python3 agent.py                 # all sample mail
python3 agent.py --month 2026-12 # one month only
```
Outputs are written to this folder. Verified 17 Dec 2026: 12 emails →
6 receipts totalling **$270.94**, 2 client leads, 0 needing review.

## Demo it (2 minutes, no terminal)
Open `demo.html` in a browser → **Run the agent** → sorted inbox,
receipts table and monthly summary appear. See `demo_script.md`.

## How it works
1. **Sort** — rules in priority order: receipts → admin → clients →
   newsletters → notifications. Anything unmatched = `needs-review`
   (never invented).
2. **Extract** — money amounts and invoice numbers by regex; vendor
   from the sender.
3. **Summarise** — monthly summary (Markdown), receipts CSV, JSON.
4. **Optional AI step** — run with `--ai` and `ANTHROPIC_API_KEY` set
   to let Claude classify only the ambiguous messages. **No real key is
   stored anywhere in this package** — the key comes from the environment
   of whoever runs it, and the agent works fully without it.

## Price
- **$15/task** on Hailmind (one month, done-for-you).
- **$1,000 / 7 days** on Botpool (installed in the client's own
  Gmail + n8n/Zapier). See `listing.md` for the justification.

## What is still missing (nothing blocks the demo)
- **Shani's approval** of the listing text and prices (`listing.md`).
- **Accounts:** Shani opens a Hailmind supplier account herself;
  Botpool service is created in her existing profile.
- **Payouts:** Hailmind pays via Stripe — Stripe/Israel is unverified,
  test at signup. Botpool pays via Payoneer — Shani finishes connecting
  it herself in her own browser (network-mismatch blocker in the cloud).
- **Real client inbox:** the agent reads whatever mail the buyer gives
  it; the demo uses the 12 sample emails only.

## Honest limits
- Rule-based extraction: it catches standard invoice/receipt formats;
  unusual formats land in `needs-review` for a human (or the Claude step).
- It does not send mail, publish, or share data. It never claims
  experience, clients or revenue Shani does not have.
