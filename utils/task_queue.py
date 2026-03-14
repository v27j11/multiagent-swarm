# task_queue.py - Concurrent task queue management

import asyncio
import uuid
import logging
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
import time
from collections import defaultdict

logger = logging.getLogger(__name__)

# ============================================================================
# Task Status Enum
# ============================================================================

class TaskStatus(Enum):
    """Task execution status"""
    PENDING = "pending"
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"


# ============================================================================
# Task Definition
# ============================================================================

@dataclass
class Task:
    """Represents a code generation task"""
    
    # Task identification
    task_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    
    # Task content
    content: str = ""  # The actual task/code
    language: str = "python"
    
    # Execution parameters
    max_iterations: int = 3
    priority: int = 0  # Higher = more important
    
    # Status tracking
    status: TaskStatus = TaskStatus.PENDING
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    # Results
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    
    # Metadata
    user_id: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    # Concurrency control
    timeout: int = 300  # seconds
    retries: int = 0
    max_retries: int = 1
    
    def __lt__(self, other: "Task") -> bool:
        """Compare tasks for priority queue (higher priority first, then older first)"""
        if self.priority != other.priority:
            return self.priority > other.priority  # Higher priority first
        return self.created_at < other.created_at  # Older first if same priority
    
    def duration(self) -> Optional[float]:
        """Get task execution duration in seconds"""
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None
    
    def get_elapsed(self) -> float:
        """Get elapsed time so far in seconds"""
        if self.started_at:
            return (datetime.now() - self.started_at).total_seconds()
        return 0


# ============================================================================
# Task Queue
# ============================================================================

