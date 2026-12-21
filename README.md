# Git Crypto Migrate

**Status.** This project is under active development and is not yet suitable for production cryptographic migrations.

Git Crypto Migrate is a planned Python utility for converting Git object formats and replacing commit and annotated tag signatures while preserving repository structure, file contents, and historical provenance. It constructs a separate destination repository and provides independent verification of the transformation.

The planned core requires complete physical accounting, files-based references and a nonempty scope of conforming objects under the declared SHA-1 and SHA-256 migration profiles. An empty source stops without migration. A repository with only unreachable objects can migrate through explicit roots. It preserves blob bytes and native object relationships. Preserved content can lose functionality when it refers to source identifiers, repository locations, or external resources. Review the signed manifest and diagnostic reports for coverage, limitations, and possible follow-up.

Execution requires digitally signed authorization of the exact validated plan. Completion requires independent construction verification against the original source and entire new destination, then public verification of the final attestation and protected delivery of the canonical report and all three detached signatures. Later independent verification can evaluate the current selected destination snapshot or reconstruct the authenticated historical snapshot when the original source and required original evidence remain available. With the actual destination, that report, the three signatures and verifier trust configuration, later users can [authenticate repository state](docs/design-requirements.md#dr-053) without the source. Historical-state authentication (default) checks all migrated objects against the original references. Exact-state authentication also requires the entire current logical population, references and HEAD to match. Only a completed [VERIFIED result](docs/verification-requirements.md#positive-completion) establishes the declared transformation for the evaluated inputs. An interrupted attempt or an old report cannot establish current success. Utility qualification, execution assurance, and functional equivalence are outside that result. Publication and semantic remediation are separate operator-controlled operations. Gitlink translation is deferred. The initial design admits structural preservation of Git notes, with possible loss of functional associations.

The migration authority accepts a contemporary baseline without establishing retroactive historical authenticity. Retain the original repository and public evidence for future historical signature checks.

## Preparing a migration

Use a dedicated, tightly controlled Linux x86-64 VM where practical. A VM helps restrict access and keep other writers away from the source. Physical Linux x86-64 hosts remain eligible. Keep an independently protected original repository including unreachable objects and administrative evidence. A clone can lose these. Stop writers, maintenance and synchronization from ingestion through the publicly checked signed assertion or termination. Keep the destination exclusive. Control the host, network, evidence, accounts, signing credentials and trust inputs. Give verification only public evidence and no signing access.

The utility relies on a trustworthy environment and correctly operating qualified dependencies. A deliberately malicious repository could exploit an unknown flaw in Git, a provider, Python or the OS despite defensive controls. The initial release accepts this residual risk. It supplies no comprehensive sandbox or proof that every attempted access was detected. Even an isolated VM cannot establish transformation correctness after compromise. The verifier itself may be compromised. Keep containment separate from independent verification.

## Revising a plan

VALIDATE reads the submitted plan and collections without changing them. It checks your decisions and reports problems separately. Review the cause, evidence and suggested next steps. If evidence is missing or an operation failed, address that condition before retrying. To change a choice or scope, explicitly request a PLAN revision or use the supported editing workflow, regenerate affected evidence through PLAN and resubmit the new revision. Never carry forward an earlier VALID result or approval after a bound change. A suggestion grants no authority. Require fresh validation and signed authorization before execution.

## Reviewing semantic references

The [sixth amendment](docs/requirements-amendment-6.md) specifies review of original commit and tag messages. Choose the minimum prefix length before review (7 by default, up to 40 for SHA-1 or 64 for SHA-256). Raising it can hide short references. Review ambiguous matches, bare decimal abbreviations and bare IDs with nearby SHA text individually or in bulk. The [proximity warning](docs/requirements-amendment-6-follow-up.md) includes SHA inside words up to seven bytes away on either side. A malformed qualification such as `SHA1: a12b34c` can leave an incorrect algorithm name if you translate only the digits. Review every applicable reason and explicitly preserve or translate each flagged occurrence before approval. Check the original line and complete candidates. A unique prefix can still be a number or an ordinary word. Preserve any occurrence you do not want translated. Review dependency cycles and revalidate the revised plan before approval.

Translations use full lowercase destination IDs, with the destination algorithm for qualified expressions. A malformed prefix may remain beside a translated bare ID. Blobs are never edited. Findings identify the original blob and byte ranges, even for shared or pathless objects. Only complete NUL-free UTF-8 blobs are scanned. The [LFS subset](docs/git-object-codecs.md#git-lfs-pointer-subset) excludes recognized external content IDs. No content is fetched. No findings does not guarantee that references still work.

Archive the original repository, artifacts, signatures and relevant public verification material securely. Source-dependent review and remediation need the original and applicable evidence. Later repository authentication alone cannot repeat those checks.

## Implementation design

[Software architecture, Part I](docs/software-architecture.md) explains how construction and assurance independently derive evidence, which primitives they share and when a caller may rely on a result.

[Software architecture, Part II](docs/software-architecture-part-2.md) defines package and authority boundaries, typing and diagnostic contracts, and reviews how archived evidence could identify a diagnostic catalog.

[Software architecture, Part III](docs/software-architecture-part-3.md) describes resource accounting, storage ownership, cleanup and restart after failure. It also records the v1 diagnostic catalog decision.

[Software architecture, Part IV](docs/software-architecture-part-4.md) sets development and qualification gates and proposes an assurance-first implementation roadmap.

[Offline development environment](docs/development.md) describes the reviewed wheel snapshot and local reconstruction procedure.

## Specifications

- [Amendment 7 — execution assurance and read-only validation](docs/requirements-amendment-7.md)
- [Implementation and release gates](docs/design-requirements.md#implementation-and-release-gates). Deterministic core development may begin after amendment review. Production use remains gated.
- [Sixth amendment follow-up and SHA review vectors](docs/requirements-amendment-6-follow-up.md)
- [Sixth amendment and semantic vectors](docs/requirements-amendment-6.md)
- [Fifth amendment, closed object grammar and specification vectors](docs/requirements-amendment-5.md)
- [Fourth amendment follow-up and authentication vectors](docs/requirements-amendment-4-follow-up.md)
- [Fourth requirements amendment and vectors](docs/requirements-amendment-4.md)
- [Third requirements amendment and change ledger](docs/requirements-amendment-3.md)
- [Second requirements amendment and change ledger](docs/requirements-amendment-2.md)
- [First requirements amendment and change ledger](docs/requirements-amendment-1.md)
- [Design requirements](docs/design-requirements.md)
- [Initial platform and dependencies](docs/platform-requirements.md)
- [Mathematical model](docs/mathematical-model.md)
- [Artifact formats](docs/artifact-formats.md)
- [Git object codecs and named references](docs/git-object-codecs.md)
- [Runtime capability requirements](docs/runtime-capability-requirements.md)
- [Verification requirements](docs/verification-requirements.md)
- [Verifier soundness review and resource decisions](docs/verifier-soundness-review.md)
- [Interoperability experiments](experiments/)

## License

Git Crypto Migrate is licensed under the [Apache License, Version 2.0](LICENSE).
