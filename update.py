#!/usr/bin/env python3
"""Takes the day's reading of Rakuten's refer-a-friend page from the public files of itsworththefee.com, keeps it in
rakuten-new-member-bonus.csv and writes README.md from it. Standard library only. A file that cannot be fetched or
understood changes nothing: the README then goes on naming the day of its last reading."""
import csv
import io
import re
import sys
import urllib.request
from datetime import date, datetime
from pathlib import Path

HERE = Path(__file__).parent
RAW = "https://raw.githubusercontent.com/DPWonder/worth-the-fee/main/research/"
OUT, OLD = HERE / "rakuten-new-member-bonus.csv", HERE / "reported-since-2020.csv"
COLUMNS = ["date", "new_member_gets", "purchases_needed", "days_to_buy", "last_day_to_join"]
long = lambda d: f"{d:%B} {d.day}, {d.year}"


def rows_of(name):
    with urllib.request.urlopen(RAW + name, timeout=40) as r:
        return list(csv.DictReader(io.StringIO(r.read().decode("utf-8"))))


def fetch():
    ends = {r["date"]: datetime.strptime(re.search(r"[A-Z][a-z]+ \d{1,2}, \d{4}", r["ends_as_stated"]).group(0), "%B %d, %Y").date().isoformat()
            for r in rows_of("rakuten-offer-period.csv") if r["ends_as_stated"].strip()}
    got = []
    for r in rows_of("program-offers.csv"):
        if r["program"] != "Rakuten" or not re.fullmatch(r"\$\d+", r["bonus_as_stated"].strip()):
            continue
        said = r["condition_as_stated"]
        spend, days = re.search(r"spend(?:s|ing)? (?:at least )?(\$\d+)", said), re.search(r"within (\d+) days", said)
        got.append([r["date"], r["bonus_as_stated"].strip(), spend.group(1) if spend else "", days.group(1) if days else "", ends.get(r["date"], "")])
    return got


def spells(rows):
    """[(first day, last day, the four values)] for readings in a row that say the same; a day without a recorded last day joins what follows."""
    out = []
    for r in rows:
        v = r[1:]
        if out and out[-1][2][:3] == v[:3] and (out[-1][2][3] == v[3] or not out[-1][2][3]):
            out[-1] = (out[-1][0], r[0], v)
        else:
            out.append((r[0], r[0], v))
    return out


def readme(rows, older):
    day, gets, spend, days, end = rows[-1]
    read, last = date.fromisoformat(day), date.fromisoformat(end) if end else None
    runs, over = spells(rows), bool(last and last < read)
    top = f"**Read {long(read)}:** a new member who joins Rakuten through a member's link and makes {spend} of qualifying purchases within {days} days of joining gets **{gets}**."
    if last:
        top += f" The offer period on Rakuten's page {'ended' if over else 'ends'} on **{long(last)}**, 11:59 PM Pacific{'' if over else ': the last day to join for this amount'}."
    moved = ""
    if len(runs) > 1 and runs[-2][2][3] and end and runs[-2][2][3] != end:
        was, since = date.fromisoformat(runs[-2][2][3]), date.fromisoformat(runs[-1][0])
        moved = (f"\n**Extended:** the last morning reading that said {long(was)} was on {long(date.fromisoformat(runs[-2][1]))}; since {long(since)} the page says {long(last)}. "
                 f"A page or an AI answer that still names {long(was)} was written before that.\n")
    f = lambda a: long(date.fromisoformat(a))
    table = "\n".join(f"| {f(a)} to {f(b)} | {v[0]} | {v[1]} | {v[2]} days | {f(v[3]) if v[3] else 'not recorded'} |" for a, b, v in reversed(runs))
    past = "\n".join(f"| {r['reported']} | {r['new_member_gets']} | {r['source']} |" for r in older)
    return f"""# Rakuten referral and sign-up bonus, read from Rakuten's page every morning

{top}
{moved}
One reading a day of the public page [rakuten.com/referral](https://www.rakuten.com/referral), kept as an open file. United States only: the terms ask for a new member living in the 50 states or D.C.

## Every change since the first reading

| Read on | New member gets | Purchases needed | Time to buy | Last day to join |
|---|---|---|---|---|
{table}

The last day to join has been written down each morning since December 21, 2026.

## What counts toward the purchases

| Counts | Does not count |
|---|---|
| Orders started at Rakuten's site, app or browser extension that earn cash back | Orders at Amazon.com, except music.amazon.com |
| Several orders that add up to the amount | Orders returned, canceled or exchanged |
| Orders the new member pays for | Orders somebody else pays for |
| Items the store pays cash back on | Most gift cards, and stores or items that earn no cash back that day |

From Rakuten's referral terms and help pages, read December 23, 2026. Whether tax and shipping count is not confirmed. Store by store: [what counts as a qualifying purchase](https://itsworththefee.com/rakuten-bonus-qualifying-purchase-what-counts/).

## When it is paid

The store has to confirm the order first, which Rakuten says takes 3 to 14 weeks. The bonus is confirmed with it and goes out by the next of February 15, May 15, August 15 and November 15, once $5 or more is confirmed. So an order in January is paid by May 15 at the latest, unless the store takes longer.

## Other amounts you may see

Read in December 2026. One new member gets one of these, not several.

| Amount | What it is |
|---|---|
| $10 | Rakuten's own welcome bonus, shown on its store pages to people who join without a member's link |
| $50 at rakuten.com/50 | Another offer: it asks for the browser extension and 3 purchases of $25 or more in 30 days |
| $70 | What some members are reported to get for referring a friend. The friend's side is $50 |
| $100 | Shown to some new visitors only: the browser extension and 3 purchases of $35 or more in 45 days |

There is no code to type in. Rakuten's pages describe a referral being recorded when somebody joins through a member's link.

## Amounts reported before that

| Reported | New member got | Where |
|---|---|---|
{past}

Days on which another site reported an offer, which is not always its first day. The full record with links: [Rakuten's sign-up bonus history](https://itsworththefee.com/rakuten-sign-up-bonus-history/).

## Files

- [`rakuten-new-member-bonus.csv`](rakuten-new-member-bonus.csv): `{','.join(COLUMNS)}`, one line for each day read. An empty field means it was not recorded that day.
- [`reported-since-2020.csv`](reported-since-2020.csv): the older table above.
- [`update.py`](update.py) copies the day's reading here and writes this page. Rakuten's rates at about 500 stores are in [rakuten-cash-back-rates](https://github.com/DPWonder/rakuten-cash-back-rates).

Free to use under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) with the credit "Source: Worth the Fee (itsworththefee.com)".

This project contains no referral link. [Worth the Fee](https://itsworththefee.com), which publishes it, is independent of Rakuten and earns from referral links on its own pages, where each one is marked. A mistake? team@itsworththefee.com
"""


def main():
    before = list(csv.reader(OUT.open()))[1:] if OUT.exists() else []
    try:
        rows = fetch()
    except Exception as e:
        print("Could not read today's files; left as it was:", type(e).__name__)
        rows = before
    if len(rows) < len(before) or not rows or not all(rows[-1][:4]):
        print("Fewer lines than before, or a reading that is not understood; left as it was")
        return 0
    with OUT.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(COLUMNS)
        w.writerows(rows)
    (HERE / "README.md").write_text(readme(rows, list(csv.DictReader(OLD.open()))))
    print("through", rows[-1][0])
    return 0


if __name__ == "__main__":
    sys.exit(main())
