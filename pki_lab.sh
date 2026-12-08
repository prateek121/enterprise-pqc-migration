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
    expect_rejection() {
        expected=$1
        shift
        if verify "$@" > rejected.log 2>&1; then
            echo "Unexpected acceptance (expected $expected)" >&2
            exit 1
        fi
        if ! grep -Fq "$expected" rejected.log; then
            cat rejected.log >&2
            exit 1
        fi
    }
    verify -purpose sslserver service.pem
    expect_rejection 'error 26 at 0 depth lookup: unsuitable certificate purpose' \
        -purpose sslclient service.pem
    echo 'PASS ML-DSA chain accepted for server authentication and rejected for client authentication'

    # Evaluate both certificates at one reference time without changing the clock.
    now=$(date +%s)
    rehearsal_time=$((now + 2 * 86400))
    expect_rejection 'error 10 at 0 depth lookup: certificate has expired' \
        -purpose sslserver -attime "$rehearsal_time" service.pem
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
    expect_rejection 'error 23 at 0 depth lookup: certificate revoked' \
        -purpose sslserver -crl_check -CRLfile issuer.crl service.pem
    echo 'PASS issuer CRL rejected the superseded serial and accepted the renewal'

    # The renewed leaf is valid at day two, but the original one-day CRL is stale.
    expect_rejection 'error 3 at 0 depth lookup: unable to get certificate CRL' \
        -purpose sslserver -attime "$rehearsal_time" -crl_check renewed.pem
    expect_rejection 'error 12 at 0 depth lookup: CRL has expired' \
        -purpose sslserver -attime "$rehearsal_time" -crl_check -CRLfile issuer.crl renewed.pem
    openssl ca -batch -config ca.cnf -gencrl -crldays 3 -out longer-lived.crl
    verify -purpose sslserver -attime "$rehearsal_time" -crl_check -CRLfile longer-lived.crl renewed.pem
    echo 'PASS mandatory revocation checks rejected missing and stale CRLs and accepted a current CRL'
)
