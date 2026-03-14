# workflow/graph.py - COMPLETE FIX: Proper concurrent workflow with retries

from langgraph.graph import StateGraph, START, END
from workflow.state import WorkflowState
from agents.planner import plan_task
from agents.coder import write_code
from agents.reviewer import review_code
from execution.docker_sandbox import execute_code
from utils.task_queue import TaskQueue, Task
import logging
import asyncio
import threading
from typing import Dict, Any, Optional
from datetime import datetime
from config import Language

logger = logging.getLogger(__name__)

# ============================================================================
# Original Sequential Workflow
# ============================================================================

def planner_node(state: WorkflowState) -> WorkflowState:
    """Plan the task"""
    logger.info(f"Planning task (iteration {state['iteration']})")
    state["plan"] = plan_task(state["task"])
    return state

def coder_node(state: WorkflowState) -> WorkflowState:
    """Write code"""
    logger.info(f"Writing code (iteration {state['iteration']})")
    previous_error = state.get("previous_error")
    state["code"] = write_code(
        state["task"],
        state["plan"],
        previous_error=previous_error
    )
    return state

def executor_node(state: WorkflowState) -> WorkflowState:
    """Execute code in sandbox"""
    logger.info(f"Executing code (iteration {state['iteration']})")
    state["execution_output"] = execute_code(state["code"])
    return state

def reviewer_node(state: WorkflowState) -> WorkflowState:
    """Review code"""
    logger.info(f"Reviewing code (iteration {state['iteration']})")
    state["review"] = review_code(
        state["task"],
        state["code"],
        state["execution_output"]
    )
    
    state["history"].append({
        "iteration": state["iteration"],
        "plan": state["plan"],
        "code": state["code"][:200],
        "passed": state["review"]["passed"],
        "feedback": state["review"]["feedback"][:100]
    })
    
    state["iteration"] += 1
    return state

def should_continue(state: WorkflowState) -> str:
    """Decide whether to continue or end"""
    if state["review"]["passed"]:
        logger.info("✅ Code passed review!")
        return END
    
    if state["iteration"] > state["max_iterations"]:
        logger.info("❌ Max iterations reached")
        return END
    
    logger.info(f"Retrying... (iteration {state['iteration']})")
    return "plan"

def build_workflow(max_iterations: int = 3):
    """Build the LangGraph workflow"""
    workflow = StateGraph(WorkflowState)
    
    workflow.add_node("plan", planner_node)
    workflow.add_node("code", coder_node)
    workflow.add_node("execute", executor_node)
    workflow.add_node("review", reviewer_node)
    
    workflow.add_edge(START, "plan")
    workflow.add_edge("plan", "code")
    workflow.add_edge("code", "execute")
    workflow.add_edge("execute", "review")
    
    workflow.add_conditional_edges(
        "review",
        should_continue,
        {
            "plan": "plan",
            END: END
        }
    )
    
    return workflow.compile()

def run_workflow(task: str, max_iterations: int = 3) -> dict:
    """Run the complete workflow (sequential)"""
    
    logger.info(f"Starting workflow for task: {task[:50]}...")
    
    graph = build_workflow(max_iterations)
    
    initial_state: WorkflowState = {
        "task": task,
        "plan": [],
        "code": "",
        "previous_error": None,
        "execution_output": "",
        "review": {"passed": False, "feedback": "", "issues": []},
        "iteration": 1,
        "max_iterations": max_iterations,
        "success": False,
        "error_count": 0,
        "history": []
    }
    
    try:
        final_state = graph.invoke(initial_state)
        final_state["success"] = final_state["review"]["passed"]
        logger.info(f"Workflow completed. Success: {final_state['success']}")
        return final_state
    
    except Exception as e:
        logger.error(f"Workflow failed: {e}")
        initial_state["success"] = False
        return initial_state


# ============================================================================
# Concurrent Workflow Manager
# ============================================================================

class ConcurrentWorkflowState:
    """State for concurrent workflow execution"""
    
    def __init__(self, task_id: str, task: Task):
        self.task_id = task_id
        self.task = task
        
        self.plan = []
        self.code = ""
        self.execution_output = ""
        self.review_passed = False
        self.review_feedback = ""
        
        self.iteration = 1
        self.success = False
        self.history = []
        self.started_at = datetime.now()
        self.completed_at = None
    
    def duration(self) -> Optional[float]:
        """Get workflow duration in seconds"""
        if self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "task_id": self.task_id,
            "plan": self.plan,
            "code": self.code,
            "execution_output": self.execution_output,
            "review_passed": self.review_passed,
            "review_feedback": self.review_feedback,
            "iteration": self.iteration,
            "success": self.success,
            "history": self.history,
            "duration": self.duration(),
        }


