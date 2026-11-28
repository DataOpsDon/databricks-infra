// Databricks App, its resource bindings (warehouse, secrets) and access control.
resource "databricks_app" "this" {
  name             = var.name
  description      = var.description
  user_api_scopes  = var.user_api_scopes
  source_code_path = var.source_code_path
  compute_size     = var.compute_size
  no_compute       = var.no_compute

  resources = concat(
    [{
      name          = "sql-warehouse"
      description   = "Warehouse used by the app"
      sql_warehouse = { id = var.sql_warehouse_id, permission = "CAN_USE" }
    }],
    [for s in var.secrets : {
      name   = s.name
      secret = { scope = s.scope, key = s.key, permission = "READ" }
    }],
  )
}

resource "databricks_permissions" "app" {
  app_name = databricks_app.this.name

  access_control {
    group_name       = var.manager_group
    permission_level = "CAN_MANAGE"
  }
  access_control {
    group_name       = var.user_group
    permission_level = "CAN_USE"
  }
}
