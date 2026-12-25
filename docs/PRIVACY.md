# Privacy

- **Consent.** Each party must consent before submitting anything. Sending case material to an AI provider outside this system needs every party's separate consent; without it a proceeding with an external provider halts at intake. The default provider settings are local (mock or a local Ollama).
- **What agents see.** Disclosed evidence and non-confidential statements only, with party names replaced by "Party A" / "Party B". Confidential submissions, undisclosed evidence and settlement ranges are never placed in a prompt. Tests plant canary strings and check every prompt.
- **Who sees what.** Only members of a case can reach it; others receive "not found". Undisclosed evidence and confidential submissions are visible to the submitting side only.
- **Logs.** Audit events hold ids, hashes and outcomes, not document contents, passwords or tokens.
- **Deletion.** Deleting an account erases the email, name and password hash and revokes sessions; the user's case records remain until the case is deleted because the other party has an interest in them. A case is deleted when every party to it asks. Deleting a case removes its rows and its stored evidence files; audit events for the case are kept.
- **Not implemented:** retention schedules, data export for a user, encryption at rest (depends on the host), backups.
- **No claim of compliance** with the Digital Personal Data Protection Act, 2023 or any other law is made.
