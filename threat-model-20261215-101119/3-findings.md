# Security Findings

---

## Tier 1 — Direct Exposure (No Prerequisites)

*No Tier 1 findings identified for this repository.*

---

## Tier 2 — Conditional Risk (Authenticated / Single Prerequisite)

### FIND-01: Branch and PR workflows run unreviewed Terraform with cloud credentials

| Attribute | Value |
|-----------|-------|
| SDL Bugbar Severity | Important |
| CVSS 4.0 | 7.6 (CVSS:4.0/AV:N/AC:L/AT:N/PR:L/UI:N/VC:H/VI:L/VA:N/SC:H/SI:L/SA:N) |
| CWE | [CWE-94](https://cwe.mitre.org/data/definitions/94.html): Improper Control of Generation of Code ('Code Injection') |
| OWASP | A08:2025 – Software or Data Integrity Failures |
| Exploitation Prerequisites | Authenticated User |
| Exploitability Tier | Tier 2 — Conditional Risk |
| Remediation Effort | Medium |
| Mitigation Type | Standard Mitigation |
| Component | StackWorkflows |
| Related Threats | [T01.S](2-stride-analysis.md#azuread), [T05.T](2-stride-analysis.md#stackworkflows), [T05.E](2-stride-analysis.md#stackworkflows), [T05.I](2-stride-analysis.md#stackworkflows), [T05.A](2-stride-analysis.md#stackworkflows), [T06.S](2-stride-analysis.md#sharedcicdpipeline), [T06.I](2-stride-analysis.md#sharedcicdpipeline), [T08.T](2-stride-analysis.md#terraformstatestorage) |

#### Description

Every caller workflow fires on `push` to `feature/**`, on `pull_request` and on `workflow_dispatch`, and each job declares `id-token: write` and forwards the static `MODULE_REPO_PAT` secret to the shared pipeline. The pipeline runs `terraform init` and `plan` on the branch's own code, so anyone who can push a branch can add a provider, `external` data source or `local-exec` and run it on a runner that holds an Entra token for the build identity. That identity has Reader on the subscription and Storage Blob Data Contributor (write) on the state account, and the plan job uploads the plan binary and posts plan text to the PR.

#### Evidence

**Prerequisite basis:** Any user with write access to the private repo can push a `feature/**` branch or open a PR; the workflows contain no actor or fork filter (`.github/workflows/hub.yml:25-32`).

- `.github/workflows/hub.yml:25-32` — triggers `pull_request` and `workflow_dispatch`; `push` on `feature/**` (lines 17-24).
- `.github/workflows/hub.yml:35,52` — `id-token: write` at workflow and job level; same block in all 7 workflows.
- `.github/workflows/hub.yml:50` — `module_repo_pat: ${{ secrets.MODULE_REPO_PAT }}` passed to every reusable-workflow call.
- `scripts/setup-github-oidc.ps1:108,110` — build identity: Reader on the subscription and Storage Blob Data Contributor on the state account.
- `templates/scripts/tf-plan.sh:21,31,37` — plan binary `<env>-plan` and `<env>-plan.txt` written for upload and PR comment.

#### Remediation

1) Give the plan identity read-only access to state (Storage Blob Data Reader) and run plan with `-lock=false`. 2) Require reviewer approval on the `dev` and `prd` plan environments, not only `*/apply`. 3) Restrict the plan federated subject to `refs/heads/develop` and `refs/heads/main` plus PRs from the same repo, using the `job_workflow_ref` and `ref` claims. 4) Replace `MODULE_REPO_PAT` with a GitHub App token or a read-only deploy key scoped to the module repo. 5) Mark outputs `sensitive` and stop posting full plan text to PRs, or limit it to a summary.

#### Verification

Open a test PR that adds `data "external"` echoing `$ACTIONS_ID_TOKEN_REQUEST_URL`; plan must be blocked by environment approval or fail to obtain a token. Confirm the build identity cannot write to the state container (`az role assignment list --assignee <build-client-id>`).

### FIND-02: Terraform state account allows public access and holds plaintext VM admin passwords

