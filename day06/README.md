# Day 6: Light and dark themes

Day 6 adds light and dark appearances to the two-way ANOVA program. This
change was prompted by feedback that the helpful instructions were difficult
to read while using dark mode.

The `day06` folder is a complete, runnable snapshot of the application. It
includes the previous web and desktop features, including Excel import, so the
theme update can be run and tested on its own. The earlier `day04` folder is
left unchanged.

## What changed

### Desktop window

The desktop GUI has a button in its header:

- **Use dark theme** changes the window to a dark background with readable
  light text.
- **Use light theme** switches it back.

The theme colors apply to instructions, labels, input fields, buttons, the
measurement area, and the results table. The desktop window starts in light
mode each time it opens; use the button to switch themes during that session.

### Web app

The web page starts with the computer's light or dark preference. The **Dark
mode** button switches between the themes. The selection is saved in that
browser, so it remains selected after refreshing the page or submitting data.
The theme covers instructions, input fields, upload controls, result tables,
and validation messages.

## Files in this folder

| File or folder | Purpose |
|---|---|
| `app.py` | Flask web application, manual entry, Excel upload, and ANOVA results. |
| `templates/index.html` | Web page, including its light/dark theme styles and toggle. |
| `two_way_anova_gui.py` | Desktop interface and its theme switch. |
| `two_way_anova.py` | Shared ANOVA calculations and command-line program. |
| `excel_import.py` | Excel workbook reader shared by the web and desktop apps. |
| `Mock anova data/` | Sample Excel workbook for trying the upload feature. |
| `tests/` | Web app and ANOVA calculation tests. |
| `requirements.txt` | Python packages needed to run the programs. |

## Set up the program

Open a terminal in the repository folder, then enter the Day 6 folder:

```text
cd day06
```

Install the requirements:

```text
python -m pip install -r requirements.txt
```

On Windows, use `py` instead of `python` if that is how Python is launched on
your computer. On macOS, use `python3` if `python` is not available.

## Run the web app

From inside `day06`, run:

```text
python app.py
```

Open <http://127.0.0.1:5000> in a browser. Use the **Dark mode** button in the
top-right to switch the page theme. Press **Ctrl+C** in the terminal to stop
the server.

You can enter measurements manually or upload an `.xlsx` workbook. For Excel
imports, put one group-treatment combination on each row and replicate values
in columns such as `Measurement 1` and `Measurement 2`. The app reads the first
worksheet. The included workbook in `Mock anova data/` is an example.

## Run the desktop GUI

From inside `day06`, run:

```text
python two_way_anova_gui.py
```

The **Use dark theme** button is in the top-right of the window. It changes to
**Use light theme** while dark mode is active.

## Run the tests

From inside `day06`, run:

```text
python -m unittest discover -s tests
```

The web tests check the home page, manual analysis form, Excel upload, and
validation messages. The calculation tests compare the ANOVA results with
values worked out independently and check how incomplete data is handled.

## How the theme choices work

The web app checks the browser's system color preference the first time it is
opened. Choosing a theme with the button overrides that preference and saves
the choice in browser storage. Clearing that browser's saved site data removes
the override.

The desktop GUI starts in light mode and applies a consistent color palette
across the window. Its theme button switches between light and dark mode for
the current run; closing and reopening the GUI starts it in light mode again.
