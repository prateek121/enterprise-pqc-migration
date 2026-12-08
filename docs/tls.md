# Check a hybrid-only TLS policy locally

Run the following command with Python 3 and OpenSSL 3.5 or newer. The OpenSSL build must support X25519MLKEM768. Choose a specific installation with `--openssl /absolute/path/to/openssl` or the `OPENSSL` environment variable.

```sh
python3 tls_lab.py
```

The program creates a one-day ECDSA P-256 test certificate with a localhost DNS subject alternative name. It starts an OpenSSL TLS 1.3 server on a kernel-assigned IPv4 loopback port and permits only the hybrid X25519MLKEM768 key establishment group. All clients require a trusted certificate and a matching hostname. The temporary self-signed certificate serves as their trust anchor.

The first client offers the hybrid group. The program requires the client's negotiated-group output, TLS 1.3 protocol and successful verification. The second offers the same hybrid group and uses the same trust anchor and SNI, but expects the certificate to identify `other.invalid`. It must exit unsuccessfully with a hostname mismatch. This isolates peer identity verification from group selection. The third client offers only X25519. The program checks its exit status and handshake-failure alert, then confirms the server reported `no suitable key share`. A successful run prints JSON and exits 0. Unsupported software, timeouts or unexpected outcomes exit 1.

The certificate, private key and logs live in a private temporary directory. The server is stopped and the directory is removed when the program exits normally or through its error handler. The server accepts three connections. The CLI has no remote-target parameter.

## Interpreting a result

A pass demonstrates hybrid key establishment with conventional authentication in this OpenSSL client/server pair. Certificate signatures remain ECDSA. Deployed service configuration, interoperability with other implementations, performance and production trust chains require separate verification.

OpenSSL documents the relevant [client options](https://docs.openssl.org/3.5/man1/openssl-s_client/) and [server options](https://docs.openssl.org/3.5/man1/openssl-s_server/).
