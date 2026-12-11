# Assistant specification

The improvement assistant turns analysis results into deduplicated suggestions and generates
contract tests that check each public function's signature.

## Suggestions are deduplicated per type and element

tags: assistant

* Given a source file with "12" undocumented functions each taking "3" untyped parameters
* When it is analyzed
* Then the score is below "60"
* When suggestions are generated
* Then the parameter-hint suggestion count is "12"
* Then a priority suggestion is included

## Generated contract tests pass on unchanged source

tags: assistant

* Given the source file "specs/data/add.py"
* When a contract test module is generated
* When the generated tests are run
* Then the generated test names are "test_add_signature"
* Then every generated test passes

## Generated contract tests fail when the signature changes

tags: assistant

* Given the source file "specs/data/add.py"
* When a contract test module is generated
* When the source file gains a third parameter
* When the generated tests are run
* Then the generated test "test_add_signature" fails