class TaskQueue:
    """Priority-based concurrent task queue with async support"""
    
    def __init__(self, max_concurrent: int = 4, max_queue_size: int = 100):
        """
        Initialize task queue
        
        Args:
            max_concurrent: Maximum concurrent tasks
            max_queue_size: Maximum queue size
        """
        self.max_concurrent = max_concurrent
        self.max_queue_size = max_queue_size
        
        # Task storage
        self.pending_tasks: asyncio.PriorityQueue = asyncio.PriorityQueue()
        self.running_tasks: Dict[str, Task] = {}
        self.completed_tasks: Dict[str, Task] = {}
        self.failed_tasks: Dict[str, Task] = {}
        
        # Statistics
        self.stats = {
            "total_processed": 0,
            "total_completed": 0,
            "total_failed": 0,
            "total_timeout": 0,
            "avg_duration": 0,
            "avg_queue_wait": 0,
        }
        
        # Tracking
        self.active_workers = 0
        self.semaphore = asyncio.Semaphore(max_concurrent)
        self.lock = asyncio.Lock()
        self.condition = asyncio.Condition(self.lock)
    
    async def add_task(self, task: Task) -> str:
        """
        Add task to queue
        
        Args:
            task: Task to add
            
        Returns:
            Task ID
            
        Raises:
            RuntimeError: If queue is full
        """
        if self.pending_tasks.qsize() >= self.max_queue_size:
            raise RuntimeError(f"Queue is full (max size: {self.max_queue_size})")
        
        task.status = TaskStatus.QUEUED
        
        # Use negative priority for max-heap behavior
        await self.pending_tasks.put((-task.priority, task.created_at.timestamp(), task))
        
        logger.info(f"Task {task.task_id} added to queue (priority: {task.priority})")
        return task.task_id
    
    async def get_task(self, timeout: float = 1.0) -> Optional[Task]:
        """Get next task from queue with timeout"""
        try:
            _, _, task = await asyncio.wait_for(
                self.pending_tasks.get(),
                timeout=timeout
            )
            return task
        except asyncio.TimeoutError:
            return None
    
    async def execute_task(
        self,
        task: Task,
        executor: Callable[[Task], Any]
    ) -> Task:
        """
        Execute task with concurrency control
        
        Args:
            task: Task to execute
            executor: Async function to execute the task
            
        Returns:
            Completed task with results
        """
        async with self.semaphore:
            async with self.lock:
                self.running_tasks[task.task_id] = task
                self.active_workers += 1
            
            try:
                task.status = TaskStatus.RUNNING
                task.started_at = datetime.now()
                
                logger.info(f"Executing task {task.task_id} ({task.name})")
                
                # Call executor and await the result
                result = executor(task)  # executor returns a coroutine
                if asyncio.iscoroutine(result):
                    result = await asyncio.wait_for(result, timeout=task.timeout)
                else:
                    logger.warning(f"Executor returned non-coroutine result for task {task.task_id}")
                
                task.result = result
                task.status = TaskStatus.COMPLETED
                task.completed_at = datetime.now()
                
                async with self.lock:
                    self.stats["total_completed"] += 1
                    if task.duration():
                        # Update rolling average
                        avg = self.stats["avg_duration"]
                        self.stats["avg_duration"] = (
                            avg * 0.8 + task.duration() * 0.2
                        )
                
                logger.info(f"Task {task.task_id} completed in {task.duration():.2f}s")
                
            except asyncio.TimeoutError:
                task.status = TaskStatus.TIMEOUT
                task.error = f"Task exceeded timeout ({task.timeout}s)"
                task.completed_at = datetime.now()
                
                async with self.lock:
                    self.stats["total_timeout"] += 1
                
                logger.warning(f"Task {task.task_id} timed out")
                
            except Exception as e:
                task.status = TaskStatus.FAILED
                task.error = str(e)
                task.completed_at = datetime.now()
                
                async with self.lock:
                    self.stats["total_failed"] += 1
                
                logger.error(f"Task {task.task_id} failed: {e}")
                
                # Retry logic
                if task.retries < task.max_retries:
                    task.retries += 1
                    task.status = TaskStatus.PENDING
                    logger.info(f"Retrying task {task.task_id} (attempt {task.retries})")
                    await self.add_task(task)
            
            finally:
                async with self.lock:
                    self.running_tasks.pop(task.task_id, None)
                    
                    if task.status == TaskStatus.COMPLETED:
                        self.completed_tasks[task.task_id] = task
                    elif task.status in [TaskStatus.FAILED, TaskStatus.TIMEOUT]:
                        self.failed_tasks[task.task_id] = task
                    
                    self.active_workers -= 1
                    self.stats["total_processed"] += 1
                    
                    await self.condition.notify_all()
        
        return task
    
    async def process_queue(
        self,
        executor: Callable[[Task], Any],
        worker_id: int = 0
    ):
        """
        Worker coroutine that processes tasks from queue
        
        Args:
            executor: Async function to execute tasks
            worker_id: Worker identifier for logging
        """
        logger.info(f"Worker {worker_id} started")
        
        while True:
            try:
                task = await self.get_task(timeout=0.5)
                if task:
                    await self.execute_task(task, executor)
                else:
                    await asyncio.sleep(0.1)
            except Exception as e:
                logger.error(f"Worker {worker_id} error: {e}")
                await asyncio.sleep(0.1)
    
    async def wait_completion(self, task_id: str, timeout: Optional[float] = None) -> Task:
        """
        Wait for task to complete
        
        Args:
            task_id: ID of task to wait for
            timeout: Maximum wait time in seconds
            
        Returns:
            Completed task
            
        Raises:
            asyncio.TimeoutError: If timeout exceeded
        """
        async with self.condition:
            start_time = time.time()
            
            while True:
                # Check if task is completed
                if task_id in self.completed_tasks:
                    return self.completed_tasks[task_id]
                
                if task_id in self.failed_tasks:
                    return self.failed_tasks[task_id]
                
                # Check timeout
                if timeout:
                    elapsed = time.time() - start_time
                    if elapsed > timeout:
                        raise asyncio.TimeoutError(
                            f"Task {task_id} did not complete within {timeout}s"
                        )
                
                # Wait for notification
                try:
                    await asyncio.wait_for(
                        self.condition.wait(),
                        timeout=0.5
                    )
                except asyncio.TimeoutError:
                    pass
    
    def get_task_status(self, task_id: str) -> Optional[TaskStatus]:
        """Get task status"""
        if task_id in self.running_tasks:
            return self.running_tasks[task_id].status
        if task_id in self.completed_tasks:
            return self.completed_tasks[task_id].status
        if task_id in self.failed_tasks:
            return self.failed_tasks[task_id].status
        return None
    
    def get_task_by_id(self, task_id: str) -> Optional[Task]:
        """Get task by ID"""
        if task_id in self.running_tasks:
            return self.running_tasks[task_id]
        if task_id in self.completed_tasks:
            return self.completed_tasks[task_id]
        if task_id in self.failed_tasks:
            return self.failed_tasks[task_id]
        return None
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get queue statistics"""
        async with self.lock:
            return {
                **self.stats,
                "pending_count": self.pending_tasks.qsize(),
                "running_count": len(self.running_tasks),
                "completed_count": len(self.completed_tasks),
                "failed_count": len(self.failed_tasks),
                "active_workers": self.active_workers,
            }
    
    async def clear_completed(self):
        """Clear completed tasks (cleanup)"""
        async with self.lock:
            self.completed_tasks.clear()
            logger.info("Cleared completed tasks")
    
    async def shutdown(self):
        """Gracefully shutdown queue"""
        logger.info("Shutting down task queue...")
        # Wait for running tasks to complete
        max_wait = 30
        start = time.time()
        
        while self.running_tasks and (time.time() - start) < max_wait:
            await asyncio.sleep(0.5)
        
        if self.running_tasks:
            logger.warning(
                f"Force shutting down {len(self.running_tasks)} running tasks"
            )
        
        logger.info("Task queue shutdown complete")


# ============================================================================
# Distributed Task Queue (Redis-based)
# ============================================================================

class DistributedTaskQueue:
    """Redis-based distributed task queue for multi-worker scenarios"""
    
    def __init__(self, redis_url: str = "redis://localhost", max_concurrent: int = 4):
        """Initialize distributed queue (requires redis)"""
        try:
            import aioredis
            self.redis_url = redis_url
            self.redis = None
            self.max_concurrent = max_concurrent
            logger.info(f"DistributedTaskQueue initialized (Redis URL: {redis_url})")
        except ImportError:
            raise RuntimeError("aioredis required for DistributedTaskQueue. Install with: pip install aioredis")
    
    async def connect(self):
        """Connect to Redis"""
        import aioredis
        self.redis = await aioredis.from_url(self.redis_url)
        logger.info("Connected to Redis")
    
    async def disconnect(self):
        """Disconnect from Redis"""
        if self.redis:
            await self.redis.close()
            logger.info("Disconnected from Redis")
    
    async def add_task(self, task: Task) -> str:
        """Add task to distributed queue"""
        import json
        if not self.redis:
            raise RuntimeError("Not connected to Redis")
        
        task.status = TaskStatus.QUEUED
        task_json = json.dumps({
            "task_id": task.task_id,
            "name": task.name,
            "content": task.content,
            "language": task.language,
            "max_iterations": task.max_iterations,
            "priority": task.priority,
        })
        
        # Add to sorted set with priority
        await self.redis.zadd("task_queue", {task_json: -task.priority})
        logger.info(f"Task {task.task_id} added to distributed queue")
        return task.task_id
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get distributed queue statistics"""
        if not self.redis:
            return {}
        
        queue_size = await self.redis.zcard("task_queue")
        return {
            "pending_count": queue_size,
            "queue_type": "distributed",
        }