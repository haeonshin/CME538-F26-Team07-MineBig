"""Fallback notebook executor used by run_pipeline.py when Jupyter (nbclient) is not installed.

It runs the code cells of a notebook in order, in one namespace, with the notebook's folder as the working
directory, and stores the outputs (printed text, tables, figures, errors) back into the .ipynb file, like
"Restart Kernel and Run All". With Jupyter installed, run_pipeline.py uses nbclient instead.
"""
import ast, base64, contextlib, io, json, os, sys, time, traceback, types


def _fake_ipython(sink):
    ipy = types.ModuleType("IPython"); disp = types.ModuleType("IPython.display")
    class _Obj:
        def __init__(self, data=None, filename=None, **k): self.data, self.filename = data, filename
    class Markdown(_Obj): pass
    class HTML(_Obj): pass
    class Image(_Obj): pass
    def display(*objs, **k):
        for o in objs: sink(o)
    disp.display, disp.Markdown, disp.HTML, disp.Image = display, Markdown, HTML, Image
    ipy.display = disp
    ipy.get_ipython = lambda: None
    ipy.version_info = (8, 0, 0)
    sys.modules["IPython"], sys.modules["IPython.display"] = ipy, disp
    return disp

def run(nb_path, cwd=None, log=print):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    nb_path = os.path.abspath(nb_path)
    nb = json.load(open(nb_path))
    old_cwd = os.getcwd(); os.chdir(cwd or os.path.dirname(os.path.abspath(nb_path)))
    outputs = []
    def stream_text(t):
        if t: outputs.append({"output_type": "stream", "name": "stdout", "text": t})
    def rich(o):
        buf.flush(); stream_text(buf.getvalue()); buf.seek(0); buf.truncate()
        mod = type(o).__name__
        if mod == "Markdown":
            outputs.append({"output_type": "display_data", "metadata": {}, "data": {"text/markdown": o.data, "text/plain": "<Markdown>"}})
        elif mod == "HTML":
            outputs.append({"output_type": "display_data", "metadata": {}, "data": {"text/html": o.data, "text/plain": "<HTML>"}})
        elif mod == "Image":
            raw = open(o.filename, "rb").read() if o.filename else o.data
            outputs.append({"output_type": "display_data", "metadata": {}, "data": {"image/png": base64.b64encode(raw).decode(), "text/plain": "<Image>"}})
        else:
            data = {"text/plain": repr(o)}
            if hasattr(o, "_repr_html_"):
                try: data["text/html"] = o._repr_html_()
                except Exception: pass
            outputs.append({"output_type": "display_data", "metadata": {}, "data": data})
    _fake_ipython(rich)
    def flush_figs():
        for num in plt.get_fignums():
            fig = plt.figure(num); b = io.BytesIO(); fig.savefig(b, format="png", dpi=100, bbox_inches="tight")
            outputs.append({"output_type": "display_data", "metadata": {}, "data": {"image/png": base64.b64encode(b.getvalue()).decode(), "text/plain": f"<Figure>"}})
        plt.close("all")
    plt.show = lambda *a, **k: flush_figs()
    ns = {"__name__": "__main__", "display": sys.modules["IPython.display"].display}
    count, t_all = 0, time.time()
    for i, c in enumerate(nb["cells"]):
        if c["cell_type"] != "code": continue
        count += 1; outputs = []; c["execution_count"] = count
        src = "".join(c["source"]); buf = io.StringIO(); t0 = time.time()
        try:
            tree = ast.parse(src)
            last = tree.body[-1] if tree.body and isinstance(tree.body[-1], ast.Expr) else None
            body = tree.body[:-1] if last else tree.body
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                exec(compile(ast.Module(body, []), f"<cell {i}>", "exec"), ns)
                val = eval(compile(ast.Expression(last.value), f"<cell {i}>", "eval"), ns) if last else None
            stream_text(buf.getvalue()); buf.seek(0); buf.truncate()
            flush_figs()
            if val is not None and not (src.rstrip().endswith(";")):
                data = {"text/plain": repr(val)}
                if hasattr(val, "_repr_html_"):
                    try: data["text/html"] = val._repr_html_()
                    except Exception: pass
                outputs.append({"output_type": "execute_result", "execution_count": count, "metadata": {}, "data": data})
        except Exception as e:
            stream_text(buf.getvalue())
            tb = traceback.format_exc()
            outputs.append({"output_type": "error", "ename": type(e).__name__, "evalue": str(e), "traceback": tb.splitlines()})
            c["outputs"] = outputs
            json.dump(nb, open(nb_path, "w"), indent=1, ensure_ascii=False)
            os.chdir(old_cwd)
            log(f"FAILED in code cell {count} (cell index {i}):\n{tb[-3000:]}")
            return False
        c["outputs"] = outputs
        log(f"    cell {count}: {time.time()-t0:.1f}s")
    json.dump(nb, open(nb_path, "w"), indent=1, ensure_ascii=False)
    os.chdir(old_cwd)
    pass
    return True

