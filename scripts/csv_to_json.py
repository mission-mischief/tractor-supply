import csv
import json
import datetime

today = datetime.date.today().isoformat()

stores = []
with open('data/tractor_supply_co_all_stores.csv', encoding='utf-8') as f:
    for i, row in enumerate(csv.DictReader(f)):
        stores.append({
            'id':          f'tractor_supply_{i+1}',
            'name':        'Tractor Supply',
            'brand':       'Tractor Supply',
            'type':        'tractor_supply',
            'address':     row['Address'],
            'city':        row['City'],
            'state':       row['State'],
            'zip':         row['Zip'],
            'lat':         None,
            'lng':         None,
            'phone':       row['Phone'],
            'store_url':   None,
            'verified':    False,
            'active':      True,
            'flagged':     False,
            'flagCount':   0,
            'ratingAvg':   None,
            'ratingCount': 0,
            'lastUpdated': today,
        })

with open('data/tractor-supply.json', 'w', encoding='utf-8') as f:
    json.dump(stores, f, indent=2)

print(f'Done. {len(stores)} stores written.')
