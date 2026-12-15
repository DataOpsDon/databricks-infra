# Security Assessment

---

## Report Files

| File | Description |
|------|-------------|
| [0-assessment.md](0-assessment.md) | This document — executive summary, risk rating, action plan, metadata |
| [0.1-architecture.md](0.1-architecture.md) | Architecture overview, components, scenarios, tech stack |
| [1-threatmodel.md](1-threatmodel.md) | Threat model DFD diagram with element, flow, and boundary tables |
| [1.1-threatmodel.mmd](1.1-threatmodel.mmd) | Pure Mermaid DFD source file |
| [2-stride-analysis.md](2-stride-analysis.md) | Full STRIDE-A analysis for all components |
| [3-findings.md](3-findings.md) | Prioritized security findings with remediation |
| [1.2-threatmodel-summary.mmd](1.2-threatmodel-summary.mmd) | Summary DFD for large systems |

---

## Executive Summary

The repository defines a hub-and-spoke Azure landing zone for private Azure Databricks. It is deployed by GitHub Actions workflows that call a shared reusable pipeline, authenticate to Azure with OIDC federation (no stored Azure secrets), and keep Terraform state in an Azure Storage account. The design makes sound choices: secure cluster connectivity, private endpoints, storage shared keys disabled, an isolated Unity Catalog storage credential, a plan/apply identity split, code-owner review and apply-environment gating.

The weaknesses are concentrated in three areas. First, the pipeline trust chain: branch and PR runs execute unreviewed Terraform with an Entra token and a static PAT, the shared workflow is referenced at `@main`, and the deploy identity holds unconstrained Owner. Second, network exposure that undercuts the private design: both Databricks workspaces, the data lake, the CSV account and the state account all keep public network access enabled, VNets are flat and peered without NSGs, and egress is unrestricted. Third, missing detective controls: no diagnostic settings, audit export or alerting anywhere. The Shared CI/CD repository and the Azure and Databricks runtime state were not available and are listed under Needs Verification.

The analysis covers 22 system elements across 6 trust boundaries.

### Risk Rating: Elevated

No finding is exploitable without credentials, so there are no Tier 1 findings. Elevated reflects that one compromised contributor identity can reach credentials and state with a path to subscription-wide control (FIND-01, FIND-02, FIND-17), and that public endpoints remove the network layer that the private-link design is meant to provide. These are configuration and pipeline-governance issues that can be corrected without redesigning the landing zone.

> **Note on threat counts:** This analysis identified 70 threats across 21 components. This count reflects comprehensive STRIDE-A coverage, not systemic insecurity. Of these, **0 are directly exploitable** without prerequisites (Tier 1). The remaining 70 represent conditional risks and defense-in-depth considerations.

---

## Action Summary

