# Interoperability experiments

[Git object storage and retrieval](git-experiments/) explores what a particular
executable does with independently specified inputs. A discrepancy calls for
review of the contract, fixture and environment. A passing run establishes
only the recorded observations.

The [assurance categories](../docs/verification-requirements.md) and
[runtime requirements](../docs/runtime-capability-requirements.md) give
different jobs to four other activities.

- Formal implementation qualification evaluates a specific utility version
  and configuration through review, broader fixtures and adversarial testing.
- Mandatory runtime capability tests gate each applicable stage on documented
  support and bounded probes of the actual dependency and environment.
- Per-operation verification checks each real action, such as reading back
  each written object and comparing its physical bytes.
- Independent transformation verification reconstructs the required evidence
  for one migration from repositories, artifacts and policies, without trusting
  the migration implementation or needing signing access.

Exploration can inform all four activities. Its results satisfy none of those
obligations by themselves.
