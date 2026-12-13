"""Runs one test N times in one process and counts failures. Usage: loop_test.py CHECKOUT TEST_NAME N"""
import io, os, sys, unittest
root = os.path.abspath(sys.argv[1])
sys.path[:0] = [os.path.join(root, "tests"), os.path.join(root, "hub")]
os.chdir(root)
fails = 0
for _ in range(int(sys.argv[3])):
    r = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(unittest.defaultTestLoader.loadTestsFromName(sys.argv[2]))
    fails += not r.wasSuccessful()
print(f"{os.path.basename(root)} {sys.argv[2].split('.')[-1][:40]}: {fails} of {sys.argv[3]} failed")
