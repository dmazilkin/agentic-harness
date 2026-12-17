from pathlib import Path

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": (
                "Write text content to a file. Creates the file and any missing "
                "parent directories if they do not exist."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to the file to write.",
                    },
                    "content": {
                        "type": "string",
                        "description": "Text content to write into the file.",
                    },
                },
                "required": ["path", "content"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read and return the text contents of a file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to the file to read.",
                    },
                },
                "required": ["path"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_dir",
            "description": "List files and subdirectories inside a directory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to the directory to list.",
                    },
                },
                "required": ["path"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "make_dir",
            "description": (
                "Create a directory at the given path, including any missing "
                "parent directories."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path of the directory to create.",
                    },
                },
                "required": ["path"],
                "additionalProperties": False,
            },
        },
    },
]

def write_file(path: str, content: str) -> str:
    """Write content to a file, creating parent directories if needed."""
    try:
        file_path = Path(path)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content, encoding="utf-8")
        return f"Successfully wrote to {path}"
    except OSError as exc:
        return f"Error writing file {path}: {exc}"


def read_file(path: str) -> str:
    """Read and return the contents of a file."""
    try:
        return Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return f"Error reading file {path}: {exc}"


def list_dir(path: str) -> str:
    """List entries in a directory."""
    try:
        dir_path = Path(path)
        entries = sorted(
            (f"{entry.name}/" if entry.is_dir() else entry.name)
            for entry in dir_path.iterdir()
        )
        if not entries:
            return f"Directory {path} is empty"
        return "\n".join(entries)
    except OSError as exc:
        return f"Error listing directory {path}: {exc}"


def make_dir(path: str) -> str:
    """Create a directory, including any missing parent directories."""
    try:
        Path(path).mkdir(parents=True, exist_ok=True)
        return f"Successfully created directory {path}"
    except OSError as exc:
        return f"Error creating directory {path}: {exc}"

