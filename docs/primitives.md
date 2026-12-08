# Local primitive acceptance lab

From the repository root, run on Linux or macOS with Python 3.9+ and OpenSSL 3.5+ configured to provide ML-KEM-768 and ML-DSA-65.

    python3 primitive_lab.py

If Python finds an older system OpenSSL, supply the intended executable directly. For example, on an Apple Silicon Mac with Homebrew OpenSSL:

    python3 primitive_lab.py --openssl /opt/homebrew/opt/openssl@3/bin/openssl

The recipient generates an ML-KEM-768 key pair. A sender encapsulates with its public key, and the recipient decapsulates with its private key. The lab requires both 32-byte shared secrets to match. It then generates a separate ML-DSA-65 signing key, signs a sample message and verifies the signature with the public key. Finally it changes one byte and requires an explicit signature verification failure.

Exit 0 and five PASS lines indicate successful execution. A missing algorithm, mismatched secret, verification error, or unexpectedly accepted modification fails the run. Output contains the version and check results. Each run uses a new owner-only temporary directory and restrictive OpenSSL file permissions. Normal completion and handled failures remove the temporary directory. Run the lab on a trusted machine with an appropriate local temporary-files policy.

These operations establish local primitive availability. TLS negotiation, peer interoperability, authenticated identity, protocol composition and production key storage require separate validation.

## Why a successful decapsulation command is insufficient

The lab flips one bit of its own ciphertext, keeps the length intact and repeats decapsulation. OpenSSL returns success and a 32-byte result in both cases. Only the original result matches the sender's secret. This illustrates the externally observable effect of ML-KEM implicit rejection; the lab compares both endpoints solely because it controls these synthetic test keys. Real protocol integrations need their authenticated handshake and key confirmation to complete before recording a successful connection. This exercise covers one modified input. It does not certify a provider or reveal its internal rejection flag. [FIPS 203, section 6.3](https://csrc.nist.gov/pubs/fips/203/final)

## Release-signing context compatibility

The signing fixture supplies the exact ASCII context `example-release-v1`. With the same message, signature and public key, the verifier accepts that context and rejects both `example-staging-v1` and the default empty context. A separate test changes the message while retaining the correct context. This distinguishes a context mismatch from a damaged artifact.

For a signing format that supports ML-DSA contexts, document the exact context bytes and how each verifier obtains the expected value from its trusted profile. Include older and offline verifiers in acceptance testing. Follow the existing format's context rules when integrating with a real signing system. This fixture exercises a single OpenSSL implementation; it does not establish interoperability with your release service or HSM. [OpenSSL ML-DSA signature parameters](https://docs.openssl.org/3.5/man7/EVP_SIGNATURE-ML-DSA/)

## Signing-key rollover rehearsal

The lab signs the same release bytes with two independently generated ML-DSA-65 keys using the same context. It checks all four public-key and signature combinations. Each matching pair must verify, and both crossed pairs must produce an explicit verification failure. This isolates signer identity from changes to the artifact, algorithm or context.

For a release pilot, distribute the successor public key through your authenticated trust-update channel before switching signers. Run a successor-signed canary against each supported verifier, including one restored from an older offline image. Record the trust-store version and which signer each verifier accepted. After retirement, separately test the product’s policy for archived releases and new releases signed by the retired key. A matching signature can still verify mathematically after a key leaves the trust store. This lab exercises key matching only. [OpenSSL signature verification](https://docs.openssl.org/3.5/man1/openssl-pkeyutl/)

## Exchange ML-KEM ciphertexts between Node.js and OpenSSL

With a Node.js build exposing ML-KEM-768 encapsulation and decapsulation (Node 24.7+ API) and OpenSSL 3.5+ on PATH, run `node node_kem_lab.mjs`. No npm packages are required. Each recipient generates its key pair and exports only its public key for the sender. Each sender encapsulates a 32-byte secret. The other runtime decapsulates the ciphertext and must recover that secret. Repeating each direction with one ciphertext bit flipped must yield a different 32-byte secret. The lab prints both OpenSSL versions and two PASS lines. Keys, ciphertexts and secrets stay within the process or its temporary directory.

This checks public-key encoding and ciphertext exchange across two application interfaces. Node also uses OpenSSL internally. For a vendor pilot, repeat the exchange with the actual provider and record the product build, parameter set, public-key format and results in both directions. [Node.js crypto API](https://nodejs.org/docs/latest-v24.x/api/crypto.html#cryptoencapsulatekey-callback)
