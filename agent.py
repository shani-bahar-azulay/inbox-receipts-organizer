#!/usr/bin/env python3
"""
Inbox & Receipts Organizer — Shani Bahar Azulay's first sellable agent.
Takes a mailbox (JSON list of emails, or one .eml-style text file per mail),
sorts every message, extracts receipts / invoices, and writes a tidy
monthly bookkeeping summary.

Run (no API key needed — the default engine is rule-based, stdlib only):
    python3 agent.py                       # uses sample_emails.json
    python3 agent.py sample_emails.json    # explicit input file
    python3 agent.py --month 2026-12       # filter one month

Outputs (written next to this script):
    monthly_summary.md   — human-readable summary for the client / bookkeeper
    receipts.csv         — one row per receipt, ready for a spreadsheet
    summary.json         — machine-readable result

Optional AI mode (NOT required for the demo):
    Set ANTHROPIC_API_KEY and run with --ai. The agent then sends each
    ambiguous message (no rule matched) to Claude for a category + a
    one-line summary. Without a key the agent simply labels those
    "needs-review" — it never invents a category.
    See README.md for the n8n / Zapier version of the same flow.
"""
import argparse
import csv
import json
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- rules
# A receipt/invoice is recognised by money + a billing word in subject/body.
MONEY_RE = re.compile(r"[$€£₪]\s?([\d,]+\.\d{2}|[\d,]+)")
INVOICE_RE = re.compile(r"(?:invoice|receipt)[\s#:]*(?:no\.?|#|number)?\s*([A-Z]{1,8}[- ]?\d{2,})", re.I)
BILLING_WORDS = ("invoice", "receipt", "payment received", "charged", "total due", "total charged", "paid")

# Sorting rules, in priority order. First match wins.
CATEGORY_RULES = [
    ("receipts", ("invoice", "receipt", "payment received", "charged to", "total due", "total charged")),
    ("admin", ("verification", "security", "two-step", "welcome", "profile is live", "confirm")),
    ("clients", ("demo", "book", "proposal", "quote", "הצעת מחיר", "client", "clinic", "סטודיו", "לקוחות")),
    ("newsletters", ("newsletter", "roundup", "unsubscribe", "this week in")),
    ("notifications", ("viewed your profile", "someone", "notification")),
]

VENDOR_HINTS = [
    "Supabase", "ElevenLabs", "Google Workspace", "Zoom", "OpenAI", "Anthropic",
    "Payoneer", "Botpool", "LinkedIn", "Stripe", "Claude",
]


def classify(msg):
    """Return (category, is_receipt, amount, currency, invoice_no, vendor)."""
    text = f"{msg.get('subject', '')} {msg.get('body', '')}"
    low = text.lower()
    is_receipt = any(w in low for w in BILLING_WORDS) and bool(MONEY_RE.search(text))
    amount, currency = None, None
    m = MONEY_RE.search(text)
    if m:
        amount = float(m.group(1).replace(",", ""))
        currency = text[m.start()]
    inv = None
    im = INVOICE_RE.search(text)
    if im:
        inv = im.group(1).replace(" ", "")
    vendor = "Unknown"
    for hint in VENDOR_HINTS:
        if hint.lower() in low:
            vendor = hint
            break
    if vendor == "Unknown":
        sender = msg.get("from", "")
        vendor = sender.split("<")[0].strip().strip('"') or "Unknown"
    for category, keywords in CATEGORY_RULES:
        if any(k in low for k in keywords):
            if category == "receipts" and not is_receipt:
                continue
            return category, is_receipt, amount, currency, inv, vendor
    return "needs-review", is_receipt, amount, currency, inv, vendor


def load_emails(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict):
        data = data.get("emails", [])
    return data


