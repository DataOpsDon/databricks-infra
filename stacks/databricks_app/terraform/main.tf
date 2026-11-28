// ---------------------------------------------------------------------------------------------------------------------
// DATABRICKS_APP Stack - Stack to deploy databricks App
// This Terraform configuration provisions resources for the databricks_app deployment.
//
// Notes:
// - Naming is centralised via the `naming` module to ensure consistent resource names across environments.

// Module: naming
// Purpose: Centralised naming standards for resources (location, project, environment, LZ short code).


// Module: resource_grsoup
// Purpose: Creates the databricks_app resource group to contain all resources in this stack.

// Module: app_warehouse
// Purpose: Dedicated serverless SQL warehouse the app queries through its service principal.
module "app_warehouse" {
  source              = "../../../templates/modules/uc_databricks_sql_warehouses"
  environment_short   = var.environment
  dataadmins_group    = var.app_dataadmins_group
  dataengineers_group = var.app_users_group
  providers           = { databricks = databricks.workspace }
}

// Resource: databricks_app
// Purpose: Creates the Databricks App and binds the warehouse/secrets as app resources.
// Deploy the source (app.yaml + code) via `source_code_path`, or `databricks apps deploy`.
resource "databricks_app" "this" {
  provider         = databricks.workspace
  name             = var.app_name
  description      = var.app_description
  user_api_scopes  = var.app_user_api_scopes
  source_code_path = var.app_source_code_path
  compute_size     = var.app_compute_size
  no_compute       = var.app_no_compute

  resources = concat(
    [{
      name          = "sql-warehouse"
      description   = "Warehouse used by the app"
      sql_warehouse = { id = module.app_warehouse.ids[0], permission = "CAN_USE" }
    }],
    [for s in var.app_secret_resources : {
      name   = s.name
      secret = { scope = s.scope, key = s.key, permission = "READ" }
    }],
  )
}

// Resource: databricks_permissions
// Purpose: Controls who can manage and use the app.
resource "databricks_permissions" "app" {
  provider = databricks.workspace
  app_name = databricks_app.this.name

  access_control {
    group_name       = var.app_dataadmins_group
    permission_level = "CAN_MANAGE"
  }
  access_control {
    group_name       = var.app_users_group
    permission_level = "CAN_USE"
  }
}
