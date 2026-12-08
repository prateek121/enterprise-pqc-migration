#!/bin/sh
# Generate and verify a disposable ML-DSA-65 X.509 chain offline.
set -eu
umask 077
export LC_ALL=C
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
trap 'exit 1' HUP INT TERM

(
    cd "$work"
    openssl version
    openssl req -new -x509 -newkey ML-DSA-65 -noenc -days 1 \
        -subj '/CN=Fixture root' -keyout root.key -out root.pem \
        -addext 'basicConstraints=critical,CA:TRUE,pathlen:0' \
        -addext 'keyUsage=critical,keyCertSign,cRLSign' \
        -addext 'subjectKeyIdentifier=hash'
    openssl req -new -newkey ML-DSA-65 -noenc -subj '/CN=Fixture service' \
        -keyout service.key -out service.csr
    cat > leaf.ext <<'EXT'
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature
extendedKeyUsage=serverAuth
subjectAltName=DNS:service.invalid
authorityKeyIdentifier=keyid:always
subjectKeyIdentifier=hash
EXT
    openssl x509 -req -in service.csr -CA root.pem -CAkey root.key \
        -set_serial 2 -days 1 -extfile leaf.ext -out service.pem

    verify() {
        openssl verify -trusted root.pem -x509_strict -check_ss_sig \
            -verify_hostname service.invalid -purpose "$1" service.pem
    }
    verify sslserver
    if verify sslclient > rejected.log 2>&1; then
        echo 'Unexpected acceptance for TLS client authentication' >&2
        exit 1
    fi
    if ! grep -Fq 'error 26 at 0 depth lookup: unsuitable certificate purpose' rejected.log; then
        cat rejected.log >&2
        exit 1
    fi
    echo 'PASS ML-DSA chain accepted for server authentication and rejected for client authentication'
)
