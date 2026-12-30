def preprocess(data: str) -> str:
    return data


def read_data(input_file):
    """Read input records from a text file."""
    for line in input_file:
        line = line.strip()

        if line:
            yield line


def write_data(output_file, record):
    """Write one JSON record per line."""
    import json

    output_file.write(
        json.dumps(record, ensure_ascii=False) + "\n"
    )
    output_file.flush()