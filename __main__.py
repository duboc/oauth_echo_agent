import logging
import os
import click
import uvicorn
from dotenv import load_dotenv

from a2a.server.apps import A2AStarletteApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCapabilities, AgentCard, AgentSkill
from agent import EchoAuthAgent
from agent_executor import EchoAuthAgentExecutor

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MissingAPIKeyError(Exception):
    """Exception for missing API key."""

@click.command()
@click.option('--host', default='0.0.0.0')
@click.option('--port', default=10002)
def main(host, port):
    try:
        if not os.getenv('GOOGLE_GENAI_USE_VERTEXAI') == 'TRUE':
            if not os.getenv('GEMINI_API_KEY'):
                raise MissingAPIKeyError(
                    'GEMINI_API_KEY environment variable not set and GOOGLE_GENAI_USE_VERTEXAI is not TRUE.'
                )

        # Simplified for Echo Agent - no extensions for now to keep it clean, or add timestamp if desired
        capabilities = AgentCapabilities(
            streaming=True,
            extensions=[],
        )
        
        skill = AgentSkill(
            id='echo_auth',
            name='Echo Authentication',
            description='Returns the authentication context provided to the agent.',
            tags=['auth'],
            examples=['Who am I?'],
        )

        agent_card = AgentCard(
            name='OAuth Echo Agent',
            description='An agent that echoes the authentication details received from the client.',
            url=f'http://{host}:{port}/',
            version='1.0.0',
            default_input_modes=EchoAuthAgent.SUPPORTED_CONTENT_TYPES,
            default_output_modes=EchoAuthAgent.SUPPORTED_CONTENT_TYPES,
            capabilities=capabilities,
            skills=[skill],
        )

        agent_executor = EchoAuthAgentExecutor()
        
        request_handler = DefaultRequestHandler(
            agent_executor=agent_executor,
            task_store=InMemoryTaskStore(),
        )
        
        server = A2AStarletteApplication(
            agent_card=agent_card, http_handler=request_handler
        )
        
        print(f"Starting server at http://{host}:{port}")
        uvicorn.run(server.build(), host=host, port=port)
        
    except MissingAPIKeyError as e:
        logger.error(f'Error: {e}')
        exit(1)
    except Exception as e:
        logger.error(f'An error occurred during server startup: {e}')
        exit(1)

if __name__ == '__main__':
    main()
