# workflow/state.py - Workflow state schema

from typing import TypedDict, Optional, List

class WorkflowState(TypedDict):
    """State passed between agents in the workflow"""
    
    # Input
    task: str
    
    # Planning
    plan: List[str]
    
    # Coding
    code: str
    previous_error: Optional[str]
    
    # Execution
    execution_output: str
    
    # Review
    review: dict  # Contains: passed, feedback, issues
    
    # Metadata
    iteration: int
    max_iterations: int
    success: bool
    error_count: int
    history: List[dict]  # Track all attempts
