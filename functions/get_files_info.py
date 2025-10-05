import os
import subprocess
from google.genai import types


def get_files_info(working_directory, directory="."):
    print("in get files info")
    fp = os.path.join(working_directory, directory)
    candidate_path = os.path.normpath(fp)
    working_directory = os.path.abspath(working_directory)
    candidate_path = os.path.abspath(candidate_path)

    if not os.path.isdir(candidate_path):
        return f'Error: "{directory}" is not a directory'
    if os.path.commonpath([working_directory, candidate_path]) != working_directory:
        return f'Error: Cannot list "{directory}" as it is outside the permitted working directory'
    s = None
    if directory == ".":
        s = f"Result for current directory:\n"
    else:
        s = f"Result for '{directory}' directory:\n"
    print(s)
    for f in os.listdir(candidate_path):
        d = f"{candidate_path}/{f}"
        s += f" - {f}: file_size={os.path.getsize(d)} bytes, is_dir={os.path.isdir(d)}\n"

    return s


def get_file_content(working_directory, file_path):
    fp = os.path.join(working_directory, file_path)
    candidate_path = os.path.normpath(fp)
    working_directory = os.path.abspath(working_directory)
    candidate_path = os.path.abspath(candidate_path)
    if os.path.commonpath([working_directory, candidate_path]) != working_directory:
        return f'Error: Cannot list "{file_path}" as it is outside the permitted working directory'
    if not os.path.isfile(candidate_path):
        return f'Error: File not found or is not a regular file: "{file_path}"'
    MAX_CHARS = 10000
    try:
        with open(candidate_path, "r") as f:
            file_content_string = f.read(MAX_CHARS+1)
        if len(file_content_string) == MAX_CHARS + 1:
            file_content_string = f"{file_content_string[:-1]} [...File \"{file_path}\" truncated at 10000 characters]"
        return file_content_string
    except Exception:
        return "Error: error reading content"


def write_file(working_directory, file_path, content):
    fp = os.path.join(working_directory, file_path)
    candidate_path = os.path.normpath(fp)
    working_directory = os.path.abspath(working_directory)
    candidate_path = os.path.abspath(candidate_path)
    if os.path.commonpath([working_directory, candidate_path]) != working_directory:
        return f'Error: Cannot write to "{file_path}" as it is outside the permitted working directory'
    if not os.path.exists(os.path.dirname(candidate_path)):
        try:
            os.makedirs(os.path.dirname(candidate_path))
        except Exception:
            return "Error: cant make dir"
    try:
        with open(candidate_path, "w") as f:
            f.write(content)
    except Exception:
        return "Error: cant write to file"

    return f'Successfully wrote to "{file_path}" ({len(content)} characters written)'


def run_python_file(working_directory, file_path, args=[]):
    fp = os.path.join(working_directory, file_path)
    candidate_path = os.path.normpath(fp)
    working_directory = os.path.abspath(working_directory)
    candidate_path = os.path.abspath(candidate_path)
    if os.path.commonpath([working_directory, candidate_path]) != working_directory:
        return f'Error: Cannot execute "{file_path}" as it is outside the permitted working directory'
    if not os.path.exists(candidate_path):
        return f'Error: File "{file_path}" not found.'
    root, ext = os.path.splitext(file_path)
    if ext != ".py":
        return f'Error: "{file_path}" is not a Python file.'
    try:
        commands = ["python", candidate_path]
        if args:
            commands.extend(args)
        resp = subprocess.run(
            commands,
            capture_output=True,   # captures both stdout and stderr
            text=True,             # decode to strings
            timeout=30,
            check=False,           # don't raise on non-zero exit
            cwd=os.path.abspath(working_directory)
        )

        return format_process_output(resp)

    except Exception as e:
        return f"Error: executing Python file: {e}"


def format_process_output(cp: subprocess.CompletedProcess) -> str:
    stdout = cp.stdout.strip() if cp.stdout else ""
    stderr = cp.stderr.strip() if cp.stderr else ""

    output_parts = []
    if stdout:
        output_parts.append(f"STDOUT:\n{stdout}")
    if stderr:
        output_parts.append(f"STDERR:\n{stderr}")

    # If no output at all
    if not output_parts:
        return "No output produced."

    # Append non-zero exit code info
    if cp.returncode != 0:
        output_parts.append(f"Process exited with code {cp.returncode}")

    return "\n\n".join(output_parts)


schema_get_files_info = types.FunctionDeclaration(
    name="get_files_info",
    description="Lists files in the specified directory along with their sizes, constrained to the working directory.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "directory": types.Schema(
                type=types.Type.STRING,
                description="The directory to list files from, relative to the working directory. If not provided, lists files in the working directory itself.",
            ),
        },
    ),
)


schema_get_file_content = types.FunctionDeclaration(
    name="get_file_content",
    description="Gets the content of the particular file, constrained to the working directory.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="The path to the file of the content we want to output.",
            ),
        },
    ),
)


schema_run_python_file = types.FunctionDeclaration(
    name="run_python_file",
    description="Runs python file, constrained to the working directory.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="The path to the python file you want to run"
            ),
        },
    ),
)


schema_write_file = types.FunctionDeclaration(
    name="write_file",
    description="Writes content to file in the specified directory, constrained to the working directory.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="The absoulute path to the file you want to write content to"
            ),
            "content": types.Schema(
                type=types.Type.STRING,
                description="The content you want to write to the file"
            ),
        },
    ),
)
