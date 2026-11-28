# Architecture diagrams

`databricks-landing-zone.drawio` (open in draw.io / diagrams.net) has two pages:

1. **Network** - hub, spoke and shared VNets in UK South (dev), peerings, subnets, private endpoints, Databricks account objects.
2. **Delivery pipeline** - GitHub Actions with OIDC, Terraform state, bootstrap identities, and Databricks bundle deploys.

Derived from `stacks/{hub,spoke,shared,databricks_account,databricks_workspace}/terraform/` (main.tf, locals.tf, tfvars/dev.tfvars) and `databricks-code/.github/workflows`.

## Assumptions
- Hub CIDR 10.10.0.0/22 is the variable default (not set in dev.tfvars); spoke 10.20.0.0/22 and shared 10.30.0.0/22 come from dev.tfvars. No overlaps.
- Metastore and NCC are drawn against the spoke workspace; the exact workspace map in the databricks_account tfvars was not checked.
- The databricks_ug stack is a stub (resource group only) and is not drawn.
- SVG/PNG exports were not generated: the draw.io CLI is not installed.