| Tier | Description | Threats | Findings | Priority |
|------|-------------|---------|----------|----------|
| [Tier 1](3-findings.md#tier-1--direct-exposure-no-prerequisites) | Directly exploitable | 0 | 0 | 🔴 Critical Risk |
| [Tier 2](3-findings.md#tier-2--conditional-risk-authenticated--single-prerequisite) | Requires authenticated access | 51 | 16 | 🟠 Elevated Risk |
| [Tier 3](3-findings.md#tier-3--defense-in-depth-prior-compromise--host-access) | Requires prior compromise | 19 | 5 | 🟡 Moderate Risk |
| **Total** | | **70** | **21** | |

### Priority by Tier and CVSS Score (Top 10)

| Finding | Tier | CVSS Score | SDL Severity | Title |
|---------|------|------------|-------------|-------|
| [FIND-01](3-findings.md#find-01-branch-and-pr-workflows-run-unreviewed-terraform-with-cloud-credentials) | T2 | 7.6 | Important | Branch and PR workflows run unreviewed Terraform with cloud credentials |
| [FIND-02](3-findings.md#find-02-terraform-state-account-allows-public-access-and-holds-plaintext-vm-admin-passwords) | T2 | 7.1 | Important | Terraform state account allows public access and holds plaintext VM admin passwords |
| [FIND-03](3-findings.md#find-03-shared-pipeline-and-terraform-dependencies-resolve-from-mutable-references) | T2 | 6.9 | Important | Shared pipeline and Terraform dependencies resolve from mutable references |
| [FIND-04](3-findings.md#find-04-databricks-workspaces-keep-public-network-access-enabled-next-to-private-endpoints) | T2 | 5.9 | Moderate | Databricks workspaces keep public network access enabled next to private endpoints |
| [FIND-05](3-findings.md#find-05-data-lake-and-csv-storage-accounts-allow-public-network-access-with-default-allow) | T2 | 5.7 | Moderate | Data lake and CSV storage accounts allow public network access with default Allow |
| [FIND-06](3-findings.md#find-06-repository-guardrails-leave-merge-and-apply-approvals-weak) | T2 | 5.5 | Moderate | Repository guardrails leave merge and apply approvals weak |
| [FIND-07](3-findings.md#find-07-peered-vnets-are-flat-key-subnets-have-no-nsg-and-traffic-is-forwarded-between-all-spokes) | T2 | 5.4 | Moderate | Peered VNets are flat: key subnets have no NSG and traffic is forwarded between all spokes |
| [FIND-08](3-findings.md#find-08-cluster-and-jump-box-egress-via-nat-gateways-is-unrestricted) | T2 | 5.3 | Moderate | Cluster and jump box egress via NAT gateways is unrestricted |
| [FIND-09](3-findings.md#find-09-unreviewable-binaries-and-unpinned-tooling-feed-the-developer-environment) | T2 | 5.2 | Moderate | Unreviewable binaries and unpinned tooling feed the developer environment |
| [FIND-10](3-findings.md#find-10-bastion-ip-connect-and-tunnelling-widen-reach-to-every-peered-address) | T2 | 5.1 | Moderate | Bastion IP connect and tunnelling widen reach to every peered address |

### Quick Wins

No Tier 1 findings exist, so this table lists the highest-priority low-effort fixes across tiers.

| Finding | Title | Why Quick |
|---------|-------|-----------|
| [FIND-03](3-findings.md#find-03-shared-pipeline-and-terraform-dependencies-resolve-from-mutable-references) | Shared pipeline and Terraform dependencies resolve from mutable references | Replace `@main` with a commit SHA and add lock files; Dependabot keeps them current |
| [FIND-06](3-findings.md#find-06-repository-guardrails-leave-merge-and-apply-approvals-weak) | Repository guardrails leave merge and apply approvals weak | Bootstrap config values: required checks, approvers, branch patterns, concurrency |
| [FIND-10](3-findings.md#find-10-bastion-ip-connect-and-tunnelling-widen-reach-to-every-peered-address) | Bastion IP connect and tunnelling widen reach to every peered address | Two boolean flags on the Bastion module |
| [FIND-12](3-findings.md#find-12-key-vault-secret-scope-module-grants-manage-to-all-workspace-users) | Key Vault secret scope module grants MANAGE to all workspace users | Change one argument in a template module |
| [FIND-13](3-findings.md#find-13-cluster-policies-and-templates-weaken-unity-catalog-filtering-and-disk-encryption) | Cluster policies and templates weaken Unity Catalog filtering and disk encryption | Delete one override and flip one JSON boolean |
| [FIND-15](3-findings.md#find-15-private-dns-resolver-address-is-hard-coded-in-four-places-with-a-single-inbound-endpoint) | Private DNS resolver address is hard-coded in four places with a single inbound endpoint | Replace literals with an output reference |

---

## Analysis Context & Assumptions

### Analysis Scope
| Constraint | Description |
|------------|-------------|
| Scope | Full repository at commit `b886e75`: 7 stacks, 22 reusable modules, 7 workflows, bootstrap config, scripts and dev container |
| Excluded | `threat-model-*` folders, `.git`, the external `dataopsdon/terraform-azure-cicd-bricks` pipeline source, live Azure and Databricks state, the Ignition CLI internals |
| Focus Areas | Pipeline trust chain, identity and privilege, network exposure, data-plane access, secrets in state, supply chain, logging |

### Infrastructure Context
| Category | Discovered from Codebase | Findings Affected |
|----------|--------------------------|-------------------|
| CI/CD | Caller workflows call a reusable pipeline at `@main` ([hub.yml](.github/workflows/hub.yml)); OIDC auth; Checkov in shared pipeline per [README](README.md) | FIND-01, FIND-03, FIND-06 |
| Identity | Build (Reader) and deploy (Owner) managed identities with federated credentials ([setup-github-oidc.ps1](scripts/setup-github-oidc.ps1), [config.yaml](bootstrap/terraform/config.yaml)) | FIND-17 |
| Network | Hub, spoke and shared VNets peered; NAT gateways; Bastion Standard; private DNS resolver ([hub main.tf](stacks/hub/terraform/main.tf), [spoke main.tf](stacks/spoke/terraform/main.tf)) | FIND-04, FIND-07, FIND-10, FIND-08, FIND-15 |
| Data | ADLS Gen2 lake, CSV storage, Terraform state account ([spoke main.tf](stacks/spoke/terraform/main.tf)) | FIND-05, FIND-02 |
| Databricks | Unity Catalog grants and apps ([workspace main.tf](stacks/databricks_workspace/terraform/main.tf), [app main.tf](stacks/databricks_app/terraform/main.tf)) | FIND-11, FIND-13, FIND-12 |
| Platform pattern | Standalone IaC repository (not a Kubernetes operator); Platform ratio limit 20%, actual 1 of 70 threats (1.4%) | — |

### Needs Verification
| Item | Question | What to Check | Why Uncertain |
|------|----------|---------------|---------------|
| Shared pipeline content | Does `_terraform-pipeline.yml` fork-guard, pin actions to SHAs, avoid PR plan with write credentials and mask plan output? | Read `dataopsdon/terraform-azure-cicd-bricks/.github/workflows/_terraform-pipeline.yml` and its composite actions | Source lives in a separate repository |
| GitHub environments | Do `dev`, `prd`, `dev/apply`, `prd/apply` have required reviewers and branch restrictions? | `gh api repos/<org>/<repo>/environments` | Settings are not in the repo; `approvers_gh` is empty in committed config |
| Public access in Azure | Are Databricks IP access lists, storage firewalls or Azure Policy already restricting the public endpoints? | Azure Policy assignments and `databricks_ip_access_list` in the live workspace | Repo shows public access on; tenant controls could compensate |
| Conditional Access | Is MFA and device compliance enforced for Databricks, Bastion and workload identities? | Entra Conditional Access policies | Tenant policy is outside the repo |
| Bootstrap state | Where is bootstrap Terraform state kept and does it contain the GitHub PAT? | Bootstrap backend and `terraform state pull` | Backend not declared in the committed config |
| Storage defaults | Are blob versioning, soft delete and anonymous access disabled on lake, CSV and state accounts? | `az storage account blob-service-properties show` | AVM module defaults were not inspected |
| Unreferenced configs | Are the JSON cluster, pool and warehouse files and `uc_databricks_cluster_policy` applied by any pipeline? | Search live workspace for the policies and clusters | No stack in the repo references them |

### Finding Overrides
| Finding ID | Original Severity | Override | Justification | New Status |
|------------|-------------------|----------|---------------|------------|
| — | — | — | No overrides applied. Update this section after review. | — |

### Additional Notes

CVSS 4.0 scores and vectors were estimated by the analyst from the described exposure and have not been run through the FIRST calculator; recalculate before using them for SLAs. One threat in `2-stride-analysis.md` is `Platform` (tenant Conditional Access) and one is `Mitigated` (isolated storage credential); every `Open` threat maps to a finding. Several templates and JSON files (cluster policies, clusters, pool, secret scope, SP permissions) are not wired into any stack today, so findings FIND-13 and FIND-12 are latent until they are used.

---

## References Consulted

### Security Standards
| Standard | URL | How Used |
|----------|-----|----------|
| Microsoft SDL Bug Bar | https://www.microsoft.com/en-us/msrc/sdlbugbar | Severity classification |
| OWASP Top 10:2025 | https://owasp.org/Top10/2025/ | Threat categorization |
| CVSS 4.0 | https://www.first.org/cvss/v4.0/specification-document | Risk scoring |
| CWE | https://cwe.mitre.org/ | Weakness classification |
| STRIDE | https://learn.microsoft.com/en-us/azure/security/develop/threat-modeling-tool-threats | Threat enumeration |
| GitHub Actions security hardening | https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions | Workflow trigger, pinning and token review |

### Component Documentation
| Component | Documentation URL | Relevant Section |
|-----------|------------------|------------------|
| AzureAD | https://learn.microsoft.com/en-us/entra/workload-id/workload-identity-federation | GitHub OIDC federated credentials |
| SpokeDatabricksWorkspace | https://learn.microsoft.com/en-us/azure/databricks/security/network/classic/private-link | Private link and public network access |
| SpokeDataLake | https://learn.microsoft.com/en-us/azure/storage/common/storage-network-security | Storage firewall and default action |
| HubBastion | https://learn.microsoft.com/en-us/azure/bastion/configuration-settings | IP-based connection and native client |
| DatabricksAccessConnector | https://learn.microsoft.com/en-us/azure/databricks/connect/unity-catalog/cloud-storage/azure-managed-identities | Storage credential with managed identity |

---

## Report Metadata

| Field | Value |
|-------|-------|
| Source Location | `C:\src\New folder (2)\databricks-infra` |
| Git Repository | `https://github.com/DataOpsDon/databricks-infra.git` |
| Git Branch | `main` |
| Git Commit | `b886e75` (`2026-12-12 15:34:58 +0000`) |
| Model | `claude-sonnet-5-5` |
| Machine Name | `TTUK72199606064` |
| Analysis Started | `2026-12-15 10:11:19 UTC` |
| Analysis Completed | `2026-12-15 10:23:58 UTC` |
| Duration | `12 minutes 39 seconds` |
| Output Folder | `threat-model-20261215-101119` |
| Prompt | `/threat-model-analyst` |

---

## Classification Reference

| Classification | Values |
|---------------|--------|
| **Exploitability Tiers** | **T1** Direct Exposure (no prerequisites) · **T2** Conditional Risk (single prerequisite) · **T3** Defense-in-Depth (multiple prerequisites or infrastructure access) |
| **STRIDE + Abuse** | **S** Spoofing · **T** Tampering · **R** Repudiation · **I** Information Disclosure · **D** Denial of Service · **E** Elevation of Privilege · **A** Abuse (feature misuse) |
| **SDL Severity** | `Critical` · `Important` · `Moderate` · `Low` |
| **Remediation Effort** | `Low` · `Medium` · `High` |
| **Mitigation Type** | `Redesign` · `Standard Mitigation` · `Custom Mitigation` · `Existing Control` · `Accept Risk` · `Transfer Risk` |
| **Threat Status** | `Open` · `Mitigated` · `Platform` |
| **Incremental Tags** | `[Existing]` · `[Fixed]` · `[Partial]` · `[New]` · `[Removed]` (incremental reports only) |
| **CVSS** | CVSS 4.0 vector with `CVSS:4.0/` prefix |
| **CWE** | Hyperlinked CWE ID (e.g., [CWE-306](https://cwe.mitre.org/data/definitions/306.html)) |
| **OWASP** | OWASP Top 10:2025 mapping (e.g., A01:2025 – Broken Access Control) |
