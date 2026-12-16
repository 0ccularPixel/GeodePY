# 1.3 Your first mod

Create a project with the structured template, then edit main.py:

~~~python
import geodepy

geodepy.name = "First Mod"
geodepy.id = "author.first-mod"
geodepy.version = "v1.0.0"
geodepy.developer = "Author"

@geodepy.on_load
def on_load():
    geodepy.log("First native GeodePy mod loaded")
~~~

Build it:

~~~powershell
cd C:/Mods/FirstMod
geodepy build .
~~~

GeodePy resolves declared dependencies, translates main.py to src/main.cpp, updates mod.json and invokes the Geode CLI. If native compilation fails, inspect the first C++ error rather than the later Ninja summary.

---

| [Prev Page](02-project-wizard.md) | 1.3 - Your First Mod | [Next Page](../02-python-authoring/index.md) |
|:---|:---:|---:|
