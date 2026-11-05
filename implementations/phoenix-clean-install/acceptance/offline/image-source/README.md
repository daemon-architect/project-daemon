# Pinned Debian image source

The accepted cached image is the official **Debian 13 trixie genericcloud amd64 build 20261026-2643**, published at the immutable [dated image URL](https://cloud.debian.org/images/cloud/trixie/20261026-2643/debian-13-genericcloud-amd64-20261026-2643.qcow2). Its SHA512 matches the publisher's dated [SHA512SUMS](https://cloud.debian.org/images/cloud/trixie/20261026-2643/SHA512SUMS) and the image used in the isolated rebuild. [image-lock.json](image-lock.json) records the exact 341,114,880 bytes, image digest and checksum-document digest. The earlier floating latest URL remains historical provenance.

[verify_image.py](verify_image.py) performs a read-only local check. It rejects a floating/nonpublisher source profile, unexpected schema/type/size, symlink, unsafe parent/file metadata, changed/replaced input and wrong digest before invoking the native parser. `qemu-img info/check` must confirm a qcow2 image without an external backing file, encryption or reported corruption/leaks. Full parent checks remain mandatory in the CLI. Unit fixtures inject a bounded temporary parent checker; actual native acceptance used the unchanged full policy on the protected cache.

## Existing-cache check

Run as root on the prepared Proxmox host, from this directory:

```sh
sudo python3 -B verify_image.py --lock image-lock.json --image /var/lib/daemon/phoenix-clean-acceptance/debian-13-genericcloud-amd64.qcow2
```

Expected: verified_pinned_image, structure_check_passed=true, system_image_changed=false, zero network requests. The actual cached image passed, with a 3 GiB virtual base size. The factory imports a separate disk and expands it to 16 GiB; the accepted guest's ext4 root measured16,694,517,760bytes. Neither this verifier nor `qemu-img check` is invoked with repair options.

## New-cache transfer recipe

Prerequisites: an approved Debian/Proxmox validation host with current trusted TLS, curl, Python3 and qemu-img. These commands are new-cache inputs, not a claim that every host prerequisite has been bootstrapped from scratch. A fresh cache must also meet the environment's image-staging/malware policy before use. From this directory:

```sh
sudo install -d -m 0700 /var/lib/daemon/image-staging
sudo curl --fail --location --proto '=https' --proto-redir '=https' --tlsv1.2 --connect-timeout 10 --max-time 300 --max-filesize 341114880 --output /var/lib/daemon/image-staging/debian-13-genericcloud-amd64-20261026-2643.qcow2 'https://cloud.debian.org/images/cloud/trixie/20261026-2643/debian-13-genericcloud-amd64-20261026-2643.qcow2'
sudo chmod 0600 /var/lib/daemon/image-staging/debian-13-genericcloud-amd64-20261026-2643.qcow2
sudo python3 -B verify_image.py --lock image-lock.json --image /var/lib/daemon/image-staging/debian-13-genericcloud-amd64-20261026-2643.qcow2
```

Stop on a changed URL/profile/hash, unexpected byte count or any parser/check failure. Do not modify the pin to accept an unreviewed replacement. The dated acceptance checked existing bytes and official checksum metadata; it did not redownload the binary or exercise this transfer recipe. Placement into the factory cache is a separate approved step. Never overwrite an existing unknown cache image.

**MISSING: independent image-signature verification.** This receipt records pinned HTTPS/checksum/structure assurance. It sets independent_signature_verified=false and malware_scan_performed=false. No artifact was mounted, no new image was downloaded, and no antivirus scan or whole-image malware verdict is claimed. Keep those limits visible when selecting production images.

Run the thirteen trust-boundary cases from the repository root:

```sh
python3 -B -m unittest discover -s implementations/phoenix-clean-install/acceptance/offline/image-source -p 'test_*.py' -v
```

The helper changes no system files and needs no rollback. Remove only its owned staging file after an unsuccessful new-cache transfer; retain the original approved cache and dated receipts. The [offline factory](../README.md) supplies its separate image/package/assets/guard/lease prerequisites.
