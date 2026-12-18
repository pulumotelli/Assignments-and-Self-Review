"""CLI Dictionary application with JSON persistence.

This module implements a crash-proof command-line dictionary that loads
word-definition pairs from ``dictionary.json`` in the script's directory,
allows interactive lookup and insertion, and persists updates on exit.
"""

import json
import sys
from pathlib import Path
from typing import Any

DICTIONARY_PATH: Path = Path(__file__).resolve().parent / "dictionary.json"

DEFAULT_DICTIONARY: dict[str, str] = {
    "apple": "omena",
    "book": "kirja",
    "cat": "kissa",
    "day": "päivä",
    "dog": "koira",
    "night": "yö",
    "water": "vesi",
}


def load_dictionary(file_path: Path) -> dict[str, str]:
    """Load and validate a dictionary from a UTF-8 JSON file.

    If the file is missing, unreadable, contains invalid JSON, or does not
    match the expected ``dict[str, str]`` schema, an informative error message
    is printed and a copy of ``DEFAULT_DICTIONARY`` is returned.

    Args:
        file_path: Path to the JSON dictionary file.

    Returns:
        A dictionary mapping lowercase, trimmed words to string definitions.
    """
    try:
        if not file_path.exists():
            print(
                f"Notice: '{file_path.name}' not found. "
                "Loading default dictionary.",
                file=sys.stderr,
            )
            return DEFAULT_DICTIONARY.copy()

        with file_path.open("r", encoding="utf-8") as file:
            data: Any = json.load(file)
    except FileNotFoundError:
        print(
            f"Notice: '{file_path.name}' not found. "
            "Loading default dictionary.",
            file=sys.stderr,
        )
        return DEFAULT_DICTIONARY.copy()
    except PermissionError as exc:
        print(
            f"Error: Permission denied while reading '{file_path.name}': "
            f"{exc}. Loading default dictionary.",
            file=sys.stderr,
        )
        return DEFAULT_DICTIONARY.copy()
    except OSError as exc:
        print(
            f"Error: Could not read '{file_path.name}': {exc}. "
            "Loading default dictionary.",
            file=sys.stderr,
        )
        return DEFAULT_DICTIONARY.copy()
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        print(
            f"Error: '{file_path.name}' contains corrupted or invalid JSON: "
            f"{exc}. Loading default dictionary.",
            file=sys.stderr,
        )
        return DEFAULT_DICTIONARY.copy()

    if not isinstance(data, dict):
        print(
            f"Error: Invalid schema in '{file_path.name}' "
            "(expected a JSON object). Loading default dictionary.",
            file=sys.stderr,
        )
        return DEFAULT_DICTIONARY.copy()

    normalized: dict[str, str] = {}
    for key, value in data.items():
        if not isinstance(key, str) or not isinstance(value, str):
            print(
                f"Error: Invalid schema in '{file_path.name}' "
                "(all keys and values must be strings). "
                "Loading default dictionary.",
                file=sys.stderr,
            )
            return DEFAULT_DICTIONARY.copy()

        clean_key = key.strip().lower()
        if not clean_key:
            print(
                f"Error: Invalid schema in '{file_path.name}' "
                "(empty keys are not allowed). Loading default dictionary.",
                file=sys.stderr,
            )
            return DEFAULT_DICTIONARY.copy()

        normalized[clean_key] = value.strip()

    return normalized


def save_dictionary(file_path: Path, dictionary: dict[str, str]) -> bool:
    """Save the dictionary to a UTF-8 JSON file using atomic-style writes.

    Writes serialized JSON to a temporary sibling file first, then atomically
    replaces the target file. Any I/O or serialization errors are caught and
    reported cleanly without raising an exception.

    Args:
        file_path: Destination path for the JSON dictionary file.
        dictionary: Dictionary mapping words to their definitions.

    Returns:
        True if saving succeeded, False otherwise.
    """
    temp_path = file_path.with_name(f".{file_path.name}.tmp")
    try:
        if not isinstance(dictionary, dict):
            raise TypeError("Dictionary must be a dict[str, str] instance.")

        serialized = json.dumps(
            dictionary,
            indent=4,
            ensure_ascii=False,
            sort_keys=True,
        )
        file_path.parent.mkdir(parents=True, exist_ok=True)
        with temp_path.open("w", encoding="utf-8") as file:
            file.write(f"{serialized}\n")
        temp_path.replace(file_path)
        return True
    except PermissionError as exc:
        print(
            f"Error: Permission denied while saving '{file_path}': {exc}",
            file=sys.stderr,
        )
    except OSError as exc:
        print(
            f"Error: Failed to save dictionary to '{file_path}': {exc}",
            file=sys.stderr,
        )
    except (TypeError, ValueError) as exc:
        print(
            f"Error: Failed to serialize dictionary to JSON: {exc}",
            file=sys.stderr,
        )

    try:
        temp_path.unlink(missing_ok=True)
    except OSError:
        pass

    return False


def run_dictionary_app(file_path: Path) -> None:
    """Run the interactive CLI loop for searching and adding words.

    Loads the dictionary on startup, repeatedly prompts for words to look up
    or add, and saves the dictionary on normal exit or user interruption.

    Args:
        file_path: Path to the JSON file used for loading and saving.
    """
    dictionary = load_dictionary(file_path)

    print("CLI Dictionary")
    print("Enter a word to look up its definition.")
    print("Press Enter on an empty line to save and exit.\n")

    try:
        while True:
            raw_word = input("Enter a word (or press Enter to exit): ")
            word = raw_word.strip().lower()

            if not word:
                print("Exiting dictionary...")
                break

            if word in dictionary:
                print(f"{word}: {dictionary[word]}\n")
            else:
                print("Word not found. Please input a definition")
                raw_definition = input(
                    f"Definition for '{word}' (press Enter to cancel): "
                )
                definition = raw_definition.strip()

                if definition:
                    dictionary[word] = definition
                    print(f"Added '{word}': {definition}\n")
                else:
                    print(f"Canceled adding '{word}'.\n")
    except KeyboardInterrupt:
        print("\nInterrupted by user (Ctrl+C). Exiting...")
    except EOFError:
        print("\nEnd of input detected. Exiting...")
    finally:
        if save_dictionary(file_path, dictionary):
            print(f"Dictionary saved to '{file_path.name}'.")
        else:
            print(
                "Warning: Dictionary changes could not be saved.",
                file=sys.stderr,
            )


def main() -> None:
    """Entry point for the CLI Dictionary application."""
    try:
        run_dictionary_app(DICTIONARY_PATH)
    except KeyboardInterrupt:
        print("\nInterrupted by user. Exiting...")


if __name__ == "__main__":
    main()

