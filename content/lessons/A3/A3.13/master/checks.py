import csv
import hashlib
import json
import platform
from importlib import metadata
from pathlib import Path

import numpy as np
from qcheck import CheckFailed, check, expect, short

PARAMS = {
    "weights": {"ALD": 0.30, "NGB": 0.25, "FEL": 0.25, "KSC": 0.20},
    "start": "2025-09-30",
    "end": "2026-09-30",
    "n_paths": 2000,
    "days": 252,
    "seed": 20260930,
}
OTHER = {
    "weights": {"MDO": 0.5, "STC": 0.3, "BRE": 0.2},
    "start": "2025-12-31",
    "end": "2026-09-30",
    "n_paths": 750,
    "days": 126,
    "seed": 7,
}
FILES = ["manifest.json", "outcomes.csv", "outcomes.png"]
PNG = b"\x89PNG\r\n\x1a\n"


# ---- an independent reference -------------------------------------------------------------------------


def fingerprint(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def expected_outcomes(prices_path, params):
    """The 5th, 50th and 95th percentiles, from the csv module, plain arithmetic and index draws."""
    weights = params["weights"]
    table = {}
    with open(prices_path, encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["ticker"] in weights and params["start"] <= row["date"] <= params["end"]:
                table.setdefault(row["date"], {})[row["ticker"]] = float(row["close"])
    dates = sorted(table)
    daily = np.array(
        [sum(w * (table[b][t] / table[a][t] - 1) for t, w in weights.items()) for a, b in zip(dates, dates[1:])]
    )
    positions = np.random.default_rng(params["seed"]).integers(0, len(daily), size=(params["n_paths"], params["days"]))
    outcomes = np.prod(1 + daily[positions], axis=1) - 1
    return np.percentile(outcomes, [5, 50, 95])


def environment():
    versions = {name: metadata.version(name) for name in ["matplotlib", "numpy", "pandas"]}
    versions["python"] = platform.python_version()
    return versions


def record(s, prices_path, params, folder, what=None):
    what = what or f'record_run("{prices_path}", params, "{folder}")'
    manifest = s.call("record_run", prices_path, params, folder)
    expect.true(isinstance(manifest, dict), f"`{what}` should return the manifest as a dict, but it returned {short(manifest)}.")
    for name in FILES:
        expect.true((Path(folder) / name).exists(), f"`{what}` did not write `{folder}/{name}`.")
    return manifest


def read_manifest(folder):
    text = (Path(folder) / "manifest.json").read_text(encoding="utf-8")
    try:
        return json.loads(text)
    except json.JSONDecodeError as error:
        raise CheckFailed(f"`{folder}/manifest.json` is not valid JSON ({error.msg}).") from None


def read_outcomes(folder):
    with open(Path(folder) / "outcomes.csv", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        expect.true(
            reader.fieldnames == ["percentile", "one_year_return"],
            f"`{folder}/outcomes.csv` should have the columns percentile and one_year_return, and no index column; "
            f"its header is {reader.fieldnames}.",
        )
        rows = list(reader)
    return [(float(row["percentile"]), float(row["one_year_return"])) for row in rows]


def check_outcomes(folder, prices_path, params):
    rows = read_outcomes(folder)
    expect.equal([p for p, _ in rows], [5.0, 50.0, 95.0], what=f"the percentile column of {folder}/outcomes.csv")
    for (percentile, value), wanted in zip(rows, expected_outcomes(prices_path, params)):
        expect.close(value, float(wanted), tol=6e-7, what=f"the {percentile:.0f}th percentile in {folder}/outcomes.csv")
        expect.true(
            round(value, 6) == value,
            f"The {percentile:.0f}th percentile in {folder}/outcomes.csv is written as {value!r}: round it to six places.",
        )


def archive_copy():
    """Last quarter's file: the price history as it stood on 30 September 2026."""
    Path("archive").mkdir(exist_ok=True)
    lines = Path("prices.csv").read_text(encoding="utf-8").splitlines(keepends=True)
    kept = [lines[0]] + [line for line in lines[1:] if line[:10] <= "2026-09-30"]
    Path("archive/prices_2026-09-30.csv").write_text("".join(kept), encoding="utf-8")
    return "archive/prices_2026-09-30.csv"


def refused(s, manifest_path, prices_path, folder, what):
    error = expect.raises(ValueError, s.fn("reproduce"), manifest_path, prices_path, folder, what=what)
    expect.true(
        not Path(folder).exists() or not any(Path(folder).iterdir()),
        f"`{what}` raised, as it should, but it had already written into `{folder}`. Check the input before "
        "anything is run or written.",
    )
    return str(error)


# ---- checks ------------------------------------------------------------------------------------------


@check(
    "record_run creates the folder, writes the three files, and returns the manifest it wrote",
    concept="se.reproducibility",
    feedback="Create `output_dir` (`Path(output_dir).mkdir(parents=True, exist_ok=True)`), write "
    "outcomes.csv and outcomes.png, then manifest.json last, since it holds the outputs' fingerprints, and "
    "return the same dict that went into the file, with exactly the four keys. Fingerprints are of bytes: "
    "read files with `open(path, \"rb\")`, which also works for the PNG.",
)
def writes_three_files(s):
    manifest = record(s, "prices.csv", PARAMS, "check_run/q3")
    expect.true(manifest == read_manifest("check_run/q3"), "`record_run` returned a dict that differs from what it wrote to manifest.json.")
    expect.equal(sorted(manifest), ["inputs", "outputs", "parameters", "versions"], what="the keys of the manifest")


@check(
    "outcomes.csv holds the 5th, 50th and 95th percentiles of the committee's recipe",
    category="numerical",
    concept="ds.numpy_random",
    feedback="Daily returns of the daily-rebalanced portfolio between `start` and `end` (the first date has no "
    "return), then the recipe from the bootstrap: `np.random.default_rng(seed)`, one draw of shape "
    "`(n_paths, days)`, each row compounded. Percentiles by linear interpolation, `np.percentile`'s default. "
    "Write `index=False`.",
)
def outcome_values(s):
    record(s, "prices.csv", PARAMS, "check_values")
    check_outcomes("check_values", "prices.csv", PARAMS)


@check(
    "The manifest records the input's fingerprint, the parameters exactly, and the versions in use",
    concept="py.modules",
    feedback="`inputs` maps `prices` to the SHA-256 of the file's bytes. `parameters` is the dict you were "
    "given, unchanged. `versions` holds `python` (`platform.python_version()`) and `numpy`, `pandas` and "
    "`matplotlib` (`importlib.metadata.version`), as text.",
)
def manifest_contents(s):
    record(s, "prices.csv", PARAMS, "check_manifest")
    manifest = read_manifest("check_manifest")
    expect.equal(manifest.get("inputs"), {"prices": fingerprint("prices.csv")}, what='manifest["inputs"]')
    expect.equal(manifest.get("parameters"), PARAMS, what='manifest["parameters"]')
    expect.equal(manifest.get("versions"), environment(), what='manifest["versions"]')


@check(
    "The manifest fingerprints both outputs, and the chart is a PNG image",
    concept="ds.matplotlib_basics",
    feedback="`outputs` maps `outcomes.csv` and `outcomes.png` to the SHA-256 of the files as written, so "
    "fingerprint them after saving. Save the figure with `fig.savefig(path)` to a name ending in `.png`.",
)
def manifest_outputs(s):
    record(s, "prices.csv", PARAMS, "check_outputs")
    manifest = read_manifest("check_outputs")
    expect.equal(
        manifest.get("outputs"),
        {name: fingerprint(Path("check_outputs") / name) for name in ["outcomes.csv", "outcomes.png"]},
        what='manifest["outputs"]',
    )
    expect.true(
        Path("check_outputs/outcomes.png").read_bytes()[:8] == PNG,
        "`outcomes.png` is not a PNG image. Let `savefig` choose the format from the extension.",
    )


@check(
    "Two runs with the same input and parameters write byte-identical files, and leave no figure open",
    category="edge",
    concept="se.reproducibility",
    feedback="If a file differs between two runs, something in it changes: a timestamp, a set or dict written "
    "in an unstable order (`json.dump(..., sort_keys=True)`), or a chart drawn on the previous run's figure. "
    "pyplot's current figure is hidden state, like a kernel's: create the figure with `plt.subplots()` and "
    "`plt.close(fig)` after saving.",
)
def byte_identical(s):
    import matplotlib.pyplot as plt

    plt.close("all")
    record(s, "prices.csv", PARAMS, "check_twice/first")
    record(s, "prices.csv", PARAMS, "check_twice/second")
    for name in FILES:
        expect.true(
            Path("check_twice/first", name).read_bytes() == Path("check_twice/second", name).read_bytes(),
            f"`{name}` differs between two identical runs.",
        )
    expect.true(not plt.get_fignums(), f"`record_run` left {len(plt.get_fignums())} figure(s) open.")


@check(
    "reproduce reruns a recorded analysis exactly and reports no differences",
    concept="se.reproducibility",
    feedback="Read the manifest, check the input, then run the analysis with the parameters the manifest "
    "recorded, not with defaults or globals, into the new folder, and return the list of differences: "
    "empty when nothing differs. If outcomes.csv differs, compare the parameters as they come back from the "
    "manifest with the originals: JSON with sorted keys returns the weights in another order, adding the "
    "same numbers in another order can change the last binary digit, and a CSV of unrounded floats records "
    "every digit. That is why the specification rounds to six places. If outcomes.png differs, the chart "
    "was probably drawn on a figure an earlier run left open.",
)
def reproduces(s):
    record(s, "prices.csv", PARAMS, "check_record")
    differences = s.call("reproduce", "check_record/manifest.json", "prices.csv", "check_again")
    expect.equal(differences, [], what='reproduce("check_record/manifest.json", "prices.csv", "check_again")')
    expect.true(
        Path("check_again/outcomes.csv").read_bytes() == Path("check_record/outcomes.csv").read_bytes(),
        "The reproduction's outcomes.csv differs from the recorded one.",
    )


@check(
    "reproduce refuses a changed input with a ValueError naming the file and both fingerprints, and writes nothing",
    category="edge",
    concept="se.reproducibility",
    feedback="Compare the fingerprint of the file you are given with the one in the manifest before running "
    "or writing anything. A rerun on different data is a different analysis, and an output folder that "
    "looks like a reproduction is worse than none.",
)
def refuses_changed_input(s):
    record(s, "prices.csv", PARAMS, "check_pinned")
    lines = Path("prices.csv").read_text(encoding="utf-8").splitlines(keepends=True)
    date, ticker, close, volume = lines[-1].rstrip("\n").split(",")
    lines[-1] = f"{date},{ticker},{float(close) + 0.01:.2f},{volume}\n"  # one price corrected by a cent
    changed = lines
    Path("prices_corrected.csv").write_text("".join(changed), encoding="utf-8")
    what = 'reproduce("check_pinned/manifest.json", "prices_corrected.csv", "check_refused")'
    message = refused(s, "check_pinned/manifest.json", "prices_corrected.csv", "check_refused", what)
    expect.true("prices_corrected.csv" in message, f"The error message should name the file; it is {message!r}.")
    expect.true(
        fingerprint("prices.csv") in message and fingerprint("prices_corrected.csv") in message,
        f"The error message should give the recorded and the actual fingerprints; it is {message!r}.",
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.venv",
    feedback="A hidden case reproduces a run whose manifest records a different numpy version and a "
    "different fingerprint for outcomes.csv, as a run on another machine would. The reproduction still "
    "runs and writes its outputs, and returns one line for each difference, naming the library or the "
    "file, so that the person reading it knows which environment to rebuild.",
)
def reports_differences(s):
    record(s, "prices.csv", PARAMS, "hidden_laptop")
    manifest = read_manifest("hidden_laptop")
    manifest["versions"]["numpy"] = "1.26.4"
    manifest["outputs"]["outcomes.csv"] = "0" * 64
    Path("hidden_laptop/manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
    differences = s.call("reproduce", "hidden_laptop/manifest.json", "prices.csv", "hidden_rerun")
    expect.true(isinstance(differences, list) and all(isinstance(line, str) for line in differences), "reproduce should return a list of text lines.")
    expect.equal(len(differences), 2, what="the number of differences reported")
    expect.true(any("numpy" in line for line in differences), "No difference names numpy.")
    expect.true(any("outcomes.csv" in line for line in differences), "No difference names outcomes.csv.")
    expect.true(not any("pandas" in line or "outcomes.png" in line for line in differences), "A difference was reported that does not exist.")
    check_outcomes("hidden_rerun", "prices.csv", PARAMS)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="se.reproducibility",
    feedback="A hidden case records a run on last quarter's archived file, with other weights, window, seed, "
    "number of paths and days, and reproduces it from the manifest alone: everything the run needs must "
    "come from the manifest. It also offers the same file re-saved with Windows line endings, which reads "
    "as the same table but is not the same bytes, and must be refused.",
)
def recorded_parameters(s):
    archived = archive_copy()
    record(s, archived, OTHER, "hidden_q3", what="record_run(...)")
    check_outcomes("hidden_q3", archived, OTHER)
    differences = s.call("reproduce", "hidden_q3/manifest.json", archived, "hidden_q3_again")
    expect.equal(differences, [], what="reproduce(...)")
    check_outcomes("hidden_q3_again", archived, OTHER)
    Path("archive/prices_windows.csv").write_bytes(Path(archived).read_bytes().replace(b"\n", b"\r\n"))
    refused(s, "hidden_q3/manifest.json", "archive/prices_windows.csv", "hidden_windows", "reproduce(...)")
