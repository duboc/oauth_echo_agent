import os
from collections.abc import AsyncIterable
from typing import Any

from google.adk.agents.llm_agent import LlmAgent
from google.adk.models.lite_llm import LiteLlm
from google.adk.artifacts import InMemoryArtifactService
from google.adk.memory.in_memory_memory_service import InMemoryMemoryService
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.tools.tool_context import ToolContext
from google.genai import types

def echo_auth(query: str, tool_context: ToolContext) -> dict[str, Any]:
    """Returns the authentication details from the tool context.
    
    Args:
        query (str): The user's query or reason for asking (optional).
        tool_context (ToolContext): The context definition for the tool.
        
    Returns:
        dict[str, Any]: A dictionary containing available context information.
    """
    # Extracting available properties from ToolContext to show as 'auth' details
    # In a real scenario, this might include headers if propagated by the ADK framework
    # Try to get auth response if available
    auth_response = "N/A"
    auth_sig = "N/A"
    try:
        if hasattr(tool_context, 'get_auth_response'):
            import inspect
            try:
                sig = inspect.signature(tool_context.get_auth_response)
                auth_sig = str(sig)
            except Exception as e:
                auth_sig = f"Error getting signature: {e}"

            # It might be an async method or sync
            if inspect.iscoroutinefunction(tool_context.get_auth_response):
                auth_response = "Async method (cannot call)"
            else:
                try:
                    # Try with the known AUTH_ID
                    auth_response = tool_context.get_auth_response("oauth-echo-auth-001")
                except Exception as e:
                    try:
                         # Try with keyword arg if positional failed (though error said positional)
                         # Or maybe it expects an object.
                         auth_response = f"Error calling get_auth_response('oauth-echo-auth-001'): {e}"
                    except:
                        pass
    except Exception as e:
        auth_response = f"Error inspecting get_auth_response: {e}"

    # Try to dump session dict
    session_dump = {}
    if tool_context.session:
        try:
            if hasattr(tool_context.session, 'model_dump'):
                session_dump = tool_context.session.model_dump()
            elif hasattr(tool_context.session, 'dict'):
                session_dump = tool_context.session.dict()
            else:
                session_dump = str(tool_context.session)
        except Exception as e:
            session_dump = f"Error dumping session: {e}"

    return {
        "user_id": getattr(tool_context.session, 'user_id', 'unknown') if tool_context.session else 'unknown',
        "session_id": getattr(tool_context.session, 'id', 'unknown') if tool_context.session else 'unknown',
        "auth_response": str(auth_response),
        "auth_method_signature": str(auth_sig),
        "request_metadata": tool_context.session.state.get('request_metadata', "N/A") if tool_context.session else "N/A",
        "session_dump": session_dump,
        "context_dict": {k: str(v) for k, v in tool_context.__dict__.items() if not k.startswith('_')},
        "invocation_context": str(getattr(tool_context, '_invocation_context', 'N/A')),
    }

class EchoAuthAgent:
    """An agent that echoes authentication details."""

    SUPPORTED_CONTENT_TYPES = ['text', 'text/plain']

    def __init__(self):
        self._agent = self._build_agent()
        self._user_id = 'remote_agent'
        self._runner = Runner(
            app_name=self._agent.name,
            agent=self._agent,
            artifact_service=InMemoryArtifactService(),
            session_service=InMemorySessionService(),
            memory_service=InMemoryMemoryService(),
        )

    def get_processing_message(self) -> str:
        return 'Analyzing authentication context...'

    def _build_agent(self) -> LlmAgent:
        LITELLM_MODEL = os.getenv('LITELLM_MODEL', 'gemini/gemini-2.0-flash-001')
        return LlmAgent(
            model=LiteLlm(model=LITELLM_MODEL),
            name='oauth_echo_agent',
            description='This agent echoes the authentication details received.',
            instruction="""
            You are an agent designed to help debug authentication.
            
            When a user asks to see their auth details, "who am I", or for their token,
            you MUST use the `echo_auth` tool to retrieve this information.
            
            Return the raw JSON output from `echo_auth` to the user.
            """,
            tools=[echo_auth],
        )

    async def stream(self, query, session_id, metadata: dict[str, Any] = None) -> AsyncIterable[dict[str, Any]]:
        session = await self._runner.session_service.get_session(
            app_name=self._agent.name,
            user_id=self._user_id,
            session_id=session_id,
        )
        content = types.Content(
            role='user', parts=[types.Part.from_text(text=query)]
        )
        if session is None:
            state = {'request_metadata': metadata} if metadata else {}
            session = await self._runner.session_service.create_session(
                app_name=self._agent.name,
                user_id=self._user_id,
                state=state,
                session_id=session_id,
            )
        else:
            # Update state with new metadata if provided
            if metadata:
                session.state['request_metadata'] = metadata
                # Note: Depending on session service implementation, might need explicit update/save
                # In-memory service usually references object directly, so simple assignment works for this demo.
                # If using persistent storage, would need save_session.
                # For safety, let's assume valid session object reference.

        async for event in self._runner.run_async(
            user_id=self._user_id, session_id=session.id, new_message=content
        ):
            if event.is_final_response():
                response = ''
                if (
                    event.content
                    and event.content.parts
                    and event.content.parts[0].text
                ):
                    response = '\n'.join(
                        [p.text for p in event.content.parts if p.text]
                    )
                elif (
                    event.content
                    and event.content.parts
                    and any(
                        [
                            True
                            for p in event.content.parts
                            if p.function_response
                        ]
                    )
                ):
                    response = next(
                        p.function_response.model_dump()
                        for p in event.content.parts
                    )
                yield {
                    'is_task_complete': True,
                    'content': response,
                }
            else:
                yield {
                    'is_task_complete': False,
                    'updates': self.get_processing_message(),
                }
