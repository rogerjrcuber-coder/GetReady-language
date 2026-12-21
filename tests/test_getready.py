import io
import unittest
from contextlib import redirect_stdout

from getready import GetReadyError, run


class GetReadyTests(unittest.TestCase):
    def execute(self, source):
        output = io.StringIO()
        with redirect_stdout(output): env = run(source)
        return env, output.getvalue()

    def test_objects_arrays_and_members(self):
        env, output = self.execute('''
let user = { name: "Ada", jobs: ["code"] }
user.jobs.push("test")
user.name = "Grace"
print(user.name + ": " + user.jobs.length)
''')
        self.assertEqual(env.get("user"), {"name": "Grace", "jobs": ["code", "test"]})
        self.assertEqual(output, "Grace: 2\n")

    def test_function_loop_and_condition(self):
        env, output = self.execute('''
function double(value) {
    return value * 2
}
let total = 0
for number in range(4) {
    total = total + double(number)
}
if total == 12 {
    print("ready")
}
''')
        self.assertEqual(env.get("total"), 12)
        self.assertEqual(output, "ready\n")

    def test_indentation_has_no_meaning(self):
        env, _ = self.execute("if true {\nlet x = 1\n    let y = 2\n}\n")
        self.assertEqual(env.get("x"), 1)
        self.assertEqual(env.get("y"), 2)


if __name__ == "__main__": unittest.main()
