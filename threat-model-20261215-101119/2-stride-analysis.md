# STRIDE + Abuse Cases — Threat Analysis

> This analysis uses the standard **STRIDE** methodology (Spoofing, Tampering, Repudiation, Information Disclosure, Denial of Service, Elevation of Privilege) extended with **Abuse Cases** (business logic abuse, workflow manipulation, feature misuse). The "A" column in tables below represents Abuse — a supplementary category covering threats where legitimate features are misused for unintended purposes. This is distinct from Elevation of Privilege (E), which covers authorization bypass.

## Exploitability Tiers

Threats are classified into three exploitability tiers based on the prerequisites an attacker needs:

| Tier | Label | Prerequisites | Assignment Rule |
|------|-------|---------------|----------------|
| **Tier 1** | Direct Exposure | `None` | Exploitable by unauthenticated external attacker with NO prior access. The prerequisite field MUST say `None`. |
| **Tier 2** | Conditional Risk | Single prerequisite: `Authenticated User`, `Privileged User`, `Internal Network`, or single `{Boundary} Access` | Requires exactly ONE form of access. The prerequisite field has ONE item. |
| **Tier 3** | Defense-in-Depth | `Host/OS Access`, `Admin Credentials`, `{Component} Compromise`, `Physical Access`, or MULTIPLE prerequisites joined with `+` | Requires significant prior breach, infrastructure access, or multiple combined prerequisites. |

## Summary

