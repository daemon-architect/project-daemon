# Phoenix R54 — shared management path

The management-access row is now visible in All, Enterprise, Range, Sandbox and DMZ scopes. It is a shared operator dependency; showing it does not place management systems in those networks or change access policy.

The existing collector timer runs every 30 seconds with two seconds of timer accuracy. Its management listener probes refresh when their prior observations exceed 120 seconds. The UI therefore displays an estimated next result with a 152-second window, including the next collector tick. Scheduling and probe duration may delay results; expected time is not proof a check ran. Evidence still expires after the existing 180-second limit.

The row names the actual evidence scope: CTRL-originated listener checks. A successful listener check does not verify the user's complete Mac/Wi-Fi/WG1 route. No Mac changes, network changes or new probes were made.

`build.py` applies guarded edits to local R53 environment, command and index snapshots. `deploy.py` checks their hashes, preserves the previous release target and metadata, and deploys immutable R54 assets. Restore the checkpoint metadata and previous frontend symlink to roll back. Raw source snapshots remain local. Preview and live browser receipts verify the row exists in all five scope outputs, timing is displayed and the UI parses without JavaScript errors. Existing separate page, collector and source-evidence timers are retained.
