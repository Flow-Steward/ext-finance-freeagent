# FreeAgent 0.1.4

- Operations now work on a connected company. 0.1.3 refused every operation with
  "Invalid FreeAgent connection configuration or access token", because Flow Steward adds the
  connection's OAuth status to its settings.
- The check right after **Connect** now confirms the company. 0.1.3 could not read the
  connection type and the project from that check, so a new connection was saved as needing
  attention instead of showing the company's name.
- Tests replay both calls as Flow Steward sends them.

No change to operations, settings or pages. A company connected with 0.1.3 needs no new authorization; check it with **Test connection** on its tab.
