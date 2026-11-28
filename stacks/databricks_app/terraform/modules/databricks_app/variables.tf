variable "name" {
  type        = string
  description = "App name (lowercase letters, numbers, hyphens; max 30 chars). Immutable after creation."
}

variable "description" {
  type        = string
  description = "App description."
  default     = ""
}

variable "source_code_path" {
  type        = string
  description = "Workspace path holding the app source (app.yaml + code). Null creates the app without a deployment."
  default     = null
}

variable "compute_size" {
  type        = string
  description = "App compute size: MEDIUM or LARGE. Null uses the platform default."
  default     = null
}

variable "no_compute" {
  type        = bool
  description = "Create the app without starting its compute."
  default     = false
}

variable "user_api_scopes" {
  type        = list(string)
  description = "On-behalf-of-user API scopes the app may request."
  default     = []
}

variable "sql_warehouse_id" {
  type        = string
  description = "SQL warehouse the app is granted CAN_USE on."
}

variable "secrets" {
  description = "Secrets exposed to the app (scope/key pairs), referenced via valueFrom in app.yaml."
  type = list(object({
    name  = string
    scope = string
    key   = string
  }))
  default = []
}

variable "manager_group" {
  type        = string
  description = "Group granted CAN_MANAGE on the app."
}

variable "user_group" {
  type        = string
  description = "Group granted CAN_USE on the app."
}
