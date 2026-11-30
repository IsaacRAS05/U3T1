# Direct search and live agent

The runs below record system outputs. Compare answer quality against the cited passages.

## Q001 · How do I create a virtual environment?

- Direct search in 3093.1 ms.
- Agent run in 4581.3 ms.
- Search tool calls returning evidence 1.

To create a virtual environment, you can use the `venv` module [python-3.13.9-venv.txt · chunk 4 (#779)].

The command to run is:
`python -m venv tutorial-env` [python-3.13.9-venv.txt · chunk 4 (#779)]

This will create a directory named `tutorial-env` (or whatever you name it) containing a copy of the Python interpreter and supporting files [python-3.13.9-venv.txt · chunk 4 (#779)]. A common directory name for a virtual environment is `.venv` [python-3.13.9-venv.txt · chunk 5 (#780)].

**After creation, you can activate it:**

*   **On Windows:** `tutorial-env\Scripts\activate` [python-3.13.9-venv.txt · chunk 6 (#781)]
*   **On Unix or MacOS:** `source tutorial-env/bin/activate` (This is for the bash shell; use `activate.csh` or `activate.fish` for csh or fish shells) [python-3.13.9-venv.txt · chunk 6 (#781)]

A virtual environment is a self-contained directory tree that allows different applications to use different Python versions or library requirements without affecting each other [python-3.13.9-venv.txt · chunk 2 (#777)].

Direct results

- python-3.13.9-venv.txt · chunk 3 · 0.5068
- python-3.13.9-venv.txt · chunk 4 · 0.5033
- python-3.13.9-venv.txt · chunk 5 · 0.4916
- python-3.13.9-venv.txt · chunk 2 · 0.4641
- python-3.13.9-venv.txt · chunk 6 · 0.4424

## Q002 · How can I recreate the installed packages from my environment on another computer?

- Direct search in 17.7 ms.
- Agent run in 3258.9 ms.
- Search tool calls returning evidence 1.

I could not verify a cited answer from the retrieved passages.

Direct results

- python-3.13.9-venv.txt · chunk 9 · 0.3563
- python-3.13.9-modules.txt · chunk 90 · 0.3361
- python-3.13.9-venv.txt · chunk 8 · 0.3285
- python-3.13.9-stdlib.txt · chunk 3 · 0.3259
- python-3.13.9-venv.txt · chunk 7 · 0.3098

## Q003 · Why do two calls to my function share the same default list?

- Direct search in 15.0 ms.
- Agent run in 5322.3 ms.
- Search tool calls returning evidence 1.

I could not verify a cited answer from the retrieved passages.

Direct results

- python-3.13.9-controlflow.txt · chunk 62 · 0.6351
- python-3.13.9-controlflow.txt · chunk 63 · 0.5115
- python-3.13.9-controlflow.txt · chunk 61 · 0.4790
- python-3.13.9-classes.txt · chunk 44 · 0.4351
- python-3.13.9-controlflow.txt · chunk 55 · 0.4350

## Q004 · How do I force callers to pass an argument by keyword?

- Direct search in 16.4 ms.
- Agent run in 2735.4 ms.
- Search tool calls returning evidence 1.

To prevent users from relying on the position of an argument being passed and to make the function definition more understandable by being explicit with names, you should use **keyword-only** arguments [python-3.13.9-controlflow.txt · chunk 93 (#221)].

This approach is recommended when the argument names have meaning [python-3.13.9-controlflow.txt · chunk 93 (#221)].

The documentation also mentions that you can use **positional-only** arguments to prevent breaking API changes if a parameter's name is modified in the future [python-3.13.9-controlflow.txt · chunk 93 (#221)].

Direct results

- python-3.13.9-controlflow.txt · chunk 68 · 0.5816
- python-3.13.9-controlflow.txt · chunk 74 · 0.5472
- python-3.13.9-controlflow.txt · chunk 93 · 0.5424
- python-3.13.9-controlflow.txt · chunk 70 · 0.5093
- python-3.13.9-controlflow.txt · chunk 99 · 0.4965

## Q005 · When does the else clause of a for loop run?

- Direct search in 20.4 ms.
- Agent run in 3461.2 ms.
- Search tool calls returning evidence 1.

The `else` clause of a `for` loop runs **if the loop finishes without executing a `break` statement** [python-3.13.9-controlflow.txt · chunk 17 (#145), [python-3.13.9-controlflow.txt · chunk 16 (#144)]].

Conversely, the `else` clause is **not** executed if the loop was terminated by a `break` [python-3.13.9-controlflow.txt · chunk 17 (#145)]. Other ways of ending the loop early, such as a `return` or a raised exception, will also skip the execution of the `else` clause [python-3.13.9-controlflow.txt · chunk 18 (#146)].

This behavior is similar to the `else` clause of a `try` statement, which runs when no exception occurs [python-3.13.9-controlflow.txt · chunk 21 (#149)].

Direct results

- python-3.13.9-controlflow.txt · chunk 21 · 0.7395
- python-3.13.9-controlflow.txt · chunk 17 · 0.6931
- python-3.13.9-controlflow.txt · chunk 22 · 0.6724
- python-3.13.9-controlflow.txt · chunk 16 · 0.6517
- python-3.13.9-controlflow.txt · chunk 18 · 0.6323

