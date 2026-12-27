# The app's secrets. Terraform creates them empty; their values are added once with
# `gcloud secrets versions add` (infra/README.md), so no secret value is ever in Terraform state.
# Deleting one would lose its value, hence prevent_destroy.
#
# Google gives 6 stored versions a month free, counted over prod and staging together, and bills
# disabled versions too. These three in both environments are exactly 6.

resource "google_secret_manager_secret" "database_url" {
  project   = var.project_id
  secret_id = "database-url"
  replication {
    auto {}
  }
  lifecycle {
    prevent_destroy = true
  }
}

resource "google_secret_manager_secret" "anthropic_api_key" {
  project   = var.project_id
  secret_id = "anthropic-api-key"
  replication {
    auto {}
  }
  lifecycle {
    prevent_destroy = true
  }
}

# The Discord webhook new feedback is posted to. Made and filled with gcloud first (infra/README.md).
resource "google_secret_manager_secret" "discord_webhook_url" {
  project   = var.project_id
  secret_id = "discord-webhook-url"
  replication {
    auto {}
  }
  lifecycle {
    prevent_destroy = true
  }
}

# app-runtime may read these secrets, and nothing else in Secret Manager.
resource "google_secret_manager_secret_iam_member" "app_runtime" {
  for_each = {
    database_url        = google_secret_manager_secret.database_url.id
    anthropic_api_key   = google_secret_manager_secret.anthropic_api_key.id
    discord_webhook_url = google_secret_manager_secret.discord_webhook_url.id
  }

  secret_id = each.value
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.app_runtime.email}"
}
