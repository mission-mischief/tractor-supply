import csv, io, requests

rows = [
    ('1', '1320 West Interstate 20', 'Monahans', 'TX', '79756'),
    ('2', '111 Southland Village',   'Troy',     'AL', '36079'),
    ('3', '5001 Bienville Blvd',     'Ocean Springs', 'MS', '39564'),
]

buf = io.StringIO()
w = csv.writer(buf)
for r in rows:
    w.writerow(r)

resp = requests.post(
    'https://geocoding.geo.census.gov/geocoder/locations/addressbatch',
    data={'benchmark': 'Public_AR_Current'},
    files={'addressFile': ('batch.csv', buf.getvalue().encode(), 'text/csv')},
    timeout=60,
)
print('STATUS:', resp.status_code)
print('BODY:')
print(repr(resp.text[:2000]))
