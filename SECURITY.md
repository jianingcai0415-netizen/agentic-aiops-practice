# Security Policy

## Secrets

Do not commit API keys, tokens, passwords, private keys, `.env` files, production logs, or real customer data. LLM credentials must be passed through environment variables such as `LLM_API_KEY`.

All alerts, logs, traces, deployment records, IP addresses and service names in this repository are synthetic learning data unless explicitly stated otherwise.

## Automation Boundary

The RCA system produces evidence-backed recommendations. It does not automatically restart services, roll back deployments, delete resources, or execute shell commands. High-risk remediation must remain behind validation, authorization, audit logging and human approval.

## Reporting a Problem

If a committed sample appears to contain a real credential or sensitive production detail, do not open a public issue containing that value. Contact the repository owner privately and rotate the credential immediately.
