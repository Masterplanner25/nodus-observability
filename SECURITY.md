# Security Policy

## Supported versions

Fixes go into a new release of the latest minor version. They are not backported.

| Version | Supported |
|---|---|
| 0.2.x | Yes |
| 0.1.x | No: `init_otel` sends spans to a scheme-less OTLP endpoint in plaintext and ignores `OTEL_EXPORTER_OTLP_INSECURE` and the certificate settings (#3) |

## Reporting a vulnerability

Please **do not** open a public GitHub issue for security vulnerabilities.

Report privately to: **shawnknight@the-master-plan.com**

Include a description, steps to reproduce, and potential impact.
You will receive a response within 72 hours.
