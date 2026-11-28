
output "app_name" {
  description = "Databricks app name"
  value       = module.databricks_app.name
}

output "app_url" {
  description = "Databricks app URL"
  value       = module.databricks_app.url
}

output "app_service_principal_client_id" {
  description = "Client ID of the app service principal (grant it UC access)"
  value       = module.databricks_app.service_principal_client_id
}
