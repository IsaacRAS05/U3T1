# Draft query review

AI-assisted answerability check against the Python 3.13.9 tutorial. The team approved the recommended set: `Q001`–`Q020` and `Q023`. The locators below are for query review, not for the blind judging sheets. This check does not assign relevance grades or establish that a given retrieval run finds the answer.

| Query | Tutorial file | Answer locator |
| --- | --- | --- |
| Q001 | `venv.txt` | Creating virtual environments: `python -m venv` |
| Q002 | `venv.txt` | Managing packages: `pip freeze` and `pip install -r` |
| Q003 | `controlflow.txt` | Default argument values are evaluated only once; list example |
| Q004 | `controlflow.txt` | Keyword-only arguments after `*` |
| Q005 | `controlflow.txt` | Loop `else` runs when the loop ends without `break` |
| Q006 | `datastructures.txt` | `list.sort` sorts in place; mutating list methods return `None` |
| Q007 | `datastructures.txt` | Looping techniques: dictionary `items()` |
| Q008 | `datastructures.txt` | Lists as queues: `collections.deque` |
| Q009 | `floatingpoint.txt` | Binary representation of tenths; example comparing the sum to `0.3` |
| Q010 | `floatingpoint.txt` | Approximate comparison with `math.isclose()` |
| Q011 | `inputoutput.txt` | Saving structured data with `json.dump()` and `json.load()` |
| Q012 | `inputoutput.txt` | Reading and writing files: `with` closes the file even when an exception occurs |
| Q013 | `errors.txt` | Exception chaining with `raise ... from ...` |
| Q014 | `errors.txt` | Defining clean-up actions: `finally` executes before leaving `try` |
| Q015 | `modules.txt` | Executing modules as scripts: `if __name__ == "__main__"` |
| Q016 | `modules.txt` | Module search path: built-ins and `sys.path` |
| Q017 | `classes.txt` | Class and instance variables: shared mutable `tricks` list |
| Q018 | `classes.txt` | Generators: `yield` and resuming execution |
| Q019 | `stdlib.txt` | Command line arguments: `sys.argv` |
| Q020 | `stdlib.txt` | File wildcards: `glob.glob()` |
| Q023 | `datastructures.txt` | Using lists as stacks: `append()` and `pop()` |

Q023 adds a short keyword query. Leave Q024 and Q025 as reserves to avoid giving extra weight to module lookup and floating-point rounding already covered by Q016 and Q009. Q021 and Q022 are also reserves for this proposed set.
