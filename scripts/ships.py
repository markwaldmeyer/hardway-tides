"""Parse KHM Portsmouth shipping movement PDFs (as text) into ships.json.

Usage: python3 scripts/ships.py ships.json file1.txt [file2.txt ...]
Each .txt is the output of `pdftotext -layout` for one day's movements PDF.
Movements are merged by date; days older than 14 days are dropped.
"""
import json, re, sys, datetime, os

MONTHS = {m: i for i, m in enumerate(
    ['january','february','march','april','may','june','july','august',
     'september','october','november','december'], 1)}
CODE = r'(?:OSB|[A-Z]{2,4}\d{0,2}(?:-[A-Z0-9]+)?|\d{1,2}[A-Z]?)'
ROW = re.compile(r'^\s*(\d{1,3})\s+(\d{4})\s+(.+?)\s{2,}(' + CODE + r')\s{2,}(' + CODE + r')(?:\s{2,}(.*?))?\s*$')
ROW_LOOSE = re.compile(r'^\s*(\d{1,3})\s+(\d{4})\s+(.+?)\s+(' + CODE + r')\s+(' + CODE + r')\s*$')

def parse(text):
    m = re.search(r'MOVEMENTS\s+\w+\s+(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})', text)
    if not m:
        return None, []
    date = datetime.date(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1))).isoformat()
    rows = []
    for line in text.splitlines():
        if re.match(r'^\s*(Notes|Planned Diving)', line):
            break
        r = ROW.match(line) or ROW_LOOSE.match(line)
        if not r:
            continue
        g = r.groups()
        extra = (g[5] if len(g) > 5 and g[5] else '').strip()
        rows.append({"ser": int(g[0]), "time": g[1][:2] + ':' + g[1][2:], "ship": re.sub(r'\s+', ' ', g[2]).strip(),
                     "from": g[3], "to": g[4], "notes": extra})
    return date, rows

def main():
    out, files = sys.argv[1], sys.argv[2:]
    data = {}
    if os.path.exists(out):
        try:
            data = json.load(open(out)).get('days', {})
        except Exception:
            data = {}
    for f in files:
        try:
            date, rows = parse(open(f, encoding='utf-8', errors='ignore').read())
        except Exception as e:
            print('skip', f, e); continue
        if date and rows:
            data[date] = rows
            print(date, len(rows), 'movements')
    cutoff = (datetime.date.today() - datetime.timedelta(days=14)).isoformat()
    data = {k: v for k, v in sorted(data.items()) if k >= cutoff}
    json.dump({"updated": datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'), "days": data}, open(out, 'w'), indent=1)

if __name__ == '__main__':
    main()
