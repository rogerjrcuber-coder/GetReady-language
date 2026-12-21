#!/usr/bin/env python3
"""The reference interpreter for the GetReady language (v0.1)."""
from __future__ import annotations

import sys
from dataclasses import dataclass


class GetReadyError(Exception):
    pass


@dataclass
class Token:
    kind: str
    value: object
    line: int
    column: int


KEYWORDS = {"let", "if", "else", "while", "for", "in", "function", "return",
            "break", "true", "false", "null", "and", "or", "not"}


def lex(source: str) -> list[Token]:
    tokens, indent_stack = [], [0]
    lines = source.splitlines()
    for line_no, raw in enumerate(lines, 1):
        content = raw.split("#", 1)[0].rstrip()
        if not content.strip():
            continue
        spaces = len(content) - len(content.lstrip(" "))
        if "\t" in content[:len(raw) - len(raw.lstrip())]:
            raise GetReadyError(f"line {line_no}: use spaces, not tabs, for indentation")
        if spaces > indent_stack[-1]:
            indent_stack.append(spaces); tokens.append(Token("INDENT", None, line_no, 1))
        while spaces < indent_stack[-1]:
            indent_stack.pop(); tokens.append(Token("DEDENT", None, line_no, 1))
        if spaces != indent_stack[-1]:
            raise GetReadyError(f"line {line_no}: indentation does not match an outer block")
        i = spaces
        while i < len(content):
            char = content[i]
            if char.isspace(): i += 1; continue
            if char in "'\"":
                quote, start, value = char, i, ""; i += 1
                while i < len(content) and content[i] != quote:
                    if content[i] == "\\" and i + 1 < len(content):
                        escapes = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", '"': '"', "'": "'"}
                        i += 1; value += escapes.get(content[i], content[i]); i += 1
                    else: value += content[i]; i += 1
                if i == len(content): raise GetReadyError(f"line {line_no}: unclosed string")
                tokens.append(Token("STRING", value, line_no, start + 1)); i += 1; continue
            if char.isdigit():
                start = i
                while i < len(content) and (content[i].isdigit() or content[i] == "."): i += 1
                text = content[start:i]
                if text.count(".") > 1: raise GetReadyError(f"line {line_no}: invalid number {text}")
                tokens.append(Token("NUMBER", float(text) if "." in text else int(text), line_no, start + 1)); continue
            if char.isalpha() or char == "_":
                start = i
                while i < len(content) and (content[i].isalnum() or content[i] == "_"): i += 1
                word = content[start:i]
                tokens.append(Token(word.upper() if word in KEYWORDS else "NAME", word, line_no, start + 1)); continue
            pair = content[i:i+2]
            if pair in {"==", "!=", "<=", ">=", "//"}:
                tokens.append(Token(pair, pair, line_no, i + 1)); i += 2; continue
            if char in "+-*/%=<>():,.[ ]{}":
                if char != " ": tokens.append(Token(char, char, line_no, i + 1))
                i += 1; continue
            raise GetReadyError(f"line {line_no}: unexpected character {char!r}")
        tokens.append(Token("NEWLINE", None, line_no, len(content) + 1))
    while len(indent_stack) > 1:
        indent_stack.pop(); tokens.append(Token("DEDENT", None, len(lines) + 1, 1))
    tokens.append(Token("EOF", None, len(lines) + 1, 1))
    return tokens


