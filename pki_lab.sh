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
    openssl req -new -x509 -newkey ML-DSA-65 -noenc -days 7 \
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
    issue() {
        openssl x509 -req -in service.csr -CA root.pem -CAkey root.key \
            -set_serial "$1" -days "$2" -extfile leaf.ext -out "$3"
    }
    issue 2 1 service.pem
    issue 3 4 renewed.pem

    verify() {
        openssl verify -trusted root.pem -x509_strict -check_ss_sig \
            -verify_hostname service.invalid "$@"
    }
    verify -purpose sslserver service.pem
    if verify -purpose sslclient service.pem > rejected.log 2>&1; then
        echo 'Unexpected acceptance for TLS client authentication' >&2
        exit 1
    fi
    if ! grep -Fq 'error 26 at 0 depth lookup: unsuitable certificate purpose' rejected.log; then
        cat rejected.log >&2
        exit 1
    fi
    echo 'PASS ML-DSA chain accepted for server authentication and rejected for client authentication'

    # Evaluate both certificates at one reference time without changing the clock.
    now=$(date +%s)
    rehearsal_time=$((now + 2 * 86400))
    if verify -purpose sslserver -attime "$rehearsal_time" service.pem > expired.log 2>&1; then
        echo 'Unexpected acceptance of the expired service certificate' >&2
        exit 1
    fi
    if ! grep -Fq 'error 10 at 0 depth lookup: certificate has expired' expired.log; then
        cat expired.log >&2
        exit 1
    fi
    verify -purpose sslserver -attime "$rehearsal_time" renewed.pem
    echo 'PASS two days after issuance the expired leaf failed and its renewal verified'

    # Revoke the superseded serial while both leaves are still within validity.
    touch index.txt
    cat > ca.cnf <<'CONF'
[ca]
default_ca = fixture
[fixture]
certificate = root.pem
private_key = root.key
database = index.txt
default_crl_days = 1
crl_extensions = crl
[crl]
authorityKeyIdentifier = keyid:always
CONF
    openssl ca -batch -config ca.cnf -revoke service.pem -crl_reason superseded
    openssl ca -batch -config ca.cnf -gencrl -out issuer.crl
    verify -purpose sslserver -crl_check -CRLfile issuer.crl renewed.pem
    if verify -purpose sslserver -crl_check -CRLfile issuer.crl service.pem > revoked.log 2>&1; then
        echo 'Unexpected acceptance of the revoked serial' >&2
        exit 1
    fi
    if ! grep -Fq 'error 23 at 0 depth lookup: certificate revoked' revoked.log; then
        cat revoked.log >&2
        exit 1
    fi
    echo 'PASS issuer CRL rejected the superseded serial and accepted the renewal'
)
