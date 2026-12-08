"""Exercise ML-KEM-768 and ML-DSA-65 using a local OpenSSL installation."""
import argparse
import hmac
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def run_lab(openssl="openssl"):
    binary = shutil.which(openssl)
    if not binary:
        raise ValueError("OpenSSL executable unavailable")
    binary = str(Path(binary).resolve())
    with tempfile.TemporaryDirectory(prefix="pqc-lab-") as directory:
        work = Path(directory)

        def invoke(*args, expect_rejection=False):
            result = subprocess.run(
                [binary, *args], cwd=work, capture_output=True, timeout=30,
                stdin=subprocess.DEVNULL, umask=0o077,
            )
            if expect_rejection:
                if result.returncode != 1 or b"Signature Verification Failure" not in result.stdout:
                    raise ValueError("negative signature check did not produce a verification failure")
            elif result.returncode:
                raise ValueError(f"OpenSSL {args[0]} failed; check version and enabled algorithms")
            return result.stdout

        version = invoke("version").decode("ascii", errors="replace")
        match = re.match(r"OpenSSL (\d+)\.(\d+)\.(\d+)", version)
        if not match or tuple(map(int, match.groups())) < (3, 5, 0):
            raise ValueError("OpenSSL 3.5 or newer is required")

        def keys(algorithm, stem):
            invoke("genpkey", "-algorithm", algorithm, "-out", stem + ".key")
            invoke("pkey", "-in", stem + ".key", "-pubout", "-out", stem + ".pub")

        keys("ML-KEM-768", "recipient")
        invoke("pkeyutl", "-encap", "-pubin", "-inkey", "recipient.pub",
               "-out", "ciphertext", "-secret", "sender.secret")
        invoke("pkeyutl", "-decap", "-inkey", "recipient.key",
               "-in", "ciphertext", "-out", "recipient.secret")
        sender = (work / "sender.secret").read_bytes()
        recipient = (work / "recipient.secret").read_bytes()
        if len(sender) != 32 or not hmac.compare_digest(sender, recipient):
            raise ValueError("ML-KEM-768 shared secret comparison failed")

        altered = bytearray((work / "ciphertext").read_bytes())
        altered[0] ^= 1
        (work / "altered.ciphertext").write_bytes(altered)
        invoke("pkeyutl", "-decap", "-inkey", "recipient.key",
               "-in", "altered.ciphertext", "-out", "altered.secret")
        other = (work / "altered.secret").read_bytes()
        if len(other) != 32 or hmac.compare_digest(other, sender):
            raise ValueError("altered ML-KEM ciphertext did not yield a distinct 32-byte secret")

        keys("ML-DSA-65", "signer")
        message = work / "message"
        message.write_bytes(b"Approve sample migration v1\n")
        release_context = ("-pkeyopt", "context-string:example-release-v1")
        invoke("pkeyutl", "-sign", "-rawin", "-inkey", "signer.key",
               "-in", "message", "-out", "signature", *release_context)
        verify = ("pkeyutl", "-verify", "-rawin", "-pubin", "-inkey", "signer.pub",
                  "-in", "message", "-sigfile", "signature")
        invoke(*verify, *release_context)
        invoke(*verify, "-pkeyopt", "context-string:example-staging-v1", expect_rejection=True)
        invoke(*verify, expect_rejection=True)
        # During key rollover, both keys may exist in verifier caches.
        keys("ML-DSA-65", "successor")
        invoke("pkeyutl", "-sign", "-rawin", "-inkey", "successor.key",
               "-in", "message", "-out", "successor.sig", *release_context)
        for public_key, signature, reject in (
            ("successor.pub", "successor.sig", False),
            ("signer.pub", "successor.sig", True),
            ("successor.pub", "signature", True),
        ):
            invoke("pkeyutl", "-verify", "-rawin", "-pubin", "-inkey", public_key,
                   "-in", "message", "-sigfile", signature, *release_context,
                   expect_rejection=reject)

        message.write_bytes(b"Approve sample migration v2\n")
        invoke(*verify, *release_context, expect_rejection=True)
    return match.group(0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--openssl", default="openssl", help="OpenSSL 3.5+ executable")
    args = parser.parse_args()
    try:
        version = run_lab(args.openssl)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print(f"Lab failed: {exc}", file=sys.stderr)
        return 1
    print(version)
    print("PASS ML-KEM-768 encapsulation and decapsulation produced matching 32-byte secrets")
    print("PASS a same-length altered ciphertext produced a different 32-byte secret")
    print("PASS ML-DSA-65 verified the original message and rejected the changed message")
    print("PASS the release signature failed verification with a different or omitted context")
    print("PASS both rollover keys verified their own signatures and rejected the other signer")
    return 0


if __name__ == "__main__":
    sys.exit(main())
