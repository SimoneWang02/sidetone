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
exports.fire = (name, arg) => handlers[name](arg);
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

    def held(self, script, through_a_link=False):
        """The terminals named by each request the hub was left holding, in order."""
        go = """
            const http = require('http'), path = require('path'), fs = require('fs'), vscode = require('vscode');
            const run = fs.mkdtempSync(path.join(process.env.TMPRUN, 'run-'));
            process.env.CS_RUN = run;
            if (process.env.LINK) { process.env.CS_RUN = run + '-link'; fs.symlinkSync(run, process.env.CS_RUN); }
            http.createServer((q, r) => { let b = ''; q.on('data', (c) => { b += c; });
              q.on('end', () => console.log(JSON.stringify(JSON.parse(b).terminals))); })  // held, never answered
              .listen(path.join(run, 'hub.sock'), () => { require('./extension.js').activate({ subscriptions: [] }); %s });
            setTimeout(() => process.exit(0), 1500);""" % script
        done = subprocess.run(["node", "-e", go], cwd=self.tmp, capture_output=True, text=True, timeout=10,
                              env={**os.environ, "TMPRUN": self.tmp, "LINK": "1" if through_a_link else ""})
        return [json.loads(line) for line in done.stdout.splitlines()]

    def told(self, script):
        """Every request that reached the hub, in order: (its path, its body). Those about a
        terminal are answered; the editor's own is held."""
        go = """
            const http = require('http'), path = require('path'), fs = require('fs'), vscode = require('vscode');
            const run = fs.mkdtempSync(path.join(process.env.TMPRUN, 'run-'));
            process.env.CS_RUN = run;
            http.createServer((q, r) => { let b = ''; q.on('data', (c) => { b += c; });
              q.on('end', () => { console.log(JSON.stringify([q.url, JSON.parse(b)])); if (q.url !== '/editor') r.end('{}'); }); })
              .listen(path.join(run, 'hub.sock'), () => { %s; require('./extension.js').activate({ subscriptions: [] }); });
            setTimeout(() => process.exit(0), 1500);""" % script
        done = subprocess.run(["node", "-e", go], cwd=self.tmp, capture_output=True, text=True, timeout=10,
                              env={**os.environ, "TMPRUN": self.tmp})
        return [tuple(json.loads(line)) for line in done.stdout.splitlines()]

    # A window with one terminal, which is the one in front; `keyboard(false)` takes the keyboard from the window.
    ONE_TERMINAL = """
        const one = { processId: Promise.resolve(101) };
        vscode.window.terminals.push(one); vscode.window.activeTerminal = one;
        const keyboard = (has) => { vscode.window.state.focused = has; vscode.fire('state', { focused: has }); };"""

    def test_it_says_when_its_window_loses_the_keyboard_and_gets_it_back(self):
        # The hub says a prompt at once unless you are at its terminal: for that it has to
        # know when you went to another program, which before 0.10.0 nothing told it.
        told = self.told(self.ONE_TERMINAL + "setTimeout(() => keyboard(false), 200); setTimeout(() => keyboard(true), 400);")
        self.assertEqual([body for path, body in told if path == "/terminal"],
                         [{"away": 101}, {"front": 101, "why": "window"}], told)

    def test_each_request_says_which_terminal_you_are_at(self):
        # So a hub that has just started knows without waiting for you to move, and a report
        # that went missing is put right within half a minute.
        editor = [body for path, body in self.told(self.ONE_TERMINAL) if path == "/editor"]
        self.assertEqual([body.get("front") for body in editor], [101], editor)
        away = [body for path, body in self.told(self.ONE_TERMINAL + "vscode.window.state.focused = false;") if path == "/editor"]
        self.assertEqual([body.get("front") for body in away], [0], away)

    def test_the_hub_holds_every_terminal_when_two_open_close_together(self):
        # A window reloaded with several terminals opens them one after the other, and each
        # shell takes a moment to start. The request for the first one to start must not be
        # the one left with the hub: it would not name the second, and the hub could not stop,
        # clear or show the session there until it next asks (half a minute).
        held = self.held("vscode.opening(101, 200); setTimeout(() => vscode.opening(102, 500), 50);")
        self.assertTrue(held, "no request reached the hub")
        self.assertEqual(sorted(held[-1]), [101, 102], held)

    def test_a_run_folder_that_is_a_link_is_not_the_hubs(self):
        # Another user's link at /tmp/sidetone-UID (macOS follows one there, Linux does not) can
        # point at a folder of ours that they may write in: what answers there would have keys
        # typed into our terminals. hooks/lib.sh refuses such a run folder too.
        self.assertTrue(self.held("vscode.opening(101, 0);"), "no request reached the hub")
        self.assertEqual(self.held("vscode.opening(101, 0);", through_a_link=True), [])


if __name__ == "__main__":
    unittest.main()
