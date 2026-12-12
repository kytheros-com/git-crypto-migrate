# Object storage observations

Keep one UTF-8 JSON document per actual run, including useful failures.
Choose an operator-controlled name like
`ubuntu-24.04.5-dev-vm-x86_64-git-2.43.0.json`. Append `-run02`, `-run03`
and so on for repeats. A provisional machine/run name can be renamed after
checking the recorded version. Preserve the bytes and review paths and
diagnostics before sharing. Compare program digests before comparing builds.
No result is authenticated or intended to implement AF-025.

## object-storage-v1

Keys are sorted lexically, arrays retain execution order, indentation is two
spaces and the file ends with LF. Byte strings and SHA-512 digests use
lowercase hex. Lengths count bytes. Times are ISO 8601 UTC.

- The root contains start and completion times, system, release, architecture
  (`machine`), optional Linux distribution, Python implementation and version,
  program SHA-512, resolved Git path, initial and final executable SHA-512,
  version and optional build output, reference manuals, environment, limits,
  limitations, metadata tests, formats and aggregate outcome. Substitute the
  temporary root for `<root>` and add `repository_environment` for repository
  calls. Initialization stdout hashes include the actual transient path.
- Each format records requested and observed names, missing ID when reached,
  tests and outcome. Test IDs are local to their enclosing section.
  `references` identifies the experimental requirements. Synthetic tests
  record the input hex, expected fixture name and parser rejection.
- Subprocess tests include full argv, expected and observed status, stdout
  length and SHA-512, stderr length and any diagnostic text. Null expected
  status allows any normal exit. Other null values indicate unavailable
  observations. Failed captures may describe partial streams or a killed
  child. Missing later tests were never reached. See the enclosing diagnostic
  or first failed test. FAIL indicates a mismatch, UNAVAILABLE indicates
  inability to evaluate, and PASS requires all mandatory checks in scope.
  Optional build metadata can be UNAVAILABLE. An unsupported option can
  appear as FAIL if Git's diagnostic is unrecognized.
- For each `write/NAME`, decode `payload_hex` and recompute the ID using
  [the fixture recipe](../). Compare with `expected_id` and `observed_id`.
  The reference test lists the empty and binary answers in that order.
- For each batch concatenate records in `requests` order, preserving repeats.
  Encode ASCII expected ID, space, kind, space, decimal length, LF, payload
  bytes and LF. For `missing` use only ASCII missing ID, space, `missing`
  and LF. Compare `expected_length` and `expected_sha512` with
  `stdout_length` and `stdout_sha512`. The `exact` flag records direct
  byte equality. Negative batches also store both complete streams in hex.
