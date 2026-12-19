# Git Crypto Migrate

**Status.** This project is under active development and is not yet suitable for production cryptographic migrations.

Git Crypto Migrate is a planned Python utility for converting Git object formats and replacing commit and annotated tag signatures while preserving repository structure, file contents, and historical provenance. It constructs a separate destination repository and provides independent verification of the transformation.

The planned core requires complete physical accounting, files-based references and a nonempty scope of conforming objects under the declared SHA-1 and SHA-256 migration profiles. An empty source stops without migration. A repository with only unreachable objects can migrate through explicit roots. It preserves blob bytes and native object relationships. Preserved content can lose functionality when it refers to source identifiers, repository locations, or external resources. Review the signed manifest and diagnostic reports for coverage, limitations, and possible follow-up.

Execution requires digitally signed authorization of the exact validated plan. Completion requires independent construction verification against the original source and entire new destination, then public verification of the final attestation and protected delivery of the canonical report and all three detached signatures. Later independent verification can evaluate the current selected destination snapshot or reconstruct the authenticated historical snapshot when the original source and required original evidence remain available. With the actual destination, that report, the three signatures and verifier trust configuration, later users can [authenticate repository state](docs/design-requirements.md#dr-053) without the source. Historical-state authentication (default) checks all migrated objects against the original references. Exact-state authentication also requires the entire current logical population, references and HEAD to match. Only a completed [VERIFIED result](docs/verification-requirements.md#positive-completion) establishes the declared transformation for the evaluated inputs. An interrupted attempt or an old report cannot establish current success. Utility qualification, execution assurance, and functional equivalence are outside that result. Publication and semantic remediation are separate operator-controlled operations. Gitlink translation is deferred. The initial design admits structural preservation of Git notes, with possible loss of functional associations.

The migration authority accepts a contemporary baseline without establishing retroactive historical authenticity. Retain the original repository and public evidence for future historical signature checks.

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
