"""Describe actual backup proof without promoting old archives to new coverage."""
def backup_status(receipt,current):
    if not current:return 'unknown','No current backup receipt. Inspect the native job and schedule before assuming protection.'
    if receipt.get('success') is False:return 'failed','The latest native configuration backup failed. Prior retained copies are separate historical evidence.'
    flags=['success','encrypted','decryption_verified','archive_integrity_verified']
    if not all(receipt.get(k) is True for k in flags):return 'unknown','Encrypted archive, decryption and integrity proof are incomplete.'
    if receipt.get('coverage_schema')!='daemon.hypervisor-config-coverage.v3' or receipt.get('fixed_readers_verified') is not True or receipt.get('current_input_coverage_verified') is not True or not all(receipt.get(k) is True for k in ['network_includes_verified','shared_modules_verified']):
        return 'unknown','A prior archive passed integrity checks; current network, automation and fixed inventory-reader coverage is not verified.'
    if not isinstance(receipt.get('unit_dropin_directories_verified'),int) or isinstance(receipt.get('unit_dropin_directories_verified'),bool) or receipt['unit_dropin_directories_verified']<0:
        return 'unknown','Service drop-in coverage is not recorded.'
    return 'verified','Encrypted archive, decryption, network includes, shared automation modules, fixed inventory readers and declared service drop-ins verified. Five copies retained; an actual system restore has not been tested.'
