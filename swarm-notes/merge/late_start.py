"""Runs a test file with the speech worker starting LATE seconds late (default 0.3) (see repro_notice.py), to find
tests that assume a line is taken from the queue at once. Usage: late_start.py CHECKOUT PATTERN"""
import os, sys, time, unittest
root = os.path.abspath(sys.argv[1])
sys.path[:0] = [os.path.join(root, "tests"), os.path.join(root, "hub")]
os.chdir(root)
import tts  # noqa: E402
real = tts.NullEngine.load
tts.NullEngine.load = lambda self: (time.sleep(float(os.environ.get("LATE", "0.3"))), real(self))[1]
suite = unittest.defaultTestLoader.discover(os.path.join(root, "tests"), pattern=sys.argv[2])
r = unittest.TextTestRunner(verbosity=0).run(suite)
for t, _ in r.failures + r.errors:
    print("LATE-START FAIL:", t.id())
