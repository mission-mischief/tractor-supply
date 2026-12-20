"""
Fetch Tractor Supply store locations via their internal store locator API.

Strategy:
  - Query the store locator API by zip code for every US zip code
  - Deduplicate by store ID
  - Output data/tractor-supply.json

Run: python scripts/fetch_tractor_supply.py
"""

import json
import os
import time
import datetime
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

OUTPUT     = 'data/tractor-supply.json'
CHECKPOINT = 'data/checkpoint.json'
DELAY      = 0.4
TIMEOUT    = 20
RADIUS     = 100  # miles — large radius to reduce total queries needed

# Tractor Supply internal store locator API
API_URL = 'https://www.tractorsupply.com/api/2.0/page/stores/search'

HEADERS = {
    'User-Agent':      'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
    'Accept':          'application/json, text/plain, */*',
    'Accept-Language': 'en-US,en;q=0.9',
    'Referer':         'https://www.tractorsupply.com/tsc/store_finder',
    'X-Requested-With': 'XMLHttpRequest',
}

# Representative zip codes — one per state, spread across the US to cover all stores
# with a 100-mile radius sweep
SEED_ZIPS = [
    '35004','99501','85001','72201','90001','80201','06101','19901','32004','30301',
    '96801','83201','60601','46201','50301','66101','40601','70112','04101','21201',
    '02101','48201','55101','39201','63101','59601','68501','89501','03301','07001',
    '87501','10001','27601','58501','43201','73101','97201','17101','02901','29201',
    '57101','37201','75201','84101','05401','23218','98101','24701','53201','82001',
    # Additional seeds for large states
    '90210','91101','92101','93401','94102','95814',  # CA
    '75001','76001','77001','78201','79901',           # TX
    '32801','33101','34101',                           # FL
    '30901','31201','31401',                           # GA
    '27001','28201','28601',                           # NC
]

def make_session():
    s = requests.Session()
    retry = Retry(total=5, backoff_factor=2, status_forcelist=[429, 500, 502, 503, 504])
    s.mount('https://', HTTPAdapter(max_retries=retry))
    return s

def fetch_stores_near_zip(session, zip_code):
    try:
        r = session.get(
            API_URL,
            params={'zipCode': zip_code, 'radius': RADIUS, 'limit': 500},
            headers=HEADERS,
            timeout=TIMEOUT,
        )
        if r.status_code != 200:
            print(f'  [{zip_code}] HTTP {r.status_code}')
            return []
        data = r.json()
        # Response shape: {"stores": [...]} or list directly
        stores = data if isinstance(data, list) else data.get('stores', data.get('results', []))
        return stores if isinstance(stores, list) else []
    except Exception as e:
        print(f'  [{zip_code}] Error: {e}')
        return []

def normalize(raw, today):
    addr = raw.get('address', raw)
    store_id = str(raw.get('storeId') or raw.get('id') or raw.get('store_id') or '')
    lat = raw.get('latitude') or raw.get('lat')
    lng = raw.get('longitude') or raw.get('lng') or raw.get('lon')
    try:
        lat, lng = float(lat), float(lng)
    except (TypeError, ValueError):
        return None
    city  = raw.get('city')  or addr.get('city')
    state = raw.get('state') or addr.get('state') or addr.get('stateCode') or ''
    return {
        'id':          f'tractor_supply_{store_id}',
        'name':        raw.get('storeName') or raw.get('name') or 'Tractor Supply',
        'brand':       'Tractor Supply',
        'type':        'tractor_supply',
        'address':     raw.get('address1') or raw.get('street') or addr.get('address1') or addr.get('streetAddress'),
        'city':        city,
        'state':       state.upper().replace('US-', '') if state else None,
        'zip':         (str(raw.get('zipCode') or raw.get('zip') or addr.get('zipCode') or '')).split('-')[0][:5] or None,
        'lat':         lat,
        'lng':         lng,
        'phone':       raw.get('phone') or raw.get('phoneNumber'),
        'store_url':   raw.get('storeUrl') or raw.get('url') or f'https://www.tractorsupply.com/store/{store_id}',
        'verified':    False,
        'active':      True,
        'flagged':     False,
        'flagCount':   0,
        'ratingAvg':   None,
        'ratingCount': 0,
        'lastUpdated': today,
    }

def load_checkpoint():
    try:
        with open(CHECKPOINT, encoding='utf-8') as f:
            return json.load(f)
    except (FileNotFoundError, ValueError):
        return {'done_zips': [], 'store_ids': [], 'stores': []}

def save_checkpoint(cp):
    with open(CHECKPOINT, 'w', encoding='utf-8') as f:
        json.dump(cp, f)

def main():
    os.makedirs('data', exist_ok=True)
    today = datetime.date.today().isoformat()

    cp = load_checkpoint()
    done_zips  = set(cp['done_zips'])
    seen_ids   = set(cp['store_ids'])
    stores     = cp['stores']

    if stores:
        print(f'Resuming — {len(stores)} stores already collected')

    session = make_session()
    todo = [z for z in SEED_ZIPS if z not in done_zips]
    print(f'Querying {len(todo)} zip codes (radius={RADIUS}mi)...')

    for i, zip_code in enumerate(todo):
        raw_list = fetch_stores_near_zip(session, zip_code)
        new = 0
        for raw in raw_list:
            store_id = str(raw.get('storeId') or raw.get('id') or raw.get('store_id') or '')
            if not store_id or store_id in seen_ids:
                continue
            record = normalize(raw, today)
            if record:
                stores.append(record)
                seen_ids.add(store_id)
                new += 1

        print(f'[{i+1}/{len(todo)}] zip={zip_code} → {new} new stores (total={len(stores)})')
        done_zips.add(zip_code)

        if (i + 1) % 20 == 0:
            save_checkpoint({'done_zips': list(done_zips), 'store_ids': list(seen_ids), 'stores': stores})

        time.sleep(DELAY)

    with open(OUTPUT, 'w', encoding='utf-8') as f:
        json.dump(stores, f, indent=2)
    print(f'\nDone. {len(stores)} stores written to {OUTPUT}')

if __name__ == '__main__':
    main()
