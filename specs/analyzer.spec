# Analyzer specification

The analyzer counts functions, classes and imports, flags documentation and simple quality issues,
and scores each file. Executable checks run with `gauge run specs`.

## Counts functions, methods, classes and imports once

tags: analyzer

* Given the source file "specs/data/counts.py"
* When it is analyzed
* Then the function count is "3"
* Then the class count is "1"
* Then the import count is "2"
* Then there are no issues
* Then the quality score is "100"

## Methods skip self and flag missing docstrings and parameter hints

tags: analyzer

* Given the source file "specs/data/method_hints.py"
* When it is analyzed
* Then the issue type "missing_docstring" appears "1" times
* Then the issue type "missing_param_hint" appears "1" times
* Then the issue type "missing_return_hint" does not appear

## Bare except and mutable default arguments are flagged

tags: analyzer

* Given the source file "specs/data/risky.py"
* When it is analyzed
* Then the issue type "bare_except" appears "1" times
* Then the issue type "mutable_default" appears "1" times

## Functions longer than 50 statements are flagged

tags: analyzer

* Given a source file with a function of "55" statements
* When it is analyzed
* Then the issue type "long_function" appears "1" times

## The quality score is an integer and never drops below zero

tags: analyzer

* Given a source file with "30" undocumented functions each taking "1" untyped parameters
* When it is analyzed
* Then the quality score is "0"
* Then the score is an integer
* Then the file has no main guard

## Syntax errors are recorded and valid files are still analyzed

tags: analyzer

* Given a folder with a valid module and a module with a syntax error
* When both files are analyzed together
* Then the analyzed file names are "good.py"
* Then the number of recorded failures is "1"

## A missing file raises FileNotFoundError

tags: analyzer

* Given a path to a file that does not exist
* When it is analyzed
* Then analysis fails with "FileNotFoundError"
