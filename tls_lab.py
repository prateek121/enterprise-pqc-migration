"""Verify a hybrid-only TLS 1.3 policy on a temporary loopback server."""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path


GROUP = "X25519MLKEM768"
TIMEOUT = 10


def invoke(binary, args, directory, data="", check=True):
    result = subprocess.run([binary, *args], cwd=directory, input=data, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=TIMEOUT)
    if check and result.returncode:
        raise ValueError(f"{args[0]} failed: {result.stdout.strip()}")
    return result


def endpoint(server, log):
    deadline = time.monotonic() + TIMEOUT
    while time.monotonic() < deadline:
        output = log.read_text(errors="replace")
        if server.poll() is not None:
            raise ValueError("loopback server failed to start: " + output.strip())
        match = re.search(r"^ACCEPT 127\.0\.0\.1:(\d+)\b", output, re.MULTILINE)
        if match:
            return match.group(0).split()[1]
        time.sleep(0.05)
    raise ValueError("timed out waiting for loopback listener: " + output.strip())


def run(binary):
    with tempfile.TemporaryDirectory(prefix="hybrid-tls-") as tmp:
        directory = Path(tmp)
        version = invoke(binary, ["version"], directory).stdout.strip()
        match = re.match(r"OpenSSL (\d+)\.(\d+)", version)
        if not match or tuple(map(int, match.groups())) < (3, 5):
            raise ValueError(f"OpenSSL 3.5+ required, found {version}")
        invoke(binary, ["req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256",
                        "-noenc", "-days", "1", "-subj", "/CN=localhost",
                        "-addext", "subjectAltName=DNS:localhost", "-keyout", "key.pem",
                        "-out", "cert.pem"], directory)
        log = directory / "server.log"
        with log.open("wb") as output:
            server = subprocess.Popen([binary, "s_server", "-accept", "127.0.0.1:0",
                                       "-cert", "cert.pem", "-key", "key.pem", "-tls1_3",
                                       "-groups", GROUP, "-www", "-naccept", "3"],
                                      cwd=directory, stdin=subprocess.DEVNULL,
                                      stdout=output, stderr=subprocess.STDOUT)
            try:
                address = endpoint(server, log)
                client = ["s_client", "-connect", address, "-servername", "localhost",
                          "-verify_return_error", "-CAfile", "cert.pem",
                          "-no-CApath", "-no-CAstore", "-tls1_3", "-brief"]
                success = invoke(binary, [*client, "-verify_hostname", "localhost", "-groups", GROUP], directory)
                group = re.search(r"^(?:Negotiated TLS1\.3 group|Server Temp Key):\s*"
                                  r"(X25519MLKEM768)\b", success.stdout, re.MULTILINE | re.IGNORECASE)
                if not group or "Protocol version: TLSv1.3" not in success.stdout or "Verification: OK" not in success.stdout:
                    raise ValueError("missing authenticated hybrid handshake evidence: " + success.stdout)
                wrong_host = invoke(binary, [*client, "-verify_hostname", "other.invalid",
                                             "-groups", GROUP], directory, check=False)
                if not wrong_host.returncode or "hostname mismatch" not in wrong_host.stdout.lower():
                    raise ValueError("unable to verify hostname rejection: " + wrong_host.stdout)
                failure = invoke(binary, [*client, "-verify_hostname", "localhost",
                                          "-groups", "X25519"], directory, check=False)
                server.wait(timeout=TIMEOUT)
                if (not failure.returncode or "alert handshake failure" not in failure.stdout.lower()
                        or "no suitable key share" not in log.read_text(errors="replace").lower()):
                    raise ValueError("unable to verify group-policy rejection: " + failure.stdout)
            finally:
                if server.poll() is None:
                    server.kill()
                server.wait()
        return {"openssl": version, "protocol": "TLSv1.3", "negotiated_group": group.group(1),
                "verified_hostname": "localhost", "certificate": "ECDSA P-256",
                "wrong_hostname": "rejected", "classical_only_client": "rejected", "server_reason": "no suitable key share"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--openssl", default=os.environ.get("OPENSSL", "openssl"),
                        help="OpenSSL executable name or absolute path")
    args = parser.parse_args()
    try:
        print(json.dumps(run(args.openssl), indent=2))
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
