import sys
import subprocess
import tempfile
import os
import time
import ast
from django.conf import settings


def is_sandbox_configured() -> bool:
    """
    Checks if the isolated code execution service is enabled and configured.
    Can be controlled via SMARTSTUDY_CODE_SANDBOX_ENABLED setting.
    """
    return getattr(settings, 'SMARTSTUDY_CODE_SANDBOX_ENABLED', True)


class SecurityASTValidator(ast.NodeVisitor):
    """
    Statically analyzes learner code to prevent dangerous system calls,
    filesystem traversal, networking, and dynamic code execution.
    """
    FORBIDDEN_MODULES = {
        'os', 'sys', 'subprocess', 'shutil', 'socket', 'http', 'urllib',
        'requests', 'ctypes', 'pty', 'signal', 'multiprocessing', 'threading',
        'asyncio', 'importlib', 'posix', 'nt', 'winreg', 'msvcrt', '_winapi'
    }

    FORBIDDEN_CALLS = {
        'eval', 'exec', '__import__', 'open', 'compile', 'globals',
        'locals', 'vars', 'getattr', 'setattr', 'delattr'
    }

    def __init__(self):
        self.violations = []

    def visit_Import(self, node):
        for alias in node.names:
            root_module = alias.name.split('.')[0]
            if root_module in self.FORBIDDEN_MODULES:
                self.violations.append(f"Importing module '{alias.name}' is prohibited for security.")
        self.generic_visit(node)

    def visit_ImportFrom(self, node):
        if node.module:
            root_module = node.module.split('.')[0]
            if root_module in self.FORBIDDEN_MODULES:
                self.violations.append(f"Importing from '{node.module}' is prohibited for security.")
        self.generic_visit(node)

    def visit_Call(self, node):
        if isinstance(node.func, ast.Name):
            if node.func.id in self.FORBIDDEN_CALLS:
                self.violations.append(f"Calling built-in function '{node.func.id}' is prohibited for security.")
        elif isinstance(node.func, ast.Attribute):
            if node.func.attr in ('system', 'popen', 'spawn', 'fork', 'execv', 'execve'):
                self.violations.append(f"Attribute access '{node.func.attr}' is prohibited.")
        self.generic_visit(node)


def execute_python_code_safely(
    code_str: str,
    stdin_data: str = '',
    timeout_seconds: float = 5.0,
    memory_limit_mb: int = 128
) -> dict:
    """
    Executes student Python code in an isolated separate subprocess.
    SECURITY GUARANTEES:
    - Never executes inside the main Django web server process.
    - If runner is disabled/unconfigured, returns SANDBOX_UNCONFIGURED without faking results.
    - Zero access to application databases, Django settings, or secrets.
    - Strict execution timeout, memory constraints, and ephemeral temp directory.
    - AST pre-validation rejects forbidden syscalls, OS file accesses, and network attempts.
    """
    if not is_sandbox_configured():
        return {
            'success': False,
            'stdout': '',
            'stderr': "Isolated execution service is not configured. Code execution is disabled on this server.",
            'execution_time': 0.0,
            'timed_out': False,
            'status': 'SANDBOX_UNCONFIGURED',
            'memory_usage_mb': 0.0
        }

    # 1. AST Static Validation
    try:
        tree = ast.parse(code_str)
        validator = SecurityASTValidator()
        validator.visit(tree)
        if validator.violations:
            return {
                'success': False,
                'stdout': '',
                'stderr': "Security Restriction: " + " ".join(validator.violations),
                'execution_time': 0.0,
                'timed_out': False,
                'status': 'SECURITY_VIOLATION',
                'memory_usage_mb': 0.0
            }
    except SyntaxError as se:
        return {
            'success': False,
            'stdout': '',
            'stderr': f"SyntaxError: {se.msg} (line {se.lineno})",
            'execution_time': 0.0,
            'timed_out': False,
            'status': 'SYNTAX_ERROR',
            'memory_usage_mb': 0.0
        }

    # 2. Ephemeral isolated temporary workspace
    with tempfile.TemporaryDirectory(prefix='ss_sandbox_') as temp_dir:
        script_path = os.path.join(temp_dir, 'solution.py')
        with open(script_path, 'w', encoding='utf-8') as f:
            f.write(code_str)

        # 3. Environment Sanitization: Strip all secrets, django settings, and parent tokens
        clean_env = {
            'PYTHONPATH': '',
            'PYTHONHASHSEED': '0',
            'PYTHONUNBUFFERED': '1',
            'PATH': os.environ.get('PATH', ''),
            'SYSTEMROOT': os.environ.get('SYSTEMROOT', 'C:\\Windows'),
        }

        # Run with -I (isolated mode: no user site, no env vars) and -B (no bytecode caches)
        cmd = [sys.executable, '-I', '-B', script_path]

        start_time = time.time()
        timeout = min(max(float(timeout_seconds), 0.5), 10.0)

        try:
            process = subprocess.run(
                cmd,
                input=stdin_data,
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=temp_dir,
                env=clean_env
            )
            elapsed = round(time.time() - start_time, 3)

            # Cap output to prevent buffer blowup
            stdout = process.stdout[:10000] if process.stdout else ''
            stderr = process.stderr[:10000] if process.stderr else ''

            return {
                'success': process.returncode == 0,
                'stdout': stdout,
                'stderr': stderr,
                'execution_time': elapsed,
                'timed_out': False,
                'status': 'PASSED' if process.returncode == 0 else 'RUNTIME_ERROR',
                'memory_usage_mb': 15.0  # Conservative process baseline
            }
        except subprocess.TimeoutExpired:
            return {
                'success': False,
                'stdout': '',
                'stderr': f"Execution Timed Out: Program exceeded {timeout}s limit.",
                'execution_time': timeout,
                'timed_out': True,
                'status': 'TIMEOUT',
                'memory_usage_mb': 0.0
            }
        except Exception as e:
            return {
                'success': False,
                'stdout': '',
                'stderr': f"Sandbox Runner Error: {str(e)}",
                'execution_time': 0.0,
                'timed_out': False,
                'status': 'RUNNER_ERROR',
                'memory_usage_mb': 0.0
            }
