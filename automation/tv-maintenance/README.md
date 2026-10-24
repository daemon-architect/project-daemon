# Android TV responsiveness maintenance

## Current state: recovery verified; performance issue unresolved

The owner confirmed that the home screen, remote arrows and volume controls work again. Android boot, home foreground, all 13 original package enabled states and the three original animation settings were verified after connectivity returned. The broad optimization worker remains suspended. Spotify is installed and enabled, but its sustained streaming stability is unverified.

The owner clarified that opening or using streaming apps is slow. Subsequent targeted trials did not establish a fix: disabling home video/audio previews increased measured delayed frames from 26.96% to 36.98%, so both preview toggles were restored. Restarting only the launcher produced no material improvement. Full Plex compilation changed the median first-window launch from 1110 ms to 1137 ms across three launches per condition, so its original speed-profile compilation mode was restored. No application data or logins were cleared.

These navigation samples used injected keys and are not controlled user-experience benchmarks; first-window timing excludes content loading. An earlier high CPU report was historical: a fresh sample was 3.1%. Wi-Fi reported -56 dBm and an 866 Mbps link; these link metrics do not establish end-to-end throughput. Android reported normal memory pressure. A subsequent short sample remained on the home screen, with 1.6–8.3% CPU use, and did not capture the reported slow app action. Diagnosis remains open pending reproduction; there is no accepted performance fix.

## Historical optimization and recovery record

Deployed and checked on 23 October 2026 on an owner-authorized Sony Android TV 8.0 device with about 1.5 GiB RAM. The owner selected Plex and YouTube as the streaming apps to preserve. No application data was erased and no packages were uninstalled.

## Suspended following a reported lockup

The owner reported that Spotify and the TV froze after Spotify was restored. The cause is not established. The optimization worker is now blocked from running pending diagnosis. Earlier successful launch checks did not establish stable playback.

Recovery found ADB shell access working but app stop, HOME and Android service commands timing out. All 13 original package-state restore commands returned success, but readback is pending; original animation-setting restoration timed out. A normal reboot was accepted. Network services had not returned at the last check. The owner performed a power reset and reported seeing the Android startup logo; completed boot and functional recovery remain unverified.

A bounded pre-reboot event sample contained one low-memory marker and no ANR or crash marker. This is not proof of the cause. No application data was cleared, no factory reset was performed, and the original configuration checkpoint remains local. Further tuning is suspended until recovery and sustained playback are verified.

## Historical Spotify clarification

The owner clarified that Spotify streaming is required. Spotify is now a protected package in the worker and must remain enabled alongside Plex and YouTube. The original 13-package deployment and measurements below are historical; the intended disabled set at that stage was the remaining 12 packages. No new memory or startup improvement is inferred from the earlier measurements after this correction.

## Original applied changes

Disabled 13 optional packages for Android user 0: Spotify, ESPN, Hulu, Disney+, Netflix, two Amazon video packages, Vudu, Crackle, Google video, retired Google Play Music, Samba TV and Sony Select. Twelve had boot receivers. Their enabled states were captured before changes. Package inspection found no shared-user or declared shared-library dependency in these candidates; functional verification remains necessary for vendor integrations.

Set window, transition and animator duration scales to 0.5. Preserved the existing launcher and recommendation infrastructure, Google services and Play Store, Cast receiver, Bluetooth, remote services, keyboard, HDMI and tuner packages. Protected package enabled states were checked against the baseline. This is not a functional test of every HDMI, tuner or casting path.

## Measured verification

Eight candidate processes were present before the change; none remained in the immediate post-change process sample. Free memory rose from 101404 to 112836 KiB; cached memory rose from 208268 to 290096 KiB. Their combined increase was about 91 MiB. This sum is not Android's available-memory metric and is not proof of sustained speed improvement. Process RSS includes shared pages and must not be summed as reclaimed physical RAM.

Short CPU samples were 2.46% before and 3.66% after; they do not demonstrate a CPU improvement. Plex and YouTube launched successfully, reporting 2512 ms and 3675 ms respectively. These are single post-change observations, not before/after startup benchmarks. The existing home launcher still resolves. User-perceived navigation and audiovisual playback, reboot persistence, HDMI and casting remain unverified.

Earlier cache-only maintenance reclaimed 908600 KiB (about 887 MiB), leaving about 4.98 GiB free. That cache operation is separate from the optimization worker.

## Operation and rollback

The implementation is an explicitly invoked worker, not a scheduled debloater. It requires an already paired ADB client and reads a JSON object containing the private device address from standard input. Never include real addresses, ADB keys or authorization material in published artifacts. Run only after reviewing the package list for the specific device and obtaining owner authorization; it changes the visible app list and launches Plex and YouTube for checks.

The worker refuses to proceed if it observes active playback, saves original package/settings states and a device-shell rollback script in a protected local checkpoint directory, and attempts rollback on verification failure. Disabling preserves package data; re-enabling restores availability. Restore each package to its recorded enabled state, and restore original animation values (deleting overrides that were originally absent). The generated rollback script is intended to run through the same authenticated ADB device connection. Do not substitute blanket enable commands for recorded default states.

No background-process limit, low-memory-killer, swap, thermal, DRM, codec, firmware or automatic-update policy was changed. Temporary debugging remains enabled for owner acceptance testing and should be disabled on completion. Native settings, current-state records and the existing maintenance task were reconciled locally; historical records and credentials remain inside the lab.

Validation: worker syntax compiled, deployed state assertions passed, protected states were unchanged, both app launches returned success, and the home launcher resolved. Source and this verification receipt were manually reviewed for outbound publication. No screenshots or raw logs are included.
