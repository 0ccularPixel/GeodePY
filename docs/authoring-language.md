# 2. Authoring language

## 2.1 Compilation model

GeodePy parses the source into Python's AST. It does not execute the mod source as a normal Python program. DSL calls such as geodepy.log are compile-time declarations. They raise an error if called directly outside the compiler.

Python syntax that parses successfully is not automatically supported by the native backend.

## 2.2 Supported imports

~~~python
import geodepy
import geodepy.node_ids as node_ids
from geodepy import node_ids
~~~

Other Python imports are rejected. Importing a Python package does not make its runtime available in native C++.

## 2.3 Module metadata

~~~python
geodepy.name = "Example"
geodepy.id = "author.example"
geodepy.desc = "An example mod."
geodepy.version = "v1.0.0"
geodepy.developer = "Author"
geodepy.developers = ["Author", "Contributor"]
geodepy.geode = "6.1.0"
geodepy.gd = {"win": "2.2091", "android": "2.2091"}
geodepy.repository = "https://github.com/author/example"
geodepy.tags = ["utility", "enhancement"]
geodepy.early_load = False
~~~

Metadata is merged into mod.json. Unassigned manifest fields are preserved. Structured values must be literal lists, tuples or dictionaries.

## 2.4 Scalar values

| Python value | Native type |
|---|---|
| True, False, comparisons | bool |
| Integer | long long |
| Float, division | double |
| String and f-string | std::string |
| NodeID constant | std::string |

Type inference is intentionally limited. The native compiler performs final C++ type checking.

## 2.5 Assignments

~~~python
score = 0
speed: float = 1.25
score += 10
speed *= 2
~~~

Only simple local variable names are supported. Tuple unpacking, arbitrary attribute assignment and subscripting are not.

## 2.6 Expressions

Supported operators include arithmetic + - * / % // **, bitwise & | ^ << >>, unary + - and not, single comparisons, boolean and/or, and conditional expressions.

Supported built-ins include abs, two-argument min and max, round, pow, int, float, bool, str, and len for strings.

F-strings support default or !s conversion and literal format specifications. String values support c_str(), size() and empty() in the documented limited form.

Chained comparisons, arbitrary object methods, general list/dict operations, and Python operator overloading are not implemented.

## 2.7 Control flow

~~~python
if score >= 100:
    geodepy.log("Target reached")
else:
    geodepy.log("Keep going")

while score < 100:
    score += 1

for index in range(5):
    geodepy.log(f"Step {index}")

for countdown in range(5, 0, -1):
    geodepy.log(countdown)
~~~

Supported statements include assignment, augmented assignment, if/else, while, range-based for, break, continue and return. range supports one, two or three arguments; a step must currently be a non-zero integer literal.

## 2.8 Functions and classes

Top-level functions must use a supported lifecycle, click, update or hook decorator. Arbitrary helper functions and Python classes are rejected for now. General functions, closures, classes, exceptions, generators and async/await are not supported.

## 2.9 Diagnostics

Compiler errors include a stable diagnostic code and, where available, source filename and line number. Fix the Python source rather than editing generated C++ as the first response.
