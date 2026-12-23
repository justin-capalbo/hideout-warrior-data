# hideout-warrior-data

Path of Exile 2 currency exchange prices from [poe.ninja](https://poe.ninja/poe2/economy), as one small file for the Hideout Warrior app. A job refreshes it every 30 minutes, so each copy of the app doesn't have to ask poe.ninja itself.

- The file: [`prices.json` on the branch `prices`](https://raw.githubusercontent.com/justin-capalbo/hideout-warrior-data/prices/prices.json)
- [`market.json`](https://raw.githubusercontent.com/justin-capalbo/hideout-warrior-data/prices/market.json) has the last 6 runs with item ids, volume and 7 day change.
- For a new league, change `league` in `config.json`.

This isn't affiliated with or endorsed by Grinding Gear Games or poe.ninja in any way.
