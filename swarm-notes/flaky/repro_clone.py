"""Makes test_clone.Window.test_a_voice_named_made_from_the_ticked_recordings_and_kept fail every
time, with no change to the code or the test: only `Hub.publish` is slowed (0.2 s) on the clone
worker's thread, as a loaded machine can. The worker marks itself not busy, publishes, and only
then redraws with "Voices"; the test, once not busy, takes the earlier redraw as the one it waits
for. Run from a checkout: python -I swarm-notes/flaky/repro_clone.py CHECKOUT
"""
import os, sys, threading, time, unittest

root = os.path.abspath(sys.argv[1])
sys.path[:0] = [os.path.join(root, "tests"), os.path.join(root, "hub")]
os.chdir(root)
import hub  # noqa: E402

real = hub.Hub.publish
def slow(self):
    if threading.current_thread().name.startswith("clone "):
        time.sleep(0.2)
    return real(self)
hub.Hub.publish = slow

suite = unittest.defaultTestLoader.loadTestsFromName(
    "test_clone.Window.test_a_voice_named_made_from_the_ticked_recordings_and_kept")
sys.exit(not unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful())
