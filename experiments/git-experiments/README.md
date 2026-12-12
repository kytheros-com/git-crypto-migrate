# Native object storage and retrieval

Run from the project root with Python 3.9+ on Linux or macOS and a trusted
Git executable. No installation or source repository is needed.

```sh
python3 experiments/git-experiments/object_storage.py --help
python3 experiments/git-experiments/object_storage.py --output experiments/git-experiments/results/macbook-run01.json
```

Optionally append `--git /absolute/path/to/git`. Choose a fresh filename in
an existing directory. Exit 0 means all required observations passed, 1
means failure or unavailable required evidence, and 2 indicates CLI or
output-file error. Inspect stderr and the [JSON report](results/) for details.
Build details are optional. A failure stops dependent checks for that format.
Both formats are attempted independently when Git is available.

## Scope and contracts

At baseline `e40b30b17b670bcabcbda32fd88a7b6efe88a5394bebd4d2bca05c0b72666a28`,
see [RC-001–005 and RC-007](../../docs/runtime-capability-requirements.md),
[OC-001, OC-004–008 and OCV-001](../../docs/git-object-codecs.md),
[DR-002 and DR-028](../../docs/design-requirements.md) and
[VR-023](../../docs/verification-requirements.md).

The reference manuals are the upstream Git **v2.43.0** sources and the
development VM's installed Git 2.43.0 manual pages. Review the corresponding
manuals for each additional build before drawing compatibility conclusions.
The program does not select commands by version or fall back to alternatives.

- RCT-001 uses [git-init](https://github.com/git/git/blob/v2.43.0/Documentation/git-init.txt)
  for bare initialization, template selection and explicit object format.
  Command-local `-c init.defaultBranch=main` avoids default-branch hints.
  Check the C-locale success line, absence of hooks and info directories,
  [git-rev-parse](https://github.com/git/git/blob/v2.43.0/Documentation/git-rev-parse.txt)
  storage format (default for `--show-object-format`) and bare flag.
  Require empty stdout from `cat-file --batch-all-objects --batch-check`.
  This samples only the initial empty state.
- RCT-002 uses [git-hash-object](https://github.com/git/git/blob/v2.43.0/Documentation/git-hash-object.txt)
  with `-w --stdin --literally -t TYPE`. Standard input without a path
  implies no filters. Literal mode permits unvalidated data. Only the fixed
  canonical fixtures below are supplied. Check the full lowercase ID plus
  exactly one LF, then immediately read the object back with a one-ID batch.
- RCT-003 uses [git-cat-file](https://github.com/git/git/blob/v2.43.0/Documentation/git-cat-file.txt)
  (BATCH OUTPUT) for default records and missing responses. Send full IDs
  with LF. Compare the complete output and independently parse each record
  using the declared byte count. Require exact identity, type, canonical
  decimal size, contents, separate LF and final exhaustion.

The manuals do not fully specify empty-string template suppression, the
initialization message, exact hash and format line terminators or missing
batch process status. These checks record local behavior. The hash-object
synopsis also shows file operands even though the stdin option describes
reading in place of a file. We exercise stdin alone. A difference warrants
review even when the documented contract may still hold.

## Independent fixtures

Before writing, hash ASCII type, space, decimal byte count, NUL and payload
with hashlib for the requested format. Require 40 or 64 lowercase hex digits,
distinct IDs and both published OCV-001 answers. Use these calculated IDs
throughout, including in every request.

1. In order, blobs contain empty bytes, hex `00ff0d0a`, bytes 0 through 255
   ascending, ASCII `hello` and ASCII `hello` plus LF.
2. The tree contains ASCII `100644 binary.dat`, NUL and the binary blob's
   complete raw ID (20 or 32 bytes).
3. The root commit and annotated tag use the following ASCII templates.
   Replace angle-bracketed ID placeholders with full lowercase hex. Keep
   the identity addresses literal. Every line ends in LF, including the last.

```text
tree <tree-id>
author Experiment Author <author@example.invalid> 1700000000 +0000
committer Experiment Committer <committer@example.invalid> 1700000000 +0000

Experimental root commit
```

```text
object <commit-id>
type commit
tag experimental-tag
tagger Experiment Tagger <tagger@example.invalid> 1700000000 +0000

Experimental annotated tag
```

Request all eight in construction order, then in reverse followed by another
all-byte blob. Expect 1100 and 1407 bytes for SHA-1, 1352 and 1683 for SHA-256.
The missing ID is all digit ones, checked against every fixture. Expect only
the ID, space, `missing` and LF. Repeat between empty and binary blobs.
Accept any normal exit for these two batches with exact bytes and no stderr.
All other Git operations expect status zero and empty stderr.

Synthetic parser tests mutate the binary response to check information line,
ID, type, invalid and excessive size, truncation, delimiter, trailing data
and changed payload. Each must raise a parsing error. Git never receives these
mutations.

## Isolation and limits

Resolve Git once via the operator's path or PATH. No parent environment
variables are copied to Git. Use only the following settings.

- HOME and TMPDIR point at a private temporary root. GIT_CEILING_DIRECTORIES
  limits upward discovery. Metadata runs in its own child directory.
  Each repository uses another new child as cwd and GIT_DIR set to dot.
- LC_ALL=C fixes message locale. GIT_CONFIG_NOSYSTEM=1 and GIT_CONFIG_GLOBAL
  set to the null device exclude system and global settings.
  GIT_ATTR_NOSYSTEM=1 excludes system attributes.
- GIT_NO_REPLACE_OBJECTS=1 disables replacement. GIT_TERMINAL_PROMPT=0 and
  empty GIT_ALLOW_PROTOCOL suppress prompts and transport. No inherited
  configuration injections, alternates, namespaces, agent sockets, signing
  settings or credential helpers are passed. Use explicit `--template=`.
  No external hooks, signing, named ref operations or remote commands are needed.

Each direct process uses shell-free argv, binary temporary stdin, a 10-second
deadline for output and exit, and selector reads capped at 16,384 bytes per
stream plus one overflow detection byte. Information lines are read up to
128 bytes. Check size against the fixture before reading payload bytes.
Kill a still-running direct child on errors and clean up temporary state on
ordinary exit. Process creation, reaping, descendants, filesystem use and
system resources have no hard sandbox bounds. This assumes a trusted local
installation and OS. Endpoint SHA-512 checks cannot detect every replacement,
launcher target or dynamic dependency change.

No OS sandbox, implementation qualification, stage gate or migration result
is established. No RCT-005 inventory qualification, RCT-010–012 isolation
or fault qualification, historical irregularities, shallow history, packed
or delta forms, grafts, replacement refs, ref discovery or signatures are
tested. SHA-1 is used solely for interoperability.
