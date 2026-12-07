"""The VS Code extension (vscode/extension.js), run by node with stand-ins for the editor and the hub."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# The editor: terminals whose shells take `ms` to start (their processId), and a way to open one.
EDITOR = """
const handlers = {};
const on = (name) => (f) => { handlers[name] = f; return { dispose() {} }; };
exports.ColorThemeKind = { Light: 1, Dark: 2, HighContrast: 3, HighContrastLight: 4 };
exports.workspace = { workspaceFolders: [], onDidChangeWorkspaceFolders: on("folders") };
exports.window = {
  state: { focused: true }, terminals: [], activeTerminal: undefined, activeColorTheme: { kind: 2 },
  onDidChangeActiveTerminal: on("active"), onDidChangeWindowState: on("state"), onDidOpenTerminal: on("open"),
  onDidCloseTerminal: on("close"), onDidChangeActiveColorTheme: on("theme"),
};
exports.opening = (pid, ms) => {
  exports.window.terminals.push({ processId: new Promise((done) => setTimeout(() => done(pid), ms)) });
  handlers.open();
};
"""


@unittest.skipUnless(shutil.which("node"), "needs node to run the editor extension")
class TheExtension(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="st-ext-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        os.makedirs(os.path.join(self.tmp, "node_modules", "vscode"))
        shutil.copy(os.path.join(ROOT, "vscode", "extension.js"), self.tmp)
        with open(os.path.join(self.tmp, "node_modules", "vscode", "index.js"), "w") as f:
            f.write(EDITOR)

    def held(self, script):
        """The terminals named by each request the hub was left holding, in order."""
        go = """
            const http = require('http'), path = require('path'), fs = require('fs'), vscode = require('vscode');
            const run = path.join(process.env.TMPRUN, 'run'); fs.mkdirSync(run, { recursive: true });
            process.env.CS_RUN = run;
            http.createServer((q, r) => { let b = ''; q.on('data', (c) => { b += c; });
              q.on('end', () => console.log(JSON.stringify(JSON.parse(b).terminals))); })  // held, never answered
              .listen(path.join(run, 'hub.sock'), () => { require('./extension.js').activate({ subscriptions: [] }); %s });
            setTimeout(() => process.exit(0), 1500);""" % script
        done = subprocess.run(["node", "-e", go], cwd=self.tmp, capture_output=True, text=True, timeout=10,
                              env={**os.environ, "TMPRUN": self.tmp})
        return [json.loads(line) for line in done.stdout.splitlines()]

    def test_the_hub_holds_every_terminal_when_two_open_close_together(self):
        # A window reloaded with several terminals opens them one after the other, and each
        # shell takes a moment to start. The request for the first one to start must not be
        # the one left with the hub: it would not name the second, and the hub could not stop,
        # clear or show the session there until it next asks (half a minute).
        held = self.held("vscode.opening(101, 200); setTimeout(() => vscode.opening(102, 500), 50);")
        self.assertTrue(held, "no request reached the hub")
        self.assertEqual(sorted(held[-1]), [101, 102], held)


if __name__ == "__main__":
    unittest.main()
