variable "region" {
  type    = string
  default = "us-east-1"
}

variable "app_name" {
  type    = string
  default = "larkspur-treasury"
}

variable "environment" {
  type    = string
  default = "staging"
}

variable "backend_image" {
  type        = string
  description = "Full image reference, e.g. ghcr.io/<owner>/fde-07-treasury-dashboard-deploy/backend:<sha>"
}

variable "frontend_image" {
  type = string
}

variable "desired_count" {
  type    = number
  default = 1
}

variable "allowed_cidrs" {
  type        = list(string)
  description = "Who can reach the load balancer. Keep this to the client's office or VPN ranges."
  default     = []
}
