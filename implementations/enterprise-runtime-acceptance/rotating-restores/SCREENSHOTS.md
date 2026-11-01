# Isolated restore evidence in Phoenix

These are genuine captures of the deployed Phoenix interface on 31 October 2026 Eastern, after the four real backup-copy acceptance tests and graceful cleanup. The route is `#operations`, Jobs & recovery. They are dated evidence, not a live status feed.

| Capture | View | Evidence |
| --- | --- | --- |
| [Desktop](images/restore-four-profile-desktop.png) | 1440-pixel browser viewport; cropped to the actual panel | CTRL/Phoenix, LOG, Wazuh and MON each have dated accepted results. The observed native schedule and independent guard are verified. |
| [Mobile layout](images/restore-four-profile-mobile.png) | 390-pixel responsive browser viewport; cropped to the actual panel | The same four results and automation schedule remain readable without horizontal overflow. This is a responsive browser test, not a claim of testing Safari on a physical phone. |

Read-only UI verification also opened Wazuh's evidence drawer, confirmed the protected serial scope and retained original predicate failure were visible, then closed the drawer with Escape. No operational control was executed. Browser automation used its existing trust override; native application acceptance separately verified TLS against the installed CA.

[Native acceptance and UI checks](verification-20261031.json) include timestamps, application checks, copy isolation and cleanup. The four restored applications were tested locally without a NIC; upstream network delivery, historical NAS-data recovery and clean installation are separate acceptance boundaries.
