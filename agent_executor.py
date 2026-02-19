from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.tasks import TaskUpdater
from a2a.types import (
    Part,
    Task,
    TaskState,
    TextPart,
    UnsupportedOperationError,
)
from a2a.utils import (
    new_agent_text_message,
    new_task,
)
from a2a.utils.errors import ServerError
from agent import EchoAuthAgent


class EchoAuthAgentExecutor(AgentExecutor):
    """Executes the OAuth Echo Agent."""

    def __init__(self):
        self.agent = EchoAuthAgent()

    async def execute(
        self,
        context: RequestContext,
        event_queue: EventQueue,
    ) -> None:
        query = context.get_user_input()
        task = context.current_task

        if not task:
            task = new_task(context.message)
            await event_queue.enqueue_event(task)
        
        updater = TaskUpdater(event_queue, task.id, task.context_id)
        
        # Invoke the underlying agent
        # Pass metadata (headers) to stream
        metadata = context.metadata
        async for item in self.agent.stream(query, task.context_id, metadata):
            is_task_complete = item['is_task_complete']
            if not is_task_complete:
                await updater.update_status(
                    TaskState.working,
                    new_agent_text_message(
                        item['updates'], task.context_id, task.id
                    ),
                )
                continue
            
            # For this simple agent, we just output the content
            await updater.update_status(
                TaskState.completed,
                new_agent_text_message(
                    item['content'], task.context_id, task.id
                ),
                final=True
            )
            # await updater.complete() # update_status with final=True might complete it? 
            # Reference used updater.complete() after adding artifact, but here we just send text message.
            # Let's check reference again: update_status(..., final=True) for success.
            break

    async def cancel(
        self, request: RequestContext, event_queue: EventQueue
    ) -> Task | None:
        raise ServerError(error=UnsupportedOperationError())
