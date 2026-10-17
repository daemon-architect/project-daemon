# Observer latency correction

The deployed PHP observer changed only this gateway-state predicate:

```php
$protonGatewayHealthy = is_array($protonStatus) && in_array(($protonStatus['status'] ?? 'down'), ['none', 'delay'], true);
```

It retains the existing interface-up requirement, a successful source-bound tunnel probe, and a handshake age between zero and 180 seconds. It does not accept loss/down/unknown states or bypass the media guests’ own egress checks. Before/after live evidence: the selected endpoint had a latency-only warning and zero packet loss; the independent tunnel probe passed, then the observer reported reachable and both media safety gates permitted acquisition. No gateway thresholds or routing policy changed.
