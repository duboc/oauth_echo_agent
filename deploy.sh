#!/bin/bash

SERVICE_NAME="oauth-echo-agent"
REGION="us-central1"

echo "Deploying $SERVICE_NAME to Cloud Run..."

# Using --source . requires Google Cloud Build to be enabled.
# We map the local .env to Cloud Run env vars for simplicity (not recommended for prod secrets, but fine for dev).

# Extract API Key from .env if it exists
if [ -f .env ]; then
  export $(grep -v '^#' .env | xargs)
fi

ENV_VARS=""
if [ ! -z "$GEMINI_API_KEY" ]; then
  ENV_VARS="--set-env-vars=GEMINI_API_KEY=$GEMINI_API_KEY"
fi

echo "Running deploy command..."
gcloud run deploy $SERVICE_NAME \
    --source . \
    --region $REGION \
    --allow-unauthenticated \
    --port 8080 \
    $ENV_VARS

echo "Done."
