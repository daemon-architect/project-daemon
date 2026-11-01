# Offline browser contracts

Use an already provisioned Python environment containing Playwright and an existing compatible Chromium. No production requests or operations are made. This helper does not install browsers or dependencies.

```sh
python3 tests/run_browser_contracts.py --chromium '<EXISTING_CHROMIUM_EXECUTABLE>'
```

Set the local runtime library/font environment if required by that browser installation. The two modules are imported as data URLs; HTTP is blocked. These fixture contracts are separate from real deployed UI receipts and isolated installation acceptance.
