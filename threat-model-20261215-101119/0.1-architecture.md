# Architecture Overview

## System Purpose

This repository is the Infrastructure as Code for a hub-and-spoke Azure landing zone that hosts private Azure Databricks workspaces, a Unity Catalog medallion data lake, a Databricks App, a Bastion-reached jump box and a SQL Server VM. It is deployed by GitHub Actions through OIDC federation into Azure and Databricks, using Terraform with Azure Verified Modules, and bootstrapped once by the Ignition (`ign`) CLI. The users are platform engineers who change and approve the infrastructure and data engineers and analysts who use the deployed workspaces.

## Key Components

| Component | Type | Description |
|-----------|------|-------------|
| PlatformEngineer | External Interactor | Platform engineer or admin who writes Terraform, approves PRs and applies, and reaches private workspaces |
| AzureAD | External Service | Microsoft Entra ID: GitHub OIDC token exchange, Databricks SSO, Windows VM AADLogin |
| AzureResourceManager | External Service | Azure control plane targeted by the azurerm provider for every stack |
| DatabricksAccountConsole | External Service | Databricks account console: Unity Catalog metastore, NCC private gateway, workspace assignment |
| GitHubRepository | Data Store | Private repository holding stacks, tfvars, workflows, CODEOWNERS, committed binaries |
| StackWorkflows | Process | Seven caller workflows that map branch and event to environment and call the shared pipeline |
| SharedCICDPipeline | Process | Reusable workflow in dataopsdon/terraform-azure-cicd-bricks: init, fmt, validate, Checkov, plan, apply |
| DeployManagedIdentity | Process | User-assigned managed identities for build (Reader) and deploy (Owner) trusted by GitHub OIDC |
| TerraformStateStorage | Data Store | Azure Storage account holding all stack state and cross-stack remote state |
| BootstrapTerraform | Process | One-time bootstrap that creates state storage, managed identities, role assignments, GitHub rulesets and teams |
| DevContainer | Process | Ubuntu dev container with Azure CLI, Terraform, gh, Checkov and the Ignition CLI; mounts host ~/.azure |
| PlatformScripts | Process | Operator and template shell scripts: UC cleanup, Terraform install/destroy, SPN generator, backend creation |
| HubDatabricksWorkspace | Process | Premium Databricks workspace in the hub VNet (secure cluster connectivity, public access on, browser auth private endpoint) |
| HubBastion | Process | Azure Bastion Standard with public IP, IP connect and native-client tunnelling reaching peered VNets |
| HubPrivateDNSResolver | Process | Private DNS resolver (inbound 10.10.0.132) and the privatelink and internal private DNS zones |
| SpokeDatabricksWorkspace | Process | Premium Databricks workspace in the spoke VNet with NAT egress, Unity Catalog and the databricks_ui_api private endpoint |
| DatabricksAccessConnector | Process | Databricks access connector with system-assigned identity used by the Unity Catalog storage credential |
| DatabricksApp | Process | Databricks App bound to a serverless SQL warehouse and optional secrets, with on-behalf-of-user SQL scope |
| SpokeDataLake | Data Store | ADLS Gen2 account with bronze, silver and gold containers; public access on, dfs private endpoint, shared key off |
| SpokeCSVStorage | Data Store | Separate storage account hosting CSV files; public access on, blob private endpoint, shared key off |
| SharedJumpbox | Process | Windows Server 2025 jump box, no public IP, reached through Bastion, used to browse private workspaces |
| SharedSQLVM | Process | Windows VM with SQL Server Developer edition and SQL IaaS agent (Full), reached through Bastion and peering |

<!-- POST-TABLE CHECK done: PascalCase names, allowed types, 22 rows = 22 diagram nodes -->

## Component Diagram

