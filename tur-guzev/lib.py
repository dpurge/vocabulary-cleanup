def preprocess(data: str) -> str:
    turkish_mapping = str.maketrans({
        "þ": "ş",
        "Þ": "Ş",
        "ý": "ı",
        "Ý": "İ",
        "ð": "ğ",
        "Ð": "Ğ",
        "ø": "ı",
    })

    def restore_russian(text: str) -> str:
        result = []
        for char in text:
            try:
                result.append(char.encode("latin-1").decode("cp1251"))
            except (UnicodeEncodeError, UnicodeDecodeError):
                result.append(char)
        return "".join(result)

    result = []

    for line in data.splitlines():
        if "—" in line:
            turkish, russian = line.split("—", 1)

            turkish = turkish.translate(turkish_mapping)
            russian = restore_russian(russian)

            result.append(f"{turkish}—{russian}")
        else:
            result.append(line.translate(turkish_mapping))

    return "\n".join(result)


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