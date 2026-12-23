terraform {
  required_version = ">= 1.5"
  required_providers { google = { source = "hashicorp/google", version = "~> 6.0" } }
}
variable "project_id" { type = string }
variable "region" { type = string, default = "us-central1" }
variable "image" { type = string, description = "Artifact Registry image URL" }
provider "google" { project = var.project_id, region = var.region }
resource "google_project_service" "run" { service = "run.googleapis.com", disable_on_destroy = false }
resource "google_cloud_run_v2_service" "api" {
  name = "marginpilot-api"
  location = var.region
  template { containers { image = var.image, ports { container_port = 8000 } } }
  depends_on = [google_project_service.run]
}
