# Scanner specification

The scanner selects Python files from folders and explicit paths, skipping virtual environments and caches.

## Folder scans skip virtualenv and cache folders

tags: scanner

* Given a folder tree with a module in "app" and modules in ".venv" and "__pycache__"
* When the folder is scanned
* Then the found file names are "core.py"

## Collecting files and folders together does not duplicate files

tags: scanner

* Given a folder containing "a.py" and "notes.txt"
* When the folder and its files are collected together
* Then the found file names are "a.py"
