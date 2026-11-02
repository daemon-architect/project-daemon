"""Recognize only a fresh native fail-closed VPN gate, never an arbitrary stop."""
def guard_blocks_torrent(value,now,active_state):
 return (active_state=='inactive' and value.get('permitted') is False and isinstance(value.get('observed_at'),(int,float)) and 0<=now-value['observed_at']<=60 and 'qbittorrent-nox@media-download.service' in value.get('units',[]))
