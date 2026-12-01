# Plugin Development

Welcome to the NeoDeck plugin development documentation.

A plugin adds buttons to the deck and the Python code they run. It can also add
settings, routes, monitors, frontend scripts and translations. Plugins are
distributed as `.deck` packages and loaded when NeoDeck starts.

A button is declared once, next to its function:

```python
@buttons.action("/my_plugin_greet", category="my_plugin", name="Greet",
                inputs=[Text("who", required=True)])
def greet(who):
    print(f"Hello {who}")
```

---

## Getting started

- [Getting Started](getting-started.md)
- [Plugin Structure](plugin-structure.md)
- [Metadata](metadata.md)

## Core concepts

- [Buttons](buttons.md)
- [Inputs](inputs.md)
- [Commands](commands.md)
- [Dynamic Folders](dynamic-folders.md)
- [Settings](settings.md)
- [Routes](routes.md)

## Resources

- [Assets](assets.md)
- [Languages](languages.md)
- [Requirements](requirements.md)

## Plugin system

- [Loading Process](loading-process.md)
- [Packaging](packaging.md)
- [Debugging](debugging.md)
