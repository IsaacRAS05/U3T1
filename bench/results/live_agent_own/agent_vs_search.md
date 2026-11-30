# Direct search and live agent

The runs below record system outputs. Compare answer quality against the cited passages.

## Q001 · How do I create a virtual environment?

- Direct search in 5534.2 ms.
- Agent run in 4150.5 ms.
- Search tool calls returning evidence 1.

I could not verify a cited answer from the retrieved passages.

Direct results

- python-3.13.9-interactive.txt · chunk 5 · 0.6813
- python-3.13.9-appetite.txt · chunk 1 · 0.6454
- python-3.13.9-modules.txt · chunk 70 · 0.6290
- python-3.13.9-appendix.txt · chunk 14 · 0.6241
- python-3.13.9-appetite.txt · chunk 0 · 0.6197

## Q002 · How can I recreate the installed packages from my environment on another computer?

- Direct search in 109.9 ms.
- Agent run in 3272.7 ms.
- Search tool calls returning evidence 1.

I could not verify a cited answer from the retrieved passages.

Direct results

- python-3.13.9-appendix.txt · chunk 16 · 0.7833
- python-3.13.9-appetite.txt · chunk 1 · 0.7536
- python-3.13.9-inputoutput.txt · chunk 64 · 0.7475
- python-3.13.9-modules.txt · chunk 25 · 0.7465
- python-3.13.9-modules.txt · chunk 70 · 0.7442

## Q003 · Why do two calls to my function share the same default list?

- Direct search in 111.0 ms.
- Agent run in 5744.7 ms.
- Search tool calls returning evidence 1.

I could not verify a cited answer from the retrieved passages.

Direct results

- python-3.13.9-controlflow.txt · chunk 119 · 0.7659
- python-3.13.9-stdlib2.txt · chunk 29 · 0.7530
- python-3.13.9-controlflow.txt · chunk 27 · 0.7426
- python-3.13.9-controlflow.txt · chunk 63 · 0.7361
- python-3.13.9-controlflow.txt · chunk 50 · 0.7350

## Q004 · How do I force callers to pass an argument by keyword?

- Direct search in 110.0 ms.
- Agent run in 5726.5 ms.
- Search tool calls returning evidence 1.

I could not verify a cited answer from the retrieved passages.

Direct results

- python-3.13.9-controlflow.txt · chunk 119 · 0.7490
- python-3.13.9-controlflow.txt · chunk 67 · 0.7090
- python-3.13.9-controlflow.txt · chunk 60 · 0.6966
- python-3.13.9-controlflow.txt · chunk 58 · 0.6959
- python-3.13.9-controlflow.txt · chunk 71 · 0.6935

## Q005 · When does the else clause of a for loop run?

- Direct search in 105.1 ms.
- Agent run in 4296.9 ms.
- Search tool calls returning evidence 1.

The `else` clause of a `for` loop runs **after the loop finishes its final iteration, provided that no `break` occurred** [python-3.13.9-controlflow.txt · chunk 17 (#145)].

The `else` clause is **not** executed if the loop was terminated by a `break` [python-3.13.9-controlflow.txt · chunk 17 (#145)].

In summary:
*   **Runs:** If the loop completes normally (i.e., iterates through all items without a `break`) [python-3.13.9-controlflow.txt · chunk 17 (#145)].
*   **Does not run:** If a `break` statement is encountered inside the loop [python-3.13.9-controlflow.txt · chunk 17 (#145)].

The `else` clause in a `for` loop is more similar to the `else` clause of a `try` statement (which runs when no exception occurs) than it is to the `else` clause of an `if` statement [python-3.13.9-controlflow.txt · chunk 21 (#149)].

Direct results

- python-3.13.9-controlflow.txt · chunk 20 · 0.8773
- python-3.13.9-controlflow.txt · chunk 21 · 0.8450
- python-3.13.9-controlflow.txt · chunk 17 · 0.8413
- python-3.13.9-controlflow.txt · chunk 18 · 0.8226
- python-3.13.9-introduction.txt · chunk 48 · 0.8124

