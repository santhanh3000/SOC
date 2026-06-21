"""Agentic investigation engine (Phase 4): read-only, tenant-scoped tools, bounded + hardened.

The provider is given an allowlisted toolset and gathers its own evidence to build a structured,
grounded :class:`~core.schema.Investigation`. Tools are read-only and hard-scoped to the case's
tenant (the tenant_id is injected from trusted context, never from model output). Investigation is
Axis 2 (optional) and runs through the Phase 2b resilient seam.
"""