```mermaid
%%{init: {'theme': 'base', 'themeVariables': { 'background': '#ffffff', 'primaryColor': '#ffffff', 'lineColor': '#666666' }}}%%
flowchart LR
    classDef service fill:#6baed6,stroke:#2171b5,stroke-width:2px,color:#000000
    classDef external fill:#fdae61,stroke:#d94701,stroke-width:2px,color:#000000
    classDef datastore fill:#74c476,stroke:#238b45,stroke-width:2px,color:#000000
    linkStyle default stroke:#666666,stroke-width:2px

    PlatformEngineer(["PlatformEngineer"]):::external
    AzureAD(["AzureAD"]):::external
    AzureResourceManager(["AzureResourceManager"]):::external
    DatabricksAccountConsole(["DatabricksAccountConsole"]):::external

    subgraph Workstation["Developer Workstation"]
        BootstrapTerraform["BootstrapTerraform"]:::service
        DevContainer["DevContainer"]:::service
        PlatformScripts["PlatformScripts"]:::service
    end
    subgraph GitHubLayer["GitHub"]
        GitHubRepository[("GitHubRepository")]:::datastore
        StackWorkflows["StackWorkflows"]:::service
        SharedCICDPipeline["SharedCICDPipeline"]:::service
    end
    subgraph MgmtLayer["Azure Management Plane"]
        DeployManagedIdentity["DeployManagedIdentity"]:::service
        TerraformStateStorage[("TerraformStateStorage")]:::datastore
    end
    subgraph HubLayer["Hub VNet"]
        HubDatabricksWorkspace["HubDatabricksWorkspace"]:::service
        HubBastion["HubBastion"]:::service
        HubPrivateDNSResolver["HubPrivateDNSResolver"]:::service
    end
    subgraph SpokeLayer["Spoke VNet"]
        SpokeDatabricksWorkspace["SpokeDatabricksWorkspace"]:::service
        DatabricksAccessConnector["DatabricksAccessConnector"]:::service
        DatabricksApp["DatabricksApp"]:::service
        SpokeDataLake[("SpokeDataLake")]:::datastore
        SpokeCSVStorage[("SpokeCSVStorage")]:::datastore
    end
    subgraph SharedLayer["Shared VNet"]
        SharedJumpbox["SharedJumpbox"]:::service
        SharedSQLVM["SharedSQLVM"]:::service
    end

    PlatformEngineer -->|"Edits and runs tooling"| DevContainer
    DevContainer -->|"git push, gh CLI"| GitHubRepository
    PlatformEngineer -->|"PR review and approval"| GitHubRepository
    GitHubRepository -->|"Triggers"| StackWorkflows
    StackWorkflows -->|"Calls reusable workflow"| SharedCICDPipeline
    SharedCICDPipeline -->|"OIDC token"| AzureAD
    AzureAD -->|"Federated trust"| DeployManagedIdentity
    SharedCICDPipeline -->|"State"| TerraformStateStorage
    SharedCICDPipeline -->|"Deploys Azure resources"| AzureResourceManager
    SharedCICDPipeline -->|"Metastore, NCC"| DatabricksAccountConsole
    SharedCICDPipeline -->|"Catalogs, grants, app"| SpokeDatabricksWorkspace
    BootstrapTerraform -->|"Creates identities"| DeployManagedIdentity
    BootstrapTerraform -->|"Rulesets, environments"| GitHubRepository
    BootstrapTerraform -->|"Creates state account"| TerraformStateStorage
    PlatformScripts -->|"Cleanup via CLI"| SpokeDatabricksWorkspace
    PlatformScripts -->|"az CLI"| AzureResourceManager
    PlatformEngineer -->|"RDP via Bastion"| HubBastion
    HubBastion -->|"RDP"| SharedJumpbox
    HubBastion -->|"RDP, IP connect"| SharedSQLVM
    SharedJumpbox -->|"Browse private workspace"| SpokeDatabricksWorkspace
    SharedJumpbox -->|"Browse hub workspace"| HubDatabricksWorkspace
    PlatformEngineer -->|"Public sign-in"| SpokeDatabricksWorkspace
    PlatformEngineer -->|"Public sign-in"| HubDatabricksWorkspace
    SpokeDatabricksWorkspace -->|"Storage credential"| DatabricksAccessConnector
    DatabricksAccessConnector -->|"Reads and writes"| SpokeDataLake
    SpokeDatabricksWorkspace -->|"ABFSS"| SpokeDataLake
    SpokeDatabricksWorkspace -->|"Blob"| SpokeCSVStorage
    DatabricksApp -->|"SQL warehouse"| SpokeDatabricksWorkspace
    SpokeDatabricksWorkspace -->|"SSO"| AzureAD
    HubDatabricksWorkspace -->|"SSO"| AzureAD
    SharedJumpbox -->|"DNS"| HubPrivateDNSResolver
    SpokeDatabricksWorkspace -->|"DNS"| HubPrivateDNSResolver
    SharedJumpbox -->|"AADLogin"| AzureAD
    SharedSQLVM -->|"AADLogin"| AzureAD
    SpokeDatabricksWorkspace -->|"Control plane"| DatabricksAccountConsole

    style Workstation fill:#f5f5f5,stroke:#666666,stroke-width:2px,stroke-dasharray: 5 5
    style GitHubLayer fill:#f0f4ff,stroke:#2171b5,stroke-width:2px,stroke-dasharray: 5 5
    style MgmtLayer fill:#f5f5f5,stroke:#666666,stroke-width:2px,stroke-dasharray: 5 5
    style HubLayer fill:#f0f4ff,stroke:#2171b5,stroke-width:2px,stroke-dasharray: 5 5
    style SpokeLayer fill:#f0f4ff,stroke:#2171b5,stroke-width:2px,stroke-dasharray: 5 5
    style SharedLayer fill:#f0f4ff,stroke:#2171b5,stroke-width:2px,stroke-dasharray: 5 5
```

