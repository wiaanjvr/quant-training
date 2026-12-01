# Modules, packages and environments

Tobias copied your month-end script to his laptop and it failed twice. First on line one:
`ModuleNotFoundError: No module named 'vh'`. The script was never the whole program; it leaned on other
files that stayed on your machine. Then, with those files copied across, it failed inside pandas, because
his laptop had a different pandas from yours. The script also leaned on software nobody had written down.

Both failures have the same cause: **code depends on things outside its own file**. This lesson is about
naming those things precisely.

## A module is a file; a package is a folder

Any file `fees.py` is a **module** called `fees`. A folder of modules that contains an `__init__.py` is a
**package**. The firm's shared code is laid out like this:

```text
vh/
  __init__.py      marks the folder as a package; runs first when the package is imported
  returns.py       the module vh.returns
  formatting.py    the module vh.formatting
```

There are three ways to bring its names into your file:

| You write | You then call | Notes |
|---|---|---|
| `import vh.returns` | `vh.returns.simple_return(100, 110)` | longest, and always clear about where a name came from |
| `from vh.returns import simple_return` | `simple_return(100, 110)` | shorter; the usual choice for a few names |
| `import vh.returns as rt` | `rt.simple_return(100, 110)` | an alias, for long names |

`from vh.returns import *` imports every name at once. Avoid it: nobody reading the file can tell where
anything came from. Inside a package, a module imports its neighbours the same way, by their full name:
`from vh.returns import simple_return`.

## Importing runs the file, once

The first `import` of a module runs that file from top to bottom and keeps the result. Later imports
anywhere in the program reuse it and run nothing. So whatever sits at the top level of a module happens to
everyone who imports it: a stray `print` there appears in every colleague's output.

Every module has a variable `__name__`. It holds the module's import name (`"vh.returns"`), except in the
one file that was run directly, where it is `"__main__"`. That is what this idiom tests:

```python
def simple_return(start_value, end_value):
    return (end_value - start_value) / start_value

if __name__ == "__main__":
    print(simple_return(100.0, 110.0))   # runs for `python returns.py`, skipped on import
```

A module also carries `__file__`, the path it was loaded from, and `dir(module)` lists the names it defines.

## Where Python looks

When Python meets `import vh`, it searches the folders in the list `sys.path`, **in order**, and takes the
first match. The list normally holds the folder of the script you ran, the standard library, and a folder
called `site-packages`. `ModuleNotFoundError` means that no folder on the list contains the name. It is a
statement about folders, not about your code, which is why the same script works on one machine and fails
on another.

Because the first match wins, a file of yours named `json.py` or `statistics.py` can hide the real one.
Never give a module the name of something you intend to import.

| Kind | Examples | Where it lives | How it arrives |
|---|---|---|---|
| standard library | `math`, `sys`, `csv`, `json`, `pathlib` | inside the Python installation | with Python itself |
| third-party | `numpy`, `pandas` | `site-packages` | installed separately, with `pip` |
| your own | `vh` | your project folder | you wrote it |

`sys.stdlib_module_names` is the set of standard-library names, if you ever need to ask which kind a
module is.

## Virtual environments

`pip install pandas` downloads a package into `site-packages`. A Python installation has one such folder,
holding one version of each package, so two projects that need different versions cannot share it. A
**virtual environment** is a folder containing its own `site-packages` and a pointer back to the Python it
was made from:

```text
python -m venv .venv            create it, once per project
source .venv/bin/activate       use it in this terminal (Windows: .venv\Scripts\activate)
pip install pandas              now installs into .venv only
```

Those are terminal commands, and the workstation cannot run them: it has no network and may not start
other programs. What your code can always do is ask which Python it is running in:

```python
import sys
sys.prefix        # the environment in use
sys.base_prefix   # the installation it was created from
sys.prefix != sys.base_prefix    # True inside a virtual environment
```

## Pinning what you depend on

`pip install pandas` means "the newest pandas today". Run on another day, it installs something else.
A **requirements file** removes the ambiguity by pinning exact versions:

```text
# requirements.txt
numpy==2.2.6
pandas==2.3.3
```

`pip install -r requirements.txt` installs exactly those, and `pip freeze` prints the pins for whatever is
installed now. A line that says `pandas`, or `pandas>=2.0`, is a wish, not a record. From inside Python you
can ask what is installed:

```python
from importlib.metadata import version, PackageNotFoundError

version("pandas")          # '2.3.3', as text
version("no-such-thing")   # raises PackageNotFoundError
```

The name you install is not always the name you import. The firm's package is installed as `vh-analytics`
and imported as `vh`, and you will meet the same split in public libraries.

## What a professional would add

A pin records what the code was **tested with**. It does not say that version is correct, and it does not
stay safe: old versions stop receiving security fixes. Pins are therefore moved forward on purpose, by
changing the number and re-running the tests, never by letting each machine pick for itself. And a file
that pins only the packages you import leaves *their* dependencies free to drift, which is why real projects
record the complete output of `pip freeze` or use a lock file. Reproducing an environment is not a
guarantee that a result is right. It is what makes it possible to check.
