# Threat Model

## Data Flow Diagram

```mermaid
%%{init: {'theme': 'base', 'themeVariables': { 'background': '#ffffff', 'primaryColor': '#ffffff', 'lineColor': '#666666' }}}%%
flowchart LR
    classDef process fill:#6baed6,stroke:#2171b5,stroke-width:2px,color:#000000
    classDef external fill:#fdae61,stroke:#d94701,stroke-width:2px,color:#000000
    classDef datastore fill:#74c476,stroke:#238b45,stroke-width:2px,color:#000000

    PlatformEngineer["PlatformEngineer"]:::external
    AzureAD["AzureAD"]:::external
    AzureResourceManager["AzureResourceManager"]:::external
    DatabricksAccountConsole["DatabricksAccountConsole"]:::external

    subgraph DeveloperWorkstation["Developer Workstation"]
        BootstrapTerraform(("BootstrapTerraform")):::process
        DevContainer(("DevContainer")):::process
        PlatformScripts(("PlatformScripts")):::process
    end
    subgraph GitHub["GitHub"]
        GitHubRepository[("GitHubRepository")]:::datastore
        StackWorkflows(("StackWorkflows")):::process
        SharedCICDPipeline(("SharedCICDPipeline")):::process
    end
    subgraph AzureManagement["Azure Management Plane"]
        DeployManagedIdentity(("DeployManagedIdentity")):::process
        TerraformStateStorage[("TerraformStateStorage")]:::datastore
    end
    subgraph HubNetwork["Hub VNet"]
        HubDatabricksWorkspace(("HubDatabricksWorkspace")):::process
        HubBastion(("HubBastion")):::process
        HubPrivateDNSResolver(("HubPrivateDNSResolver")):::process
    end
    subgraph SpokeNetwork["Spoke VNet"]
        SpokeDatabricksWorkspace(("SpokeDatabricksWorkspace")):::process
        DatabricksAccessConnector(("DatabricksAccessConnector")):::process
        DatabricksApp(("DatabricksApp")):::process
        SpokeDataLake[("SpokeDataLake")]:::datastore
        SpokeCSVStorage[("SpokeCSVStorage")]:::datastore
    end
    subgraph SharedNetwork["Shared VNet"]
        SharedJumpbox(("SharedJumpbox")):::process
        SharedSQLVM(("SharedSQLVM")):::process
    end

    PlatformEngineer <-->|"DF01: VS Code / terminal"| DevContainer
    DevContainer <-->|"DF02: HTTPS (git, gh, GH_TOKEN)"| GitHubRepository
    PlatformEngineer <-->|"DF03: HTTPS (GitHub UI)"| GitHubRepository
    GitHubRepository <-->|"DF04: GitHub events"| StackWorkflows
    StackWorkflows <-->|"DF05: GitHub reusable workflow call"| SharedCICDPipeline
    SharedCICDPipeline <-->|"DF06: HTTPS (OIDC token exchange)"| AzureAD
    SharedCICDPipeline <-->|"DF07: HTTPS (Azure Blob, Entra ID)"| TerraformStateStorage
    SharedCICDPipeline <-->|"DF08: HTTPS (ARM REST)"| AzureResourceManager
    SharedCICDPipeline <-->|"DF09: HTTPS (Databricks account API)"| DatabricksAccountConsole
    SharedCICDPipeline <-->|"DF10: HTTPS (Databricks workspace API)"| SpokeDatabricksWorkspace
    AzureAD <-->|"DF11: Federated credential trust"| DeployManagedIdentity
    BootstrapTerraform <-->|"DF12: HTTPS (ARM REST)"| DeployManagedIdentity
    BootstrapTerraform <-->|"DF13: HTTPS (GitHub API, ghPAT)"| GitHubRepository
    BootstrapTerraform <-->|"DF14: HTTPS (ARM and Blob)"| TerraformStateStorage
    PlatformScripts <-->|"DF15: HTTPS (Databricks CLI profile)"| SpokeDatabricksWorkspace
    PlatformScripts <-->|"DF16: HTTPS (az CLI)"| AzureResourceManager
    PlatformEngineer <-->|"DF17: HTTPS 443 (portal or native client tunnel)"| HubBastion
    HubBastion <-->|"DF18: RDP over VNet peering"| SharedJumpbox
    HubBastion <-->|"DF19: RDP and IP connect over VNet peering"| SharedSQLVM
    SharedJumpbox <-->|"DF20: HTTPS (private endpoint)"| SpokeDatabricksWorkspace
    SharedJumpbox <-->|"DF21: HTTPS (private endpoint)"| HubDatabricksWorkspace
    PlatformEngineer <-->|"DF22: HTTPS 443 (public endpoint)"| SpokeDatabricksWorkspace
    SpokeDatabricksWorkspace <-->|"DF23: Azure managed identity"| DatabricksAccessConnector
    DatabricksAccessConnector <-->|"DF24: HTTPS (ABFSS, managed identity)"| SpokeDataLake
    SpokeDatabricksWorkspace <-->|"DF25: HTTPS (ABFSS)"| SpokeDataLake
    SpokeDatabricksWorkspace <-->|"DF26: HTTPS (Blob)"| SpokeCSVStorage
    DatabricksApp <-->|"DF27: HTTPS (SQL warehouse, OBO)"| SpokeDatabricksWorkspace
    SpokeDatabricksWorkspace <-->|"DF28: HTTPS (OIDC SSO)"| AzureAD
    HubDatabricksWorkspace <-->|"DF29: HTTPS (OIDC SSO)"| AzureAD
    SharedJumpbox <-->|"DF30: DNS 53"| HubPrivateDNSResolver
    SpokeDatabricksWorkspace <-->|"DF31: DNS 53"| HubPrivateDNSResolver
    SharedJumpbox <-->|"DF32: HTTPS (AADLogin)"| AzureAD
    SharedSQLVM <-->|"DF33: HTTPS (AADLogin)"| AzureAD
    PlatformEngineer <-->|"DF34: HTTPS 443 (public endpoint)"| HubDatabricksWorkspace
    SpokeDatabricksWorkspace <-->|"DF35: HTTPS (control plane)"| DatabricksAccountConsole

    style DeveloperWorkstation fill:none,stroke:#e31a1c,stroke-width:3px,stroke-dasharray: 5 5
    style GitHub fill:none,stroke:#e31a1c,stroke-width:3px,stroke-dasharray: 5 5
    style AzureManagement fill:none,stroke:#e31a1c,stroke-width:3px,stroke-dasharray: 5 5
    style HubNetwork fill:none,stroke:#e31a1c,stroke-width:3px,stroke-dasharray: 5 5
    style SpokeNetwork fill:none,stroke:#e31a1c,stroke-width:3px,stroke-dasharray: 5 5
    style SharedNetwork fill:none,stroke:#e31a1c,stroke-width:3px,stroke-dasharray: 5 5

    linkStyle default stroke:#666666,stroke-width:2px
```

