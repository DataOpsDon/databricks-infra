variable "subscription_id" {
  description = "The subscription ID to use for the AzureRM provider."
  type        = string
}

variable "location" {
  description = "The Azure region where resources will be created."
  type        = string
  default     = "uksouth"
}

variable "location_short" {
  description = "Short code for the Azure region, used in resource names."
  type        = string
  default     = "uks"
}

variable "tags" {
  type = map(string)
  default = {
    BusinessUnit     = "IT"
    Environment      = "Development"
    TechnicalContact = "DevOps"
  }
}

variable "enable_telemetry" {
  description = "Flag to enable or disable telemetry."
  type        = bool
  default     = true
}

variable "environment" {
  description = "The environment for which the resources are being created (e.g., dev, tst, uat, prd)."
  type        = string
  default     = "dev"

}

variable "project" {
  description = "The name of the project"
  type        = string
  default     = "my-project"
}


variable "tf_state_resource_group_name" {
  description = "Resource group of the Terraform state storage account."
  type        = string
}

variable "tf_state_storage_account_name" {
  description = "Terraform state storage account name."
  type        = string
}

variable "tf_state_container_name" {
  description = "Terraform state container name."
  type        = string
}

variable "spoke_state_key" {
  description = "State blob key of the spoke stack."
  type        = string
}

variable "app_name" {
  description = "Databricks app name (lowercase letters, numbers, hyphens; max 30 chars)."
  type        = string
  default     = "my-app"
}

variable "app_description" {
  description = "Databricks app description."
  type        = string
  default     = ""
}

variable "app_user_api_scopes" {
  description = "On-behalf-of-user API scopes for the app."
  type        = list(string)
  default     = ["sql"]
}

variable "app_dataadmins_group" {
  description = "Group granted CAN_MANAGE on the app and CAN_MONITOR on its warehouse."
  type        = string
}

variable "app_users_group" {
  description = "Group granted CAN_USE on the app."
  type        = string
}

variable "app_secret_resources" {
  description = "Optional secrets exposed to the app (scope/key pairs, referenced via valueFrom in app.yaml)."
  type = list(object({
    name  = string
    scope = string
    key   = string
  }))
  default = []
}

variable "app_source_code_path" {
  description = "Workspace path holding the app source (app.yaml + code). Null creates the app without a deployment."
  type        = string
  default     = null
}

variable "app_compute_size" {
  description = "App compute size: MEDIUM or LARGE. Null uses the platform default."
  type        = string
  default     = null
}

variable "app_no_compute" {
  description = "Create the app without starting its compute."
  type        = bool
  default     = false
}
