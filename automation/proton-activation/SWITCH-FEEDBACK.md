# Profile switching feedback

The deployed location page presents queued, media hold, switch/verification, completed, rollback and failed states. Pending local requests remain visible through polling until an action receipt arrives. Unavailable status is marked unconfirmed. Saved profiles identify the last successful activation instead of falsely claiming every profile is inactive. This is action history, not an independent live peer assertion.

The original profile display label was matched to its retained source configuration filename internally; protected profile contents remain unexported. Deployment retained a root-only rollback checkpoint and changed no tunnel settings or services.

Verification: live authenticated page at desktop and mobile widths; simulated activation request intercepted in browser; queued status survived refresh; switching, rollback, failure and completion rendering checked; zero JavaScript errors. No real VPN activation occurred during tests.