## Element Table

| Element | Type | TMT Category | Description | Trust Boundary |
|---------|------|--------------|-------------|----------------|
| PlatformEngineer | External Interactor | SE.EI.TMCore.User | Platform engineer or admin who writes Terraform, approves PRs and applies, and reaches private workspaces | External |
| AzureAD | External Interactor | SE.EI.TMCore.AuthProvider | Microsoft Entra ID: GitHub OIDC token exchange, Databricks SSO, Windows VM AADLogin | External |
| AzureResourceManager | External Interactor | SE.EI.TMCore.Megaservice | Azure control plane targeted by the azurerm provider for every stack | External |
| DatabricksAccountConsole | External Interactor | SE.EI.TMCore.WebSvc | Databricks account console: Unity Catalog metastore, NCC private gateway, workspace assignment | External |
| GitHubRepository | Data Store | SE.DS.TMCore.FS | Private repository holding stacks, tfvars, workflows, CODEOWNERS, committed binaries | GitHub |
| StackWorkflows | Process | SE.P.TMCore.OSProcess | Seven caller workflows that map branch and event to environment and call the shared pipeline | GitHub |
| SharedCICDPipeline | Process | SE.P.TMCore.OSProcess | Reusable workflow in dataopsdon/terraform-azure-cicd-bricks: init, fmt, validate, Checkov, plan, apply | GitHub |
| DeployManagedIdentity | Process | SE.P.TMCore.WebSvc | User-assigned managed identities for build (Reader) and deploy (Owner) trusted by GitHub OIDC | AzureManagement |
| TerraformStateStorage | Data Store | SE.DS.TMCore.CloudStorage | Azure Storage account holding all stack state and cross-stack remote state | AzureManagement |
| BootstrapTerraform | Process | SE.P.TMCore.OSProcess | One-time bootstrap that creates state storage, managed identities, role assignments, GitHub rulesets and teams | DeveloperWorkstation |
| DevContainer | Process | SE.P.TMCore.VM | Ubuntu dev container with Azure CLI, Terraform, gh, Checkov and the Ignition CLI; mounts host ~/.azure | DeveloperWorkstation |
| PlatformScripts | Process | SE.P.TMCore.OSProcess | Operator and template shell scripts: UC cleanup, Terraform install/destroy, SPN generator, backend creation | DeveloperWorkstation |
| HubDatabricksWorkspace | Process | SE.P.TMCore.WebApp | Premium Databricks workspace in the hub VNet (secure cluster connectivity, public access on, browser auth private endpoint) | HubNetwork |
| HubBastion | Process | SE.P.TMCore.WebSvc | Azure Bastion Standard with public IP, IP connect and native-client tunnelling reaching peered VNets | HubNetwork |
| HubPrivateDNSResolver | Process | SE.P.TMCore.NetApp | Private DNS resolver (inbound 10.10.0.132) and the privatelink and internal private DNS zones | HubNetwork |
| SpokeDatabricksWorkspace | Process | SE.P.TMCore.WebApp | Premium Databricks workspace in the spoke VNet with NAT egress, Unity Catalog and the databricks_ui_api private endpoint | SpokeNetwork |
| DatabricksAccessConnector | Process | SE.P.TMCore.WebSvc | Databricks access connector with system-assigned identity used by the Unity Catalog storage credential | SpokeNetwork |
| DatabricksApp | Process | SE.P.TMCore.WebApp | Databricks App bound to a serverless SQL warehouse and optional secrets, with on-behalf-of-user SQL scope | SpokeNetwork |
| SpokeDataLake | Data Store | SE.DS.TMCore.CloudStorage | ADLS Gen2 account with bronze, silver and gold containers; public access on, dfs private endpoint, shared key off | SpokeNetwork |
| SpokeCSVStorage | Data Store | SE.DS.TMCore.CloudStorage | Separate storage account hosting CSV files; public access on, blob private endpoint, shared key off | SpokeNetwork |
| SharedJumpbox | Process | SE.P.TMCore.VM | Windows Server 2025 jump box, no public IP, reached through Bastion, used to browse private workspaces | SharedNetwork |
| SharedSQLVM | Process | SE.P.TMCore.VM | Windows VM with SQL Server Developer edition and SQL IaaS agent (Full), reached through Bastion and peering | SharedNetwork |

