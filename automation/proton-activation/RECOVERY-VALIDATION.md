# Guarded profile recovery validation

The deployed receiver matched the local source under test. The installed startup recovery hook was present, executable and invoked the expected fixed recovery command. No pending activation transactions were found.

Six isolated tests use temporary checkpoint files and mocked firewall operations. They verify pending restoration applies only wg4, completed states remain unchanged, startup recovery selects only pending transactions and is idempotent, settings/runtime failures retain pending status, and missing snapshots refuse mutation. The full relevant suite passes 28 tests.

The watchdog's configured 150-second sleep was asserted with simulated time. It acquires the transaction lock before rollback, so 150 seconds is the initial wait, not a guaranteed maximum restoration deadline while another process holds that lock. The tests do not exercise a real 150-second child process or a live reboot. No production switch, reboot, shutdown or recovery command was executed. Live failure/reboot acceptance remains a separate maintenance validation; do not report it as completed from these tests.
