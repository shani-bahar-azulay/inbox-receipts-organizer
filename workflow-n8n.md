# n8n / Zapier version of the same agent

The Python agent (`agent.py`) is the demo. This is the same flow rebuilt
with tools Shani already knows, so a client gets it running in their own
account — no code on their machine.

## n8n workflow (recommended)
1. **Schedule trigger** — every weekday, 08:00.
2. **Gmail node** — "Get many messages", label INBOX, newer than yesterday.
   Credentials: the client's own Google account (OAuth, they approve it).
3. **IF node — is it a receipt?** Subject/body contains
   `invoice OR receipt OR "payment received" OR charged` AND a money
   amount (`$ / € / ₪` + number). Yes → step 4, No → step 6.
4. **Set node — extract receipt fields:** vendor (sender domain),
   amount (regex `[$€£₪]\s?([\d,]+\.\d{2})`), invoice number
   (regex `(?:invoice|receipt)[\s#:]*([A-Z]{1,8}[- ]?\d{2,})`), date.
5. **Google Sheets node** — append one row per receipt to the client's
   "Receipts — YYYY-MM" sheet (date, vendor, invoice, amount).
6. **Claude node (optional, only for "needs-review")** — prompt:
   "Classify this email into receipts / clients / newsletters / admin /
   notifications and give a one-line summary. Do not invent facts."
   Credentials: client's own Anthropic API key.
7. **IF node — is it a client lead?** Subject/body contains
   `demo OR quote OR הצעת מחיר OR book OR proposal` → **Gmail node:**
   add label `LEAD` and star it. Nothing is sent to the client.
8. **Gmail node — daily digest:** send the client ONE email at 08:30
   with the sorted counts, the receipts table, and the leads.
   Human approval: the digest is a draft until the client approves
   sending — same control-room rule as Shani's own system.

## Zapier version (same logic)
Trigger: Gmail "New email" → Filter (receipt words) → Formatter
(extract amount + invoice with regex) → Google Sheets "Create row" →
Digest by Zapier (daily summary email). Client-lead branch: Filter
(demo/quote) → Gmail "Add label".

## What the client needs to provide
- A Gmail account (their own) + approval to connect it.
- A Google Sheet for receipts (template in `receipts.csv`).
- Optional: an Anthropic API key, only if they want the Claude
  classification step for ambiguous mail.

## What Shani delivers in the $1,000 / 7-day build
The workflow above, installed in the client's n8n/Zapier, tested on
their real inbox for 3 days, a 2-minute Loom-style walkthrough, and
the monthly summary format from `monthly_summary.md`. Nothing is
published or sent without the client's approval.
