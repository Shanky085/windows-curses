"""Verification-only CPython 3.14 prototype; no production defaults changed."""
from pathlib import Path

p = Path("py314/_cursesmodule.c")
s = p.read_text(encoding="utf-8")
anchor = "/* List of functions defined in the module */\n\nstatic PyMethodDef cursesmodule_methods[] = {"
assert s.count(anchor) == 1
wrappers = r"""
/* PDCurses-specific opt-in debug support, tested on Python 3.14. */
static PyObject *
windows_curses_traceon(PyObject *module, PyObject *Py_UNUSED(ignored))
{
    PDC_VERSION info;
    PyCursesStatefulInitialised(module);
    PDC_get_version(&info);
    if (!(info.flags & PDC_VFLAG_DEBUG)) {
        PyErr_SetString(PyExc_RuntimeError,
                        "PDCurses was built without debug tracing");
        return NULL;
    }
    traceon();
    if (!SP || !SP->dbfp) {
        PyErr_SetString(PyExc_OSError, "Unable to open PDCurses trace file");
        return NULL;
    }
    Py_RETURN_NONE;
}

static PyObject *
windows_curses_traceoff(PyObject *module, PyObject *Py_UNUSED(ignored))
{
    PyCursesStatefulInitialised(module);
    traceoff();
    Py_RETURN_NONE;
}

"""
s = s.replace(anchor, wrappers + anchor + """
    {"traceon", windows_curses_traceon, METH_NOARGS,
     "Enable PDCurses debug tracing to the trace file in the working directory."},
    {"traceoff", windows_curses_traceoff, METH_NOARGS,
     "Disable PDCurses debug tracing."},
""")
p.write_text(s, encoding="utf-8", newline="\n")
