# agents/coder.py - Code writing agent with Re-Act loop (IMPROVED)

from utils.llm import call_llm
from agents.tools import doc_search, error_debugger
import logging
import re

logger = logging.getLogger(__name__)

def write_code(task: str, plan: list[str], previous_error: str = None) -> str:
    """Write code using Re-Act reasoning loop
    
    Thought → Action → Observation → Code Refinement
    
    Args:
        task: The original task
        plan: List of steps to follow
        previous_error: Error from previous attempt (if any)
        
    Returns:
        Generated Python code (complete and runnable)
    """
    
    logger.info("🤔 CODER: Starting Re-Act reasoning loop")
    
    plan_text = "\n".join(f"{i+1}. {step}" for i, step in enumerate(plan))
    
    # THOUGHT: Understand requirements
    thought = f"""
I need to write Python code for:
{task}

Following these steps:
{plan_text}

The code must be:
1. Complete with all imports
2. Have a working function/class
3. Include test code with print statements
4. Be runnable as-is"""
    
    logger.info(f"THOUGHT: Analyzing requirements...")
    
    # ACTION: Search for relevant libraries and patterns
    search_query = task.split('\n')[0][:50]
    docs = doc_search.search(search_query, max_results=2)
    logger.info("ACTION: Searched for relevant libraries and patterns")
    
    # OBSERVATION: Extract useful patterns from docs
    logger.info("OBSERVATION: Reviewing documentation patterns")
    
    # THOUGHT: Plan the code structure
    thought = f"""
Based on the documentation and task requirements, I should:
1. Use these imports: {extract_imports_from_docs(docs)}
2. Create a function that: {plan[0] if plan else 'solves the task'}
3. Handle edge cases: empty inputs, invalid types, etc.
4. IMPORTANT: Include complete test code with print statements
5. Ensure the code is fully executable"""
    
    logger.info("THOUGHT: Planning code structure")
    
    # ACTION: Generate code with improved prompt
    prompt = f"""You are an expert Python developer. Generate COMPLETE, FULLY RUNNABLE Python code.

TASK:
{task}

PLAN TO FOLLOW:
{plan_text}

DOCUMENTATION REFERENCE:
{docs[:500] if docs else 'No documentation found'}

REQUIREMENTS - MUST FOLLOW ALL:
1. Write COMPLETE Python code (not partial, not incomplete)
2. Include ALL necessary imports at the top
3. Define the main function/class completely
4. ALWAYS include test/example code with print statements
5. The code must be executable immediately without any modifications
6. Include output demonstrations (e.g., "print(result)")
7. No placeholders, no incomplete code
8. No markdown formatting - ONLY raw Python code

IMPORTANT: 
- The code MUST have example usage that prints output
- Test code should demonstrate the function working
- Include at least 2-3 test cases with different inputs
- Use print statements to show what the function does

Example format:
def function_name(...):
    # implementation
    return result

# Test the function
print(f"Test 1: {{function_name(input1)}}")
print(f"Test 2: {{function_name(input2)}}")
print(f"Test 3: {{function_name(input3)}}")

Now generate the COMPLETE code:"""
    
    if previous_error:
        thought = f"""
Previous attempt had an error:
{previous_error}

I need to fix this by:
1. Understanding what went wrong
2. Revising the approach
3. Testing edge cases
4. Including test code that demonstrates the fix works"""
        logger.info(f"THOUGHT: Fixing previous error")
        
        prompt = f"""You are an expert Python developer. Generate COMPLETE, FIXED Python code.

TASK:
{task}

PLAN TO FOLLOW:
{plan_text}

PREVIOUS ERROR TO FIX:
{previous_error}

CRITICAL REQUIREMENTS:
1. Fix the error from the previous attempt
2. Generate COMPLETE, fully working code
3. Include ALL necessary imports
4. Include COMPREHENSIVE test code with print statements
5. Test multiple cases to prove it works
6. NO placeholders or incomplete sections
7. The code must run without any modifications

Example of complete code with tests:
def solution(...):
    # complete implementation
    return result

# Comprehensive tests
print(f"Test case 1: {{solution(input1)}}")
print(f"Test case 2: {{solution(input2)}}")
print(f"Test case 3: {{solution(input3)}}")

GENERATE THE COMPLETE, FIXED CODE:"""
    
    try:
        code = call_llm(prompt, max_tokens=1500)  # Increased token limit for complete code
        logger.info("ACTION: Generated code from LLM")
        
        # OBSERVATION: Clean up markdown formatting
        code = code.replace("```python", "").replace("```", "").strip()
        
        # Ensure code has function definition
        if "def " in code:
            logger.info("OBSERVATION: Code contains function definitions")
        else:
            logger.warning("OBSERVATION: Code missing function definition!")
        
        # Ensure code has imports
        if "import " in code:
            logger.info("OBSERVATION: Code contains imports")
        else:
            logger.info("OBSERVATION: Code uses only built-in functions")
        
        # Ensure code has test/examples
        if "print(" in code:
            logger.info("OBSERVATION: Code contains test examples")
        else:
            logger.warning("OBSERVATION: Code missing test examples!")
        
        logger.info(f"✅ CODER: Code generation complete ({len(code)} chars)")
        return code
    
    except Exception as e:
        logger.error(f"Code generation failed: {e}")
        return f"# Error: {e}\nprint('Failed to generate code')"

def extract_imports_from_docs(docs: str) -> str:
    """Extract import statements from documentation"""
    imports = []
    for line in docs.split('\n'):
        if 'import' in line.lower():
            imports.append(line.strip())
    return ', '.join(imports[:3]) if imports else 'standard library modules'