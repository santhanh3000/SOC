-- 0002_alert_source_product.sql — record which detector fired, source-neutrally.
--
-- source_product is the specific product/detector within a source (e.g. GuardDuty or
-- Inspector under aws_securityhub; Microsoft Defender under azure_sentinel). Every connector
-- populates it, so the portal can show which tool raised an alert without parsing the raw
-- payload (CLAUDE.md §10). This is a generic column, not an AWS-specific one.

alter table alerts add column if not exists source_product text;
