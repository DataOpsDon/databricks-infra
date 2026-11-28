// ---------------------------------------------------------------------------------------------------------------------
// DATABRICKS_APP Stack - Stack to deploy databricks App
// This Terraform configuration provisions resources for the databricks_app deployment.
//
// Notes:
// - Naming is centralised via the `naming` module to ensure consistent resource names across environments.

// Module: naming
// Purpose: Centralised naming standards for resources (location, project, environment, LZ short code).
module "naming" {
  source   = "../../../templates/utils"
  location = var.location
  project  = var.project
  lz       = "<FILL ME IN>"
  suffix   = var.environment
  lz_short = "<FILL ME IN>"
}

// Module: resource_group
// Purpose: Creates the databricks_app resource group to contain all resources in this stack.
module "resource_group" {
  source           = "Azure/avm-res-resources-resourcegroup/azurerm"
  version          = "0.2.1"
  enable_telemetry = var.enable_telemetry
  location         = var.location
  name             = "${module.naming.name.resource_group}-databricks_app"
  tags             = var.tags
}


// Module: app_warehouse
// Purpose: Dedicated serverless SQL warehouse the app queries through its service principal.
module "app_warehouse" {
  source              = "../../../templates/modules/uc_databricks_sql_warehouses"
  environment_short   = var.environment
  dataadmins_group    = var.app_dataadmins_group
  dataengineers_group = var.app_users_group
  providers           = { databricks = databricks.workspace }
}

// Module: databricks_app
// Purpose: Creates the Databricks App, binds the warehouse/secrets as app resources and sets access control.
// Deploy the source (app.yaml + code) via `source_code_path`, or `databricks apps deploy`.
module "databricks_app" {
  source           = "./modules/databricks_app"
  name             = var.app_name
  description      = var.app_description
  user_api_scopes  = var.app_user_api_scopes
  source_code_path = var.app_source_code_path
  compute_size     = var.app_compute_size
  no_compute       = var.app_no_compute
  sql_warehouse_id = module.app_warehouse.ids[0]
  secrets          = var.app_secret_resources
  manager_group    = var.app_dataadmins_group
  user_group       = var.app_users_group
  providers        = { databricks = databricks.workspace }
}