class Parser:
    def __init__(self, tokens): self.tokens, self.at = tokens, 0
    def peek(self, *kinds): return self.tokens[self.at].kind in kinds
    def take(self, kind=None):
        token = self.tokens[self.at]
        if kind and token.kind != kind: self.fail(f"expected {kind}, got {token.kind}")
        self.at += 1; return token
    def fail(self, message):
        t = self.tokens[self.at]; raise GetReadyError(f"line {t.line}, column {t.column}: {message}")
    def optional_newlines(self):
        while self.peek("NEWLINE"): self.take()
    def parse(self):
        body = []; self.optional_newlines()
        while not self.peek("EOF"): body.append(self.statement()); self.optional_newlines()
        return ("block", body)
    def suite(self):
        self.take(":"); self.take("NEWLINE"); self.take("INDENT"); self.optional_newlines()
        body = []
        while not self.peek("DEDENT", "EOF"): body.append(self.statement()); self.optional_newlines()
        self.take("DEDENT"); return ("block", body)
    def statement(self):
        if self.peek("LET"):
            self.take(); name = self.take("NAME").value; self.take("="); value = self.expression(); self.take("NEWLINE"); return ("let", name, value)
        if self.peek("IF"):
            self.take(); condition = self.expression(); yes = self.suite(); no = None
            if self.peek("ELSE"): self.take(); no = self.suite()
            return ("if", condition, yes, no)
        if self.peek("WHILE"):
            self.take(); condition = self.expression(); return ("while", condition, self.suite())
        if self.peek("FOR"):
            self.take(); name = self.take("NAME").value; self.take("IN"); iterable = self.expression(); return ("for", name, iterable, self.suite())
        if self.peek("FUNCTION"):
            self.take(); name = self.take("NAME").value; self.take("("); args = []
            if not self.peek(")"):
                args.append(self.take("NAME").value)
                while self.peek(","): self.take(); args.append(self.take("NAME").value)
            self.take(")"); return ("function", name, args, self.suite())
        if self.peek("RETURN"):
            self.take(); value = None if self.peek("NEWLINE") else self.expression(); self.take("NEWLINE"); return ("return", value)
        if self.peek("BREAK"): self.take(); self.take("NEWLINE"); return ("break",)
        left = self.expression()
        if self.peek("="):
            self.take(); right = self.expression(); self.take("NEWLINE"); return ("assign", left, right)
        self.take("NEWLINE"); return ("expression", left)
    def expression(self, minimum=0):
        left = self.unary()
        powers = {"OR": 1, "AND": 2, "==": 3, "!=": 3, "<": 4, "<=": 4, ">": 4, ">=": 4, "+": 5, "-": 5, "*": 6, "/": 6, "//": 6, "%": 6}
        while self.tokens[self.at].kind in powers and powers[self.tokens[self.at].kind] >= minimum:
            op = self.take().kind; prec = powers[op]; right = self.expression(prec + 1); left = ("binary", op, left, right)
        return left
    def unary(self):
        if self.peek("-", "NOT"): return ("unary", self.take().kind, self.unary())
        return self.postfix()
    def postfix(self):
        value = self.primary()
        while True:
            if self.peek("("):
                self.take(); args = []
                if not self.peek(")"):
                    args.append(self.expression())
                    while self.peek(","): self.take(); args.append(self.expression())
                self.take(")"); value = ("call", value, args)
            elif self.peek("["):
                self.take(); key = self.expression(); self.take("]"); value = ("index", value, key)
            elif self.peek("."):
                self.take(); value = ("member", value, self.take("NAME").value)
            else: return value
    def primary(self):
        if self.peek("NUMBER", "STRING"): t = self.take(); return ("literal", t.value)
        if self.peek("TRUE", "FALSE", "NULL"): return ("literal", {"TRUE": True, "FALSE": False, "NULL": None}[self.take().kind])
        if self.peek("NAME"): return ("name", self.take().value)
        if self.peek("("):
            self.take(); value = self.expression(); self.take(")"); return value
        if self.peek("["):
            self.take(); values = []
            if not self.peek("]"):
                values.append(self.expression())
                while self.peek(","): self.take(); values.append(self.expression())
            self.take("]"); return ("array", values)
        if self.peek("{"):
            self.take(); pairs = []
            if not self.peek("}"):
                while True:
                    key = self.take("NAME").value if self.peek("NAME") else self.take("STRING").value
                    self.take(":"); pairs.append((key, self.expression()))
                    if not self.peek(","): break
                    self.take()
            self.take("}"); return ("object", pairs)
        self.fail("expected a value")


class ReturnSignal(Exception):
    def __init__(self, value): self.value = value
class BreakSignal(Exception): pass


class Environment:
    def __init__(self, parent=None): self.values, self.parent = {}, parent
    def get(self, name):
        if name in self.values: return self.values[name]
        if self.parent: return self.parent.get(name)
        raise GetReadyError(f"unknown name: {name}")
    def set(self, name, value): self.values[name] = value
    def assign(self, name, value):
        if name in self.values or not self.parent: self.values[name] = value
        else: self.parent.assign(name, value)


class Function:
    def __init__(self, args, body, closure): self.args, self.body, self.closure = args, body, closure
    def __call__(self, *values):
        if len(values) != len(self.args): raise GetReadyError(f"expected {len(self.args)} arguments, got {len(values)}")
        env = Environment(self.closure)
        for name, value in zip(self.args, values): env.set(name, value)
        try: execute(self.body, env)
        except ReturnSignal as result: return result.value
        return None


