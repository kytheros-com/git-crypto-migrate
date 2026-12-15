"""RCT-012 corrective model for completed blob lookups. No process execution."""
import hashlib
import re


def classify(fmt, requests, expected, raw, required, *, status, stderr, observed):
    """Use a complete independently validated ID-to-body census, or None if unavailable.

    Requests are ordered full IDs as bytes. Status is the decoded exit code.
    The caller must handle isolation, resource and cleanup failures separately.
    """
    width = {"sha1": 40, "sha256": 64}[fmt]
    keys = tuple(requests)
    if any(not re.fullmatch(rb"[0-9a-f]{%d}" % width, key) for key in keys):
        return "invalid"
    if status is not None and status != 0:
        return "execution"
    if status is None or observed is not True or stderr != b"" or expected is None:
        return "indeterminate"

    negative = disagreement = False
    for key in keys:
        header, lf, raw = raw.partition(b"\n")
        if not lf:
            return "protocol"
        ident = key.decode("ascii")
        if header == key+b" missing":
            negative = True
            disagreement |= required or ident in expected
            continue  # A later framing failure invalidates the entire observation.
        body = expected.get(ident)
        if body is None or header != key+b" blob %d" % len(body):
            return "protocol"
        if not raw.startswith(body+b"\n"):
            return "protocol"
        frame = b"blob %d\0" % len(body) + body
        if hashlib.new(fmt, frame).hexdigest() != ident:
            return "protocol"
        raw = raw[len(body)+1:]
    if raw:
        return "protocol"
    if disagreement:
        return "disagreement"
    return "negative" if negative else "complete"