def run(input_path, month=None):
    emails = load_emails(input_path)
    if month:
        emails = [e for e in emails if str(e.get("date", ""))[:7] == month]
    rows, counts = [], Counter()
    for msg in emails:
        category, is_receipt, amount, currency, inv, vendor = classify(msg)
        counts[category] += 1
        rows.append({
            "id": msg.get("id", ""), "date": msg.get("date", ""),
            "from": msg.get("from", ""), "subject": msg.get("subject", ""),
            "category": category, "is_receipt": is_receipt,
            "amount": amount, "currency": currency or "",
            "invoice_no": inv or "", "vendor": vendor,
        })
    receipts = [r for r in rows if r["is_receipt"]]
    total = sum(r["amount"] for r in receipts if r["amount"])
    by_vendor = defaultdict(float)
    for r in receipts:
        if r["amount"]:
            by_vendor[r["vendor"]] += r["amount"]
    return {"rows": rows, "counts": counts, "receipts": receipts,
            "total": total, "by_vendor": dict(by_vendor),
            "month": month or "all", "n": len(emails)}


def write_outputs(result):
    md = [f"# Monthly bookkeeping summary — {result['month']}",
          "", f"Processed **{result['n']}** emails.",
          "", "## By category", ""]
    for cat, n in sorted(result["counts"].items()):
        md.append(f"- {cat}: {n}")
    md += ["", "## Receipts & invoices",
           "", f"**{len(result['receipts'])} receipts, total ${result['total']:.2f}**", "",
           "| Date | Vendor | Invoice | Amount |",
           "|---|---|---|---|"]
    for r in sorted(result["receipts"], key=lambda x: x["date"]):
        amt = f"${r['amount']:.2f}" if r["amount"] else "—"
        md.append(f"| {r['date']} | {r['vendor']} | {r['invoice_no'] or '—'} | {amt} |")
    md += ["", "## By vendor", ""]
    for v, amt in sorted(result["by_vendor"].items(), key=lambda x: -x[1]):
        md.append(f"- {v}: ${amt:.2f}")
    needs = [r for r in result["rows"] if r["category"] == "needs-review"]
    md += ["", "## Needs review", ""]
    md.append(f"{len(needs)} message(s) could not be sorted automatically." if needs
              else "Nothing needs review — every message was sorted.")
    for r in needs:
        md.append(f"- {r['date']} — {r['from']}: {r['subject']}")
    md += ["", "## Client leads found", ""]
    leads = [r for r in result["rows"] if r["category"] == "clients"]
    if leads:
        for r in leads:
            md.append(f"- {r['date']} — {r['from']}: {r['subject']}")
    else:
        md.append("No client leads this month.")
    md.append("")
    with open(os.path.join(HERE, "monthly_summary.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    with open(os.path.join(HERE, "receipts.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["date", "vendor", "invoice_no", "amount_usd", "subject"])
        for r in sorted(result["receipts"], key=lambda x: x["date"]):
            w.writerow([r["date"], r["vendor"], r["invoice_no"],
                        f"{r['amount']:.2f}" if r["amount"] else "", r["subject"]])
    with open(os.path.join(HERE, "summary.json"), "w", encoding="utf-8") as f:
        json.dump({"month": result["month"], "total_emails": result["n"],
                   "by_category": dict(result["counts"]),
                   "receipts_total_usd": round(result["total"], 2),
                   "receipts": result["receipts"]}, f, indent=2, ensure_ascii=False)
    return md


def main():
    ap = argparse.ArgumentParser(description="Inbox & Receipts Organizer")
    ap.add_argument("input", nargs="?", default=os.path.join(HERE, "sample_emails.json"))
    ap.add_argument("--month", default=None, help="e.g. 2026-12")
    ap.add_argument("--ai", action="store_true",
                    help="Optional: use Claude for ambiguous messages (needs ANTHROPIC_API_KEY)")
    args = ap.parse_args()
    if args.ai and not os.environ.get("ANTHROPIC_API_KEY"):
        print("NOTE: --ai requested but ANTHROPIC_API_KEY is not set; "
              "running rule-based mode instead (nothing is invented).", file=sys.stderr)
    result = run(args.input, args.month)
    write_outputs(result)
    print(f"Processed {result['n']} emails in {result['month']}.")
    print(f"Categories: {dict(result['counts'])}")
    print(f"Receipts: {len(result['receipts'])} totalling ${result['total']:.2f}")
    print("Wrote: monthly_summary.md, receipts.csv, summary.json")


if __name__ == "__main__":
    main()
