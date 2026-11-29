# Provisional agent comparison — scripted provider

Searches used the live index. The script selects exact excerpts with a question-specific rubric; no LLM generated these responses.

## Q001: How do I create a virtual environment?

Direct first result: `python-3.13.9-interactive.txt` · chunk 5.

Tool calls: 2. Citation validated: True.

Retrieved excerpt:

"--version" option). For instance,
executing the command with "python3.12" will install version 3.12.

To create a virtual environment, decide upon a directory where you
want to place it, and run the "venv" module as a script with the
directory path:

   python -m venv tutorial-env

This will create the "tutorial-env" directory if it doesn’t exist, and
also create directories inside it containing a copy of the Python
interpreter and

[python-3.13.9-venv.txt · chunk 4 (#779)]

## Q003: Why do two calls to my function share the same default list?

Direct first result: `python-3.13.9-controlflow.txt` · chunk 119.

Tool calls: 2. Citation validated: True.

Retrieved excerpt:

UTF-8, or even plain
  ASCII work best in any case.

* Likewise, don’t use non-ASCII characters in identifiers if there is
  only the slightest chance people speaking a different language will
  read or maintain the code.

-[ Footnotes ]-

[1] Actually, *call by object reference* would be a better
    description, since if a mutable object is passed, the caller will
    see any changes the callee makes to it (items inserted into a
    list).

[python-3.13.9-controlflow.txt · chunk 119 (#247)]

## Q009: Why does adding 0.1 three times differ from 0.3?

Direct first result: `python-3.13.9-floatingpoint.txt` · chunk 13.

Tool calls: 1. Citation validated: True.

Retrieved excerpt:

sense, an illusion:
you’re simply rounding the *display* of the true machine value.

One illusion may beget another.  For example, since 0.1 is not exactly
1/10, summing three values of 0.1 may not yield exactly 0.3, either:

   >>> 0.1 + 0.1 + 0.1 == 0.3
   False

Also, since the 0.1 cannot get any closer to the exact value of 1/10
and 0.3 cannot get any closer to the exact value

[python-3.13.9-floatingpoint.txt · chunk 12 (#416)]

## Q013: How do I chain a new exception to the original error?

Direct first result: `python-3.13.9-classes.txt` · chunk 54.

Tool calls: 2. Citation validated: True.

Retrieved excerpt:

is often the case in concurrency
frameworks, when several tasks may have failed in parallel, but there
are also other use cases where it is desirable to continue execution
and collect multiple errors rather than raise the first exception.

The builtin "ExceptionGroup" wraps a list of exception instances so
that they can be raised together. It is an exception itself, so it can
be caught like any other exception.

   >>> def f():
   ...     excs = [OSError('error

[python-3.13.9-errors.txt · chunk 51 (#382)]

## Q018: What does yield do inside a function?

Direct first result: `python-3.13.9-controlflow.txt` · chunk 12.

Tool calls: 2. Citation validated: True.

Retrieved excerpt:

for creating iterators.
They are written like regular functions but use the "yield" statement
whenever they want to return data.  Each time "next()" is called on
it, the generator resumes where it left off (it remembers all the data
values and which statement was last executed).  An example shows that
generators can be trivially easy to create:

   def reverse(data):
       for index in range(len(data)-1, -1, -1):
           yield

[python-3.13.9-classes.txt · chunk 90 (#120)]

## Control: What is the Wi-Fi password at the campus library?

Direct first result: `python-3.13.9-datastructures.txt` · chunk 57.

Tool calls: 1. Citation validated: False.

I could not verify a cited answer from the retrieved passages.
