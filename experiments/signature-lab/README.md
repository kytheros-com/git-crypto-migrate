# Signature interoperability lab

Advisory experiments at deaa169. See the [findings and decision table](../../docs/amendment-5-signature-investigation.md). Only synthetic bare Git objects are signed. There is no operation on project history. Use a disposable offline Linux environment with the [recorded builds](bindings.json). Run in this directory with Python assertions enabled.

## Check the supplied public evidence

```sh
sha256sum -c SHA256SUMS
python3 -B bindings.py | diff -u bindings.json -
python3 -B audit.py
python3 -B controls.py
```

The checksum file detects differences from this snapshot. It conveys no authority. Inspect the code and verify provenance before execution. Replay requires the recorded executables, shared libraries, Node headers, OpenSSL headers and compiler. No package installation, network, test secret, personal trust database or signing service is required. The tests clear inherited environment settings for child processes, use an empty home under /tmp and invoke known programs from the system path. Git has no system/global config or templates. Temporary repositories have no remotes or checkout. Public verification uses fixed lab keys. An isolated gpg-agent may be started by Git's gpgsm backend. If the environment forbids local sockets this can change its diagnostics. Never forward an agent.

* [probe.py](probe.py) records [raw cases](evidence/) with version probes, paths, executable SHA-256 values, status, stdout and stderr. Data bytes are standard padded Base64. For native signing the temporary forwarding script copies the provider input and armor unchanged. SSH receives a file. GnuPG receives stdin. The independent CMS cases use provider DER with the Git SIGNED MESSAGE wrapper. ML-DSA logs begin with a failed no-attributes attempt followed by the successful signed-attributes operation, certificate import and Git verification. `public` is an SSH public line, exported OpenPGP certificate or X.509 DER. No secret exports. Each case records the original object and its packed read after pruning the loose copy. Grammar rows are [type, payload, OID, fsck log] in probe order.
* [audit.py](audit.py) has its own framing, header, extraction, encoding, packet and TLV checks. It never imports the generator. It derives the empty-tree ID and expected payload from constants. It compares the native input, calculates the scheme input, checks the recorded Git status and invokes providers on reconstructed evidence, changed content and changed signatures. [Replay](replay.json) groups results by filename then case order. The field `provider_input` contains the SSHSIG signing buffer, OpenPGP v4 hash input or CMS signature input. For Git's provider boundary see `payload`. Each `signature` contains the scheme bytes measured in the report. The checks record provider output and command labels. For the OpenPGP two-packet test the input is two identical decoded packets concatenated. The no-LF test removes exactly one byte. The independent certificate checks pin a time within the certificate lifetime and a separate 2100 expiry control. A system-clock change may affect native Git results.
* [controls.py](controls.py) rebuilds temporary repositories from the public data. [Controls](controls.json) index Git results by original OID. Baseline here starts with fresh trust state. Each variation resets to the same bytes. Alternate replaces only the key, dual adds the other key with the same signature, duplicate repeats the native block. Tag variations remove LF, remove nine bytes, append garbage plus LF, append the same envelope, or change both OpenPGP labels. No transformed input is claimed to be a new signature. Synthetic size probes use repeated X bytes. The captured streams and exact byte counts permit independent inspection.
* [provider.c](provider.c) and [nodecms.py](nodecms.py) call the existing OpenSSL APIs exported by the pinned Node executable. This adapter uses system 3.0 headers for common functions and no link to system libcrypto. It compiles inside each temporary directory. Node loads only this local adapter. Keys exist inside a single generating process. The verifier checks the supplied self-signature and restricts CMS verification to the supplied public certificate. The adapter does no certificate path authorization. No cryptographic or composite primitive is implemented here. The same provider underlies generation and verification of ML-DSA.
* The default replay compares evidence digests, decoded facts, measurements, check names, commands and statuses. Check raw transcript integrity with SHA256SUMS separately. Provider diagnostics may contain volatile process values and temporary paths. Never replay command strings from the JSON. The finite fixture decoders and post-capture size checks are unsuitable for hostile repositories.

## Regenerate separately

Copy just the source files into an empty directory. Use a host where a fresh GnuPG agent can bind local sockets. The commands below create unprotected disposable keys inside private temporary directories. Use ephemeral storage and disable core dumps. Only public files belong in evidence. Run to completion so the temporary homes and agents are cleaned up. No existing GNUPGHOME, Git identity or SSH key is needed.

```sh
umask 077
ulimit -c 0
mkdir evidence
python3 -B probe.py --family grammar evidence/grammar.json
python3 -B probe.py --family ssh evidence/ssh.json rsa:2048 dsa ecdsa:256 ecdsa:384 ecdsa:521 ed25519
python3 -B probe.py --family openpgp evidence/pgp.json rsa2048 dsa2048 nistp384 ed25519
python3 -B probe.py --family x509 evidence/sm.json rsa2048
python3 -B probe.py --family cms evidence/cms.json rsa:2048
python3 -B probe.py --family cms evidence/curves.json p384 dsa2048
python3 -B probe.py --family cms evidence/pq.json ML-DSA-44 ML-DSA-65 ML-DSA-87
python3 -B bindings.py > bindings.json
python3 -B audit.py --save
python3 -B controls.py --save
```

The generator refuses to overwrite an evidence group. The two --save commands replace derived results in the copy. Expect different keys, serials, signing times, temporary paths, signature lengths and object IDs. Compare relationships, outcomes and measured ranges. For a separate future SSH provider probe use `--bin /absolute/isolated/bin --family ssh` with an output outside this corpus and the provider's key type. The current auditor deliberately fixes the tested programs, case count and historical profiles. A new provider needs its own independently checked semantics, identifiers, component binding and negative tests.
