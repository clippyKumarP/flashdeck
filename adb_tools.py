import subprocess
from dataclasses import dataclass


@dataclass
class CommandResult:
    command: str
    output: str
    success: bool


def run_command(command_string: str) -> CommandResult:
    """Run a system command and return output without raising exceptions."""
    try:
        completed = subprocess.run(
            command_string,
            shell=True,
            check=False,
            capture_output=True,
            text=True,
        )
        output = (completed.stdout or "").strip()
        error_output = (completed.stderr or "").strip()
        combined = "\n".join([line for line in [output, error_output] if line])
        return CommandResult(
            command=command_string,
            output=combined,
            success=completed.returncode == 0,
        )
    except Exception as exc:
        return CommandResult(
            command=command_string,
            output=f"Error running command: {exc}",
            success=False,
        )
