# execution/docker_sandbox.py - Final integrated execution with multi-language support

import docker
import logging
import tempfile
import subprocess
import os
from typing import Tuple
from config import Language, LANGUAGE_DOCKER_IMAGES, LANGUAGE_FILE_EXTENSIONS, LANGUAGE_EXECUTION_COMMANDS, DOCKER_TIMEOUT, DOCKER_MEMORY_LIMIT

logger = logging.getLogger(__name__)


class MultiLanguageExecutor:
    """Execute code in multiple programming languages"""
    
    def __init__(self):
        try:
            self.client = docker.from_env()
            self.docker_available = True
            logger.info("Docker client initialized")
        except Exception as e:
            logger.warning(f"Docker not available: {e}. Will use local execution.")
            self.docker_available = False
    
    def is_docker_available(self) -> bool:
        """Check if Docker is available"""
        return self.docker_available
    
    def execute(
        self,
        code: str,
        language: Language = Language.PYTHON,
        timeout: int = DOCKER_TIMEOUT,
    ) -> Tuple[str, str, bool]:
        """
        Execute code in specified language
        
        Returns:
            Tuple of (stdout, stderr, success)
        """
        
        if self.docker_available:
            return self._execute_docker(code, language, timeout)
        else:
            return self._execute_local(code, language, timeout)
    
    def _execute_docker(
        self,
        code: str,
        language: Language,
        timeout: int,
    ) -> Tuple[str, str, bool]:
        """Execute code in Docker container"""
        
        logger.info(f"Executing {language.value} code in Docker")
        
        try:
            image = LANGUAGE_DOCKER_IMAGES[language]
            
            # Prepare execution command based on language
            if language == Language.PYTHON:
                run_cmd = ["python", "-c", code]
            elif language == Language.JAVASCRIPT:
                run_cmd = ["node", "-e", code]
            elif language == Language.JAVA:
                run_cmd = ["sh", "-c", f"echo '{code}' > Main.java && javac Main.java && java Main"]
            elif language == Language.GO:
                run_cmd = ["sh", "-c", f"echo '{code}' > main.go && go run main.go"]
            elif language == Language.RUST:
                run_cmd = ["sh", "-c", f"mkdir -p /tmp/rust && cd /tmp/rust && echo '{code}' > main.rs && rustc main.rs && ./main"]
            elif language == Language.RUBY:
                run_cmd = ["ruby", "-e", code]
            elif language == Language.PHP:
                run_cmd = ["php", "-r", code]
            elif language == Language.TYPESCRIPT:
                run_cmd = ["sh", "-c", f"echo '{code}' | npx ts-node"]
            elif language == Language.CSHARP:
                run_cmd = ["sh", "-c", f"echo '{code}' > Program.cs && dotnet run"]
            elif language == Language.KOTLIN:
                run_cmd = ["sh", "-c", f"echo '{code}' > Main.kt && kotlinc -script Main.kt"]
            else:
                return "", f"Unsupported language: {language.value}", False
            
            # Run container
            output = self.client.containers.run(
                image,
                run_cmd,
                mem_limit=DOCKER_MEMORY_LIMIT,
                remove=True,
                stdout=True,
                stderr=True,
                timeout=timeout,
            )
            
            result = output.decode('utf-8') if isinstance(output, bytes) else str(output)
            logger.info(f"Docker execution completed for {language.value}")
            return result, "", True
        
        except docker.errors.ContainerError as e:
            error_msg = str(e)
            logger.warning(f"Container error: {error_msg}")
            return "", error_msg, False
        
        except docker.errors.ImageNotFound:
            logger.warning(f"Docker image not found for {language.value}")
            return "", f"Docker image not found: {LANGUAGE_DOCKER_IMAGES[language]}", False
        
        except Exception as e:
            logger.error(f"Docker execution failed: {e}")
            return "", str(e), False
    
    def _execute_local(
        self,
        code: str,
        language: Language,
        timeout: int,
    ) -> Tuple[str, str, bool]:
        """Execute code locally (fallback)"""
        
        logger.warning(f"Using local execution for {language.value}")
        
        try:
            ext = LANGUAGE_FILE_EXTENSIONS[language]
            cmd = LANGUAGE_EXECUTION_COMMANDS[language]
            
            with tempfile.NamedTemporaryFile(
                mode='w',
                suffix=ext,
                delete=False,
                encoding='utf-8'
            ) as f:
                f.write(code)
                f.flush()
                temp_file = f.name
            
            try:
                if language in [Language.PYTHON, Language.RUBY, Language.PHP]:
                    result = subprocess.run(
                        [cmd, temp_file],
                        capture_output=True,
                        text=True,
                        timeout=timeout,
                    )
                elif language == Language.JAVASCRIPT:
                    result = subprocess.run(
                        ["node", temp_file],
                        capture_output=True,
                        text=True,
                        timeout=timeout,
                    )
                else:
                    result = subprocess.run(
                        [cmd, temp_file],
                        capture_output=True,
                        text=True,
                        timeout=timeout,
                    )
                
                return result.stdout, result.stderr, result.returncode == 0
            
            except subprocess.TimeoutExpired:
                return "", f"Execution timeout ({timeout}s)", False
            
            finally:
                if os.path.exists(temp_file):
                    os.remove(temp_file)
        
        except Exception as e:
            logger.error(f"Local execution failed: {e}")
            return "", str(e), False
    
    def validate_syntax(
        self,
        code: str,
        language: Language,
    ) -> Tuple[bool, str]:
        """Validate code syntax without executing"""
        
        logger.info(f"Validating {language.value} syntax")
        
        try:
            if language == Language.PYTHON:
                import ast
                try:
                    ast.parse(code)
                    return True, ""
                except SyntaxError as e:
                    return False, str(e)
            
            elif language == Language.JAVASCRIPT:
                try:
                    result = subprocess.run(
                        ["node", "--check", "-"],
                        input=code,
                        capture_output=True,
                        text=True,
                        timeout=5,
                    )
                    if result.returncode == 0:
                        return True, ""
                    return False, result.stderr
                except:
                    if code.count("{") != code.count("}"):
                        return False, "Mismatched braces"
                    return True, ""
            
            elif language == Language.JAVA:
                if "class" not in code or "public static void main" not in code:
                    return False, "Missing class definition or main method"
                return True, ""
            
            else:
                return True, ""
        
        except Exception as e:
            return False, str(e)