## Top Scenarios

### Scenario 1: Plan and apply an infrastructure change

An engineer pushes a branch and opens a PR. The caller workflow calls the shared pipeline, which exchanges a GitHub OIDC token for an Entra token, runs init, validate, Checkov and plan against the state account, and posts the plan to the PR. After approval and merge, the apply job in the `<env>/apply` environment runs with the deploy identity.

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {
  'background': '#ffffff',
  'actorBkg': '#6baed6', 'actorBorder': '#2171b5', 'actorTextColor': '#000000',
  'signalColor': '#666666', 'signalTextColor': '#666666',
  'noteBkgColor': '#fdae61', 'noteBorderColor': '#d94701', 'noteTextColor': '#000000',
  'activationBkgColor': '#ddeeff', 'activationBorderColor': '#2171b5'
}}}%%
sequenceDiagram
    actor PlatformEngineer
    participant GitHubRepository
    participant StackWorkflows
    participant SharedCICDPipeline
    participant AzureAD
    participant TerraformStateStorage
    participant AzureResourceManager
    PlatformEngineer->>GitHubRepository: Push feature branch, open PR
    GitHubRepository->>StackWorkflows: pull_request event
    StackWorkflows->>SharedCICDPipeline: Call _terraform-pipeline.yml@main (MODULE_REPO_PAT)
    activate SharedCICDPipeline
    SharedCICDPipeline->>AzureAD: GitHub OIDC token for build identity
    Note over AzureAD: Validates subject repo:org/repo:environment:dev
    AzureAD-->>SharedCICDPipeline: Entra access token
    SharedCICDPipeline->>TerraformStateStorage: terraform init, read state
    SharedCICDPipeline->>AzureResourceManager: terraform plan (read)
    SharedCICDPipeline-->>GitHubRepository: Plan comment and artifact
    deactivate SharedCICDPipeline
    PlatformEngineer->>GitHubRepository: Approve and merge
    GitHubRepository->>StackWorkflows: push to develop or main
    StackWorkflows->>SharedCICDPipeline: apply job, environment dev/apply
    Note over SharedCICDPipeline: Environment reviewers gate the deploy identity
    SharedCICDPipeline->>AzureAD: OIDC token for deploy identity
    SharedCICDPipeline->>AzureResourceManager: terraform apply (Owner)
    SharedCICDPipeline->>TerraformStateStorage: write state
