# API implementation notes

The API has its own copy of the full system design at the UI repository's DESIGN.md. This file summarizes the backend-specific decisions.

- User extends Django's authentication user and adds the warehouse role.
- Location stores every coordinate. Pallet.location is one-to-one, ensuring at most one pallet at a storage location.
- A1 is modeled as a transfer location but cannot hold a Pallet.
- Load/unload and today's occupancy snapshot run in an atomic transaction.
- Role checks are DRF permissions on every protected API view. The UI role menu is only a convenience.
- OccupancySnapshot.is_sample distinguishes seeded/missing historical examples from current-state counts.
- Demo account setup is idempotent; it updates only the selected demo usernames and never resets inventory.

