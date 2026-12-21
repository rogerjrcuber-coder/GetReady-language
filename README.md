# GetReady

GetReady is a small, approachable programming language with JavaScript-like
containers and brace-delimited blocks. Indentation is only for readability.

```getready
let person = { name: "Riley", tasks: [] }
person.tasks.push("learn GetReady")

if person.tasks.length > 0 {
    print(person.name + " is ready!")
}
```

## Run a program

GetReady currently needs Python 3.10 or later.

```powershell
python getready.py examples\hello.gr
```

Run the test suite with:

```powershell
python -m unittest discover -s tests
```

## Visual Studio Code

The repository includes a VS Code language extension in
[`vscode-getready`](vscode-getready). It gives `.gr` files syntax highlighting,
brace matching, auto-closing pairs, and snippets. Open that folder in VS Code
and press `F5` to try it in an Extension Development Host window. From the
repository root, `Ctrl+Shift+B` runs the current GetReady file.

## v0.1 language guide

### Values and containers

```getready
let title = "Get ready"
let complete = true
let steps = ["plan", "build"]
let user = { name: "Riley", level: 1 }

steps.push("share")
print(steps.length)    # 3
print(user.name)       # Riley
user.level = 2
```

Arrays use zero-based indexes: `steps[0]`. Objects support dot access for
simple keys and bracket access for any key: `user["name"]`.

### Control flow and functions

Blocks use braces, as in JavaScript. Whitespace and indentation do not change
what the program means. Put statements on separate lines or separate them with
semicolons.

```getready
function greeting(name) {
    return "Hello, " + name
}

for step in steps {
    print(greeting(step))
}

if steps.length >= 3 {
    print("ready")
} else {
    print("not ready")
}
```

Supported statements are `let`, assignment, `if`/`else`, `while`, `for`,
`function`, `return`, `break`, and expression statements. The standard built-ins
are `print`, `len`, `range`, `type`, and `input`.

This is an early interpreter intended as a clear foundation for expanding the
language.