```

### Scenario 2: Operator reaches a private workspace through Bastion and the jump box

An engineer signs in to the Azure portal, opens a Bastion session to the shared jump box over VNet peering, and from there browses the private Databricks workspace, whose name resolves through the hub DNS resolver to a private endpoint.

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {
  'background': '#ffffff',
  'actorBkg': '#6baed6', 'actorBorder': '#2171b5', 'actorTextColor': '#000000',
  'signalColor': '#666666', 'signalTextColor': '#666666',
  'noteBkgColor': '#fdae61', 'noteBorderColor': '#d94701', 'noteTextColor': '#000000',
  'activationBkgColor': '#ddeeff', 'activationBorderColor': '#2171b5'
}}}%%
sequenceDiagram
    actor PlatformEngineer
    participant HubBastion
    participant SharedJumpbox
    participant HubPrivateDNSResolver
    participant SpokeDatabricksWorkspace
    participant AzureAD
    PlatformEngineer->>HubBastion: HTTPS 443, Entra sign-in and RDP session request
    HubBastion->>SharedJumpbox: RDP over peering (AADLogin or local admin)
    SharedJumpbox->>AzureAD: AADLogin authentication
    SharedJumpbox->>HubPrivateDNSResolver: Resolve workspace privatelink name
    HubPrivateDNSResolver-->>SharedJumpbox: Private endpoint IP
    SharedJumpbox->>SpokeDatabricksWorkspace: HTTPS over private endpoint
    Note over SpokeDatabricksWorkspace: Entra SSO; public endpoint also enabled
    SpokeDatabricksWorkspace-->>SharedJumpbox: Workspace UI
```

### Scenario 3: Unity Catalog access to the data lake

A user runs a query in the spoke workspace. Unity Catalog resolves the catalog to an external location whose storage credential uses the Databricks access connector; the connector's managed identity reads the bronze, silver or gold container through the dfs private endpoint.

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {
  'background': '#ffffff',
  'actorBkg': '#6baed6', 'actorBorder': '#2171b5', 'actorTextColor': '#000000',
  'signalColor': '#666666', 'signalTextColor': '#666666',
  'noteBkgColor': '#fdae61', 'noteBorderColor': '#d94701', 'noteTextColor': '#000000',
  'activationBkgColor': '#ddeeff', 'activationBorderColor': '#2171b5'
}}}%%
sequenceDiagram
    actor PlatformEngineer
    participant SpokeDatabricksWorkspace
    participant DatabricksAccessConnector
    participant SpokeDataLake
    PlatformEngineer->>SpokeDatabricksWorkspace: Run SQL or notebook (Entra SSO)
    Note over SpokeDatabricksWorkspace: Unity Catalog checks grants (databricks_admins ALL_PRIVILEGES)
    SpokeDatabricksWorkspace->>DatabricksAccessConnector: Use storage credential (ISOLATED, workspace bound)
    DatabricksAccessConnector->>SpokeDataLake: ABFSS read or write as managed identity
    Note over SpokeDataLake: Storage Blob Data Contributor, shared key disabled
    SpokeDataLake-->>SpokeDatabricksWorkspace: Data
    SpokeDatabricksWorkspace-->>PlatformEngineer: Query result