## Data Flow Table

| ID | Source | Target | Protocol | Description |
|----|--------|--------|----------|-------------|
| DF01 | PlatformEngineer | DevContainer | VS Code / terminal | Engineer edits and runs tooling in the dev container |
| DF02 | DevContainer | GitHubRepository | HTTPS (git, gh, GH_TOKEN) | Push, pull and gh CLI calls using the host-supplied token |
| DF03 | PlatformEngineer | GitHubRepository | HTTPS (GitHub UI) | PR creation, review, approval and environment approvals |
| DF04 | GitHubRepository | StackWorkflows | GitHub events | Push, pull_request and workflow_dispatch events trigger caller workflows |
| DF05 | StackWorkflows | SharedCICDPipeline | GitHub reusable workflow call | Caller workflows invoke the shared pipeline at @main and pass MODULE_REPO_PAT |
| DF06 | SharedCICDPipeline | AzureAD | HTTPS (OIDC token exchange) | Runner exchanges the GitHub OIDC token for an Entra token via azure/login |
| DF07 | SharedCICDPipeline | TerraformStateStorage | HTTPS (Azure Blob, Entra ID) | Terraform init, plan and apply read and write remote state |
| DF08 | SharedCICDPipeline | AzureResourceManager | HTTPS (ARM REST) | azurerm provider creates and changes Azure resources |
| DF09 | SharedCICDPipeline | DatabricksAccountConsole | HTTPS (Databricks account API) | Databricks provider manages metastore, NCC and assignments |
| DF10 | SharedCICDPipeline | SpokeDatabricksWorkspace | HTTPS (Databricks workspace API) | Databricks provider manages catalogs, grants, warehouses and the app |
| DF11 | AzureAD | DeployManagedIdentity | Federated credential trust | Entra validates the GitHub subject and issues a token for the managed identity |
| DF12 | BootstrapTerraform | DeployManagedIdentity | HTTPS (ARM REST) | Bootstrap creates identities, federated credentials and role assignments |
| DF13 | BootstrapTerraform | GitHubRepository | HTTPS (GitHub API, ghPAT) | Bootstrap applies rulesets, environments, teams and Actions policy |
| DF14 | BootstrapTerraform | TerraformStateStorage | HTTPS (ARM and Blob) | Bootstrap creates the state account and containers |
| DF15 | PlatformScripts | SpokeDatabricksWorkspace | HTTPS (Databricks CLI profile) | Cleanup script force-deletes catalogs, locations and credentials |
| DF16 | PlatformScripts | AzureResourceManager | HTTPS (az CLI) | Scripts create SPNs, backends, role assignments and run terraform destroy |
| DF17 | PlatformEngineer | HubBastion | HTTPS 443 (portal or native client tunnel) | Engineer opens an RDP session through Bastion |
| DF18 | HubBastion | SharedJumpbox | RDP over VNet peering | Bastion reaches the jump box in the shared VNet |
| DF19 | HubBastion | SharedSQLVM | RDP and IP connect over VNet peering | Bastion reaches the SQL Server VM by IP |
| DF20 | SharedJumpbox | SpokeDatabricksWorkspace | HTTPS (private endpoint) | Jump box browses the spoke workspace over the private endpoint |
| DF21 | SharedJumpbox | HubDatabricksWorkspace | HTTPS (private endpoint) | Jump box browses the hub workspace and browser-auth endpoint |
| DF22 | PlatformEngineer | SpokeDatabricksWorkspace | HTTPS 443 (public endpoint) | Engineer or user signs in to the spoke workspace over the public endpoint |
| DF23 | SpokeDatabricksWorkspace | DatabricksAccessConnector | Azure managed identity | Unity Catalog storage credential uses the access connector |
| DF24 | DatabricksAccessConnector | SpokeDataLake | HTTPS (ABFSS, managed identity) | Connector identity reads and writes the data lake |
| DF25 | SpokeDatabricksWorkspace | SpokeDataLake | HTTPS (ABFSS) | Clusters and SQL warehouses read and write medallion containers |
| DF26 | SpokeDatabricksWorkspace | SpokeCSVStorage | HTTPS (Blob) | Workspace reads CSV files from the CSV storage account |
| DF27 | DatabricksApp | SpokeDatabricksWorkspace | HTTPS (SQL warehouse, OBO) | App queries the SQL warehouse as the signed-in user and reads bound secrets |
| DF28 | SpokeDatabricksWorkspace | AzureAD | HTTPS (OIDC SSO) | Workspace delegates sign-in to Entra ID |
| DF29 | HubDatabricksWorkspace | AzureAD | HTTPS (OIDC SSO) | Hub workspace delegates sign-in to Entra ID |
| DF30 | SharedJumpbox | HubPrivateDNSResolver | DNS 53 | Shared VNet resolves privatelink and internal names via the hub resolver |
| DF31 | SpokeDatabricksWorkspace | HubPrivateDNSResolver | DNS 53 | Spoke VNet and serverless gateway resolve private names via the hub resolver |
| DF32 | SharedJumpbox | AzureAD | HTTPS (AADLogin) | Jump box authenticates RDP sign-ins against Entra ID |
| DF33 | SharedSQLVM | AzureAD | HTTPS (AADLogin) | SQL VM authenticates RDP sign-ins against Entra ID |
| DF34 | PlatformEngineer | HubDatabricksWorkspace | HTTPS 443 (public endpoint) | Engineer signs in to the hub workspace over the public endpoint |
| DF35 | SpokeDatabricksWorkspace | DatabricksAccountConsole | HTTPS (control plane) | Workspace is bound to the metastore and NCC held in the account console |

