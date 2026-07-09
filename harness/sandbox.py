import resource
import os
import signal
from contextlib import contextmanager
from typing import Callable, Any


SANDBOX_LIMITS = {
    # Hard memory ceiling: 512MB
    "memory_bytes":    512 * 1024 * 1024,
    # CPU time per synthesis/eval run: 120s
    "cpu_seconds":     120,
    # Max open file descriptors (prevents socket exhaustion)
    "max_open_files":  64,
    # Max child processes
    "max_procs":       8,
    # Max output file size: 10MB
    "max_file_size":   10 * 1024 * 1024,
}


@contextmanager
def sandboxed_execution():
    """
    Apply resource limits for synthesizer and eval sub-processes.
    Called in child process after fork, before exec.
    """
    # Memory
    resource.setrlimit(
        resource.RLIMIT_AS,
        (SANDBOX_LIMITS["memory_bytes"], SANDBOX_LIMITS["memory_bytes"]),
    )
    # CPU time
    resource.setrlimit(
        resource.RLIMIT_CPU,
        (SANDBOX_LIMITS["cpu_seconds"], SANDBOX_LIMITS["cpu_seconds"]),
    )
    # Open files
    resource.setrlimit(
        resource.RLIMIT_NOFILE,
        (SANDBOX_LIMITS["max_open_files"], SANDBOX_LIMITS["max_open_files"]),
    )
    # Child processes
    resource.setrlimit(
        resource.RLIMIT_NPROC,
        (SANDBOX_LIMITS["max_procs"], SANDBOX_LIMITS["max_procs"]),
    )
    # File size
    resource.setrlimit(
        resource.RLIMIT_FSIZE,
        (SANDBOX_LIMITS["max_file_size"], SANDBOX_LIMITS["max_file_size"]),
    )

    # SIGXCPU fires when CPU limit hit — treat as hard timeout
    signal.signal(signal.SIGXCPU, lambda s, f: (_ for _ in ()).throw(
        TimeoutError("Sandbox CPU limit exceeded")
    ))

    yield
