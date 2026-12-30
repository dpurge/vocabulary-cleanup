
#!/usr/bin/env python3

import json
import argparse
from pathlib import Path


def export_data(input_path: Path):
    output_path = input_path.with_name(
        f"{input_path.stem}-export.ff"
    )

    with input_path.open("r", encoding="utf-8") as infile, \
         output_path.open("w", encoding="utf-8") as outfile:

        for line_number, line in enumerate(infile, start=1):
            line = line.strip()

            if not line:
                continue

            try:
                entry = json.loads(line)

                phrase = entry.get("phrase", "")
                grammar = entry.get("grammar", "").strip()
                transcription = entry.get("transcription", "").strip()
                translation = entry.get("translation", "")

                export_line = phrase

                if grammar:
                    export_line += f" {{{grammar}}}"

                if transcription:
                    export_line += f" [{transcription}]"

                export_line += f" = {translation}"

                outfile.write(export_line + "\n")

            except json.JSONDecodeError as error:
                raise ValueError(
                    f"Invalid JSON on line {line_number}: {error}"
                )

    print(f"Export completed: {output_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Export dictionary JSONL data to FF format."
    )

    parser.add_argument(
        "input",
        type=Path,
        help="Path to the input data file"
    )

    args = parser.parse_args()

    if not args.input.is_file():
        parser.error(f"Input file does not exist: {args.input}")

    export_data(args.input)


if __name__ == "__main__":
    main()