```

### Scenario 4: One-time bootstrap of state, identities and repository guardrails

An administrator runs `ign bootstrap` (Terraform in `bootstrap/terraform`) with `az login` and a GitHub PAT. It creates the state storage account, the build and deploy managed identities with federated credentials and role assignments, GitHub environments, rulesets, teams and the shared CI/CD repository. `scripts/setup-github-oidc.ps1` is the manual alternative.

### Scenario 5: Databricks App deployment

The `databricks_app` stack creates a dedicated serverless SQL warehouse and a Databricks App bound to it, with on-behalf-of-user `sql` scope and CAN_MANAGE and CAN_USE groups. Source code is deployed from a workspace path or with `databricks apps deploy`.

<!-- POST-SECTION CHECK done: 3 sequence diagrams with participants and arrows -->

## Technology Stack

| Layer | Technologies |
|-------|--------------|
| Languages | HCL (Terraform), YAML (GitHub Actions), Bash, PowerShell, JSON configuration |
| Frameworks | Terraform with Azure Verified Modules (`Azure/avm-res-*`), `Azure/naming/azurerm`, `databricks/databricks` provider (>= 1.144.0), `hashicorp/azurerm`, `microsoft/fabric` 1.11.0, Ignition (`ign`) CLI |
| Data Stores | Azure Storage (Terraform state, ADLS Gen2 data lake, CSV blob), Unity Catalog metastore, SQL Server 2022 on a Windows VM |
| Infrastructure | Azure (VNets and peering, NAT gateway, Bastion Standard, Private DNS Resolver and zones, private endpoints, Windows VMs), Azure Databricks Premium, GitHub Actions, dev container |
| Security | GitHub OIDC federation to user-assigned managed identities, GitHub environments and rulesets, CODEOWNERS, Checkov (in shared pipeline), Dependabot, secure cluster connectivity (no public IP), private endpoints, storage shared key disabled, Entra ID AADLogin on VMs, Unity Catalog isolated storage credential |

## Deployment Model

Terraform is applied from GitHub-hosted runners using OIDC into a subscription in `uksouth`. Three VNets (hub `10.10.0.0/22`, spoke `10.20.0.0/22`, shared `10.30.0.0/22`) are peered with forwarded traffic allowed. Both Databricks workspaces run with secure cluster connectivity but keep public network access enabled next to their private endpoints; the data lake, CSV storage and Terraform state account also keep public network access enabled with Entra ID RBAC as the barrier. Bastion Standard has a public IP and reaches VMs in peered VNets. Databricks account-level objects (metastore, NCC private gateway) are managed through `accounts.azuredatabricks.net`.

**Deployment Classification:** `NETWORK_SERVICE`

### Component Exposure Table

| Component | Listens On | Auth Required | Reachability | Min Prerequisite | Derived Tier |
|-----------|------------|---------------|--------------|------------------|-------------|
| PlatformEngineer | N/A — no listener | Yes (GitHub, Entra ID) | No Listener | Host/OS Access | T3 |
| AzureAD | login.microsoftonline.com:443 | Yes (Entra ID) | External | Authenticated User | T2 |
| AzureResourceManager | management.azure.com:443 | Yes (Azure RBAC) | External | Authenticated User | T2 |
| DatabricksAccountConsole | accounts.azuredatabricks.net:443 | Yes (Entra ID / account admin) | External | Authenticated User | T2 |
| GitHubRepository | github.com:443 | Yes (GitHub) | External | Authenticated User | T2 |
| StackWorkflows | GitHub events (push, pull_request, workflow_dispatch) | Yes (GitHub) | External | Authenticated User | T2 |
| SharedCICDPipeline | GitHub-hosted runner, no inbound listener | Yes (GitHub, OIDC) | External | Authenticated User | T2 |
| DeployManagedIdentity | N/A — token exchange only | Yes (federated credential) | Internal Only | Privileged User | T2 |
| TerraformStateStorage | *.blob.core.windows.net:443 (public network access enabled) | Yes (Entra ID RBAC) | External | Authenticated User | T2 |
| BootstrapTerraform | N/A — no listener | Yes (az login, GitHub PAT) | No Listener | Host/OS Access | T3 |
| DevContainer | N/A — no listener | Yes (host user) | No Listener | Host/OS Access | T3 |
| PlatformScripts | N/A — no listener | Yes (az login, Databricks CLI profile) | No Listener | Host/OS Access | T3 |
| HubDatabricksWorkspace | *.azuredatabricks.net:443 (public and private endpoint) | Yes (Entra ID SSO) | External | Authenticated User | T2 |
| HubBastion | Public IP :443 | Yes (Entra ID, Azure RBAC) | External | Authenticated User | T2 |
| HubPrivateDNSResolver | 10.10.0.132:53 | No | Internal Only | Internal Network | T2 |
| SpokeDatabricksWorkspace | *.azuredatabricks.net:443 (public and private endpoint) | Yes (Entra ID SSO) | External | Authenticated User | T2 |
| DatabricksAccessConnector | N/A — managed identity, no listener | Yes (managed identity RBAC) | Internal Only | Privileged User | T2 |
| DatabricksApp | App URL :443 (workspace-hosted) | Yes (Entra ID / workspace ACL) | External | Authenticated User | T2 |
| SpokeDataLake | *.dfs.core.windows.net:443 (public and private endpoint) | Yes (Entra ID RBAC, shared key disabled) | External | Authenticated User | T2 |
| SpokeCSVStorage | *.blob.core.windows.net:443 (public and private endpoint) | Yes (Entra ID RBAC, shared key disabled) | External | Authenticated User | T2 |
| SharedJumpbox | 10.30.0.0/26:3389 | Yes (AADLogin, local admin password) | Internal Only | Internal Network | T2 |
| SharedSQLVM | 10.30.0.64/26:1433,3389 | Yes (AADLogin, SQL, local admin password) | Internal Only | Internal Network | T2 |

## Security Infrastructure Inventory

| Component | Security Role | Configuration | Notes |
|-----------|---------------|---------------|-------|
| AzureAD | Workload identity federation | Issuer `token.actions.githubusercontent.com`, audience `api://AzureADTokenExchange`, subject `repo:<org>/<repo>:environment:<env>[/apply]` (`scripts/setup-github-oidc.ps1:54-55,101-102`) | No stored Azure secrets for the pipeline; `oidcSubjectFormat_gh: immutable` in bootstrap |
| DeployManagedIdentity | Separate plan and apply identities | `umi-tfbuild-*` Reader, `umi-tfdeploy-*` Owner | Least-privilege split on paper, deploy identity is broad (FIND-17) |
| GitHubRepository | Branch ruleset and code owners | `enableRulesets_gh: true`, `requiredApprovals_gh: 1`, `requireCodeOwnerReview_gh: true`, `requireLastPushApproval_gh: true` | No required status checks, no signed commits |
| StackWorkflows | Apply gate | `<env>/apply` GitHub environments with `preventSelfReviewDeploy_gh: true`, `canAdminsBypassDeploy_gh: false` | `approvers_gh` empty in committed config |
| SharedCICDPipeline | CI scanning | Checkov action in the shared pipeline (README) and Actions allow-list `azure/login@*`, `bridgecrewio/checkov-action@*` | Pipeline content is in another repo and was not reviewed |
| GitHubRepository | Dependency updates | `.github/dependabot.yml` weekly grouped PRs for Terraform and Actions | Single combined PR |
| SpokeDatabricksWorkspace | Network isolation | `no_public_ip = true`, `databricks_ui_api` private endpoint, NSG on Databricks subnets | Public network access remains enabled |
| SpokeDataLake | Storage hardening | `shared_access_key_enabled = false`, dfs private endpoint | Default action Allow, public access enabled |
| DatabricksAccessConnector | Credential isolation | `isolation_mode = ISOLATION_MODE_ISOLATED` plus `databricks_workspace_binding` | Account-wide Blob Data Contributor |
| SharedJumpbox | Entra sign-in and patching | `AADLoginForWindows`, `patch_mode = AutomaticByPlatform`, no public IP | Local admin password also exists |
| GitHubRepository | Secret hygiene | `.gitignore` excludes `.env`, `*.pem`, `*.key`, `*.tfstate` | No secret scanning enabled |

