# agents/reviewer.py - Code review agent with Re-Act loop (IMPROVED)

from utils.llm import call_llm
from agents.tools import error_debugger
import logging

logger = logging.getLogger(__name__)

def review_code(task: str, code: str, execution_output: str) -> dict:
    """Review code using Re-Act reasoning loop
    
    Thought → Action → Observation → Verdict
    
    Args:
        task: The original task
        code: The generated code
        execution_output: Output from running the code
        
    Returns:
        Dict with review results
    """
    
    logger.info("🤔 REVIEWER: Starting Re-Act reasoning loop")
    
    # THOUGHT: Initial assessment
    thought = f"""
Does this code solve the task?
Task: {task}

Code quality checks:
1. Has function definition?
2. Has test/example code?
3. Has necessary imports?
4. Execution output present?

Execution output: {execution_output[:100]}...

Did it crash? Is output correct?"""
    
    logger.info("THOUGHT: Analyzing code execution")
    
    # ACTION: Check for basic requirements
    has_error = "Traceback" in execution_output or "Error:" in execution_output
    has_function = "def " in code
    has_test = "print(" in code.lower() or "if __name__" in code
    has_imports = "import " in code
    has_output = execution_output and len(execution_output.strip()) > 0 and "Error" not in execution_output
    
    logger.info(f"ACTION: Code quality checks - function={has_function}, test={has_test}, imports={has_imports}, error={has_error}")
    
    # OBSERVATION: Analyze code quality
    issues = []
    
    if not has_function:
        issues.append("Missing function definition")
        logger.info("OBSERVATION: Code missing function definition")
    
    if not has_imports and "import" not in code:
        # It's ok if no imports for simple code
        pass
    
    if not has_test:
        issues.append("Missing test/example code with print statements")
        logger.info("OBSERVATION: Code missing test examples")
    
    if has_error:
        logger.info("OBSERVATION: Code has runtime errors")
        analysis = error_debugger.analyze_error(execution_output)
        logger.info(f"OBSERVATION: Error analysis - {analysis[:60]}...")
        issues.append(f"Runtime error: {execution_output[:100]}")
    else:
        logger.info("OBSERVATION: Code executed without crashes")
    
    if not has_output:
        issues.append("No output generated - test code may be missing")
        logger.info("OBSERVATION: No execution output")
    
    # THOUGHT: Determine pass/fail
    thought = f"""
The code executed: {'with errors' if has_error else 'successfully'}

Code quality:
- Has function: {has_function}
- Has test code: {has_test}
- Has imports: {has_imports}
- Has output: {has_output}

Quality issues found: {len(issues)}
Issues: {issues}

Does the output match the task requirements?
Expected: Solve - {task[:50]}
Got: {execution_output[:100]}
"""
    
    logger.info("THOUGHT: Evaluating against requirements")
    
    # ACTION: Generate detailed review using LLM
    prompt = f"""You are a senior code reviewer. Review this code implementation CAREFULLY.

TASK:
{task}

CODE:
{code}

EXECUTION OUTPUT:
{execution_output if execution_output else "(No output)"}

---

REVIEW INSTRUCTIONS (VERY IMPORTANT):
1. Check if code has function definition - YES or NO
2. Check if code has test/example usage with print statements - YES or NO
3. Check if code ran without errors - YES or NO
4. Check if output demonstrates the function working - YES or NO
5. Does the implementation solve the task? - YES or NO

CRITICAL: The code MUST include test code with print statements showing it works!

RESPONSE FORMAT (MUST START WITH ONE):
- "PASS: [brief explanation of what works]" - if code is COMPLETE and WORKING
- "FAIL: [specific issues to fix]" - if ANY issue found

List specific problems:
- If missing function definition
- If missing test/example code
- If has runtime errors
- If missing imports
- If output is incomplete"""
    
    try:
        response = call_llm(prompt, max_tokens=400)
        logger.info("ACTION: Generated review from LLM")
        
        # OBSERVATION: Parse review carefully
        response_upper = response.strip().upper()
        is_pass = response_upper.startswith("PASS")
        
        logger.info(f"OBSERVATION: Review verdict - {'PASS' if is_pass else 'FAIL'}")
        
        # Double-check: if code has errors or missing parts, it's a FAIL
        if has_error or not has_function or not has_test:
            is_pass = False
            logger.info("OBSERVATION: Code quality check - forcing FAIL due to missing components")
        
        # THOUGHT: Extract issues if failed
        if not is_pass:
            thought = f"""
The code failed review because:
{response[:100]}

Issues found:
{issues}

What specific changes are needed?"""
            logger.info("THOUGHT: Identifying specific issues for refinement")
        
        logger.info(f"✅ REVIEWER: Review complete - {'PASS' if is_pass else 'FAIL'}")
        
        return {
            "passed": is_pass,
            "feedback": response.strip(),
            "issues": extract_issues(response) if not is_pass else [],
            "quality_issues": issues
        }
    
    except Exception as e:
        logger.error(f"Review failed: {e}")
        return {
            "passed": False,
            "feedback": f"Review error: {e}",
            "issues": ["Code review failed"],
            "quality_issues": ["Review process failed"]
        }

def extract_issues(feedback: str) -> list[str]:
    """Extract specific issues from review feedback
    
    Args:
        feedback: The review feedback text
        
    Returns:
        List of specific issues mentioned
    """
    
    issues = []
    lines = feedback.split('\n')
    
    for line in lines:
        line = line.strip().lower()
        if any(word in line for word in ['error', 'fail', 'wrong', 'issue', 'problem', 'missing']):
            if line and len(line) > 10:
                issues.append(line)
    
    return issues[:5]  # Return top 5 issues