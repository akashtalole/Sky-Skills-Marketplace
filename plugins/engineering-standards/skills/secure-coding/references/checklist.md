# Secure coding checklist

Mapped to the OWASP Top 10 (2021). Check every item that applies to the code in scope.

## A01 Broken access control
- [ ] Every endpoint enforces authorization server-side, not only in the UI.
- [ ] Object-level checks prevent IDOR (user A can't read user B's resource by changing an ID).
- [ ] Deny by default; admin functions need explicit roles.
- [ ] CORS allows only known origins; no `*` with credentials.

## A02 Cryptographic failures
- [ ] TLS 1.2+ for all transport; certificate validation is never disabled.
- [ ] Passwords hashed with Argon2id, scrypt or bcrypt. Never MD5, SHA-1 or unsalted SHA-256.
- [ ] Encryption uses vetted libraries and AEAD modes (AES-GCM, ChaCha20-Poly1305).
- [ ] Keys and secrets come from the secret manager, never from source, images or env files in git.
- [ ] Randomness for tokens uses a CSPRNG.

## A03 Injection
- [ ] SQL uses parameterized queries or a safe ORM API; identifiers are allow-listed.
- [ ] No shell invocation with interpolated input; use argument arrays.
- [ ] Output is encoded for its context (HTML, attribute, JS, URL).
- [ ] Template engines auto-escape; no `|safe` / `dangerouslySetInnerHTML` on user data.
- [ ] LDAP, XPath and NoSQL queries are parameterized.

## A04 Insecure design
- [ ] Rate limits on authentication, OTP and expensive endpoints.
- [ ] Business limits enforced server-side (quantities, amounts, workflow order).

## A05 Security misconfiguration
- [ ] Debug modes, stack traces and directory listings are off in production.
- [ ] Security headers set: CSP, HSTS, X-Content-Type-Options, frame-ancestors.
- [ ] Default credentials and sample apps removed.

## A06 Vulnerable and outdated components
- [ ] Dependencies are pinned and come from the approved internal registry.
- [ ] No known critical CVEs in new or upgraded packages.

## A07 Identification and authentication failures
- [ ] Use the enterprise IdP (OIDC/SAML); no home-grown login.
- [ ] Session tokens are HttpOnly, Secure and SameSite; rotated on login.
- [ ] JWTs: signature verified, `alg` pinned, `aud`, `iss` and `exp` validated.

## A08 Software and data integrity failures
- [ ] No deserialization of untrusted data with native serializers (pickle, Java serialization, BinaryFormatter).
- [ ] CI pipelines pin actions and images by digest or SHA.

## A09 Security logging and monitoring failures
- [ ] Authentication failures and access-control denials are logged.
- [ ] Logs never contain secrets, tokens, full card numbers or unmasked PII.

## A10 Server-side request forgery
- [ ] Outbound requests to user-supplied URLs use an allow-list of hosts.
- [ ] Requests to link-local and metadata addresses (169.254.169.254) are blocked.

## Files and uploads
- [ ] Paths are canonicalized and confined to a base directory (no `../`).
- [ ] Upload size and type are validated by content, not only by extension.
