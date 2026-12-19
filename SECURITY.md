# Security Policy

## Scope and Runtime Isolation

Clepsydrion enforces two runtime security boundaries by default:

1. **Outbound Network Audit Hook (`src/clepsydrion/guards.py`):** CPython `sys.addaudithook` blocks outbound socket, HTTP, FTP, and mail operations inside the mathematical solver modules (`PermissionError`).
2. **Loopback Origin Firewall (`src/clepsydrion/http_app.py`):** The local studio binds exclusively to `127.0.0.1` and rejects cross-origin browser requests (`HTTP 403`).

## Reporting a Vulnerability

Please report security issues privately through GitHub Security Advisories on `https://github.com/nahianakhtar/Clepsydrion/security/advisories`.