## Repository Structure

| Directory | Purpose |
|-----------|---------|
| .github/workflows/ | Seven caller workflows (hub, spoke, shared, databricks_account, databricks_workspace, databricks_app, databricks_ug) and Dependabot config |
| stacks/hub/ | Hub VNet, Databricks workspace, Bastion, private DNS resolver and zones |
| stacks/spoke/ | Spoke VNet, NAT gateway, access connector, data lake, CSV storage, Databricks workspace |
| stacks/shared/ | Shared VNet, jump box VM and SQL Server VM |
| stacks/databricks_account/ | Account-level metastore, assignments and private network gateway; cluster, pool, warehouse JSON |
| stacks/databricks_workspace/ | Storage credential, external locations, catalogs and grants in the spoke workspace |
| stacks/databricks_app/ | SQL warehouse and Databricks App module |
| stacks/databricks_ug/ | Unity Gateway stack scaffold (resource group only) |
| templates/modules/ | Reusable Unity Catalog and Databricks Terraform modules |
| templates/scripts/ | Terraform and Azure DevOps era helper scripts |
| scripts/ | Manual OIDC setup and Unity Catalog cleanup scripts |
| bootstrap/terraform/ | Ignition bootstrap configuration for state, identities and GitHub guardrails |
| .devcontainer/ | Dev container definition, bundled `ign` wheel and post-create script |
| docs/architecture/ | Landing zone draw.io diagram |
