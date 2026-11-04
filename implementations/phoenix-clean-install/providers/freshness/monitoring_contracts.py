"""Shared collector contracts for recovery and independent metrics consumers."""
TARGETS = [
    ('Host liveness', 'host-liveness-current.json', 'daemon-control-cycle', 600, []),
    ('functional', 'functional-health-current.json', 'daemon-functional-assurance', 360, []),
    ('restore_assurance', 'restore-assurance-current.json', 'phoenix-inventory', 180, []),
    ('hypervisor_updates', 'hypervisor-updates-current.json', 'daemon-hypervisor-update-observer', 900, []),
    ('witness', 'quorum01-current.json', 'daemon-quorum01-observer', 180, [('coverage_guard', 720)]),
    ('wazuh', 'infrastructure-security-current.json', 'phoenix-cerberus-observer', 180, [('endpoint_coverage', 180), ('coverage_health', 180), ('index_coverage', 600)]),
    ('delivery', 'coverage-remediation-current.json', 'daemon-coverage-receipts', 1200, []),
    ('network', 'feed-coverage-current.json', 'phoenix-feed-coverage', 720, []),
    ('deep', 'argus-deep-current.json', 'phoenix-argus-deep', 180, []),
    ('plex_usage', 'plex-usage-current.json', 'daemon-plex-usage', 180, []),
    ('plex_health', 'plex-current.json', 'daemon-plex-health', 420, []),
    ('media_health', 'media-automation-current.json', 'daemon-media-health', 420, []),
    ('media_pipeline', 'media-pipeline-current.json', 'daemon-media-pipeline-health', 420, []),
    ('inventory', 'inventory-current.json', 'phoenix-inventory', 240, []),
    ('network_paths', 'cerberus-current.json', 'phoenix-cerberus-observer', 180, []),
    ('storage', 'arrakis-current.json', 'phoenix-arrakis', 300, []),
    ('scanner', 'scanner-current.json', 'phoenix-scanner', 300, []),
    ('defense_checks', 'defense-health-current.json', 'daemon-defense-health', 900, []),
    ('automation', 'automation-current.json', 'daemon-autonomy-observer', 600, []),
    ('updates', 'internet-updates-current.json', 'daemon-internet-update-control', 1500, []),
    ('services', 'services-current.json', 'daemon-service-directory', 180, []),
]
SUPERVISION_NAME = "Watchdog supervision"
NAMES = frozenset([row[0] for row in TARGETS] + [SUPERVISION_NAME])
