import os
import subprocess
from pathlib import Path

from mcp.server.fastmcp import FastMCP

project_dir = Path(__file__).resolve().parent.parent
mcp = FastMCP("dbt-databricks-lakehouse")


def run_shell_command(command: str) -> str:
    result = subprocess.run(
        command,
        shell=True,
        cwd=str(project_dir),
        capture_output=True,
        text=True,
        env=os.environ.copy(),
    )

    output = []
    if result.stdout.strip():
        output.append(result.stdout.strip())
    if result.stderr.strip():
        output.append(result.stderr.strip())
    return "\n\n".join(output) if output else "Command succeeded with no output."


@mcp.tool()
def run_dbt_command(command: str) -> str:
    """Run any dbt CLI command inside the project. Example: 'dbt parse' or 'dbt run --select fct_daily_banking_summary'."""
    return run_shell_command(command)


@mcp.tool()
def git_status() -> str:
    """Check repository status and view current branch changes."""
    return run_shell_command("git status --short --branch")


@mcp.tool()
def list_env() -> str:
    """Print the current Databricks and AI-related environment variables that are configured."""
    keys = [
        "DATABRICKS_HOST",
        "DATABRICKS_HTTP_PATH",
        "DATABRICKS_TOKEN",
        "DBT_PROFILES_DIR",
        "OPENROUTER_API_KEY",
        "GITHUB_TOKEN",
    ]
    values = []
    for key in keys:
        value = os.getenv(key)
        if value:
            values.append(f"{key}=set")
        else:
            values.append(f"{key}=missing")
    return "\n".join(values)


@mcp.tool()
def validate_dbt_project() -> str:
    """Run a dbt parse and return the result for local validation."""
    return run_shell_command("dbt parse --project-dir . --profiles-dir .")


if __name__ == "__main__":
    mcp.run()
