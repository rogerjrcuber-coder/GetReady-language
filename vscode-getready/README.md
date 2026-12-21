# GetReady Language Support for VS Code

This extension provides GetReady (`.gr`) syntax highlighting, brace matching,
auto-closing pairs, comments, indentation assistance, and snippets.

## Use it while developing this repository

1. Open the repository in Visual Studio Code.
2. Open the `vscode-getready` folder in a separate VS Code window.
3. Press `F5`. VS Code opens an **Extension Development Host** window.
4. In that new window, open any `.gr` file. Its language mode should show
   **GetReady** in the lower-right corner.

No build step is needed: this extension is declarative and has no dependencies.

## Run a GetReady file

From the repository root, open a `.gr` program and use **Terminal: Run Task** →
**Run GetReady file** (or press `Ctrl+Shift+B`). It invokes the included
`getready.py` interpreter.

## Snippets

Type `function`, `if`, `for`, or `object`, then choose the GetReady snippet.

## Later: publish it

When you create a Visual Studio Marketplace publisher named `rogerjrcuber`, you
can package and publish this folder with the official `@vscode/vsce` tool.
