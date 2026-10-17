# Proton location matching

This pure module parses location hints from provider-style profile comments and matches metadata to a runtime peer fingerprint. It returns unknown for missing peers, unmatched profiles and conflicting hints. Four offline tests cover country/state labels, secure-core formatting, changed peers and ambiguous metadata.

```sh
python3 -m unittest discover -s automation/proton-location -p 'test_*.py'
```

The deployed collector uses this logic for the primary Proton hop. It describes profile-provided location information; it is not independent geolocation or cryptographic proof of provider ownership. An arbitrary manual peer change requires a matching known profile; otherwise the location remains unverified. No production profiles, addresses, keys or peer fingerprints are included here.

Phoenix now also exposes guarded profile activation and a saved return profile. See [activation implementation and verification limits](../proton-activation/README.md). The control, live switching and guard-triggered rollback have now been verified. Timed watchdog and reboot recovery remain untested.
