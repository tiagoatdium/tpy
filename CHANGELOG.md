# Changelog

## 0.1.1

- Worksheets open beside the code. In a narrow window they still open in a tab.
- File names in worksheets are highlighted, and a click opens the file. If needed, it starts the worksheet or offers to create the program.
- tpy asks for the language the first time it starts.
- Ctrl + mouse wheel changes the text size of the panel under the mouse only. Ctrl+= and Ctrl+- change every panel.
- About has its own button, with a link to the project on GitHub.
- The file explorer grows with the window until you drag its divider.
- Fixed: Stop was ignored if clicked while the program was starting.
- Fixed: the horizontal scrollbar could flicker and slow down the editor when the last visible line was long.

## 0.1.0

First public release.

- Single-file Python editor with a file explorer, a console and an interactive interpreter.
- Step-by-step execution, variables as a table or as boxes and arrows, a function call tree and line counts.
- pytest integration, with readable results and links to the lines that failed.
- Introductory programming course in Portuguese, with 28 worksheets, hints and solutions.
- Interface in English, Portuguese, Spanish, French and German, with light and dark themes.
- Automated tests pass on Linux and Windows. Used by hand on Linux only. macOS has not been tested yet.
