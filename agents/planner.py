# agents/planner.py - Task planning agent with Re-Act loop

from utils.llm import call_llm
from agents.tools import doc_search
import logging

logger = logging.getLogger(__name__)

def plan_task(task: str) -> list[str]:
    """Plan the task using Re-Act reasoning loop
    
    Thought → Action → Observation → Refined Plan
    
    Args:
        task: The coding task to plan
        
    Returns:
        List of plan steps
    """
    
    logger.info("🤔 PLANNER: Starting Re-Act reasoning loop")
    
    # THOUGHT: Understand the task
    thought = f"""
I need to break down this task into clear steps:
{task}

What are the main components? What needs to be done first?"""
    
    logger.info(f"THOUGHT: {thought[:60]}...")
    
    # ACTION: Call LLM for initial analysis
    prompt = f"""You are a software engineer planning a coding task.

TASK:
{task}

Break this into 4-5 clear, actionable steps.
Return only the steps, one per line, starting with numbers.

Steps:"""
    
    try:
        initial_plan = call_llm(prompt, max_tokens=300)
        logger.info(f"ACTION: Generated initial plan")
        
        # OBSERVATION: Parse and validate the plan
        lines = initial_plan.split('\n')
        steps = []
        
        for line in lines:
            line = line.strip()
            if line and any(line.startswith(prefix) for prefix in ['1.', '2.', '3.', '4.', '5.', '-', '*']):
                step = line.lstrip('0123456789.-* ')
                if step:
                    steps.append(step)
        
        logger.info(f"OBSERVATION: Parsed {len(steps)} steps from plan")
        
        # THOUGHT: Evaluate if plan is complete
        if len(steps) < 3:
            logger.info("THOUGHT: Plan seems too simple, searching for better approach...")
            
            # ACTION: Search for similar patterns
            search_query = task.split('\n')[0][:50]
            docs = doc_search.search(search_query, max_results=2)
            logger.info("ACTION: Searched documentation for better patterns")
            
            # OBSERVATION: Refine plan based on docs
            refined_prompt = f"""Based on the following approach:
{initial_plan}

And considering documentation on similar tasks, provide an improved 5-step plan:
{docs}

Refined steps:"""
            
            refined_plan = call_llm(refined_prompt, max_tokens=300)
            refined_steps = []
            
            for line in refined_plan.split('\n'):
                line = line.strip()
                if line and any(line.startswith(prefix) for prefix in ['1.', '2.', '3.', '4.', '5.', '-', '*']):
                    step = line.lstrip('0123456789.-* ')
                    if step:
                        refined_steps.append(step)
            
            if refined_steps:
                steps = refined_steps
                logger.info(f"OBSERVATION: Refined plan to {len(steps)} steps")
        
        logger.info(f"✅ PLANNER: Plan complete with {len(steps)} steps")
        return steps if steps else [task]
    
    except Exception as e:
        logger.error(f"Planning failed: {e}")
        return [task]