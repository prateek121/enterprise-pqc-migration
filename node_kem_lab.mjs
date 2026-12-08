// Compare Node's ML-KEM API with a separately installed OpenSSL CLI.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { encapsulate, decapsulate, generateKeyPairSync, timingSafeEqual } from 'node:crypto';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const directory = mkdtempSync(join(tmpdir(), 'kem-interop-'));
function openssl(...args) {
  return execFileSync('openssl', args, { cwd: directory, timeout: 30000 });
}
function read(name) {
  return readFileSync(join(directory, name));
}
function write(name, bytes) {
  writeFileSync(join(directory, name), bytes, { mode: 0o600 });
}

try {
  console.log(`Node ${process.version} (OpenSSL ${process.versions.openssl}); CLI ${openssl('version').toString().trim()}`);
  openssl('genpkey', '-algorithm', 'ML-KEM-768', '-out', 'recipient.pem');
  const publicPem = openssl('pkey', '-in', 'recipient.pem', '-pubout');
  const { sharedKey, ciphertext } = encapsulate(publicPem);
  const recover = () => openssl('pkeyutl', '-decap', '-inkey', 'recipient.pem', '-in', 'ciphertext');
  write('ciphertext', ciphertext);
  assert.equal(sharedKey.length, 32);
  assert.ok(timingSafeEqual(sharedKey, recover()));
  ciphertext[0] ^= 1;
  write('ciphertext', ciphertext);
  assert.ok(!timingSafeEqual(sharedKey, recover()));
  console.log('PASS Node sender and OpenSSL recipient agree only on the original ciphertext');

  const nodeRecipient = generateKeyPairSync('ml-kem-768');
  write('node.pub', nodeRecipient.publicKey.export({ type: 'spki', format: 'pem' }));
  openssl('pkeyutl', '-encap', '-inkey', 'node.pub', '-pubin', '-out', 'ciphertext', '-secret', 'sender.secret');
  const sender = read('sender.secret');
  const received = read('ciphertext');
  assert.equal(sender.length, 32);
  assert.ok(timingSafeEqual(sender, decapsulate(nodeRecipient.privateKey, received)));
  received[0] ^= 1;
  assert.ok(!timingSafeEqual(sender, decapsulate(nodeRecipient.privateKey, received)));
  console.log('PASS OpenSSL sender and Node recipient agree only on the original ciphertext');
} finally {
  rmSync(directory, { recursive: true, force: true });
}