class ConcurrentWorkflowManager:
    """Manages concurrent execution with proper async handling"""
    
    def __init__(self, max_concurrent: int = 4, worker_pool_size: int = 4):
        self.task_queue = TaskQueue(max_concurrent=max_concurrent, max_queue_size=100)
        self.worker_pool_size = worker_pool_size
        self.workflows: Dict[str, ConcurrentWorkflowState] = {}
        self.processing = False
        self.processing_thread = None
        
        logger.info(f"ConcurrentWorkflowManager initialized with {worker_pool_size} workers")
    
    async def submit_task(
        self,
        task_content: str,
        language: Language = Language.PYTHON,
        task_name: str = "",
        max_iterations: int = 3,
        priority: int = 0,
        user_id: Optional[str] = None,
        **kwargs,
    ) -> str:
        """Submit a code generation task"""
        
        task = Task(
            name=task_name or task_content[:50],
            description=task_content,
            content=task_content,
            language=language.value,
            max_iterations=max_iterations,
            priority=priority,
            user_id=user_id,
            metadata=kwargs,
        )
        
        task_id = await self.task_queue.add_task(task)
        self.workflows[task_id] = ConcurrentWorkflowState(task_id, task)
        
        # START PROCESSING
        if not self.processing:
            self._start_processing_async()
        
        logger.info(f"Task submitted: {task_id}")
        return task_id
    
    def _start_processing_async(self):
        """Start worker pool in background thread"""
        if self.processing:
            logger.info("Worker pool already running")
            return
        
        self.processing = True
        logger.info(f"Starting worker pool with {self.worker_pool_size} workers")
        
        def run_workers():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                loop.run_until_complete(self._process_queue_workers())
            finally:
                loop.close()
        
        self.processing_thread = threading.Thread(target=run_workers, daemon=True)
        self.processing_thread.start()
    
    async def _process_queue_workers(self):
        """Run worker pool"""
        workers = [
            self.task_queue.process_queue(
                executor=self._execute_workflow,
                worker_id=i,
            )
            for i in range(self.worker_pool_size)
        ]
        
        try:
            await asyncio.gather(*workers)
        except Exception as e:
            logger.error(f"Worker pool error: {e}")
        finally:
            self.processing = False
            logger.info("Worker pool stopped")
    
    async def _execute_workflow(self, task: Task) -> None:
        """Execute workflow for a task - FIXED to return None properly"""
        
        workflow_state = self.workflows.get(task.task_id)
        if not workflow_state:
            logger.error(f"Workflow state not found for task {task.task_id}")
            return  # Return None (proper async function)
        
        try:
            logger.info(f"Starting workflow execution for task {task.task_id}")
            
            # Run full workflow with multiple iterations
            result = run_workflow(task.content, max_iterations=task.max_iterations)
            
            # Update workflow state with final result
            workflow_state.plan = result.get("plan", [])
            workflow_state.code = result.get("code", "")
            workflow_state.execution_output = result.get("execution_output", "")
            workflow_state.review_feedback = result.get("review", {}).get("feedback", "")
            workflow_state.review_passed = result.get("review", {}).get("passed", False)
            workflow_state.success = result.get("success", False)
            workflow_state.iteration = result.get("iteration", 1)
            workflow_state.history = result.get("history", [])
            
            if workflow_state.success:
                logger.info(f"✅ Workflow {task.task_id} PASSED after {workflow_state.iteration} iterations")
            else:
                logger.warning(f"❌ Workflow {task.task_id} FAILED after {workflow_state.iteration} iterations")
        
        except Exception as e:
            logger.error(f"Workflow {task.task_id} error: {e}")
            workflow_state.success = False
        
        finally:
            workflow_state.completed_at = datetime.now()
            logger.info(f"Workflow {task.task_id} completed in {workflow_state.duration():.2f}s")
            # Don't return anything - just return None implicitly
    
    async def get_task_result(self, task_id: str, timeout: Optional[float] = None) -> Optional[Dict]:
        """Get task result if available"""
        workflow_state = self.workflows.get(task_id)
        
        if not workflow_state:
            return None
        
        if workflow_state.completed_at:
            return workflow_state.to_dict()
        
        return workflow_state.to_dict()
    
    async def get_task_status(self, task_id: str) -> Optional[Dict]:
        """Get task status"""
        workflow_state = self.workflows.get(task_id)
        
        if not workflow_state:
            return None
        
        task_status = self.task_queue.get_task_status(task_id)
        
        return {
            "task_id": task_id,
            "status": task_status.value if task_status else "unknown",
            "iteration": workflow_state.iteration,
            "max_iterations": workflow_state.task.max_iterations,
            "success": workflow_state.success,
            "review_passed": workflow_state.review_passed,
            "completed": workflow_state.completed_at is not None,
        }
    
    async def get_queue_stats(self) -> Dict[str, Any]:
        """Get queue statistics"""
        return await self.task_queue.get_stats()
    
    async def shutdown(self):
        """Shutdown manager"""
        logger.info("Shutting down concurrent workflow manager")
        await self.task_queue.shutdown()


# Global manager instance
_manager: Optional[ConcurrentWorkflowManager] = None

async def get_workflow_manager() -> ConcurrentWorkflowManager:
    """Get or create global workflow manager"""
    global _manager
    if _manager is None:
        _manager = ConcurrentWorkflowManager()
    return _manager