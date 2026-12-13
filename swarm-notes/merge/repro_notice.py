"""Makes test_prompts_at_once.SaidAtOnce.test_a_notice_is_said_once_the_agent_whose_prompt_was_said_has_ended
fail every time, with no change to the code or the test: the speech worker starts 0.3 s late (its
engine's load sleeps), as on a loaded machine where the thread is not scheduled at once. The
"Permission needed" line then still waits in the queue when the notice's "I need your input"
comes, and a session's newer needs-you line replaces its waiting one (hub/tts.py, put).
Usage: python -I repro_notice.py CHECKOUT
"""
import os, sys, time, unittest
root = os.path.abspath(sys.argv[1])
sys.path[:0] = [os.path.join(root, "tests"), os.path.join(root, "hub")]
os.chdir(root)
import tts  # noqa: E402

real = tts.NullEngine.load
def late(self):
    time.sleep(0.3)
    return real(self)
tts.NullEngine.load = late
name = "test_prompts_at_once.SaidAtOnce.test_a_notice_is_said_once_the_agent_whose_prompt_was_said_has_ended"
sys.exit(not unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromName(name)).wasSuccessful())
