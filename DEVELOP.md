# Build

Windows, Python 3.12:

```
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python get_models.py
.venv\Scripts\python app.py
```

- Tests: `tests\test_core.py tests\zh.wav tests\lesson.wav`, `tests\test_ui.py`, `tests\test_setup.py`, `tests\test_nonstop.py`
- Portable folder: `build.cmd`, then `.venv\Scripts\python package.py <version>` makes the zip in `release\`
