import argparse
import importlib.util
import json
import sys
from pathlib import Path

import ollama
import re


MAX_RETRIES = 3

# Expected response structure
JSON_SCHEMA = {
    "type": "object",
    "properties": {
        "phrase": {
            "type": "string",
            "description": "The original phrase or sentence."
        },
        "grammar": {
            "type": "string",
            "description": "Grammatical explanation or analysis of the phrase."
        },
        "transcription": {
            "type": "string",
            "description": "Phonetic transcription of the phrase."
        },
        "translation": {
            "type": "string",
            "description": "Translation of the phrase."
        }
    },
    "required": [
        "phrase",
        "grammar",
        "transcription",
        "translation"
    ],
    "additionalProperties": False
}


def load_library(directory: Path):
    """Import read_data(), write_data() and preprocess() from lib.py."""

    lib_path = directory / "lib.py"

    if not lib_path.exists():
        raise FileNotFoundError(f"Missing library: {lib_path}")

    spec = importlib.util.spec_from_file_location("custom_lib", lib_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return (
        module.read_data,
        module.write_data,
        getattr(module, "preprocess", lambda data: data)
    )


def postprocess_response(content: str) -> str:
    """Extract JSON from an LLM response."""

    content = content.strip()

    # Remove Markdown code fences.
    content = re.sub(
        r"^```(?:json)?\s*",
        "",
        content,
        flags=re.IGNORECASE
    )

    content = re.sub(r"\s*```$", "", content)

    return content.strip()


def validate_response(result: dict):
    """Validate the model's JSON response."""

    if not isinstance(result, dict):
        raise ValueError("Response must be a JSON object.")

    expected_fields = {
        "phrase",
        "grammar",
        "transcription",
        "translation"
    }

    actual_fields = set(result.keys())

    missing = expected_fields - actual_fields
    unexpected = actual_fields - expected_fields

    if missing:
        raise ValueError(f"Missing fields: {', '.join(sorted(missing))}")

    if unexpected:
        raise ValueError(f"Unexpected fields: {', '.join(sorted(unexpected))}")

    for field in expected_fields:
        if not isinstance(result[field], str):
            raise ValueError(
                f"Field '{field}' must be a string, "
                f"got {type(result[field]).__name__}."
            )

    return result


def call_ollama(prompt: str, data: str, model: str, client):
    """Call Ollama and retry if the response is invalid."""

    messages = [
        {
            "role": "system",
            "content": prompt
        },
        {
            "role": "user",
            "content": data
        }
    ]

    for attempt in range(1, MAX_RETRIES + 1):

        response = client.chat(
            model=model,
            messages=messages,
            format=JSON_SCHEMA,
            think=False,
            options={
                "temperature": 0,
                "num_predict": 512
            }
        )

        content = response["message"]["content"]
        content = postprocess_response(content)
        
        if not content:
            raise ValueError("Model returned empty content.")

        try:
            result = json.loads(content)
            return validate_response(result)
            
        except (json.JSONDecodeError, ValueError) as error:

            print(
                f"Attempt {attempt}/{MAX_RETRIES} failed: {error}",
                file=sys.stderr
            )
            print(f"Raw response: {content!r}", file=sys.stderr)
            print(
                f"Duration: {response.get('total_duration', 0) / 1e9:.2f}s",
                file=sys.stderr
            )

            if attempt == MAX_RETRIES:
                raise RuntimeError(
                    f"Failed after {MAX_RETRIES} attempts. "
                    f"Last response: {content}"
                )

            # Give the model its previous response and the error.
            messages.append({
                "role": "assistant",
                "content": content
            })

            messages.append({
                "role": "user",
                "content": (
                    f"Your previous response was invalid.\n"
                    f"Error: {error}\n\n"
                    f"Previous response:\n{content}\n\n"
                    "Correct the response and return ONLY valid JSON "
                    "matching the required schema. "
                    "All four fields must be present and contain strings."
                )
            })


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "directory",
        help="Directory containing lib.py, prompt.txt and data.txt"
    )

    parser.add_argument(
        "--model",
        default="gemma4:26b",
        help="Ollama model name"
    )
    
    parser.add_argument(
        "--host",
        default="http://192.168.10.58:11434",
        help="Remote Ollama server URL"
    )

    args = parser.parse_args()

    directory = Path(args.directory)

    if not directory.is_dir():
        raise NotADirectoryError(f"Directory not found: {directory}")
        
    client = ollama.Client(host=args.host)

    # Import processing functions.
    read_data, write_data, preprocess = load_library(directory)

    # Read prompt.
    prompt = (directory / "prompt.md").read_text(encoding="utf-8")

    data_path = directory / "data.txt"
    output_path = directory / "data.json"

    # Process input and write output.
    with (
        data_path.open("r", encoding="utf-8") as input_file,
        output_path.open("w", encoding="utf-8") as output_file
    ):

        for index, line in enumerate(read_data(input_file), start=1):

            print(f"{index}) {line}", file=sys.stderr)

            try:
                processed_data = preprocess(line)

                result = call_ollama(
                    prompt=prompt,
                    data=processed_data,
                    model=args.model,
                    client=client
                )

                print(f"-> {result}", file=sys.stderr)

                write_data(output_file, result)

            except Exception as error:
                print(
                    f"Error processing line {index}: {error}",
                    file=sys.stderr
                )


if __name__ == "__main__":
    main()