# Global executor instance
_executor: MultiLanguageExecutor = None


def get_executor() -> MultiLanguageExecutor:
    """Get or create global executor instance"""
    global _executor
    if _executor is None:
        _executor = MultiLanguageExecutor()
    return _executor


def execute_code(code: str, language: Language = Language.PYTHON, timeout: int = DOCKER_TIMEOUT) -> str:
    """
    Execute code and return output (backward compatible)
    
    Args:
        code: Source code
        language: Programming language
        timeout: Execution timeout
        
    Returns:
        Execution output string
    """
    executor = get_executor()
    stdout, stderr, success = executor.execute(code, language, timeout)
    
    if success:
        return stdout if stdout else "(No output)"
    else:
        return f"Error: {stderr}" if stderr else "Execution failed"


# Keep original single-language executor for backward compatibility
class DockerSandbox:
    """Execute Python code in isolated Docker container (original)"""
    
    def __init__(self):
        try:
            self.client = docker.from_env()
            logger.info("Docker client initialized")
        except Exception as e:
            logger.error(f"Failed to connect to Docker: {e}")
            self.client = None
    
    def is_available(self) -> bool:
        """Check if Docker is available"""
        return self.client is not None
    
    def execute(self, code: str) -> str:
        """Execute Python code in Docker container"""
        
        if not self.is_available():
            logger.warning("Docker not available, executing locally")
            return self._execute_local(code)
        
        try:
            logger.info("Executing code in Docker container")
            
            result = self.client.containers.run(
                LANGUAGE_DOCKER_IMAGES[Language.PYTHON],
                ["python", "-c", code],
                mem_limit=DOCKER_MEMORY_LIMIT,
                remove=True,
                stdout=True,
                stderr=True,
                timeout=DOCKER_TIMEOUT,
            )
            
            logger.info(f"Execution completed")
            return result.decode('utf-8') if isinstance(result, bytes) else str(result)
        
        except docker.errors.ContainerError as e:
            logger.warning(f"Container exited with error")
            return f"Error: {str(e)}"
        
        except Exception as e:
            logger.error(f"Docker execution failed: {e}")
            return self._execute_local(code)
    
    def _execute_local(self, code: str) -> str:
        """Fallback: Execute code locally"""
        
        import tempfile
        
        logger.warning("Using local execution (not sandboxed)")
        
        try:
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
                f.write(code)
                f.flush()
                temp_file = f.name
            
            result = subprocess.run(
                ["python", temp_file],
                capture_output=True,
                text=True,
                timeout=DOCKER_TIMEOUT
            )
            
            output = result.stdout + result.stderr
            return output
        
        except subprocess.TimeoutExpired:
            return "Error: Execution timeout"
        
        except Exception as e:
            return f"Error: {str(e)}"
        
        finally:
            if os.path.exists(temp_file):
                os.remove(temp_file)


# Global sandbox instance
sandbox = DockerSandbox()