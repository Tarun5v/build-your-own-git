"""
ANSI color codes for terminal output.

Makes the CLI output way more readable.
"""


class Colors:
    """ANSI escape codes for colored terminal output."""
    
    # Reset
    RESET = "\033[0m"
    
    # Regular colors
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    
    # Bold
    BOLD = "\033[1m"
    DIM = "\033[2m"
    
    # Bright colors
    BRIGHT_RED = "\033[91m"
    BRIGHT_GREEN = "\033[92m"
    BRIGHT_YELLOW = "\033[93m"
    BRIGHT_BLUE = "\033[94m"
    BRIGHT_CYAN = "\033[96m"


def green(text: str) -> str:
    """Wrap text in green color."""
    return f"{Colors.GREEN}{text}{Colors.RESET}"


def red(text: str) -> str:
    """Wrap text in red color."""
    return f"{Colors.RED}{text}{Colors.RESET}"


def yellow(text: str) -> str:
    """Wrap text in yellow color."""
    return f"{Colors.YELLOW}{text}{Colors.RESET}"


def cyan(text: str) -> str:
    """Wrap text in cyan color."""
    return f"{Colors.CYAN}{text}{Colors.RESET}"


def bold(text: str) -> str:
    """Wrap text in bold."""
    return f"{Colors.BOLD}{text}{Colors.RESET}"


def dim(text: str) -> str:
    """Wrap text in dim."""
    return f"{Colors.DIM}{text}{Colors.RESET}"
