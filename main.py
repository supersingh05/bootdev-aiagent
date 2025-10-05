import os
import sys
from dotenv import load_dotenv
from google import genai
from google.genai import types
from functions.get_files_info import get_files_info, get_file_content, write_file, run_python_file,  schema_get_files_info, schema_get_file_content, schema_run_python_file, schema_write_file


def call_function(function_call_part, verbose=False):
    if verbose:
        print(
            f"Calling function: {function_call_part.name}({function_call_part.args})")
    else:
        print(f" - Calling function: {function_call_part.name}")
    tools = {}
    tools["get_files_info"] = lambda x: get_files_info(**x)
    tools["get_file_content"] = lambda x: get_file_content(**x)
    tools["run_python_file"] = lambda x: run_python_file(**x)
    tools["write_file"] = lambda x: write_file(**x)

    if function_call_part.name not in tools:
        return types.Content(
            role="tool",
            parts=[
                types.Part.from_function_response(
                    name=function_call_part.name,
                    response={
                        "error": f"Unknown function: {function_call_part.name}"},
                )
            ],
        )
    args = function_call_part.args.copy()
    args["working_directory"] = "./calculator"
    resp = tools[function_call_part.name](args)
    return types.Content(
        role="tool",
        parts=[
            types.Part.from_function_response(
                name=function_call_part.name,
                response={"result": resp},
            )
        ],
    )


def main():
    SYSTEM_PROMPT = """
You are a helpful AI coding agent.

When a user asks a question or makes a request, make a function call plan. You can perform the following operations:

- List files and directories
- Read file contents
- Execute Python files with optional arguments
- Write or overwrite files

All paths you provide should be relative to the working directory. You do not need to specify the working directory in your function calls as it is automatically injected for security reasons.
"""
    load_dotenv()
    api_key = os.environ.get("GEMINI_API_KEY")
    client = genai.Client(api_key=api_key)
    available_functions = types.Tool(
        function_declarations=[
            schema_get_files_info,
            schema_get_file_content,
            schema_run_python_file,
            schema_write_file
        ]
    )
    verbose = False
    if len(sys.argv) < 2:
        raise Exception("not enought input")
    prompt = sys.argv[1]
    messages = [
        types.Content(role="user", parts=[types.Part(text=prompt)]),
    ]
    for i in range(0, 20):
        response = client.models.generate_content(
            model='gemini-2.0-flash-001',
            contents=messages, config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT, tools=[available_functions])
        )
        if response.text is not None and response.function_calls is None:
            print(response.text)
            break

        for cand in response.candidates:
            messages.append(cand.content)
        if len(sys.argv) == 3 and sys.argv[2] == "--verbose":
            verbose = True
            print(f"User prompt: {prompt}")
            print(
                f"Prompt tokens: {response.usage_metadata.prompt_token_count}")
            print(
                f"Response tokens: {response.usage_metadata.candidates_token_count}")
        for funp in response.function_calls:
            function_call_result = call_function(funp, verbose)
            rc = types.Content(role="user", parts=function_call_result.parts)
            messages.append(rc)
            if verbose:
                print(
                    f"-> {function_call_result.parts[0].function_response.response}")


if __name__ == "__main__":
    main()
