import csv, io, json, datetime, time, requests, os

INPUT  = 'tractor_supply_co_all_stores.csv'
OUTPUT = 'data/tractor-supply.json'
BATCH  = 1000
URL    = 'https://geocoding.geo.census.gov/geocoder/locations/addressbatch'
today  = datetime.date.today().isoformat()

with open(INPUT, encoding='utf-8') as f:
    raw = list(csv.DictReader(f))
for i, r in enumerate(raw):
    r['_id'] = str(i + 1)

all_coords = {}
chunks = [raw[i:i+BATCH] for i in range(0, len(raw), BATCH)]
for n, chunk in enumerate(chunks, 1):
    print(f'Batch {n}/{len(chunks)} ({len(chunk)} addresses)...')
    buf = io.StringIO()
    w = csv.writer(buf)
    for r in chunk:
        w.writerow([r['_id'], r['Address'], r['City'], r['State'], r['Zip']])
    resp = requests.post(URL,
        data={'benchmark': 'Public_AR_Current'},
        files={'addressFile': ('b.csv', buf.getvalue().encode(), 'text/csv')},
        timeout=120)
    for parts in csv.reader(io.StringIO(resp.text)):
        if len(parts) >= 6 and parts[2].strip() == 'Match':
            try:
                lng, lat = parts[5].split(',')
                all_coords[parts[0].strip()] = (float(lat), float(lng))
            except Exception:
                pass
    print(f'  Matched so far: {len(all_coords)}')
    if n < len(chunks):
        time.sleep(2)

os.makedirs('data', exist_ok=True)
stores = []
for r in raw:
    lat = lng = None
    if r['_id'] in all_coords:
        lat, lng = all_coords[r['_id']]
    stores.append({
        'id':          f'tractor_supply_{r["_id"]}',
        'name':        'Tractor Supply',
        'brand':       'Tractor Supply',
        'type':        'tractor_supply',
        'address':     r['Address'],
        'city':        r['City'],
        'state':       r['State'],
        'zip':         r['Zip'],
        'lat':         lat,
        'lng':         lng,
        'phone':       r['Phone'],
        'store_url':   None,
        'verified':    False,
        'active':      True,
        'flagged':     False,
        'flagCount':   0,
        'ratingAvg':   None,
        'ratingCount': 0,
        'lastUpdated': today,
    })

with open(OUTPUT, 'w', encoding='utf-8') as f:
    json.dump(stores, f, indent=2)
print(f'Done. {len(stores)} stores, {len(all_coords)} with coords.')