def truth(value): return bool(value)
def stringify(value):
    if value is True: return "true"
    if value is False: return "false"
    if value is None: return "null"
    return str(value)

def add(left, right):
    """Join text naturally, while retaining ordinary numeric addition."""
    if isinstance(left, str) or isinstance(right, str):
        return stringify(left) + stringify(right)
    return left + right

def member(value, key):
    if isinstance(value, dict):
        if key not in value: raise GetReadyError(f"object has no key '{key}'")
        return value[key]
    if isinstance(value, list):
        if key == "length": return len(value)
        if key == "push": return lambda item: value.append(item) or len(value)
        if key == "pop": return value.pop
    if isinstance(value, str) and key == "length": return len(value)
    raise GetReadyError(f"cannot read .{key} from {type(value).__name__}")

def evaluate(node, env):
    kind = node[0]
    if kind == "literal": return node[1]
    if kind == "name": return env.get(node[1])
    if kind == "array": return [evaluate(x, env) for x in node[1]]
    if kind == "object": return {key: evaluate(value, env) for key, value in node[1]}
    if kind == "member": return member(evaluate(node[1], env), node[2])
    if kind == "index": return evaluate(node[1], env)[evaluate(node[2], env)]
    if kind == "call":
        fn = evaluate(node[1], env)
        if not callable(fn): raise GetReadyError("only functions can be called")
        return fn(*[evaluate(x, env) for x in node[2]])
    if kind == "unary":
        value = evaluate(node[2], env); return -value if node[1] == "-" else not truth(value)
    if kind == "binary":
        op = node[1]; left = evaluate(node[2], env)
        if op == "AND": return evaluate(node[3], env) if truth(left) else left
        if op == "OR": return left if truth(left) else evaluate(node[3], env)
        right = evaluate(node[3], env)
        return {"+": lambda: add(left, right), "-": lambda: left - right, "*": lambda: left * right,
                "/": lambda: left / right, "//": lambda: left // right, "%": lambda: left % right,
                "==": lambda: left == right, "!=": lambda: left != right, "<": lambda: left < right,
                "<=": lambda: left <= right, ">": lambda: left > right, ">=": lambda: left >= right}[op]()
    raise GetReadyError(f"cannot evaluate {kind}")


def assign(target, value, env):
    if target[0] == "name": env.assign(target[1], value)
    elif target[0] == "member": evaluate(target[1], env)[target[2]] = value
    elif target[0] == "index": evaluate(target[1], env)[evaluate(target[2], env)] = value
    else: raise GetReadyError("left side of assignment must be a name, object key, or array index")

def execute(node, env):
    kind = node[0]
    if kind == "block":
        for statement in node[1]: execute(statement, env)
    elif kind == "let": env.set(node[1], evaluate(node[2], env))
    elif kind == "assign": assign(node[1], evaluate(node[2], env), env)
    elif kind == "expression": evaluate(node[1], env)
    elif kind == "if": execute(node[2], env) if truth(evaluate(node[1], env)) else (execute(node[3], env) if node[3] else None)
    elif kind == "while":
        while truth(evaluate(node[1], env)):
            try: execute(node[2], env)
            except BreakSignal: break
    elif kind == "for":
        for value in evaluate(node[2], env):
            env.set(node[1], value)
            try: execute(node[3], env)
            except BreakSignal: break
    elif kind == "function": env.set(node[1], Function(node[2], node[3], env))
    elif kind == "return": raise ReturnSignal(evaluate(node[1], env) if node[1] else None)
    elif kind == "break": raise BreakSignal()


def default_environment():
    return Environment(None)

def run(source: str, env=None):
    env = env or default_environment()
    env.values.update({"print": lambda *values: print(*map(stringify, values)), "len": len,
                       "range": lambda *args: list(range(*args)), "type": lambda value: type(value).__name__,
                       "input": input})
    execute(Parser(lex(source)).parse(), env)
    return env

def main():
    if len(sys.argv) != 2:
        print("usage: python getready.py <program.gr>", file=sys.stderr); return 2
    try:
        with open(sys.argv[1], encoding="utf-8") as file: run(file.read())
    except (OSError, GetReadyError, TypeError, ValueError, IndexError, KeyError) as error:
        print(f"GetReady error: {error}", file=sys.stderr); return 1
    return 0

if __name__ == "__main__": sys.exit(main())
