environment    = "staging"
backend_image  = "ghcr.io/OWNER/fde-07-treasury-dashboard-deploy/backend:SHA"
frontend_image = "ghcr.io/OWNER/fde-07-treasury-dashboard-deploy/frontend:SHA"
allowed_cidrs  = ["203.0.113.0/24"] # documentation range; replace with the client's VPN range
