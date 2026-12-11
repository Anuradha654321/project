"""Discovery of Python source files for analysis."""
import logging
import os
from pathlib import Path
from typing import Iterable, List, Union

logger = logging.getLogger(__name__)

EXCLUDED_DIRS = {'.git', '__pycache__', '.venv', 'venv', 'env', '.pytest_cache', '.mypy_cache', 'node_modules'}


class FileScanner:
    """Finds Python files in folders and explicit file selections."""

    def get_python_files(self, folder_path: Union[str, Path]) -> List[str]:
        """
        Recursively find Python files under a folder, skipping virtualenv, cache and VCS directories.

        Args:
            folder_path: Folder to scan

        Returns:
            Sorted list of .py file paths

        Raises:
            NotADirectoryError: If folder_path is not an existing directory
        """
        if not Path(folder_path).is_dir():
            raise NotADirectoryError(f"Not a directory: {folder_path}")

        python_files = []
        for root, dirs, files in os.walk(folder_path):
            dirs[:] = [d for d in dirs if d not in EXCLUDED_DIRS]
            for file_name in files:
                if file_name.endswith('.py'):
                    python_files.append(os.path.join(root, file_name))
        return sorted(python_files)

    def collect(self, targets: Iterable[Union[str, Path]]) -> List[str]:
        """
        Expand a mix of .py files and folders into a sorted, de-duplicated list of .py files.

        Args:
            targets: File paths and/or folder paths. Missing paths are logged and skipped.

        Returns:
            Sorted list of unique .py file paths
        """
        selected = set()
        for target in targets:
            path = Path(target)
            if path.is_dir():
                selected.update(str(Path(p).resolve()) for p in self.get_python_files(path))
            elif path.is_file() and path.suffix == '.py':
                selected.add(str(path.resolve()))
            else:
                logger.warning("Skipping '%s': not a Python file or folder", target)
        return sorted(selected)
