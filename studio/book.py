"""Execute a trusted local notebook using this exact Python interpreter."""

import json
import os
import sys
import tempfile
from pathlib import Path

import nbformat
from nbclient import NotebookClient


def main():
    path = Path(sys.argv[1])
    if path.suffix.lower() != ".ipynb":
        raise ValueError("Choose a notebook file")
    book = nbformat.read(path, as_version=4)
    with tempfile.TemporaryDirectory() as spec:
        folder = Path(spec) / "kernels" / "ds-local"
        folder.mkdir(parents=True)
        (folder / "kernel.json").write_text(
            json.dumps(
                dict(
                    argv=[sys.executable, "-m", "ipykernel_launcher", "-f", "{connection_file}"],
                    display_name="DataStudio",
                    language="python",
                )
            ),
            encoding="utf-8",
        )
        os.environ["JUPYTER_PATH"] = spec
        NotebookClient(book, kernel_name="ds-local", timeout=300).execute(cwd=str(path.parent))
    dest = Path("results") / (path.stem + ".executed.ipynb")
    nbformat.write(book, dest)
    print(dest)


if __name__ == "__main__":
    main()
