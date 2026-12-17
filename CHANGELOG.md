# Changelog

## 0.1.4

- Operations now work on a connected company. 0.1.3 refused every operation with
  "Invalid FreeAgent connection configuration or access token", because Flow Steward adds the
  connection's OAuth status to its settings.
- The check right after **Connect** now confirms the company. 0.1.3 could not read the
  connection type and the project from that check, so a new connection was saved as needing
  attention instead of showing the company's name.
- Tests replay both calls as Flow Steward sends them.

## 0.1.3

- New **Connection** and **Sandbox connection** tabs: connect a real or a sandbox FreeAgent company with the **Connect** button, and check it with **Test connection**.
- OAuth configurations saved with 0.1.2 are kept and used by the new tabs.
- A test checks that every connection type can be connected from the extension's pages.

## 0.1.2

- The extension installs from the Flow Steward catalog and from a release archive again.
  The extension descriptor now takes its operations, OAuth providers and OAuth callback
  from the extension manifest, so the install check finds everything it references.
- A test checks every file the host validates on its own for undeclared OAuth callbacks.

## 0.1.1

First Marketplace release.

- 166 operations over the FreeAgent company API v2: sales, purchases, banking, accounting,
  reports, tax and payroll records.
- Production and sandbox companies, each with its own OAuth provider and connection type.
- Invoice, estimate and credit note PDFs as artifacts; receipts and bank statement files from
  artifacts.
- Test Run suppresses every change and email; per-connection switches for create, update,
  delete and email.
