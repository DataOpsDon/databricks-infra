output "name" {
  description = "App name."
  value       = databricks_app.this.name
}

output "url" {
  description = "App URL."
  value       = databricks_app.this.url
}

output "service_principal_client_id" {
  description = "Client ID of the app's service principal. Grant it Unity Catalog access."
  value       = databricks_app.this.service_principal_client_id
}
