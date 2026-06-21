-- 0017_tenant_sso.sql — Enterprise SSO config per tenant (DEOWL_REVIEW §4).
--
-- OwlSOC wraps Supabase Auth for sign-in (email+password+MFA already; SSO added here) — it does NOT
-- build custom auth. This table is the per-tenant SSO POLICY OwlSOC owns on top of Supabase's
-- registered IdP: whether a tenant must use SSO, which provider type (Entra ID / Google / generic
-- SAML-OIDC), the email domain that routes its users to that IdP, and whether the IdP's own MFA
-- satisfies the MFA policy (so SSO users aren't asked for a second TOTP). The authenticated identity
-- still flows into the EXISTING authz layer (role + tenant_id JWT claims → Principal); this table
-- changes only the sign-in ROUTING, never the tenant-isolation enforcement.
--
-- Operator-managed config (no tenant data) → reached only via operator-gated routes + a narrow,
-- pre-auth discovery lookup that returns whether a domain uses SSO and the provider type, and NEVER
-- the tenant id or any tenant data (CLAUDE.md §7).

create table if not exists tenant_sso_config (
    tenant_id          text primary key references tenants (id),
    sso_required       boolean not null default false,  -- if true, password login is disallowed
    provider           text not null default 'none',    -- entra | google | saml_oidc | none
    idp_domain         text,                             -- email domain that routes to this IdP
    sso_satisfies_mfa  boolean not null default true,    -- IdP MFA satisfies policy (no 2nd TOTP)
    updated_at         timestamptz not null default now()
);

-- A given email domain maps to exactly one tenant's IdP (case-insensitive).
create unique index if not exists tenant_sso_idp_domain_idx
    on tenant_sso_config (lower(idp_domain))
    where idp_domain is not null;