| Attribute | Value |
|-----------|-------|
| SDL Bugbar Severity | Important |
| CVSS 4.0 | 7.1 (CVSS:4.0/AV:N/AC:L/AT:N/PR:L/UI:N/VC:H/VI:N/VA:N/SC:N/SI:N/SA:N) |
| CWE | [CWE-922](https://cwe.mitre.org/data/definitions/922.html): Insecure Storage of Sensitive Information |
| OWASP | A02:2025 – Security Misconfiguration |
| Exploitation Prerequisites | Authenticated User |
| Exploitability Tier | Tier 2 — Conditional Risk |
| Remediation Effort | Medium |
| Mitigation Type | Standard Mitigation |
| Component | TerraformStateStorage |
| Related Threats | [T08.I](2-stride-analysis.md#terraformstatestorage), [T08.D](2-stride-analysis.md#terraformstatestorage) |

#### Description

The bootstrap configuration sets `stateStoragePublic_network_access_enabled: true`, so the account that stores all stack state is reachable from the internet with only Entra ID RBAC in front of it. The state contains the generated Windows admin passwords for the jump box and SQL VM, plus resource IDs and Databricks identifiers, and the build and deploy identities both have data-plane write access. Anyone who obtains a token for an identity with a blob role, for example through the PR path in FIND-01, can read every secret in state from any network.

#### Evidence

**Prerequisite basis:** Account is reachable at `<account>.blob.core.windows.net` from any network (public access enabled); Entra ID RBAC is the only barrier, so the prerequisite is a token with a blob data role (`bootstrap/terraform/config.yaml:31`).

- `bootstrap/terraform/config.yaml:31` — `stateStoragePublic_network_access_enabled: true`.
- `stacks/shared/terraform/main.tf:107,162` — admin passwords are 'generated by the module and kept in Terraform state'.
- `scripts/setup-github-oidc.ps1:110-111` — both identities get Storage Blob Data Contributor on the state account.
- `templates/scripts/azp-backend.sh:58-59` — only container delete retention (7 days) configured; no versioning, no network rules, no private endpoint.

#### Remediation

Disable public network access and add a private endpoint in the hub VNet; allow the GitHub runner path through self-hosted runners or a trusted-service exception. Read state with Storage Blob Data Reader for plan. Enable blob versioning, soft delete and a `CanNotDelete` lock. Remove generated passwords from state by switching the VMs to Entra-only sign-in or an ephemeral/Key Vault-sourced password.

#### Verification

`az storage account show -n <state> --query publicNetworkAccess` returns `Disabled`; `terraform state pull | jq` shows no `admin_password` values.

### FIND-03: Shared pipeline and Terraform dependencies resolve from mutable references

| Attribute | Value |
|-----------|-------|
| SDL Bugbar Severity | Important |
| CVSS 4.0 | 6.9 (CVSS:4.0/AV:N/AC:H/AT:N/PR:H/UI:N/VC:H/VI:H/VA:N/SC:H/SI:H/SA:N) |
| CWE | [CWE-829](https://cwe.mitre.org/data/definitions/829.html): Inclusion of Functionality from Untrusted Control Sphere |
| OWASP | A03:2025 – Software Supply Chain Failures |
| Exploitation Prerequisites | Privileged User |
| Exploitability Tier | Tier 2 — Conditional Risk |
| Remediation Effort | Low |
| Mitigation Type | Standard Mitigation |
| Component | SharedCICDPipeline |
| Related Threats | [T06.T](2-stride-analysis.md#sharedcicdpipeline), [T06.E](2-stride-analysis.md#sharedcicdpipeline) |

#### Description

All seven caller workflows call `_terraform-pipeline.yml@main`, even though the adjacent comment says it is 'pinned to a release'. Anyone with push rights to the CI/CD repository, or whoever compromises such an account, changes the code that executes with the Owner-scoped deploy identity in every stack at the next run. The same pattern appears for providers: only the spoke stack commits a `.terraform.lock.hcl`, `azurerm` has no version constraint in hub and spoke, and `shaPinningRequired_gh` is false.

#### Evidence

**Prerequisite basis:** Requires write or maintainer access to `dataopsdon/terraform-azure-cicd-bricks` (a separate repo), enforced by that repo's own permissions (`cicdRepoMaintainers_gh` in `bootstrap/terraform/config.yaml`).

- `.github/workflows/hub.yml:44-45` — `# Pinned to a release of the shared CI/CD repo - bump deliberately.` followed by `...@main`.
- `.ignition.json` — `"cicd_ref": "main"`.
- `bootstrap/terraform/config.yaml:75` — `shaPinningRequired_gh: false`.
- `stacks/hub/terraform/providers.tf:3-5` — `azurerm` has no `version`; lock file exists only at `stacks/spoke/terraform/.terraform.lock.hcl`.
- `.github/dependabot.yml` — one grouped weekly PR bumps Terraform modules, providers and Actions together.

#### Remediation

Pin the reusable workflow and every third-party action to a full commit SHA and let Dependabot raise PRs for updates; set `shaPinningRequired_gh: true`. Add `required_providers` version constraints for `azurerm` in every stack and commit `.terraform.lock.hcl` for all stacks. Split Dependabot groups so provider and workflow bumps are reviewed separately.

#### Verification

`grep -rn '@main' .github/workflows` returns nothing; `ls stacks/*/terraform/.terraform.lock.hcl` lists every stack.

### FIND-04: Databricks workspaces keep public network access enabled next to private endpoints

| Attribute | Value |
|-----------|-------|
| SDL Bugbar Severity | Moderate |
| CVSS 4.0 | 5.9 (CVSS:4.0/AV:N/AC:L/AT:N/PR:L/UI:N/VC:L/VI:L/VA:N/SC:N/SI:N/SA:N) |
| CWE | [CWE-284](https://cwe.mitre.org/data/definitions/284.html): Improper Access Control |
| OWASP | A01:2025 – Broken Access Control |
| Exploitation Prerequisites | Authenticated User |
| Exploitability Tier | Tier 2 — Conditional Risk |
| Remediation Effort | Medium |
| Mitigation Type | Standard Mitigation |
| Component | SpokeDatabricksWorkspace |
| Related Threats | [T12.S](2-stride-analysis.md#hubdatabricksworkspace), [T12.I](2-stride-analysis.md#hubdatabricksworkspace), [T15.S](2-stride-analysis.md#spokedatabricksworkspace) |

#### Description

Both workspaces are deployed with `public_network_access_enabled = true` and `network_security_group_rules_required = "AllRules"`, with the comment that public access 'stays on next to the private endpoints'. The workspace sign-in and API endpoints are therefore reachable from any network, so private link gives no network barrier and a phished or stolen Entra credential or PAT works from anywhere. No IP access list or Conditional Access constraint is defined in the repo.

#### Evidence

**Prerequisite basis:** Workspace URL resolves publicly and sign-in is delegated to Entra ID, so reaching it needs only network access, and use needs a valid identity (`stacks/spoke/terraform/main.tf:296`).

- `stacks/spoke/terraform/main.tf:296-297` — `public_network_access_enabled = true`, `network_security_group_rules_required = "AllRules"`.
- `stacks/hub/terraform/main.tf:265-266` — identical settings for the hub workspace.
- No `databricks_workspace_conf` or `databricks_ip_access_list` resource exists under `stacks/`.

#### Remediation

Set `public_network_access_enabled = false` and `network_security_group_rules_required = "NoAzureDatabricksRules"` once the jump box path is validated, or at minimum add `databricks_ip_access_list` allow-lists for corporate egress and the NAT IP. Enforce Conditional Access with MFA and compliant device for the Databricks enterprise app.

#### Verification

`az databricks workspace show --query publicNetworkAccess` returns `Disabled`; the public URL returns an access-denied page from an outside network.

### FIND-05: Data lake and CSV storage accounts allow public network access with default Allow

| Attribute | Value |
|-----------|-------|
| SDL Bugbar Severity | Moderate |
| CVSS 4.0 | 5.7 (CVSS:4.0/AV:N/AC:L/AT:N/PR:L/UI:N/VC:H/VI:N/VA:N/SC:N/SI:N/SA:N) |
| CWE | [CWE-668](https://cwe.mitre.org/data/definitions/668.html): Exposure of Resource to Wrong Sphere |
| OWASP | A02:2025 – Security Misconfiguration |
| Exploitation Prerequisites | Authenticated User |
| Exploitability Tier | Tier 2 — Conditional Risk |
| Remediation Effort | Medium |
| Mitigation Type | Standard Mitigation |
| Component | SpokeDataLake |
| Related Threats | [T18.I](2-stride-analysis.md#spokedatalake), [T18.T](2-stride-analysis.md#spokedatalake), [T18.D](2-stride-analysis.md#spokedatalake), [T19.I](2-stride-analysis.md#spokecsvstorage), [T19.T](2-stride-analysis.md#spokecsvstorage) |

#### Description

The ADLS Gen2 account that backs the bronze, silver and gold catalogs and the CSV account both set `public_network_access_enabled = true` with `network_rules.default_action = "Allow"`, leaving the dfs and blob endpoints open to every network. `shared_access_key_enabled = false` is a real control that removes key and SAS access, but any Entra identity holding a data role, including a leaked token for the access connector's principal, can read or write all layers from the internet. No versioning, immutability or delete lock is declared for the lake.

#### Evidence

**Prerequisite basis:** Endpoints are public with Entra ID RBAC as the only barrier (`stacks/spoke/terraform/main.tf:184-189`).

- `stacks/spoke/terraform/main.tf:184-189` — data lake: `public_network_access_enabled = true`, `default_action = "Allow"`, `shared_access_key_enabled = false` (control, line 185).
- `stacks/spoke/terraform/main.tf:244-249` — CSV account: same settings.
- `stacks/spoke/terraform/main.tf:203` — connector identity holds `Storage Blob Data Contributor` on the whole account.

#### Remediation

Set `public_network_access_enabled = false` and `default_action = "Deny"` with `bypass = ["AzureServices"]` only where required; keep the private endpoints. Add blob versioning, soft delete, container immutability for bronze and a `CanNotDelete` lock. Assign roles per container instead of account-wide.

#### Verification

`az storage account show -n <lake> --query "{p:publicNetworkAccess,d:networkRuleSet.defaultAction}"` returns `Disabled`/`Deny`; a data-plane call from an outside IP gets 403.

### FIND-06: Repository guardrails leave merge and apply approvals weak

| Attribute | Value |
|-----------|-------|
| SDL Bugbar Severity | Moderate |
| CVSS 4.0 | 5.5 (CVSS:4.0/AV:N/AC:L/AT:N/PR:L/UI:N/VC:N/VI:H/VA:N/SC:N/SI:H/SA:N) |
| CWE | [CWE-693](https://cwe.mitre.org/data/definitions/693.html): Protection Mechanism Failure |
| OWASP | A06:2025 – Insecure Design |
| Exploitation Prerequisites | Authenticated User |
| Exploitability Tier | Tier 2 — Conditional Risk |
| Remediation Effort | Low |
| Mitigation Type | Standard Mitigation |
| Component | GitHubRepository |
| Related Threats | [T04.T](2-stride-analysis.md#githubrepository), [T04.R](2-stride-analysis.md#githubrepository), [T06.D](2-stride-analysis.md#sharedcicdpipeline), [T07.S](2-stride-analysis.md#deploymanagedidentity) |

#### Description

The bootstrap defaults leave `requiredStatusChecks_gh` empty, so a PR can merge without init, validate or Checkov passing and the merge to `develop` or `main` then triggers apply. Commit signing is not required, secret scanning is off, `approvers_gh` is empty while `deployApprovalRequired` is true, and `applyBranchPatterns_gh` lets both `main` and `develop` use the apply environment. The caller workflows also have no `concurrency` group, so overlapping runs can contend for the state lock.

#### Evidence

**Prerequisite basis:** Any contributor with write access who gets one code-owner approval can merge (`bootstrap/terraform/config.yaml:62-70`); no status check blocks the merge (line 69).

- `bootstrap/terraform/config.yaml:69` — `requiredStatusChecks_gh: []`.
- `bootstrap/terraform/config.yaml:70,77` — `requireSignedCommits_gh: false`, `enableSecretScanning_gh: false`.
- `bootstrap/terraform/config.yaml:51,53` — `applyBranchPatterns_gh: ["main", "develop"]`, `approvers_gh: []`.
- `.github/workflows/hub.yml:25-32` — no `concurrency` key in any caller workflow.

#### Remediation

Populate `requiredStatusChecks_gh` with the pipeline's CI check names, enable secret scanning and push protection, require signed commits, set `approvers_gh` and restrict `applyBranchPatterns_gh` per environment (`["main"]` for prd, `["develop"]` for dev). Add `concurrency: group: <stack>-<env>` to each caller workflow.

#### Verification

`gh api repos/<org>/<repo>/rulesets` shows required status checks; the `prd/apply` environment lists reviewers and only the `main` branch.

### FIND-07: Peered VNets are flat: key subnets have no NSG and traffic is forwarded between all spokes

| Attribute | Value |
|-----------|-------|
| SDL Bugbar Severity | Moderate |
| CVSS 4.0 | 5.4 (CVSS:4.0/AV:A/AC:L/AT:N/PR:L/UI:N/VC:H/VI:L/VA:N/SC:N/SI:N/SA:N) |
| CWE | [CWE-653](https://cwe.mitre.org/data/definitions/653.html): Improper Isolation or Compartmentalization |
| OWASP | A06:2025 – Insecure Design |
| Exploitation Prerequisites | Internal Network |
| Exploitability Tier | Tier 2 — Conditional Risk |
| Remediation Effort | Medium |
| Mitigation Type | Standard Mitigation |
| Component | SharedSQLVM |
| Related Threats | [T13.T](2-stride-analysis.md#hubbastion), [T20.E](2-stride-analysis.md#sharedjumpbox), [T21.T](2-stride-analysis.md#sharedsqlvm) |

#### Description

Hub, spoke and shared VNets are peered with `allow_virtual_network_access` and `allow_forwarded_traffic` in both directions, and only the Databricks subnets carry an NSG (with no rules defined). The jump box, SQL VM, private endpoint, DNS resolver and `AzureBastionSubnet` subnets have no NSG, and there is no firewall or route table. A host in one VNet therefore reaches the SQL listener, the RDP port of the jump box and the private endpoints of the data lake in every other VNet.

#### Evidence

**Prerequisite basis:** Requires a foothold on any peered VNet; no NSG on `stacks/shared/terraform/main.tf:64-77` limits lateral reach, matching the Component Exposure Table (Internal Only).

- `stacks/shared/terraform/main.tf:64-77` — `jumpbox` and `sql` subnets declared with only a NAT gateway; no `network_security_group`.
- `stacks/shared/terraform/main.tf:84,88,94,98` — forwarded traffic and VNet access enabled both ways to hub and spoke.
- `stacks/hub/terraform/main.tf:85-102` — `private_endpoints`, `bastion` and `dns_resolver_inbound` subnets without NSG.
- `stacks/spoke/terraform/main.tf:143,147` — spoke peering allows forwarded traffic.

#### Remediation

Attach NSGs to the jump box, SQL, private endpoint and Bastion subnets with explicit allow rules (RDP only from `AzureBastionSubnet`, 1433 only from approved sources, 443 to private endpoints from workspace subnets). Set `allow_forwarded_traffic = false` unless a hub firewall is added. Consider Azure Firewall or NVA in the hub.

#### Verification

`az network vnet subnet show` lists an NSG for every subnet; a test connection to 1433 from the spoke host subnet is blocked.

### FIND-08: Cluster and jump box egress via NAT gateways is unrestricted

| Attribute | Value |
|-----------|-------|
| SDL Bugbar Severity | Moderate |
| CVSS 4.0 | 5.3 (CVSS:4.0/AV:N/AC:L/AT:N/PR:L/UI:N/VC:L/VI:N/VA:N/SC:L/SI:N/SA:N) |
| CWE | [CWE-668](https://cwe.mitre.org/data/definitions/668.html): Exposure of Resource to Wrong Sphere |
| OWASP | A02:2025 – Security Misconfiguration |
| Exploitation Prerequisites | Authenticated User |
| Exploitability Tier | Tier 2 — Conditional Risk |
| Remediation Effort | High |
| Mitigation Type | Redesign |
| Component | SpokeDatabricksWorkspace |
| Related Threats | [T15.I](2-stride-analysis.md#spokedatabricksworkspace), [T20.A](2-stride-analysis.md#sharedjumpbox) |

#### Description

Databricks host and container subnets, the jump box subnet and the SQL subnet use NAT gateways for outbound access, with no firewall, UDR, service-endpoint policy or egress allow-list. An authenticated user who can run a notebook or an RDP session can send data from the lake to any internet host, and the comments in the code state that the NAT IP is simply 'a fixed public egress IP for PyPI/Maven/etc.'.

#### Evidence

**Prerequisite basis:** Any user who can execute code on a cluster or sign in to the jump box can open outbound connections (`stacks/spoke/terraform/main.tf:91`); user access needs workspace or RDP credentials.

- `stacks/spoke/terraform/main.tf:91,107` — NAT gateway on both Databricks subnets.
- `stacks/shared/terraform/main.tf:67,74` — NAT gateway on the jump box and SQL subnets.
- No `azurerm_firewall`, route table or serverless egress network policy is defined in any stack.

#### Remediation

Route egress through Azure Firewall or an NVA with FQDN rules for PyPI, Maven and Databricks endpoints, or use Databricks serverless egress control and private package mirrors. Alert on unusual egress volume.

#### Verification

From a notebook, `curl https://example.org` fails; firewall logs show allowed FQDNs only.

### FIND-09: Unreviewable binaries and unpinned tooling feed the developer environment

| Attribute | Value |
|-----------|-------|
| SDL Bugbar Severity | Moderate |
| CVSS 4.0 | 5.2 (CVSS:4.0/AV:N/AC:H/AT:N/PR:L/UI:P/VC:H/VI:H/VA:N/SC:N/SI:N/SA:N) |
| CWE | [CWE-494](https://cwe.mitre.org/data/definitions/494.html): Download of Code Without Integrity Check |
| OWASP | A08:2025 – Software or Data Integrity Failures |
| Exploitation Prerequisites | Authenticated User |
| Exploitability Tier | Tier 2 — Conditional Risk |
| Remediation Effort | Medium |
| Mitigation Type | Standard Mitigation |
| Component | GitHubRepository |
| Related Threats | [T04.T2](2-stride-analysis.md#githubrepository), [T10.I](2-stride-analysis.md#devcontainer), [T10.T](2-stride-analysis.md#devcontainer) |

#### Description

The repo commits a 1.5 MB JDBC jar (`ngdbc-2.25.13.jar`) and a 3.6 MB Python wheel (`ign-1.0.26-py3-none-any.whl`) that reviewers cannot read in a PR, and `post-create.sh` installs the newest local wheel with `uv tool install --force` and no hash check. The dev container also pulls every feature at `latest`, installs `uv` with `curl | sh`, mounts the host `~/.azure` directory and forwards a `GH_TOKEN` from the host, so a tampered feature, extension or wheel runs with the engineer's Azure CLI tokens and GitHub token.

#### Evidence

**Prerequisite basis:** A contributor with write access can merge a replaced binary through a PR that code owners cannot diff (`CODEOWNERS`); the developer then runs it locally.

- `stacks/databricks_account/config/ngdbc-2.25.13.jar` (1,521,112 bytes) and `.devcontainer/wheels/ign-1.0.26-py3-none-any.whl` (3,676,398 bytes) committed.
- `.devcontainer/post-create.sh:41-62` — wheel picked by `sort -V | tail -n1`, installed with `uv tool install "$WHEEL" --force`; default `IGN_VERSION=1.0.22` does not match the committed 1.0.26.
- `.devcontainer/devcontainer.json:9-33` — six features at `"version": "latest"`.
- `.devcontainer/devcontainer.json:40` — `curl -LsSf https://astral.sh/uv/install.sh | sh`.
- `.devcontainer/devcontainer.json:62,104-108` — `GH_TOKEN` forwarded; host `.azure` bind-mounted into the container.

#### Remediation

Remove binaries from git; fetch the jar and wheel from a private artifact feed with pinned version and SHA-256 verification (`uv tool install --require-hashes`). Pin dev container features to versions or digests, install `uv` from a pinned release, mount a dedicated Azure CLI config volume instead of host `~/.azure`, and use a fine-grained, short-lived `GH_TOKEN`.

#### Verification

`git ls-files | grep -E '\.(jar|whl)$'` returns nothing; `devcontainer.json` has no `latest`; `docker inspect` shows no host `.azure` mount.

### FIND-10: Bastion IP connect and tunnelling widen reach to every peered address

| Attribute | Value |
|-----------|-------|
| SDL Bugbar Severity | Moderate |
| CVSS 4.0 | 5.1 (CVSS:4.0/AV:N/AC:L/AT:N/PR:L/UI:N/VC:L/VI:L/VA:N/SC:L/SI:L/SA:N) |
| CWE | [CWE-269](https://cwe.mitre.org/data/definitions/269.html): Improper Privilege Management |
| OWASP | A01:2025 – Broken Access Control |
| Exploitation Prerequisites | Authenticated User |
| Exploitability Tier | Tier 2 — Conditional Risk |
| Remediation Effort | Low |
| Mitigation Type | Standard Mitigation |
| Component | HubBastion |
| Related Threats | [T13.E](2-stride-analysis.md#hubbastion) |

#### Description

Bastion is created with `ip_connect_enabled = true` and `tunneling_enabled = true` on the Standard SKU with a public IP. Any identity that holds Reader plus the Bastion connect rights on the hub can open RDP or tunnelled TCP sessions to any IP in the peered VNets, not only to the two VMs the stack deploys. Combined with FIND-07 (no NSGs) this is a broad internal pivot, and no diagnostic or session logging is configured.

#### Evidence

**Prerequisite basis:** Bastion is reachable on its public IP and signs users in through Entra ID, so an Entra identity with Azure RBAC on the Bastion is required (`stacks/hub/terraform/main.tf:293-298`).

- `stacks/hub/terraform/main.tf:289,299-300` — `sku = "Standard"`, `ip_connect_enabled = true`, `tunneling_enabled = true`.
- `stacks/hub/terraform/main.tf:293-298` — `create_public_ip = true`; no `diagnostic_settings` block.

#### Remediation

Disable `ip_connect_enabled` and `tunneling_enabled` unless required; if kept, restrict who can connect with a custom role and just-in-time access, and enable Bastion diagnostic logs (`BastionAuditLogs`). Require MFA for the Bastion users.

#### Verification

`az network bastion show --query "{ip:enableIpConnect,t:enableTunneling}"` returns `false`; Log Analytics shows `BastionAuditLogs`.

### FIND-11: Broad Unity Catalog, workspace and app permissions granted to a single admin group

| Attribute | Value |
|-----------|-------|
| SDL Bugbar Severity | Moderate |
| CVSS 4.0 | 5.0 (CVSS:4.0/AV:N/AC:L/AT:N/PR:H/UI:N/VC:H/VI:H/VA:N/SC:N/SI:N/SA:N) |
| CWE | [CWE-269](https://cwe.mitre.org/data/definitions/269.html): Improper Privilege Management |
| OWASP | A01:2025 – Broken Access Control |
| Exploitation Prerequisites | Privileged User |
| Exploitability Tier | Tier 2 — Conditional Risk |
| Remediation Effort | Medium |
| Mitigation Type | Standard Mitigation |
| Component | SpokeDatabricksWorkspace |
| Related Threats | [T03.E](2-stride-analysis.md#databricksaccountconsole), [T12.E](2-stride-analysis.md#hubdatabricksworkspace), [T15.E](2-stride-analysis.md#spokedatabricksworkspace), [T16.E](2-stride-analysis.md#databricksaccessconnector), [T16.T](2-stride-analysis.md#databricksaccessconnector), [T17.E](2-stride-analysis.md#databricksapp), [T17.T](2-stride-analysis.md#databricksapp) |

#### Description

Every catalog grant file gives `databricks_admins` `ALL_PRIVILEGES` and `MANAGE`, the same group becomes workspace ADMIN, and the app stack sets both `app_dataadmins_group` and `app_users_group` to `databricks_admins`, so there is no separation between platform admin, data owner and app consumer. The two metastore permission files name different principals (`databricks_metastore_admins` and `metastore_admins`), so the effective metastore owner depends on which file a stack reads. The access connector identity also has account-wide Blob Data Contributor, so any principal granted its storage credential or external locations reaches all layers; the storage credential is `ISOLATED` and workspace-bound, which limits cross-workspace reuse.

#### Evidence

**Prerequisite basis:** Exploitation needs membership in `databricks_admins` or a granted principal, i.e. an admin-level role (`stacks/databricks_workspace/terraform/main.tf:103-106`).

- `stacks/databricks_workspace/config/unity-catalog-permissions/dev/catalog_bronze.json:4-8` — `databricks_admins` gets `ALL_PRIVILEGES`, `MANAGE` (same for silver, gold, resources).
- `stacks/databricks_workspace/terraform/main.tf:103-106` — `databricks_admins` assigned workspace `ADMIN`.
- `stacks/databricks_app/terraform/tfvars/dev.tfvars:17-18` — both app groups are `databricks_admins`.
- `stacks/databricks_account/config/unity-catalog-permissions/global/metastore.json:4` vs `stacks/databricks_workspace/config/unity-catalog-permissions/global/metastore.json:4` — different principals.
- `templates/modules/uc_storage_credential/main.tf:3` — `isolation_mode = ISOLATION_MODE_ISOLATED` plus workspace binding (control).
- `stacks/spoke/terraform/main.tf:203` — account-level Blob Data Contributor for the connector.

#### Remediation

Create separate groups for platform admin, data owner per layer and app user; grant `ALL_PRIVILEGES` only to owners and `SELECT`/`MODIFY` to consumers. Align the metastore owner principal across stacks. Scope the connector role to one container per credential. Do not reuse the admin group for app users.

#### Verification

`databricks grants get catalog <name>` shows no `ALL_PRIVILEGES` for broad groups; the metastore owner matches a single documented group.

### FIND-12: Key Vault secret scope module grants MANAGE to all workspace users

| Attribute | Value |
|-----------|-------|
| SDL Bugbar Severity | Moderate |
| CVSS 4.0 | 4.9 (CVSS:4.0/AV:N/AC:L/AT:N/PR:L/UI:N/VC:L/VI:L/VA:N/SC:N/SI:N/SA:N) |
| CWE | [CWE-732](https://cwe.mitre.org/data/definitions/732.html): Incorrect Permission Assignment for Critical Resource |
| OWASP | A01:2025 – Broken Access Control |
| Exploitation Prerequisites | Authenticated User |
| Exploitability Tier | Tier 2 — Conditional Risk |
| Remediation Effort | Low |
| Mitigation Type | Standard Mitigation |
| Component | DatabricksApp |
| Related Threats | [T17.I](2-stride-analysis.md#databricksapp) |

#### Description

`uc_kv_secret_scope` creates the Key Vault-backed scope with `initial_manage_principal = "users"`, which gives every workspace user MANAGE on the scope, so any user can read, list and add secrets that the app binds via `app_secret_resources`. The module is not instantiated by any current stack, so this is a latent defect in a shared template, but the app stack already accepts scope/key pairs and will inherit it as soon as a scope is created from the module.

#### Evidence

**Prerequisite basis:** Any signed-in workspace user would hold MANAGE on the scope, so the prerequisite is an authenticated workspace identity (`templates/modules/uc_kv_secret_scope/main.tf:4`).

- `templates/modules/uc_kv_secret_scope/main.tf:4` — `initial_manage_principal = "users"`.
- `stacks/databricks_app/terraform/variables.tf:353-361` — `app_secret_resources` accepts scope/key pairs.
- `stacks/databricks_app/terraform/modules/databricks_app/main.tf:217-220` — secrets bound with `READ`.

#### Remediation

Set `initial_manage_principal` to a named admin group (or leave unset for creator-only), add `databricks_secret_acl` for the app service principal with `READ` only, and keep the Key Vault behind RBAC with private endpoint.

#### Verification

`databricks secrets list-acls <scope>` shows only the admin group and the app principal.

### FIND-13: Cluster policies and templates weaken Unity Catalog filtering and disk encryption

| Attribute | Value |
|-----------|-------|
| SDL Bugbar Severity | Moderate |
| CVSS 4.0 | 4.7 (CVSS:4.0/AV:N/AC:L/AT:N/PR:L/UI:N/VC:L/VI:L/VA:N/SC:N/SI:N/SA:N) |
| CWE | [CWE-693](https://cwe.mitre.org/data/definitions/693.html): Protection Mechanism Failure |
| OWASP | A02:2025 – Security Misconfiguration |
| Exploitation Prerequisites | Authenticated User |
| Exploitability Tier | Tier 2 — Conditional Risk |
| Remediation Effort | Low |
| Mitigation Type | Custom Mitigation |
| Component | SpokeDatabricksWorkspace |
| Related Threats | [T15.T](2-stride-analysis.md#spokedatabricksworkspace), [T15.D](2-stride-analysis.md#spokedatabricksworkspace) |

#### Description

The data-science GPU and CPU cluster policies fix `spark.databricks.remoteFiltering.blockSelfJoins` to `false`, which turns off a Spark protection against self-join based bypass of row filters and column masks on shared compute. The committed cluster templates also set `enable_local_disk_encryption: false`, and the instance pool allows 20 nodes with no budget or quota control. These templates are not applied by a stack today, so the risk is latent until the module or JSON is wired in.

#### Evidence

**Prerequisite basis:** Authenticated workspace users with CAN_USE on the policy can create clusters under it; no network barrier applies once signed in (`templates/modules/uc_databricks_cluster_policy/main.tf:612-634`).

- `templates/modules/uc_databricks_cluster_policy/main.tf:172,212` — `blockSelfJoins` fixed to `"false"`.
- `stacks/databricks_account/config/clusters/job-cluster-01.json:12` and `user-cluster-tdr-01.json:12` — `enable_local_disk_encryption: false`.
- `stacks/databricks_account/config/pool/pool-job-01.json:4` — `max_capacity: 20`.

#### Remediation

Remove the `blockSelfJoins = false` override or justify it with a documented exception limited to single-user clusters; set `enable_local_disk_encryption` to `true` in templates; add `custom_tags`, `max_workers` and `autotermination_minutes` caps and workspace budgets.

#### Verification

`databricks cluster-policies list` shows no policy with `blockSelfJoins=false`; created clusters show local disk encryption enabled.

### FIND-14: No diagnostic logging, audit export or alerting is defined for any layer

| Attribute | Value |
|-----------|-------|
| SDL Bugbar Severity | Moderate |
| CVSS 4.0 | 4.6 (CVSS:4.0/AV:N/AC:L/AT:N/PR:L/UI:N/VC:N/VI:N/VA:N/SC:N/SI:N/SA:N/E:U) |
| CWE | [CWE-778](https://cwe.mitre.org/data/definitions/778.html): Insufficient Logging |
| OWASP | A09:2025 – Security Logging and Alerting Failures |
| Exploitation Prerequisites | Authenticated User |
| Exploitability Tier | Tier 2 — Conditional Risk |
| Remediation Effort | Medium |
| Mitigation Type | Standard Mitigation |
| Component | AzureResourceManager |
| Related Threats | [T02.R](2-stride-analysis.md#azureresourcemanager), [T07.R](2-stride-analysis.md#deploymanagedidentity), [T08.R](2-stride-analysis.md#terraformstatestorage), [T12.R](2-stride-analysis.md#hubdatabricksworkspace), [T13.R](2-stride-analysis.md#hubbastion), [T15.R](2-stride-analysis.md#spokedatabricksworkspace), [T18.R](2-stride-analysis.md#spokedatalake) |

#### Description

No stack defines a Log Analytics workspace, `diagnostic_settings`, activity-log export, Defender plans, or Databricks audit log delivery and system tables. Sign-ins by the deploy identity, Bastion sessions, storage data-plane reads on the lake and state account, workspace admin actions and grant changes therefore have no retained, queryable record beyond platform defaults.

#### Evidence

**Prerequisite basis:** Absence of a monitoring component is observable by any user who acts in the environment; no prerequisite beyond a valid identity (`stacks/hub/terraform/main.tf`).

- `stacks/hub/terraform/main.tf` and `stacks/spoke/terraform/main.tf` — no `diagnostic_settings` on Bastion, workspaces, storage or private endpoints.
- `stacks/databricks_workspace/terraform/main.tf` — no `databricks_mws_log_delivery` or system-table enablement.
- `grep -ri 'log_analytics\|diagnostic' stacks/` returns no matches.

#### Remediation

Add a Log Analytics workspace in the hub, wire `diagnostic_settings` through the AVM modules, export the activity log, enable Defender for Storage and Servers, enable Databricks audit logs and system tables, and alert on role-assignment writes, Bastion sessions and catalog grants.

#### Verification

Log Analytics tables `AzureActivity`, `StorageBlobLogs`, `BastionAuditLogs` and `system.access.audit` receive data; an alert fires on a test role assignment.

### FIND-15: Private DNS resolver address is hard-coded in four places with a single inbound endpoint

| Attribute | Value |
|-----------|-------|
| SDL Bugbar Severity | Low |
| CVSS 4.0 | 3.4 (CVSS:4.0/AV:A/AC:L/AT:N/PR:L/UI:N/VC:N/VI:L/VA:L/SC:N/SI:N/SA:N) |
| CWE | [CWE-1051](https://cwe.mitre.org/data/definitions/1051.html): Initialization with Hard-Coded Network Resource Configuration Data |
| OWASP | A02:2025 – Security Misconfiguration |
| Exploitation Prerequisites | Internal Network |
| Exploitability Tier | Tier 2 — Conditional Risk |
| Remediation Effort | Low |
| Mitigation Type | Standard Mitigation |
| Component | HubPrivateDNSResolver |
| Related Threats | [T14.D](2-stride-analysis.md#hubprivatednsresolver), [T14.T](2-stride-analysis.md#hubprivatednsresolver) |

#### Description

The resolver's inbound IP `10.10.0.132` is typed into the hub and spoke VNet `dns_servers`, the dev tfvars and the NCC default instead of read from the hub output. The resolver has one inbound endpoint; if the address changes or the endpoint fails, name resolution for all private endpoints and the private gateway fails across all VNets. Private zone links are listed through a variable, so a mistaken or malicious link or record edit redirects private names.

#### Evidence

**Prerequisite basis:** Requires a position inside the peered network (Internal Network) to observe or influence DNS (`stacks/hub/terraform/main.tf:118-123`).

- `stacks/hub/terraform/main.tf:55` and `stacks/spoke/terraform/main.tf:83` — `dns_servers = ["10.10.0.132"]`.
- `stacks/databricks_account/terraform/variables.tf:93` — `default = ["10.10.0.132"]`.
- `stacks/hub/terraform/main.tf:118-123` — a single inbound endpoint.

#### Remediation

Read the address from the hub remote state or output, add a second inbound endpoint and DNS forwarding rules, and protect the private zones with a `CanNotDelete` lock and RBAC limited to the platform team.

#### Verification

`grep -rn '10.10.0.132' stacks` returns only the hub tfvars/outputs source; resolution still works after stopping one endpoint.

### FIND-16: Identifiers and a personal email are committed in configuration

| Attribute | Value |
|-----------|-------|
| SDL Bugbar Severity | Low |
| CVSS 4.0 | 2.1 (CVSS:4.0/AV:N/AC:L/AT:N/PR:L/UI:N/VC:L/VI:N/VA:N/SC:N/SI:N/SA:N/E:U) |
| CWE | [CWE-200](https://cwe.mitre.org/data/definitions/200.html): Exposure of Sensitive Information to an Unauthorized Actor |
| OWASP | A02:2025 – Security Misconfiguration |
| Exploitation Prerequisites | Authenticated User |
| Exploitability Tier | Tier 2 — Conditional Risk |
| Remediation Effort | Low |
| Mitigation Type | Standard Mitigation |
| Component | GitHubRepository |
| Related Threats | [T04.I](2-stride-analysis.md#githubrepository) |

#### Description

Subscription IDs, the Databricks account ID, a workspace profile name and a named user's email are committed in providers, tfvars and JSON. None of these is a secret by itself, but together they reduce reconnaissance effort for anyone who gains read access to the private repository, and the email is personal data that should not live in infrastructure code.

#### Evidence

**Prerequisite basis:** Requires read access to the private repository (`CODEOWNERS`, `ghRepositoryVisibility` set to private in `bootstrap/terraform/config.yaml`).

- `stacks/databricks_account/terraform/providers.tf:21` — `account_id = "e1530838-69ea-465a-b7f6-1783147c36e4"` (also in four other providers.tf files).
- `stacks/*/terraform/tfvars/dev.tfvars` — subscription ID `1e1f62ac-0120-4c72-b6a7-87eb14060fb9`.
- `stacks/databricks_account/config/clusters/user-cluster-tdr-01.json:14` — `single_user_name` set to an individual's email.
- `scripts/cleanup-old-uc-objects.sh:14` — hard-coded Databricks profile `adb-7405619318376778`.

#### Remediation

Move account ID and subscription IDs to environment variables or GitHub environment variables, remove the personal email and stale cluster JSON, and parameterise the cleanup profile.

#### Verification

`git grep -n '@adatis\|e1530838'` returns no matches.

---

## Tier 3 — Defense-in-Depth (Prior Compromise / Host Access)

### FIND-17: Deploy identity and bootstrap credentials hold unconstrained high privilege

| Attribute | Value |
|-----------|-------|
| SDL Bugbar Severity | Important |
| CVSS 4.0 | 6.5 (CVSS:4.0/AV:N/AC:L/AT:P/PR:H/UI:N/VC:H/VI:H/VA:H/SC:H/SI:H/SA:H) |
| CWE | [CWE-250](https://cwe.mitre.org/data/definitions/250.html): Execution with Unnecessary Privileges |
| OWASP | A01:2025 – Broken Access Control |
| Exploitation Prerequisites | SharedCICDPipeline Compromise |
| Exploitability Tier | Tier 3 — Defense-in-Depth |
| Remediation Effort | Medium |
| Mitigation Type | Standard Mitigation |
| Component | DeployManagedIdentity |
| Related Threats | [T02.E](2-stride-analysis.md#azureresourcemanager), [T03.T](2-stride-analysis.md#databricksaccountconsole), [T07.E](2-stride-analysis.md#deploymanagedidentity), [T08.E](2-stride-analysis.md#terraformstatestorage), [T09.E](2-stride-analysis.md#bootstrapterraform), [T09.T](2-stride-analysis.md#bootstrapterraform), [T09.I](2-stride-analysis.md#bootstrapterraform) |

#### Description

The manual OIDC script grants the deploy identity plain `Owner` on the whole subscription, and the bootstrap README lists `Owner` on both the subscription and the state resource group. Owner includes `Microsoft.Authorization/roleAssignments/write`, key regeneration on the state account and policy changes, so any compromise of the apply job becomes a subscription takeover and a path to tamper with state. The bootstrap also needs a classic GitHub PAT with `repo`, `admin:org` and `workflow` scopes, which can rewrite rulesets and teams across the organisation.

#### Evidence

**Prerequisite basis:** Needs control of the apply job (a compromised shared pipeline or an approved malicious change), which is a component compromise of `SharedCICDPipeline` (`.github/workflows/hub.yml:44-45`).

- `scripts/setup-github-oidc.ps1:109` — `Role = "Owner"; Scope = $subScope`; line 120 warns it is 'granted unconstrained here'.
- `bootstrap/terraform/README.md:191,193` — `umi-tfdeploy-*` has `Owner` on the state resource group and on the application subscription.
- `bootstrap/terraform/README.md:217` — classic PAT scopes `repo`, `admin:org`, `workflow`.
- `stacks/databricks_account/terraform/providers.tf:19-22` — the same identity drives the Databricks account provider.

#### Remediation

Replace Owner with Contributor plus User Access Administrator constrained by an ABAC condition that blocks Owner, User Access Administrator and RBAC Administrator assignments, scoped per resource group. Use the conditional Owner produced by `ign bootstrap` and retire the manual script. Use a fine-grained GitHub App or short-lived PAT for bootstrap and revoke it afterwards.

#### Verification

`az role assignment list --assignee <deploy-client-id> --all` shows no unconditioned Owner; attempt a role assignment of Owner from the deploy identity and expect a denial.

### FIND-18: Legacy Azure DevOps scripts create tenant-root Owner principals and destroy without confirmation

| Attribute | Value |
|-----------|-------|
| SDL Bugbar Severity | Moderate |
| CVSS 4.0 | 5.5 (CVSS:4.0/AV:L/AC:L/AT:N/PR:H/UI:N/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N) |
| CWE | [CWE-250](https://cwe.mitre.org/data/definitions/250.html): Execution with Unnecessary Privileges |
| OWASP | A06:2025 – Insecure Design |
| Exploitation Prerequisites | Admin Credentials |
| Exploitability Tier | Tier 3 — Defense-in-Depth |
| Remediation Effort | Low |
| Mitigation Type | Redesign |
| Component | PlatformScripts |
| Related Threats | [T11.E](2-stride-analysis.md#platformscripts), [T11.T](2-stride-analysis.md#platformscripts), [T11.T2](2-stride-analysis.md#platformscripts) |

#### Description

`azp-spn-generator.sh` logs in with a service-principal client secret and creates ten service principals with `Owner` on the tenant root management group; `tf-destroy.sh` runs `terraform destroy -auto-approve` and, on failure, deletes management groups seven levels deep; `tf-install.sh` downloads Terraform with `wget` and moves it into `/usr/local/bin` with `sudo`, without checksum or signature verification. The Makefile references scripts that do not exist (`azp-strategy.ps1`, `tf-prepare.sh`), which suggests these files are leftover templates that nobody exercises, but they remain runnable by an engineer.

#### Evidence

**Prerequisite basis:** Needs a signed-in operator with tenant-level admin credentials running the scripts locally (`templates/scripts/azp-spn-generator.sh:11-14`).

- `templates/scripts/azp-spn-generator.sh:11-14,59-62` — `--password "$ARM_CLIENT_SECRET"`; `--role "Owner"` at `managementGroups/$ARM_TENANT_ID`.
- `templates/scripts/tf-destroy.sh:21` — `-auto-approve`; lines 43-70 delete management groups.
- `templates/scripts/tf-install.sh:18-26` — `wget` plus `sudo mv` with no hash check.
- `Makefile` — `azp-strategy` and `tf-prepare` targets point at `azp-strategy.ps1` and `tf-prepare.sh`, which are not in the repo.

#### Remediation

Delete the unused Azure DevOps templates or move them to an archive branch; if kept, remove tenant-root Owner, use OIDC or certificate auth, drop `-auto-approve` and management-group deletion, and verify the Terraform zip against the published SHA256SUMS and signature.

#### Verification

`ls templates/scripts` no longer contains the SPN generator or destroy script; `make -n tf-install` verifies a checksum.

### FIND-19: Generated VM admin passwords sit in state and sensitive outputs

| Attribute | Value |
|-----------|-------|
| SDL Bugbar Severity | Moderate |
| CVSS 4.0 | 5.0 (CVSS:4.0/AV:L/AC:L/AT:P/PR:H/UI:N/VC:H/VI:H/VA:N/SC:N/SI:N/SA:N) |
| CWE | [CWE-522](https://cwe.mitre.org/data/definitions/522.html): Insufficiently Protected Credentials |
| OWASP | A04:2025 – Cryptographic Failures |
| Exploitation Prerequisites | TerraformStateStorage Compromise |
| Exploitability Tier | Tier 3 — Defense-in-Depth |
| Remediation Effort | Medium |
| Mitigation Type | Standard Mitigation |
| Component | SharedJumpbox |
| Related Threats | [T20.S](2-stride-analysis.md#sharedjumpbox), [T21.S](2-stride-analysis.md#sharedsqlvm) |

#### Description

The jump box and SQL VM modules generate local administrator passwords and expose them as `sensitive` outputs, so the plaintext values live in the state file and in any plan artifact that renders them. Entra ID sign-in is also installed on both VMs, so a local password adds a second credential that is retained forever in state rather than rotated.

#### Evidence

**Prerequisite basis:** Needs read access to the state blob (`TerraformStateStorage Compromise`), see FIND-02 (`stacks/shared/terraform/outputs.tf:22-26`).

- `stacks/shared/terraform/outputs.tf:22-26,43-47` — `jumpbox_admin_password` and `sql_vm_admin_password` outputs (`sensitive = true` only masks CLI display).
- `stacks/shared/terraform/main.tf:107,162` — passwords 'kept in Terraform state'.
- `stacks/shared/terraform/locals.tf:15-22` — `AADLoginForWindows` extension already provides Entra sign-in.

#### Remediation

Remove the password outputs, generate passwords outside Terraform (Key Vault secret with rotation) or use `ephemeral` resources with write-only attributes, and restrict VM access to Entra ID plus Bastion; rotate the existing passwords.

#### Verification

`terraform output` shows no password outputs; the state contains no `admin_password` plaintext; the old passwords no longer authenticate.

### FIND-20: VM hardening gaps: no encryption at host, no backup and a Developer SQL edition

| Attribute | Value |
|-----------|-------|
| SDL Bugbar Severity | Low |
| CVSS 4.0 | 2.4 (CVSS:4.0/AV:P/AC:L/AT:N/PR:H/UI:N/VC:L/VI:N/VA:L/SC:N/SI:N/SA:N) |
| CWE | [CWE-311](https://cwe.mitre.org/data/definitions/311.html): Missing Encryption of Sensitive Data |
| OWASP | A04:2025 – Cryptographic Failures |
| Exploitation Prerequisites | Host/OS Access |
| Exploitability Tier | Tier 3 — Defense-in-Depth |
| Remediation Effort | Low |
| Mitigation Type | Standard Mitigation |
| Component | SharedSQLVM |
| Related Threats | [T20.I](2-stride-analysis.md#sharedjumpbox), [T21.I](2-stride-analysis.md#sharedsqlvm), [T21.D](2-stride-analysis.md#sharedsqlvm) |

#### Description

`jumpbox_encryption_at_host_enabled` defaults to `false` and the dev tfvars do not override it, so temp disks and caches of both VMs are not encrypted at the host. No Azure Backup or recovery configuration is declared, and the SQL image is `sqldev-gen2` (Developer edition, licensed for non-production only) with the SQL IaaS agent in `Full` management mode.

#### Evidence

**Prerequisite basis:** Exploitation needs host or storage-layer access to the VM disks, i.e. OS or Azure infrastructure level access (`stacks/shared/terraform/variables.tf:92-95`).

- `stacks/shared/terraform/variables.tf:92-95` — `jumpbox_encryption_at_host_enabled` default `false`.
- `stacks/shared/terraform/main.tf:121,176` — value passed to both VMs.
- `stacks/shared/terraform/variables.tf:117-119` — `sql_image_sku` default `sqldev-gen2`, with the Developer-edition licensing note.
- `stacks/shared/terraform/main.tf:220` — `sql_management = "Full"`.

#### Remediation

Register `Microsoft.Compute/EncryptionAtHost`, set the variable to `true`, add an Azure Backup policy, and use a licensed SQL edition for production environments.

#### Verification

`az vm show --query securityProfile.encryptionAtHost` returns `true`; a backup item exists for both VMs.

### FIND-21: Cleanup script force-deletes catalogs with a hard-coded workspace profile

| Attribute | Value |
|-----------|-------|
| SDL Bugbar Severity | Low |
| CVSS 4.0 | 2.3 (CVSS:4.0/AV:L/AC:L/AT:N/PR:H/UI:A/VC:N/VI:L/VA:L/SC:N/SI:N/SA:N) |
| CWE | [CWE-754](https://cwe.mitre.org/data/definitions/754.html): Improper Check for Unusual or Exceptional Conditions |
| OWASP | A10:2025 – Mishandling of Exceptional Conditions |
| Exploitation Prerequisites | Host/OS Access |
| Exploitability Tier | Tier 3 — Defense-in-Depth |
| Remediation Effort | Low |
| Mitigation Type | Custom Mitigation |
| Component | PlatformScripts |
| Related Threats | [T11.A](2-stride-analysis.md#platformscripts) |

#### Description

`cleanup-old-uc-objects.sh` defaults to a specific workspace profile and deletes catalogs, external locations and storage credentials with `--force`, which also removes schemas and tables. The `-y` flag skips the only confirmation, and the target lists are hard-coded names that may exist in a different environment than the operator expects.

#### Evidence

**Prerequisite basis:** Runs only from a shell with a configured Databricks CLI profile and no network listener (`scripts/cleanup-old-uc-objects.sh:14-20`).

- `scripts/cleanup-old-uc-objects.sh:14` — `PROFILE="adb-7405619318376778"`.
- `scripts/cleanup-old-uc-objects.sh:6,20,35` — `--force` delete; `-y` sets `ASSUME_YES`.

#### Remediation

Require an explicit `-p` profile with no default, print the workspace URL and environment in the prompt, require typing the catalog names, and archive data before `--force`.

#### Verification

Running without `-p` exits with usage; the prompt shows the target workspace URL.

---

## Threat Coverage Verification

| Threat ID | Finding ID | Status |
|-----------|------------|--------|
| T01.E | — | 🔄 Mitigated by Platform |
| T01.S | FIND-01 | ✅ Covered (FIND-01) |
| T02.E | FIND-17 | ✅ Covered (FIND-17) |
| T02.R | FIND-14 | ✅ Covered (FIND-14) |
| T03.E | FIND-11 | ✅ Covered (FIND-11) |
| T03.T | FIND-17 | ✅ Covered (FIND-17) |
| T04.I | FIND-16 | ✅ Covered (FIND-16) |
| T04.R | FIND-06 | ✅ Covered (FIND-06) |
| T04.T | FIND-06 | ✅ Covered (FIND-06) |
| T04.T2 | FIND-09 | ✅ Covered (FIND-09) |
| T05.A | FIND-01 | ✅ Covered (FIND-01) |
| T05.E | FIND-01 | ✅ Covered (FIND-01) |
| T05.I | FIND-01 | ✅ Covered (FIND-01) |
| T05.T | FIND-01 | ✅ Covered (FIND-01) |
| T06.D | FIND-06 | ✅ Covered (FIND-06) |
| T06.E | FIND-03 | ✅ Covered (FIND-03) |
| T06.I | FIND-01 | ✅ Covered (FIND-01) |
| T06.S | FIND-01 | ✅ Covered (FIND-01) |
| T06.T | FIND-03 | ✅ Covered (FIND-03) |
| T07.E | FIND-17 | ✅ Covered (FIND-17) |
| T07.R | FIND-14 | ✅ Covered (FIND-14) |
| T07.S | FIND-06 | ✅ Covered (FIND-06) |
| T08.D | FIND-02 | ✅ Covered (FIND-02) |
| T08.E | FIND-17 | ✅ Covered (FIND-17) |
| T08.I | FIND-02 | ✅ Covered (FIND-02) |
| T08.R | FIND-14 | ✅ Covered (FIND-14) |
| T08.T | FIND-01 | ✅ Covered (FIND-01) |
| T09.E | FIND-17 | ✅ Covered (FIND-17) |
| T09.I | FIND-17 | ✅ Covered (FIND-17) |
| T09.T | FIND-17 | ✅ Covered (FIND-17) |
| T10.I | FIND-09 | ✅ Covered (FIND-09) |
| T10.T | FIND-09 | ✅ Covered (FIND-09) |
| T11.A | FIND-21 | ✅ Covered (FIND-21) |
| T11.E | FIND-18 | ✅ Covered (FIND-18) |
| T11.T | FIND-18 | ✅ Covered (FIND-18) |
| T11.T2 | FIND-18 | ✅ Covered (FIND-18) |
| T12.E | FIND-11 | ✅ Covered (FIND-11) |
| T12.I | FIND-04 | ✅ Covered (FIND-04) |
| T12.R | FIND-14 | ✅ Covered (FIND-14) |
| T12.S | FIND-04 | ✅ Covered (FIND-04) |
| T13.E | FIND-10 | ✅ Covered (FIND-10) |
| T13.R | FIND-14 | ✅ Covered (FIND-14) |
| T13.T | FIND-07 | ✅ Covered (FIND-07) |
| T14.D | FIND-15 | ✅ Covered (FIND-15) |
| T14.T | FIND-15 | ✅ Covered (FIND-15) |
| T15.D | FIND-13 | ✅ Covered (FIND-13) |
| T15.E | FIND-11 | ✅ Covered (FIND-11) |
| T15.I | FIND-08 | ✅ Covered (FIND-08) |
| T15.R | FIND-14 | ✅ Covered (FIND-14) |
| T15.S | FIND-04 | ✅ Covered (FIND-04) |
| T15.T | FIND-13 | ✅ Covered (FIND-13) |
| T16.E | FIND-11 | ✅ Covered (FIND-11) |
| T16.T | FIND-11 | ✅ Mitigated (FIND-11) |
| T17.E | FIND-11 | ✅ Covered (FIND-11) |
| T17.I | FIND-12 | ✅ Covered (FIND-12) |
| T17.T | FIND-11 | ✅ Covered (FIND-11) |
| T18.D | FIND-05 | ✅ Covered (FIND-05) |
| T18.I | FIND-05 | ✅ Covered (FIND-05) |
| T18.R | FIND-14 | ✅ Covered (FIND-14) |
| T18.T | FIND-05 | ✅ Covered (FIND-05) |
| T19.I | FIND-05 | ✅ Covered (FIND-05) |
| T19.T | FIND-05 | ✅ Covered (FIND-05) |
| T20.A | FIND-08 | ✅ Covered (FIND-08) |
| T20.E | FIND-07 | ✅ Covered (FIND-07) |
| T20.I | FIND-20 | ✅ Covered (FIND-20) |
| T20.S | FIND-19 | ✅ Covered (FIND-19) |
| T21.D | FIND-20 | ✅ Covered (FIND-20) |
| T21.I | FIND-20 | ✅ Covered (FIND-20) |
| T21.S | FIND-19 | ✅ Covered (FIND-19) |
| T21.T | FIND-07 | ✅ Covered (FIND-07) |
