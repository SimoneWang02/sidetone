import sys, json, unittest
root = sys.argv[1]
sys.path[:0] = [root + "/tests", root + "/hub"]
import test_settings as t
c = t.SettingsCase(); hub = c.make()
hub._settings_open = True
hub.cfg.overlay["hotkeys"]["jump"] = "Ctrl+Alt+R"
assert hub.set_setting("overlay.hotkeys.repeat", "Ctrl+Alt+J") is None
err = hub.set_setting("reset", "Keys")
print("hub returns:", err)
sent = [m for m in c.window.sent if m.get("type") == "settings"] if hasattr(c.window, "sent") else None
if sent is None:
    print("window attrs:", [a for a in vars(c.window)])
else:
    last = json.dumps(sent[-1])
    print("window told the reason:", "Go to the Terminal" in last, "| any warn:", '"warn": true' in last)
