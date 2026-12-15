"""Offline record-level RCT-012 controls, independent of the historical runner."""
import hashlib
import unittest

from subprocess_responses import classify


class Responses(unittest.TestCase):
    def exercise(self, fmt):
        def key(frame):
            return hashlib.new(fmt, frame).hexdigest().encode()

        a = key(b"blob 3\0x\0\n")
        b = key(b"blob 0\0")
        c = key(b"blob 6\0absent")
        census = {a.decode(): b"x\0\n", b.decode(): b""}
        found = a+b" blob 3\nx\0\n\n"
        empty = b+b" blob 0\n\n"
        ma, mb, mc = (x+b" missing\n" for x in (a, b, c))

        def case(want, requests, raw, required=False, expected=census, status=0,
                 stderr=b"", observed=True):
            with self.subTest(want=want, requests=requests, raw=raw, required=required,
                              status=status, stderr=stderr, observed=observed, expected=expected):
                self.assertEqual(classify(fmt, requests, expected, raw, required,
                                          status=status, stderr=stderr, observed=observed), want)

        case("complete", [a, b], found+empty, required=True)
        case("negative", [c], mc)
        case("negative", [c], mc, expected={})
        case("negative", [a, c], found+mc)
        case("negative", [c, b], mc+empty)
        case("disagreement", [c], mc, required=True)
        case("disagreement", [a], ma)
        case("disagreement", [b], mb)
        case("disagreement", [a, c], ma+mc)
        case("disagreement", [c, b], mc+mb)
        case("disagreement", [a, b], found+mb, required=True)
        for raw in (mc[:-1], mc+b"\n", ma, c+b" missing \n", c+b" missing\r\n", b""):
            case("protocol", [c], raw)
        case("protocol", [a, c], ma+mc[:-1])
        case("protocol", [c, a], mc+found[:-1])
        case("execution", [c], mc, status=7)
        case("execution", [a, b], ma+empty, status=7, stderr=b"error")
        case("execution", [a], ma, status=-9)
        case("indeterminate", [c], mc, status=None)
        case("indeterminate", [c], mc, stderr=b"warning")
        case("indeterminate", [c], mc, observed=False)
        case("indeterminate", [c], mc, expected=None)
        case("invalid", [a[:-1]], a[:-1]+b" missing\n")

    def test_sha1(self):
        self.exercise("sha1")

    def test_sha256(self):
        self.exercise("sha256")


if __name__ == "__main__":
    unittest.main()
