# Local primitive acceptance lab

From the repository root, run on Linux or macOS with Python 3.9+ and OpenSSL 3.5+ configured to provide ML-KEM-768 and ML-DSA-65.

    python3 primitive_lab.py

If Python finds an older system OpenSSL, supply the intended executable directly. For example, on an Apple Silicon Mac with Homebrew OpenSSL:

    python3 primitive_lab.py --openssl /opt/homebrew/opt/openssl@3/bin/openssl

The recipient generates an ML-KEM-768 key pair. A sender encapsulates with its public key, and the recipient decapsulates with its private key. The lab requires both 32-byte shared secrets to match. It then generates a separate ML-DSA-65 signing key, signs a sample message and verifies the signature with the public key. Finally it changes one byte and requires an explicit signature verification failure.

Exit 0 and three PASS lines indicate successful execution. A missing algorithm, mismatched secret, verification error, or unexpectedly accepted modification fails the run. Output contains the version and check results. Each run uses a new owner-only temporary directory and restrictive OpenSSL file permissions. Normal completion and handled failures remove the temporary directory. Run the lab on a trusted machine with an appropriate local temporary-files policy.

These operations establish local primitive availability. TLS negotiation, peer interoperability, authenticated identity, protocol composition and production key storage require separate validation.

## Why a successful decapsulation command is insufficient

The lab flips one bit of its own ciphertext, keeps the length intact and repeats decapsulation. OpenSSL returns success and a 32-byte result in both cases. Only the original result matches the sender's secret. This illustrates the externally observable effect of ML-KEM implicit rejection; the lab compares both endpoints solely because it controls these synthetic test keys. Real protocol integrations need their authenticated handshake and key confirmation to complete before recording a successful connection. This exercise covers one modified input. It does not certify a provider or reveal its internal rejection flag. [FIPS 203, section 6.3](https://csrc.nist.gov/pubs/fips/203/final)