| Component | Link | S | T | R | I | D | E | A | Total | T1 | T2 | T3 | Risk |
|-----------|------|---|---|---|---|---|---|---|-------|----|----|----|------|
| AzureAD | [Link](#azuread) | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 2 | 0 | 1 | 1 | High |
| AzureResourceManager | [Link](#azureresourcemanager) | 0 | 0 | 1 | 0 | 0 | 1 | 0 | 2 | 0 | 1 | 1 | High |
| DatabricksAccountConsole | [Link](#databricksaccountconsole) | 0 | 1 | 0 | 0 | 0 | 1 | 0 | 2 | 0 | 1 | 1 | High |
| GitHubRepository | [Link](#githubrepository) | 0 | 2 | 1 | 1 | 0 | 0 | 0 | 4 | 0 | 4 | 0 | Medium |
| StackWorkflows | [Link](#stackworkflows) | 0 | 1 | 0 | 1 | 0 | 1 | 1 | 4 | 0 | 4 | 0 | High |
| SharedCICDPipeline | [Link](#sharedcicdpipeline) | 1 | 1 | 0 | 1 | 1 | 1 | 0 | 5 | 0 | 5 | 0 | High |
| DeployManagedIdentity | [Link](#deploymanagedidentity) | 1 | 0 | 1 | 0 | 0 | 1 | 0 | 3 | 0 | 2 | 1 | High |
| TerraformStateStorage | [Link](#terraformstatestorage) | 0 | 1 | 1 | 1 | 1 | 1 | 0 | 5 | 0 | 4 | 1 | High |
| BootstrapTerraform | [Link](#bootstrapterraform) | 0 | 1 | 0 | 1 | 0 | 1 | 0 | 3 | 0 | 0 | 3 | High |
| DevContainer | [Link](#devcontainer) | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 2 | 0 | 0 | 2 | Medium |
| PlatformScripts | [Link](#platformscripts) | 0 | 2 | 0 | 0 | 0 | 1 | 1 | 4 | 0 | 0 | 4 | Medium |
| HubDatabricksWorkspace | [Link](#hubdatabricksworkspace) | 1 | 0 | 1 | 1 | 0 | 1 | 0 | 4 | 0 | 4 | 0 | Medium |
| HubBastion | [Link](#hubbastion) | 0 | 1 | 1 | 0 | 0 | 1 | 0 | 3 | 0 | 3 | 0 | Medium |
| HubPrivateDNSResolver | [Link](#hubprivatednsresolver) | 0 | 1 | 0 | 0 | 1 | 0 | 0 | 2 | 0 | 2 | 0 | Low |
| SpokeDatabricksWorkspace | [Link](#spokedatabricksworkspace) | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 6 | 0 | 6 | 0 | Medium |
| DatabricksAccessConnector | [Link](#databricksaccessconnector) | 0 | 1 | 0 | 0 | 0 | 1 | 0 | 2 | 0 | 2 | 0 | Medium |
| DatabricksApp | [Link](#databricksapp) | 0 | 1 | 0 | 1 | 0 | 1 | 0 | 3 | 0 | 3 | 0 | Medium |
| SpokeDataLake | [Link](#spokedatalake) | 0 | 1 | 1 | 1 | 1 | 0 | 0 | 4 | 0 | 4 | 0 | Medium |
| SpokeCSVStorage | [Link](#spokecsvstorage) | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 2 | 0 | 2 | 0 | Medium |
| SharedJumpbox | [Link](#sharedjumpbox) | 1 | 0 | 0 | 1 | 0 | 1 | 1 | 4 | 0 | 2 | 2 | Medium |
| SharedSQLVM | [Link](#sharedsqlvm) | 1 | 1 | 0 | 1 | 1 | 0 | 0 | 4 | 0 | 1 | 3 | Medium |
| **Totals** | | **7** | **18** | **8** | **13** | **6** | **15** | **3** | **70** | **0** | **51** | **19** | |

---

## AzureAD

**Trust Boundary:** External
**Role:** Microsoft Entra ID: GitHub OIDC token exchange, Databricks SSO, Windows VM AADLogin
**Data Flows:** DF06, DF11, DF28, DF29, DF32, DF33
**Pod Co-location:** N/A

### STRIDE-A Analysis

#### Tier 1 — Direct Exposure (No Prerequisites)

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 1 threats identified.*

#### Tier 2 — Conditional Risk

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
| T01.S | Spoofing | GitHub OIDC federated credential for the build identity trusts only `environment:<env>`, so any branch or PR job that targets that environment obtains an Entra token with Reader and state write | Authenticated User | DF06 | Pin the federated subject to protected refs and require reviewers on plan environments | Open |

#### Tier 3 — Defense-in-Depth

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
| T01.E | Elevation of Privilege | Tenant Conditional Access (MFA, device, location) for workload identities and Databricks, Bastion and VM sign-ins is not defined in this repo | Admin Credentials | DF28 | Enforce Conditional Access in the tenant; owned by the identity team | Platform |

#### Categories Not Applicable

| Category | Justification |
|----------|---------------|
| Tampering | Integrity of the vendor-operated service is the vendor's responsibility; repo-side tampering paths are covered on other components. |
| Repudiation | Audit logging of the vendor service is the vendor's responsibility; repo-side logging gaps are tracked on the consuming components. |
| Information Disclosure | Data held by the vendor service is governed by vendor controls; repo-side exposure is tracked on the consuming components. |
| Denial of Service | Availability is governed by the vendor SLA and is out of scope for this repository. |
| Abuse | No feature of the external service is exposed to misuse beyond what is covered by the threats above. |

## AzureResourceManager

**Trust Boundary:** External
**Role:** Azure control plane targeted by the azurerm provider for every stack
**Data Flows:** DF08, DF16
**Pod Co-location:** N/A

### STRIDE-A Analysis

#### Tier 1 — Direct Exposure (No Prerequisites)

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 1 threats identified.*

#### Tier 2 — Conditional Risk

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
| T02.R | Repudiation | No diagnostic settings or activity-log export, so changes by the deploy identity rely on the default 90-day activity log | Authenticated User | DF08 | Export Activity Log to Log Analytics and alert on role assignment writes | Open |

#### Tier 3 — Defense-in-Depth

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
| T02.E | Elevation of Privilege | Deploy identity holds Owner on the subscription and can write role assignments, policies and keys; a compromised apply job controls the subscription | DeployManagedIdentity Compromise | DF08 | Replace Owner with ABAC-constrained role assignment and resource-group scope | Open |

#### Categories Not Applicable

| Category | Justification |
|----------|---------------|
| Spoofing | Identity of the external service is established by vendor TLS endpoints and is not configurable in this repository. |
| Tampering | Integrity of the vendor-operated service is the vendor's responsibility; repo-side tampering paths are covered on other components. |
| Information Disclosure | Data held by the vendor service is governed by vendor controls; repo-side exposure is tracked on the consuming components. |
| Denial of Service | Availability is governed by the vendor SLA and is out of scope for this repository. |
| Abuse | No feature of the external service is exposed to misuse beyond what is covered by the threats above. |

## DatabricksAccountConsole

**Trust Boundary:** External
**Role:** Databricks account console: Unity Catalog metastore, NCC private gateway, workspace assignment
**Data Flows:** DF09, DF35
**Pod Co-location:** N/A

### STRIDE-A Analysis

#### Tier 1 — Direct Exposure (No Prerequisites)

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 1 threats identified.*

#### Tier 2 — Conditional Risk

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
| T03.E | Elevation of Privilege | Metastore ownership and CREATE_CATALOG, CREATE_EXTERNAL_LOCATION, CREATE_STORAGE_CREDENTIAL, MANAGE_ALLOWLIST go to a single admin principal, and the two metastore.json files name different principals | Privileged User | DF09 | Align the metastore owner across stacks and split privileges by role | Open |

#### Tier 3 — Defense-in-Depth

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
| T03.T | Tampering | Pipeline uses the deploy identity for account-level calls, so a compromised pipeline can rebind the metastore and NCC or change ownership | DeployManagedIdentity Compromise | DF09 | Use a dedicated account-admin service principal with minimum privileges and audit it | Open |

#### Categories Not Applicable

| Category | Justification |
|----------|---------------|
| Spoofing | Identity of the external service is established by vendor TLS endpoints and is not configurable in this repository. |
| Repudiation | Audit logging of the vendor service is the vendor's responsibility; repo-side logging gaps are tracked on the consuming components. |
| Information Disclosure | Data held by the vendor service is governed by vendor controls; repo-side exposure is tracked on the consuming components. |
| Denial of Service | Availability is governed by the vendor SLA and is out of scope for this repository. |
| Abuse | No feature of the external service is exposed to misuse beyond what is covered by the threats above. |

## GitHubRepository

**Trust Boundary:** GitHub
**Role:** Private repository holding stacks, tfvars, workflows, CODEOWNERS, committed binaries
**Data Flows:** DF02, DF03, DF04, DF13
**Pod Co-location:** N/A

### STRIDE-A Analysis

#### Tier 1 — Direct Exposure (No Prerequisites)

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 1 threats identified.*

#### Tier 2 — Conditional Risk

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
| T04.T | Tampering | Merge without passing CI: `requiredStatusChecks_gh` is empty and commit signing is not required, so a PR can merge and trigger apply | Authenticated User | DF03 | Add required status checks, signed commits and per-environment apply branch patterns | Open |
| T04.R | Repudiation | Unsigned commits and empty approver teams let git history and approvals be attributed weakly or forged | Authenticated User | DF02 | Require signed commits and populate `approvers_gh` | Open |
| T04.I | Information Disclosure | Subscription IDs, Databricks account ID, workspace profile and a personal email are committed | Authenticated User | DF02 | Move identifiers to environment variables and remove personal data | Open |
| T04.T2 | Tampering | Committed jar and wheel binaries cannot be reviewed in a PR and the wheel is installed without a hash | Authenticated User | DF02 | Fetch pinned, hashed artifacts from a private feed and delete binaries from git | Open |

#### Tier 3 — Defense-in-Depth

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 3 threats identified.*

#### Categories Not Applicable

| Category | Justification |
|----------|---------------|
| Spoofing | Access is by Entra ID identities and Azure RBAC; identity spoofing is tracked on AzureAD and the OIDC components. |
| Denial of Service | Availability of the store follows the Azure Storage platform SLA and no additional DoS path was found in the repository. |
| Elevation of Privilege | Privilege paths to this store run through role assignments tracked on DeployManagedIdentity and DatabricksAccessConnector. |
| Abuse | No business-logic or feature misuse path was identified for this store beyond the threats above. |

## StackWorkflows

**Trust Boundary:** GitHub
**Role:** Seven caller workflows that map branch and event to environment and call the shared pipeline
**Data Flows:** DF04, DF05
**Pod Co-location:** N/A

### STRIDE-A Analysis

#### Tier 1 — Direct Exposure (No Prerequisites)

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 1 threats identified.*

#### Tier 2 — Conditional Risk

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
| T05.T | Tampering | Push to `feature/**` and `pull_request` events run the branch's own Terraform against Azure with OIDC and the module PAT | Authenticated User | DF04 | Gate plan with environment reviewers and read-only plan identity | Open |
| T05.E | Elevation of Privilege | `id-token: write`, `pull-requests: write`, `security-events: write` and `actions: read` are granted at workflow and job level on every trigger | Authenticated User | DF04 | Scope permissions per job and drop unused write scopes | Open |
| T05.I | Information Disclosure | Plan output is posted to the PR, exposing resource attributes not marked sensitive to all repository readers | Authenticated User | DF04 | Post a plan summary only and mark outputs sensitive | Open |
| T05.A | Abuse | `workflow_dispatch` lets any writer run the pipeline from an arbitrary branch against the dev environment | Authenticated User | DF04 | Restrict dispatch to protected branches or add environment approval | Open |

#### Tier 3 — Defense-in-Depth

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 3 threats identified.*

#### Categories Not Applicable

| Category | Justification |
|----------|---------------|
| Spoofing | The component has no independent identity surface in this repo; identity threats are tracked on AzureAD and DeployManagedIdentity. |
| Repudiation | Logging gaps are consolidated under the diagnostic logging finding. |
| Denial of Service | No additional denial of service path beyond the threats above was identified; platform limits apply. |

## SharedCICDPipeline

**Trust Boundary:** GitHub
**Role:** Reusable workflow in dataopsdon/terraform-azure-cicd-bricks: init, fmt, validate, Checkov, plan, apply
**Data Flows:** DF05, DF06, DF07, DF08, DF09, DF10
**Pod Co-location:** N/A

### STRIDE-A Analysis

#### Tier 1 — Direct Exposure (No Prerequisites)

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 1 threats identified.*

#### Tier 2 — Conditional Risk

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
| T06.T | Tampering | All callers use `_terraform-pipeline.yml@main`; a change in the CI/CD repo runs with the deploy identity in every stack | Privileged User | DF05 | Pin to a commit SHA and set `shaPinningRequired_gh: true` | Open |
| T06.E | Elevation of Privilege | Apply job runs arbitrary Terraform (provisioners, external data) as the Owner-scoped identity | Privileged User | DF08 | Constrain deploy privileges and review provider and provisioner changes | Open |
| T06.S | Spoofing | Static `MODULE_REPO_PAT` is passed to every reusable-workflow call outside the OIDC model | Authenticated User | DF05 | Replace with a GitHub App token or read-only deploy key | Open |
| T06.I | Information Disclosure | Plan binary `<env>-plan` and text are uploaded as artifacts and embed sensitive values | Authenticated User | DF05 | Shorten artifact retention, encrypt plans and mark values sensitive | Open |
| T06.D | Denial of Service | No `concurrency` group in callers, so overlapping runs contend for the state lock and block deployments | Authenticated User | DF07 | Add `concurrency` per stack and environment | Open |

#### Tier 3 — Defense-in-Depth

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 3 threats identified.*

#### Categories Not Applicable

| Category | Justification |
|----------|---------------|
| Repudiation | Logging gaps are consolidated under the diagnostic logging finding. |
| Abuse | No business-logic or feature misuse path beyond the threats above was identified. |

## DeployManagedIdentity

**Trust Boundary:** AzureManagement
**Role:** User-assigned managed identities for build (Reader) and deploy (Owner) trusted by GitHub OIDC
**Data Flows:** DF11, DF12
**Pod Co-location:** N/A

### STRIDE-A Analysis

#### Tier 1 — Direct Exposure (No Prerequisites)

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 1 threats identified.*

#### Tier 2 — Conditional Risk

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
| T07.S | Spoofing | Apply federated credential trusts `environment:<env>/apply`; both `main` and `develop` may use it and `approvers_gh` is empty in the committed config | Privileged User | DF11 | Limit `applyBranchPatterns_gh` per environment and set approvers | Open |
| T07.R | Repudiation | Sign-ins and token use by the managed identities are not exported or alerted | Privileged User | DF11 | Send Entra sign-in logs for workload identities to Log Analytics | Open |

#### Tier 3 — Defense-in-Depth

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
| T07.E | Elevation of Privilege | Plain Owner on the subscription and on the state resource group is assigned to the deploy identity | SharedCICDPipeline Compromise | DF11 | Use conditional Owner or scoped Contributor plus constrained User Access Administrator | Open |

#### Categories Not Applicable

| Category | Justification |
|----------|---------------|
| Tampering | No additional tampering path beyond the threats above was identified in the repository code. |
| Information Disclosure | No additional information disclosure path beyond the threats above was identified. |
| Denial of Service | No additional denial of service path beyond the threats above was identified; platform limits apply. |
| Abuse | No business-logic or feature misuse path beyond the threats above was identified. |

## TerraformStateStorage

**Trust Boundary:** AzureManagement
**Role:** Azure Storage account holding all stack state and cross-stack remote state
**Data Flows:** DF07, DF14
**Pod Co-location:** N/A

### STRIDE-A Analysis

#### Tier 1 — Direct Exposure (No Prerequisites)

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 1 threats identified.*

#### Tier 2 — Conditional Risk

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
| T08.I | Information Disclosure | State holds VM admin passwords and IDs and the account has public network access with Entra RBAC as the only barrier | Authenticated User | DF07 | Disable public access, add private endpoint, remove secrets from state | Open |
| T08.T | Tampering | Build (plan) identity has write access to state, so PR plans can poison state used by apply | Authenticated User | DF07 | Give plan Storage Blob Data Reader only | Open |
| T08.D | Denial of Service | Only 7-day container delete retention is configured; no blob versioning, soft delete or lock | Privileged User | DF07 | Enable versioning, soft delete and a CanNotDelete lock | Open |
| T08.R | Repudiation | No storage diagnostic logs for state reads and writes | Authenticated User | DF07 | Enable StorageBlobLogs for the state account | Open |

#### Tier 3 — Defense-in-Depth

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
| T08.E | Elevation of Privilege | Owner on the state resource group lets the deploy identity regenerate keys and change network rules on the account holding all state | DeployManagedIdentity Compromise | DF07 | Scope deploy roles to blob data only on the state account | Open |

#### Categories Not Applicable

| Category | Justification |
|----------|---------------|
| Spoofing | Access is by Entra ID identities and Azure RBAC; identity spoofing is tracked on AzureAD and the OIDC components. |
| Abuse | No business-logic or feature misuse path was identified for this store beyond the threats above. |

## BootstrapTerraform

**Trust Boundary:** DeveloperWorkstation
**Role:** One-time bootstrap that creates state storage, managed identities, role assignments, GitHub rulesets and teams
**Data Flows:** DF12, DF13, DF14
**Pod Co-location:** N/A

### STRIDE-A Analysis

#### Tier 1 — Direct Exposure (No Prerequisites)

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 1 threats identified.*

#### Tier 2 — Conditional Risk

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 2 threats identified.*

#### Tier 3 — Defense-in-Depth

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
| T09.E | Elevation of Privilege | Bootstrap uses a classic GitHub PAT with `repo`, `admin:org`, `workflow` scopes prompted at run time | Admin Credentials | DF13 | Use a fine-grained app token and revoke after bootstrap | Open |
| T09.T | Tampering | Bootstrap writes Owner role assignments and rulesets; a misconfigured run grants unconstrained Owner or weakens guardrails | Admin Credentials | DF12 | Use the conditional Owner and review rulesets after each run | Open |
| T09.I | Information Disclosure | Bootstrap state and logs may retain the prompted `ghPAT` value | Host/OS Access | DF13 | Store bootstrap state in the encrypted state account and scrub logs | Open |

#### Categories Not Applicable

| Category | Justification |
|----------|---------------|
| Spoofing | The component has no independent identity surface in this repo; identity threats are tracked on AzureAD and DeployManagedIdentity. |
| Repudiation | Logging gaps are consolidated under the diagnostic logging finding. |
| Denial of Service | No additional denial of service path beyond the threats above was identified; platform limits apply. |
| Abuse | No business-logic or feature misuse path beyond the threats above was identified. |

## DevContainer

**Trust Boundary:** DeveloperWorkstation
**Role:** Ubuntu dev container with Azure CLI, Terraform, gh, Checkov and the Ignition CLI; mounts host ~/.azure
**Data Flows:** DF01, DF02
**Pod Co-location:** N/A

### STRIDE-A Analysis

#### Tier 1 — Direct Exposure (No Prerequisites)

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 1 threats identified.*

#### Tier 2 — Conditional Risk

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 2 threats identified.*

#### Tier 3 — Defense-in-Depth

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
| T10.I | Information Disclosure | Host `~/.azure` is bind-mounted and `GH_TOKEN` is forwarded, exposing Azure CLI refresh tokens and a GitHub token to every process, extension and feature in the container | Host/OS Access | DF01 | Use a container-local Azure CLI volume and a fine-grained short-lived token | Open |
| T10.T | Tampering | Features at `latest`, `curl | sh` uv install and an unhashed wheel run with the engineer's credentials | Host/OS Access | DF02 | Pin features and verify hashes | Open |

#### Categories Not Applicable

| Category | Justification |
|----------|---------------|
| Spoofing | The component has no independent identity surface in this repo; identity threats are tracked on AzureAD and DeployManagedIdentity. |
| Repudiation | Logging gaps are consolidated under the diagnostic logging finding. |
| Denial of Service | No additional denial of service path beyond the threats above was identified; platform limits apply. |
| Elevation of Privilege | No additional privilege escalation path beyond the threats above was identified. |
| Abuse | No business-logic or feature misuse path beyond the threats above was identified. |

## PlatformScripts

**Trust Boundary:** DeveloperWorkstation
**Role:** Operator and template shell scripts: UC cleanup, Terraform install/destroy, SPN generator, backend creation
**Data Flows:** DF15, DF16
**Pod Co-location:** N/A

### STRIDE-A Analysis

#### Tier 1 — Direct Exposure (No Prerequisites)

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 1 threats identified.*

#### Tier 2 — Conditional Risk

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 2 threats identified.*

#### Tier 3 — Defense-in-Depth

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
| T11.E | Elevation of Privilege | `azp-spn-generator.sh` creates ten SPNs with Owner on the tenant root management group using a client secret login | Admin Credentials | DF16 | Remove the script or use OIDC and a narrow scope | Open |
| T11.T | Tampering | `tf-destroy.sh` runs `terraform destroy -auto-approve` and deletes management groups on failure | Admin Credentials | DF16 | Remove auto-approve and management-group deletion | Open |
| T11.T2 | Tampering | `tf-install.sh` downloads Terraform and installs it with `sudo` without checksum or signature verification | Host/OS Access | DF16 | Verify SHA256SUMS and signature before install | Open |
| T11.A | Abuse | `cleanup-old-uc-objects.sh` force-deletes catalogs, locations and credentials with a hard-coded profile and a `-y` bypass | Host/OS Access | DF15 | Require an explicit profile and typed confirmation | Open |

#### Categories Not Applicable

| Category | Justification |
|----------|---------------|
| Spoofing | The component has no independent identity surface in this repo; identity threats are tracked on AzureAD and DeployManagedIdentity. |
| Repudiation | Logging gaps are consolidated under the diagnostic logging finding. |
| Information Disclosure | No additional information disclosure path beyond the threats above was identified. |
| Denial of Service | No additional denial of service path beyond the threats above was identified; platform limits apply. |

## HubDatabricksWorkspace

**Trust Boundary:** HubNetwork
**Role:** Premium Databricks workspace in the hub VNet (secure cluster connectivity, public access on, browser auth private endpoint)
**Data Flows:** DF21, DF29, DF34
**Pod Co-location:** N/A

### STRIDE-A Analysis

#### Tier 1 — Direct Exposure (No Prerequisites)

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 1 threats identified.*

#### Tier 2 — Conditional Risk

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
| T12.S | Spoofing | Public endpoint with no IP access list or Conditional Access evidence exposes sign-in to credential attacks | Authenticated User | DF34 | Disable public access or add IP access lists and MFA | Open |
| T12.I | Information Disclosure | `public_network_access_enabled = true` and `AllRules` NSG mode allow data and token use from any network | Authenticated User | DF34 | Set public access false and NoAzureDatabricksRules | Open |
| T12.E | Elevation of Privilege | Hub workspace has no Terraform-managed admin group, UC binding or cluster policy; the deploying identity stays admin | Privileged User | DF34 | Manage admin assignment and policies for the hub workspace | Open |
| T12.R | Repudiation | No audit log delivery or system tables for the hub workspace | Authenticated User | DF29 | Enable audit logs and system tables | Open |

#### Tier 3 — Defense-in-Depth

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 3 threats identified.*

#### Categories Not Applicable

| Category | Justification |
|----------|---------------|
| Tampering | No additional tampering path beyond the threats above was identified in the repository code. |
| Denial of Service | No additional denial of service path beyond the threats above was identified; platform limits apply. |
| Abuse | No business-logic or feature misuse path beyond the threats above was identified. |

## HubBastion

**Trust Boundary:** HubNetwork
**Role:** Azure Bastion Standard with public IP, IP connect and native-client tunnelling reaching peered VNets
**Data Flows:** DF17, DF18, DF19
**Pod Co-location:** N/A

### STRIDE-A Analysis

#### Tier 1 — Direct Exposure (No Prerequisites)

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 1 threats identified.*

#### Tier 2 — Conditional Risk

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
| T13.E | Elevation of Privilege | IP connect and tunnelling let an Entra user with Bastion rights reach any IP in peered VNets, including the SQL VM and private endpoints | Authenticated User | DF17 | Disable IP connect and tunnelling or restrict by role and JIT | Open |
| T13.R | Repudiation | No Bastion diagnostic or session logs | Authenticated User | DF17 | Enable BastionAuditLogs | Open |
| T13.T | Tampering | `AzureBastionSubnet` has no NSG, leaving the subnet unfiltered | Authenticated User | DF17 | Attach the Microsoft-recommended Bastion NSG | Open |

#### Tier 3 — Defense-in-Depth

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 3 threats identified.*

#### Categories Not Applicable

| Category | Justification |
|----------|---------------|
| Spoofing | The component has no independent identity surface in this repo; identity threats are tracked on AzureAD and DeployManagedIdentity. |
| Information Disclosure | No additional information disclosure path beyond the threats above was identified. |
| Denial of Service | No additional denial of service path beyond the threats above was identified; platform limits apply. |
| Abuse | No business-logic or feature misuse path beyond the threats above was identified. |

## HubPrivateDNSResolver

**Trust Boundary:** HubNetwork
**Role:** Private DNS resolver (inbound 10.10.0.132) and the privatelink and internal private DNS zones
**Data Flows:** DF30, DF31
**Pod Co-location:** N/A

### STRIDE-A Analysis

#### Tier 1 — Direct Exposure (No Prerequisites)

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 1 threats identified.*

#### Tier 2 — Conditional Risk

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
| T14.D | Denial of Service | Resolver IP `10.10.0.132` is hard-coded in four places with a single inbound endpoint; change or failure breaks private resolution for all VNets | Internal Network | DF31 | Read the IP from outputs and add a second endpoint | Open |
| T14.T | Tampering | Private zone links and records are managed through variables; a wrong link or record edit redirects private names | Privileged User | DF30 | Lock zones and limit RBAC to the platform team | Open |

#### Tier 3 — Defense-in-Depth

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 3 threats identified.*

#### Categories Not Applicable

| Category | Justification |
|----------|---------------|
| Spoofing | The component has no independent identity surface in this repo; identity threats are tracked on AzureAD and DeployManagedIdentity. |
| Repudiation | Logging gaps are consolidated under the diagnostic logging finding. |
| Information Disclosure | No additional information disclosure path beyond the threats above was identified. |
| Elevation of Privilege | No additional privilege escalation path beyond the threats above was identified. |
| Abuse | No business-logic or feature misuse path beyond the threats above was identified. |

## SpokeDatabricksWorkspace

**Trust Boundary:** SpokeNetwork
**Role:** Premium Databricks workspace in the spoke VNet with NAT egress, Unity Catalog and the databricks_ui_api private endpoint
**Data Flows:** DF10, DF15, DF20, DF22, DF23, DF25, DF26, DF27, DF28, DF31, DF35
**Pod Co-location:** N/A

### STRIDE-A Analysis

#### Tier 1 — Direct Exposure (No Prerequisites)

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 1 threats identified.*

#### Tier 2 — Conditional Risk

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
| T15.S | Spoofing | Public endpoint with Entra SSO and no IP access list exposes sign-in | Authenticated User | DF22 | Disable public access or add IP access lists | Open |
| T15.I | Information Disclosure | NAT gateway egress is unrestricted, so notebook code can send lake data to any internet host | Authenticated User | DF25 | Add firewall FQDN allow-list or serverless egress policy | Open |
| T15.E | Elevation of Privilege | `databricks_admins` has ALL_PRIVILEGES and MANAGE on every catalog and workspace ADMIN | Privileged User | DF35 | Split roles and grant least privilege per layer | Open |
| T15.T | Tampering | Cluster policy templates fix `blockSelfJoins=false` and cluster JSON disables local disk encryption | Authenticated User | DF10 | Remove the override and enforce encryption | Open |
| T15.R | Repudiation | No audit log delivery or system tables enabled in Terraform | Authenticated User | DF22 | Enable audit logs and system tables | Open |
| T15.D | Denial of Service | Pool `max_capacity: 20` and policies without budgets let any creator consume quota | Authenticated User | DF22 | Add policy caps and workspace budgets | Open |

#### Tier 3 — Defense-in-Depth

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 3 threats identified.*

#### Categories Not Applicable

| Category | Justification |
|----------|---------------|
| Abuse | No business-logic or feature misuse path beyond the threats above was identified. |

## DatabricksAccessConnector

**Trust Boundary:** SpokeNetwork
**Role:** Databricks access connector with system-assigned identity used by the Unity Catalog storage credential
**Data Flows:** DF23, DF24
**Pod Co-location:** N/A

### STRIDE-A Analysis

#### Tier 1 — Direct Exposure (No Prerequisites)

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 1 threats identified.*

#### Tier 2 — Conditional Risk

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
| T16.E | Elevation of Privilege | Connector identity has account-wide Blob Data Contributor; any principal granted its credential reads and writes all layers | Privileged User | DF24 | Scope roles per container and per credential | Open |
| T16.T | Tampering | Cross-workspace reuse of the storage credential is blocked by `ISOLATION_MODE_ISOLATED` and a workspace binding | Privileged User | DF23 | Keep isolation mode and workspace binding | Mitigated |

#### Tier 3 — Defense-in-Depth

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 3 threats identified.*

#### Categories Not Applicable

| Category | Justification |
|----------|---------------|
| Spoofing | The component has no independent identity surface in this repo; identity threats are tracked on AzureAD and DeployManagedIdentity. |
| Repudiation | Logging gaps are consolidated under the diagnostic logging finding. |
| Information Disclosure | No additional information disclosure path beyond the threats above was identified. |
| Denial of Service | No additional denial of service path beyond the threats above was identified; platform limits apply. |
| Abuse | No business-logic or feature misuse path beyond the threats above was identified. |

## DatabricksApp

**Trust Boundary:** SpokeNetwork
**Role:** Databricks App bound to a serverless SQL warehouse and optional secrets, with on-behalf-of-user SQL scope
**Data Flows:** DF27
**Pod Co-location:** N/A

### STRIDE-A Analysis

#### Tier 1 — Direct Exposure (No Prerequisites)

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 1 threats identified.*

#### Tier 2 — Conditional Risk

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
| T17.E | Elevation of Privilege | On-behalf-of `sql` scope and both app groups set to `databricks_admins` give admins app and warehouse rights | Privileged User | DF27 | Separate manager and user groups | Open |
| T17.I | Information Disclosure | Secret scope module grants MANAGE to `users`, exposing app-bound secrets to every workspace user | Authenticated User | DF27 | Restrict scope ACLs to admins and the app principal | Open |
| T17.T | Tampering | App source is deployed from a workspace path writable by users with folder access | Authenticated User | DF27 | Lock the source folder and deploy from CI | Open |

#### Tier 3 — Defense-in-Depth

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 3 threats identified.*

#### Categories Not Applicable

| Category | Justification |
|----------|---------------|
| Spoofing | The component has no independent identity surface in this repo; identity threats are tracked on AzureAD and DeployManagedIdentity. |
| Repudiation | Logging gaps are consolidated under the diagnostic logging finding. |
| Denial of Service | No additional denial of service path beyond the threats above was identified; platform limits apply. |
| Abuse | No business-logic or feature misuse path beyond the threats above was identified. |

## SpokeDataLake

**Trust Boundary:** SpokeNetwork
**Role:** ADLS Gen2 account with bronze, silver and gold containers; public access on, dfs private endpoint, shared key off
**Data Flows:** DF24, DF25
**Pod Co-location:** N/A

### STRIDE-A Analysis

#### Tier 1 — Direct Exposure (No Prerequisites)

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 1 threats identified.*

#### Tier 2 — Conditional Risk

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
| T18.I | Information Disclosure | Public network access with default Allow leaves dfs endpoint open to any network with only Entra RBAC | Authenticated User | DF25 | Set default Deny and disable public access | Open |
| T18.T | Tampering | No blob versioning or immutability is declared for bronze, silver and gold | Authenticated User | DF25 | Enable versioning and immutability policies | Open |
| T18.D | Denial of Service | No resource lock or soft delete configuration is declared; mass delete or ransomware is recoverable only by platform defaults | Authenticated User | DF25 | Add CanNotDelete lock and soft delete | Open |
| T18.R | Repudiation | No storage diagnostic logging for data-plane access | Authenticated User | DF25 | Enable StorageBlobLogs | Open |

#### Tier 3 — Defense-in-Depth

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 3 threats identified.*

#### Categories Not Applicable

| Category | Justification |
|----------|---------------|
| Spoofing | Access is by Entra ID identities and Azure RBAC; identity spoofing is tracked on AzureAD and the OIDC components. |
| Elevation of Privilege | Privilege paths to this store run through role assignments tracked on DeployManagedIdentity and DatabricksAccessConnector. |
| Abuse | No business-logic or feature misuse path was identified for this store beyond the threats above. |

## SpokeCSVStorage

**Trust Boundary:** SpokeNetwork
**Role:** Separate storage account hosting CSV files; public access on, blob private endpoint, shared key off
**Data Flows:** DF26
**Pod Co-location:** N/A

### STRIDE-A Analysis

#### Tier 1 — Direct Exposure (No Prerequisites)

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 1 threats identified.*

#### Tier 2 — Conditional Risk

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
| T19.I | Information Disclosure | Public network access with default Allow exposes the blob endpoint to any network | Authenticated User | DF26 | Set default Deny and disable public access | Open |
| T19.T | Tampering | Anonymous container access is not explicitly disabled in configuration; the module default is relied upon | Authenticated User | DF26 | Set `allow_nested_items_to_be_public = false` explicitly | Open |

#### Tier 3 — Defense-in-Depth

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 3 threats identified.*

#### Categories Not Applicable

| Category | Justification |
|----------|---------------|
| Spoofing | Access is by Entra ID identities and Azure RBAC; identity spoofing is tracked on AzureAD and the OIDC components. |
| Repudiation | Logging gaps are consolidated under the diagnostic logging finding. |
| Denial of Service | Availability of the store follows the Azure Storage platform SLA and no additional DoS path was found in the repository. |
| Elevation of Privilege | Privilege paths to this store run through role assignments tracked on DeployManagedIdentity and DatabricksAccessConnector. |
| Abuse | No business-logic or feature misuse path was identified for this store beyond the threats above. |

## SharedJumpbox

**Trust Boundary:** SharedNetwork
**Role:** Windows Server 2025 jump box, no public IP, reached through Bastion, used to browse private workspaces
**Data Flows:** DF18, DF20, DF21, DF30, DF32
**Pod Co-location:** N/A

### STRIDE-A Analysis

#### Tier 1 — Direct Exposure (No Prerequisites)

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 1 threats identified.*

#### Tier 2 — Conditional Risk

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
| T20.E | Elevation of Privilege | Jump box is the single path into private workspaces and sits on a subnet without NSG, reachable from all peered VNets through Bastion | Internal Network | DF18 | Add an NSG allowing RDP only from Bastion | Open |
| T20.A | Abuse | Unrestricted NAT egress from the jump box can stage exfiltration of data viewed in private workspaces | Internal Network | DF20 | Route egress through a firewall with allow-list | Open |

#### Tier 3 — Defense-in-Depth

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
| T20.S | Spoofing | Generated local admin password lives in state and outputs next to Entra sign-in | TerraformStateStorage Compromise | DF32 | Remove the password output and rely on Entra ID | Open |
| T20.I | Information Disclosure | Encryption at host is disabled by default for the jump box disks and caches | Host/OS Access | DF18 | Enable encryption at host | Open |

#### Categories Not Applicable

| Category | Justification |
|----------|---------------|
| Tampering | No additional tampering path beyond the threats above was identified in the repository code. |
| Repudiation | Logging gaps are consolidated under the diagnostic logging finding. |
| Denial of Service | No additional denial of service path beyond the threats above was identified; platform limits apply. |

## SharedSQLVM

**Trust Boundary:** SharedNetwork
**Role:** Windows VM with SQL Server Developer edition and SQL IaaS agent (Full), reached through Bastion and peering
**Data Flows:** DF19, DF33
**Pod Co-location:** N/A

### STRIDE-A Analysis

#### Tier 1 — Direct Exposure (No Prerequisites)

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
*No Tier 1 threats identified.*

#### Tier 2 — Conditional Risk

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
| T21.T | Tampering | SQL listener is reachable from every peered VNet because the `sql` subnet has no NSG | Internal Network | DF19 | Add an NSG limiting 1433 to approved sources | Open |

#### Tier 3 — Defense-in-Depth

| ID | Category | Threat | Prerequisites | Affected Flow | Mitigation | Status |
|----|----------|--------|---------------|---------------|------------|--------|
| T21.S | Spoofing | Generated local admin password lives in state and outputs | TerraformStateStorage Compromise | DF33 | Remove the password output and rotate | Open |
| T21.I | Information Disclosure | Encryption at host disabled, so SQL temp and cache data is unencrypted at the host layer | Host/OS Access | DF19 | Enable encryption at host | Open |
| T21.D | Denial of Service | No backup or recovery configuration is declared; Developer edition is not licensed for production | Admin Credentials | DF19 | Add Azure Backup and use a licensed edition | Open |

#### Categories Not Applicable

| Category | Justification |
|----------|---------------|
| Repudiation | Logging gaps are consolidated under the diagnostic logging finding. |
| Elevation of Privilege | No additional privilege escalation path beyond the threats above was identified. |
| Abuse | No business-logic or feature misuse path beyond the threats above was identified. |
