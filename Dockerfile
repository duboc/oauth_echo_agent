FROM python:3.10-slim

WORKDIR /app

# Copy requirements/metadata
COPY pyproject.toml .

# Install dependencies
# Using pip directly since pyproject.toml is simple, or we can install from it if we had a build tool.
# For simplicity in this dev loop, I'll install the packages directly or generate requirements.
# Let's just install the known dependencies to keep the Dockerfile simple and self-contained or use pip to install from . (if setup right)
# But standard practice:
RUN pip install --no-cache-dir "google-adk>=1.8.0" "google-genai>=1.27.0" "python-dotenv>=1.1.0" "a2a-sdk>=0.3.0" litellm uvicorn click

COPY . .

# Expose port
EXPOSE 8080

# Run the application
# Note: Cloud Run expects the app to listen on PORT environment variable, default 8080
CMD ["python", "__main__.py", "--host", "0.0.0.0", "--port", "8080"]
