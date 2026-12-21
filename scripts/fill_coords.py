"""
Fill missing lat/lng in tractor-supply.json using Nominatim (OSM).
Targets only the 437 stores with null coords — ~7 min at 1 req/sec.

Run: python scripts/fill_coords.py
"""

import json
import time
import requests

DATA = 'data/tractor-supply.json'

SESSION = requests.Session()
SESSION.headers.update({'User-Agent': 'tractor-supply-geocoder/1.0 (github.com/mission-mischief/tractor-supply)'})

def nominatim(address, city, state, zip_code):
    for query in [
        f'{address}, {city}, {state} {zip_code}, USA',
        f'{city}, {state} {zip_code}, USA',
    ]:
        for attempt in range(3):
            try:
                r = SESSION.get('https://nominatim.openstreetmap.org/search', params={
                    'q': query, 'format': 'json', 'limit': 1, 'countrycodes': 'us',
                }, timeout=15)
                if r.status_code == 429:
                    time.sleep(10)
                    continue
                results = r.json()
                if results:
                    return float(results[0]['lat']), float(results[0]['lon'])
                break
            except Exception:
                time.sleep(5)
        time.sleep(1.5)
    return None, None

def main():
    with open(DATA, encoding='utf-8') as f:
        stores = json.load(f)

    missing = [s for s in stores if s['lat'] is None]
    print(f'{len(missing)} stores need coords...')

    filled = 0
    for i, store in enumerate(missing, 1):
        lat, lng = nominatim(store['address'], store['city'], store['state'], store['zip'])
        if lat:
            store['lat'] = lat
            store['lng'] = lng
            filled += 1
        print(f'[{i}/{len(missing)}] {store["city"]}, {store["state"]} — {"OK" if lat else "no match"}')
        time.sleep(1)

    with open(DATA, 'w', encoding='utf-8') as f:
        json.dump(stores, f, indent=2)

    total_with_coords = sum(1 for s in stores if s['lat'])
    print(f'\nFilled {filled}/{len(missing)} — {total_with_coords}/{len(stores)} total with coords ({100*total_with_coords/len(stores):.1f}%)')

if __name__ == '__main__':
    main()
