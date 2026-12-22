"""Blender entry point. fx.py starts it: blender -b -P run_blender.py -- '<json args>'."""
import importlib.util
import json
import os
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True

args = json.loads(sys.argv[sys.argv.index("--") + 1])
try:
    import wx

    spec = importlib.util.spec_from_file_location("effect", args["file"])
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    wx.render(mod, args["out"], args["scale"], args["step"], args.get("samples"), args.get("only"))
    print("WX_OK")
except Exception:
    traceback.print_exc()
    print("WX_FAIL")
