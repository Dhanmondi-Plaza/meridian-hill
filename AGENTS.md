# Agent instructions

## DM Plaza organization access and release gate

- For all new and existing DM Plaza builds, provision the organization-designated DM Plaza admin identity (resolve its address from the private company access register) with the appropriate authenticated access to the source repository, deployment project, staging/production application and relevant infrastructure before handoff. Use provider-native organization/team roles and server-side application authorization; never grant access solely because the client supplies an email address.
- Do not make a personal account the only owner. Use named identities, MFA and least privilege; preserve existing authorized access. Do not publish private builds, share credentials, copy secrets into documentation, bypass RLS, or automatically grant clinical records, sensitive financial records or production secrets. Those require separate, scoped approval.
- Before calling a build ready, record project, provider, environment, identity, effective role, verification timestamp and evidence of accepted access. Pending invitations, public viewing and documented policy are not proof of admin privileges. Report provider restrictions or missing identity mappings as blockers rather than claiming access.
- Apply this requirement when provisioning future builds, in release checklists and when transferring ownership. Prefer a company-controlled workspace and inherited team access. Do not weaken authentication or deploy solely to enforce this documentation.
