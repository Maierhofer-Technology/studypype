# StudyPype tutorial

Open `Tutorial.ipynb` for an interactive introduction, or run:

```bash
uv run python tutorial/study.py
```

Only `!sweep` creates parameter fan-out, and plain YAML lists remain regular
values. Study YAML is loaded with
`studypype.load_yaml(...)` or `studypype.load_yaml_file(...)`.

For a complete runnable workflow with registered jobs, see `../example/`.