## Trust Boundary Table

| Boundary | Description | Contains |
|----------|-------------|----------|
| DeveloperWorkstation | Engineer laptop and dev container with host credentials mounted | BootstrapTerraform, DevContainer, PlatformScripts |
| GitHub | GitHub-hosted repository, workflows and shared CI/CD pipeline running on GitHub runners | GitHubRepository, StackWorkflows, SharedCICDPipeline |
| AzureManagement | Deployment identities and Terraform state, holding the highest privileges | DeployManagedIdentity, TerraformStateStorage |
| HubNetwork | Hub VNet with Databricks workspace, Bastion and private DNS | HubDatabricksWorkspace, HubBastion, HubPrivateDNSResolver |
| SpokeNetwork | Spoke VNet with Databricks workspace, access connector, app and data storage | SpokeDatabricksWorkspace, DatabricksAccessConnector, DatabricksApp, SpokeDataLake, SpokeCSVStorage |
| SharedNetwork | Shared VNet with jump box and SQL Server VM | SharedJumpbox, SharedSQLVM |

## Summary View

```mermaid
%%{init: {'theme': 'base', 'themeVariables': { 'background': '#ffffff', 'primaryColor': '#ffffff', 'lineColor': '#666666' }}}%%
flowchart LR
    classDef process fill:#6baed6,stroke:#2171b5,stroke-width:2px,color:#000000
    classDef external fill:#fdae61,stroke:#d94701,stroke-width:2px,color:#000000
    classDef datastore fill:#74c476,stroke:#238b45,stroke-width:2px,color:#000000

    PlatformEngineer["PlatformEngineer"]:::external
    AzureAD["AzureAD"]:::external
    AzureResourceManager["AzureResourceManager"]:::external
    DatabricksAccountConsole["DatabricksAccountConsole"]:::external

    subgraph DeveloperWorkstation["Developer Workstation"]
        DevTooling(("DevTooling<br/>(DevContainer, PlatformScripts, BootstrapTerraform)")):::process
    end
    subgraph GitHub["GitHub"]
        GitHubRepository[("GitHubRepository")]:::datastore
        CICD(("CICD<br/>(StackWorkflows, SharedCICDPipeline)")):::process
    end
    subgraph AzureManagement["Azure Management Plane"]
        DeployManagedIdentity(("DeployManagedIdentity")):::process
        TerraformStateStorage[("TerraformStateStorage")]:::datastore
    end
    subgraph HubNetwork["Hub VNet"]
        HubDatabricksWorkspace(("HubDatabricksWorkspace")):::process
        HubAccess(("HubAccess<br/>(HubBastion, HubPrivateDNSResolver)")):::process
    end
    subgraph SpokeNetwork["Spoke VNet"]
        SpokeDatabricksWorkspace(("SpokeDatabricksWorkspace")):::process
        SpokeCompute(("SpokeCompute<br/>(DatabricksAccessConnector, DatabricksApp)")):::process
        SpokeStorage[("SpokeStorage<br/>(SpokeDataLake, SpokeCSVStorage)")]:::datastore
    end
    subgraph SharedNetwork["Shared VNet"]
        SharedVMs(("SharedVMs<br/>(SharedJumpbox, SharedSQLVM)")):::process
    end

    PlatformEngineer <-->|"SDF01: VS Code and terminal"| DevTooling
    DevTooling <-->|"SDF02: git, gh API"| GitHubRepository
    PlatformEngineer <-->|"SDF03: PR review, approvals"| GitHubRepository
    GitHubRepository <-->|"SDF04: Events and checkout"| CICD
    CICD <-->|"SDF05: OIDC exchange"| AzureAD
    CICD <-->|"SDF06: State"| TerraformStateStorage
    CICD <-->|"SDF07: ARM"| AzureResourceManager
    CICD <-->|"SDF08: Account API"| DatabricksAccountConsole
    CICD <-->|"SDF09: Workspace API"| SpokeDatabricksWorkspace
    AzureAD <-->|"SDF10: Federated trust"| DeployManagedIdentity
    DevTooling <-->|"SDF11: Creates identities"| DeployManagedIdentity
    DevTooling <-->|"SDF12: Creates state account"| TerraformStateStorage
    DevTooling <-->|"SDF13: CLI cleanup"| SpokeDatabricksWorkspace
    DevTooling <-->|"SDF14: az CLI"| AzureResourceManager
    PlatformEngineer <-->|"SDF15: Bastion"| HubAccess
    HubAccess <-->|"SDF16: RDP over peering"| SharedVMs
    SharedVMs <-->|"SDF17: Private endpoint"| SpokeDatabricksWorkspace
    SharedVMs <-->|"SDF18: Private endpoint"| HubDatabricksWorkspace
    PlatformEngineer <-->|"SDF19: Public sign-in"| SpokeDatabricksWorkspace
    SpokeDatabricksWorkspace <-->|"SDF20: Credential and app"| SpokeCompute
    SpokeCompute <-->|"SDF21: ABFSS"| SpokeStorage
    SpokeDatabricksWorkspace <-->|"SDF22: ABFSS and Blob"| SpokeStorage
    SpokeDatabricksWorkspace <-->|"SDF23: SSO"| AzureAD
    HubDatabricksWorkspace <-->|"SDF24: SSO"| AzureAD
    SharedVMs <-->|"SDF25: DNS"| HubAccess
    SpokeDatabricksWorkspace <-->|"SDF26: DNS"| HubAccess
    SharedVMs <-->|"SDF27: AADLogin"| AzureAD
    PlatformEngineer <-->|"SDF28: Public sign-in"| HubDatabricksWorkspace
    SpokeDatabricksWorkspace <-->|"SDF29: Control plane"| DatabricksAccountConsole

    style DeveloperWorkstation fill:none,stroke:#e31a1c,stroke-width:3px,stroke-dasharray: 5 5
    style GitHub fill:none,stroke:#e31a1c,stroke-width:3px,stroke-dasharray: 5 5
    style AzureManagement fill:none,stroke:#e31a1c,stroke-width:3px,stroke-dasharray: 5 5
    style HubNetwork fill:none,stroke:#e31a1c,stroke-width:3px,stroke-dasharray: 5 5
    style SpokeNetwork fill:none,stroke:#e31a1c,stroke-width:3px,stroke-dasharray: 5 5
    style SharedNetwork fill:none,stroke:#e31a1c,stroke-width:3px,stroke-dasharray: 5 5

    linkStyle default stroke:#666666,stroke-width:2px
```

