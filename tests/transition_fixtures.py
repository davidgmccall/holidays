"""Isolated transition-setting methods and mock presets."""
import ast
from pathlib import Path
from unittest.mock import Mock


def transition_settings_fixture():
    source = ast.parse((Path(__file__).resolve().parents[1] / "display.py").read_text())
    cls = next(n for n in source.body if isinstance(n, ast.ClassDef) and n.name == "Display")
    names = {"_validateTransitionDuration", "_setTransitionParameter", "setTransInDuration", "setTransOutDuration", "setTransInSteps", "setTransOutSteps"}
    methods = [n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name in names]
    ins, outs = [Mock(), Mock()], [Mock(), Mock()]
    namespace = {"transIns": ins, "transOuts": outs}
    exec(compile(ast.fix_missing_locations(ast.Module(body=[ast.ClassDef(name="Display", bases=[], keywords=[], body=methods, decorator_list=[])], type_ignores=[])), "display.py", "exec"), namespace)
    Display = namespace["Display"]
    return Display, ins, outs
