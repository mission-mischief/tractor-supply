# Tractor Supply Store Locations

A dataset of Tractor Supply Co. store locations across the United States, including coordinates, addresses, and contact info. Data is refreshed monthly via GitHub Actions.

## Data

`data/tractor-supply.json` — store records with name, address, city, state, zip, lat/lng, phone, and store URL.

## Usage

```bash
pip install requests
python scripts/fetch_tractor_supply.py
```

## Data Source

Store location data sourced from [Tractor Supply Co.](https://www.tractorsupply.com/tsc/store_finder) — © Tractor Supply Co. All rights reserved.

## License

MIT © 2026 [Loyal9 LLC](https://loyal9.com)