## Summary to Detailed Mapping

| Summary Element | Contains | Summary Flows | Maps to Detailed Flows |
|-----------------|----------|---------------|------------------------|
| DevTooling | DevContainer, PlatformScripts, BootstrapTerraform | SDF01, SDF02, SDF11, SDF12, SDF13, SDF14 | DF01, DF02, DF13, DF12, DF14, DF15, DF16 |
| CICD | StackWorkflows, SharedCICDPipeline | SDF04, SDF05, SDF06, SDF07, SDF08, SDF09 | DF04, DF06, DF07, DF08, DF09, DF10 |
| HubAccess | HubBastion, HubPrivateDNSResolver | SDF15, SDF16, SDF25, SDF26 | DF17, DF18, DF19, DF30, DF31 |
| SpokeCompute | DatabricksAccessConnector, DatabricksApp | SDF20, SDF21 | DF23, DF27, DF24 |
| SpokeStorage | SpokeDataLake, SpokeCSVStorage | SDF21, SDF22 | DF24, DF25, DF26 |
| SharedVMs | SharedJumpbox, SharedSQLVM | SDF16, SDF17, SDF18, SDF25, SDF27 | DF18, DF19, DF20, DF21, DF30, DF32, DF33 |
| PlatformEngineer | PlatformEngineer | SDF01, SDF03, SDF15, SDF19, SDF28 | DF01, DF03, DF17, DF22, DF34 |
| AzureAD | AzureAD | SDF05, SDF10, SDF23, SDF24, SDF27 | DF06, DF11, DF28, DF29, DF32, DF33 |
| AzureResourceManager | AzureResourceManager | SDF07, SDF14 | DF08, DF16 |
| DatabricksAccountConsole | DatabricksAccountConsole | SDF08, SDF29 | DF09, DF35 |
| GitHubRepository | GitHubRepository | SDF02, SDF03, SDF04 | DF02, DF13, DF03, DF04 |
| DeployManagedIdentity | DeployManagedIdentity | SDF10, SDF11 | DF11, DF12 |
| TerraformStateStorage | TerraformStateStorage | SDF06, SDF12 | DF07, DF14 |
| HubDatabricksWorkspace | HubDatabricksWorkspace | SDF18, SDF24, SDF28 | DF21, DF29, DF34 |
| SpokeDatabricksWorkspace | SpokeDatabricksWorkspace | SDF09, SDF13, SDF17, SDF19, SDF20, SDF22, SDF23, SDF26, SDF29 | DF10, DF15, DF20, DF22, DF23, DF27, DF25, DF26, DF28, DF31, DF35 |
