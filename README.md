# OAuth Echo Agent

A simple ADK-based agent that echoes back the OAuth 2.0 authentication details received from the client.

## 1. Setup

Ensure you have Python 3.10+ installed.

```bash
cd oauth_echo_agent
pip install -r requirements.txt
# If requirements.txt is missing, install dependencies directly:
pip install google-adk python-dotenv uvicorn click a2a-protocol
```

## 2. Run the Agent

Start the agent server locally:

```bash
python __main__.py --port 10002
```

**Note:** For Gemini Enterprise to reach your agent, you need to expose your local port 10002 to the internet (e.g., using `ngrok`).
```bash
ngrok http 10002
```
Update your `agent_card.json` URL with the public ngrok URL before registering.

## 3. Register Authorization Resource

Use the provided `register_auth.sh` script to create the authorization resource in Gemini Enterprise. This uses the credentials from your `client.json`.

```bash
chmod +x register_auth.sh
./register_auth.sh
```

Make note of the `AUTH_ID` used (default: `oauth-echo-auth-001`).

## 4. Register Agent

1. Go to Gemini Enterprise Console.
2. Select your app.
3. Click **Agents** > **Add Agents**.
4. Select **Custom agent via A2A**.
5. Copy the content of `agent_card.json` into the JSON editor.
   - **Important**: Ensure `url` matches your public endpoint (e.g., ngrok).
6. Click **Next**.
7. In the Authorization step, you can link the `AUTH_ID` if using the API, or simply enter the Client ID and Secret from `client.json` again if prompted by the UI (Console flow often asks for them directly).

### Client Credentials (from client.json)
- **Client ID**: `<YOUR_CLIENT_ID>.apps.googleusercontent.com`
- **Client Secret**: `<YOUR_CLIENT_SECRET>`
- **Auth URI**: `https://accounts.google.com/o/oauth2/auth`
- **Token URI**: `https://oauth2.googleapis.com/token`
