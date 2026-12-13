// The sidetone overlay: a glass bar with one status light per Claude session. Under the
// mouse a panel unfolds beside it with names and titles, and a speech bubble with a voice wave
// appears while a session talks. The bar can be dragged with the mouse. It only draws what the
// hub tells it to and reports hotkeys.
// Protocol: one JSON object per line.
// In on stdin: config, state, flash, wave, request, banner, keys, mode, move, peek, settings, hold_key, duck, bounds, quit.
// Out on stdout: ready, hotkey, mode, moved, setting, settings, bounds, error.
// Built with the C# compiler that ships with Windows (csc.exe of .NET Framework 4) or, failing
// that, by Windows PowerShell 5.1 (Add-Type). Both stop at C# 5, and the file is kept ASCII.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Documents;
using System.Windows.Input;
using System.Windows.Interop;
using System.Windows.Media;
using System.Windows.Media.Animation;
using System.Windows.Media.Imaging;
using System.Windows.Threading;

namespace ClaudeSpeaks
{
    static class Ui
    {
        static readonly Stopwatch watch = Stopwatch.StartNew();
        public static double Now { get { return watch.Elapsed.TotalSeconds; } }

        public static readonly FontFamily Symbols = new FontFamily("Segoe UI Symbol");
        // The status lights' colors (working_color, needs_you_color, done_color, failed_color,
        // idle_color in the overlay settings, "#RRGGBB"; added 2026-11-23 so they can be one's own).
        // Amber is "needs you", and also the edge and marks of a request.
        public static Color Amber = Color.FromRgb(0xFF, 0xB3, 0x00), Working = Color.FromRgb(0x4F, 0xC3, 0xF7),
            Done = Color.FromRgb(0x66, 0xBB, 0x6A), Failed = Color.FromRgb(0xEF, 0x53, 0x50), Idle = Color.FromRgb(0xB0, 0xB6, 0xC0);
        // The microphone's color (`mic_color`): the light, bars and wave of the session you
        // are talking to. The tool's blue; of the lights' own colors the blue of "working" is
        // the nearest to it.
        public static Color Mic = Color.FromRgb(0x00, 0x68, 0x96);
        // The same color for what is drawn thin on the dark glass (the wave of your voice, a
        // sign beside a name): a dark color is lifted toward white there, or it cannot be seen.
        // The blue itself is 2.7 to 1 against the glass; lifted by two fifths it is about 6 to 1.
        public static Color MicLine
        {
            get
            {
                double light = (0.2126 * Mic.R + 0.7152 * Mic.G + 0.0722 * Mic.B) / 255;
                return light < 0.45 ? Mix(Mic, Colors.White, 0.4) : Mic;
            }
        }
        public static readonly Brush Dim = Paint("#C8FFFFFF"), Faint = Paint("#8CFFFFFF"), MicInk = Paint("#FFFF8FA6"), LiveInk = Paint("#FFFF8FA7");
        // How many lines a sentence may take in a session's row of the details. With one, every row
        // is as high as its light and the bar never changes size; with more, a long sentence makes
        // its row higher and the bar stretches so that the lights stay level with their rows.
        public static int RowLines = 1;
        // The details key's third view, "focus" (Selected Session): only the card's session has a
        // row, and its sentence in full.
        public static bool OnlyFocus;
        public static bool SignInLight = true;  // where push-to-talk's sign goes: in the session's light, or at the right of its line

        // The overlay's own words about push-to-talk move ("Release to send", "Working out what
        // you said...", "In focus", why nothing was sent): shimmer = a glint of light runs along
        // the words, then rests a moment | pulse = the words breathe between soft and full |
        // still. Your own words stay plain. MicInk and LiveInk are only names for "this moving
        // ink", in bold and in normal weight. Its color is a soft white with a white glint, the
        // color of no session; a color of your own (talk_text_color, "#RRGGBB") is used as it
        // is, with a lighter glint.
        public static string TalkText = "shimmer";
        public static bool Motionless;  // for pictures
        // Reduce Motion's look for the lights (a still circle, a steady needs-you light). Goes with
        // Motionless, except in pictures that only hold the motion still (`still_lights` false).
        public static bool StillLights;
        static Color askInk = Color.FromArgb(0x8C, 0xFF, 0xFF, 0xFF), askGlint = Colors.White;
        static readonly LinearGradientBrush shine = MakeShine();
        static readonly SolidColorBrush breath = new SolidColorBrush(askInk), plain = new SolidColorBrush(Color.FromArgb(0xDC, 0xFF, 0xFF, 0xFF));

        static LinearGradientBrush MakeShine()
        {
            var brush = new LinearGradientBrush { MappingMode = BrushMappingMode.Absolute, StartPoint = new Point(-150, 0), EndPoint = new Point(0, 0) };
            brush.GradientStops.Add(new GradientStop(askInk, 0));
            brush.GradientStops.Add(new GradientStop(askGlint, 0.5));
            brush.GradientStops.Add(new GradientStop(askInk, 1));
            return brush;
        }

        // The mark on a light whose session has words of yours waiting: the red of a notification,
        // or a color of your own (waiting_color, "#RRGGBB").
        public static Color Waiting = Color.FromRgb(0xFF, 0x3B, 0x30);
        public static string WaitingMark = "number";  // or "clock", "dot"
        public static bool SeenFirm;  // `seen_done: firmer`: a seen check in white on a stronger ring, which reads over a light window
        public static bool WaitingInside = true;  // `waiting_place: inside`: the number in the middle of a working light, not at its corner
        // How a working light moves (`working_motion`): calm = its arc goes round once in five
        // seconds, at one length | lively = round in 1.4 s, breathing, its dot beating.
        public static bool WorkingCalm = true;
        public static bool MutedSessionMark = true;  // `muted_session_mark`: the struck-out speaker on the light of a session muted by itself
        // How see-through the glass is, 0 to 100 (`glass_clear`): 0 plain dark glass with no blur,
        // 50 a tint of 55 to 65 % over the blur, 100 the clearest (20 to 30 %).
        public static double GlassClear = 50;
        public static string WaitingMany = "face";  // above nine messages: a dismayed face | "number" = "9+"
        // Which messages show their number across the whole light before it goes to the corner:
        // never (it comes up in its corner, with a small jump) | first = the first to wait | each.
        public static string WaitingCover = "never";
        public static double WaitingSize = 9.2;  // the radius of the number's disc (and the face's) in its corner
        public static double WaitingHold = 0.9;  // seconds the number covers the whole light before it goes to the corner

        // The arc around a light: how full that session's context is. From ContextWarn percent
        // on it is drawn in the second color (0 = never).
        public static double ContextWarn = 80;
        public static Color Context = Colors.White, ContextFull = Color.FromRgb(0xFF, 0x8A, 0x3D);
        public static Color UsageFull = Color.FromRgb(0xEF, 0x53, 0x50);  // a plan usage bar at its limit

        public static Color ColorOr(string hex, Color otherwise)
        {
            try { if (hex != null && hex.Length > 0) return (Color)ColorConverter.ConvertFromString(hex); }
            catch (Exception) { }  // not a color: as it was
            return otherwise;
        }

        public static void SetWaitingColor(string hex)
        {
            try { if (hex != null && hex.Length > 0) Waiting = (Color)ColorConverter.ConvertFromString(hex); }
            catch (Exception) { }  // not a color: as it was
        }

        public static void SetTalkColor(string hex)
        {
            Color soft = Color.FromArgb(0x8C, 0xFF, 0xFF, 0xFF), glint = Colors.White, full = Color.FromArgb(0xDC, 0xFF, 0xFF, 0xFF);
            try
            {
                if (hex != null && hex.Length > 0)
                {
                    soft = full = (Color)ColorConverter.ConvertFromString(hex);
                    glint = Mix(soft, Colors.White, 0.85);
                }
            }
            catch (Exception) { }  // not a color: the default
            askInk = soft;
            askGlint = glint;
            shine.GradientStops[0].Color = shine.GradientStops[2].Color = breath.Color = soft;
            shine.GradientStops[1].Color = glint;
            plain.Color = full;
        }

        // The ink for words that ask you to do something while the microphone is open.
        public static Brush MicLive
        {
            get { return Motionless || TalkText == "still" ? plain : TalkText == "pulse" ? breath : (Brush)shine; }
        }

        // How far the glint has to travel: about the width of the words it runs along.
        public static double GlintOver = 110;
        const double GlintWide = 150, GlintSpeed = 330, GlintRest = 0.3;  // pixels, pixels a second, seconds away

        public static void GlintFor(string words)
        {
            int longest = 0;
            foreach (string line in (words ?? "").Split('\n')) longest = Math.Max(longest, line.Length);
            GlintOver = Math.Max(60, Math.Min(300, longest * 7.2));
        }

        // One frame of that motion. The glint crosses the words at one speed whatever their length,
        // and is back a moment after it left.
        public static void MoveMicInk(double now)
        {
            if (Motionless) return;
            if (TalkText == "pulse") breath.Color = Mix(askInk, askGlint, 0.5 - 0.5 * Math.Cos(now * 2 * Math.PI / 1.4));
            else if (TalkText == "shimmer")
            {
                double travel = GlintOver + GlintWide, takes = travel / GlintSpeed;
                double at = -GlintWide + travel * Clamp((now % (takes + GlintRest)) / takes);  // left edge of the glint, in pixels from the start of the line
                shine.StartPoint = new Point(at, 0);
                shine.EndPoint = new Point(at + GlintWide, 0);
            }
        }

        public static Color Mix(Color a, Color b, double share)
        {
            return Color.FromArgb((byte)(a.A + (b.A - a.A) * share), (byte)(a.R + (b.R - a.R) * share),
                                  (byte)(a.G + (b.G - a.G) * share), (byte)(a.B + (b.B - a.B) * share));
        }

        // Shape differs as well as color (see Orb), so a state reads without color vision.
        public static Color Tint(string state)
        {
            switch (state)
            {
                case "working": return Working;
                case "background": return Working;
                case "needs_you": return Amber;
                case "done": return Done;
                case "failed": return Failed;
                default: return Idle;
            }
        }

        public static Brush Paint(string hex)
        {
            var brush = (Brush)new BrushConverter().ConvertFromInvariantString(hex);
            brush.Freeze();
            return brush;
        }

        public static double Clamp(double x) { return x < 0 ? 0 : x > 1 ? 1 : x; }

        // Fast at first, soft landing.
        public static double EaseOut(double x) { x = 1 - Clamp(x); return 1 - x * x * x; }

        // Like EaseOut, but goes a little past the end and settles back.
        public static double Overshoot(double x) { x = Clamp(x) - 1; return 1 + 2.4 * x * x * x + 1.4 * x * x; }

        // Moves a value toward its goal by the share that fits the time passed; true while still moving.
        public static bool Approach(ref double value, double goal, double rate, double dt)
        {
            if (Math.Abs(goal - value) < 0.004) { value = goal; return false; }
            value += (goal - value) * (1 - Math.Exp(-rate * dt));
            return true;
        }

        // A session's own color, as the hub names it ("#8AB4FF"); white when there is none.
        public static Brush Named(string hex)
        {
            try { return hex.Length > 0 ? Paint(hex) : Brushes.White; }
            catch (Exception) { return Brushes.White; }
        }

        // A key by its name in a hotkey ("Ctrl+Alt+Plus"): "Plus" and "Minus" for the keys that
        // bear them, since a "+" would split the hotkey; the rest as WPF names them.
        public static Key KeyNamed(string name)
        {
            switch (name.Trim().ToLowerInvariant())
            {
                case "plus": return Key.OemPlus;
                case "minus": return Key.OemMinus;
                default: return (Key)new KeyConverter().ConvertFromInvariantString(name.Trim());
            }
        }

        public static string NameOfKey(Key key)
        {
            if (key == Key.OemPlus) return "Plus";
            if (key == Key.OemMinus) return "Minus";
            return new KeyConverter().ConvertToInvariantString(key);
        }

        // What a key's cap shows: the sign itself for Plus and Minus.
        public static string KeyLabel(string name)
        {
            string plain = name.Trim().ToLowerInvariant();
            return plain == "plus" ? "+" : plain == "minus" ? "-" : name;
        }

        public static SolidColorBrush Alpha(Color c, double a)
        {
            return new SolidColorBrush(Color.FromArgb((byte)(255 * Math.Max(0, Math.Min(1, a))), c.R, c.G, c.B));
        }

        public static Pen Line(Color c, double a, double width)
        {
            var pen = new Pen(Alpha(c, a), width);
            pen.StartLineCap = pen.EndLineCap = PenLineCap.Round;
            pen.LineJoin = PenLineJoin.Round;
            return pen;
        }

        static Brush Gradient(Point from, Point to, params string[] stops)
        {
            var brush = new LinearGradientBrush { StartPoint = from, EndPoint = to };
            for (int i = 0; i < stops.Length; i++)
                brush.GradientStops.Add(new GradientStop((Color)ColorConverter.ConvertFromString(stops[i]), i / (double)(stops.Length - 1)));
            brush.Freeze();
            return brush;
        }

        // Dark smoked glass: enough tint that white text stays readable over a bright page.
        // GlassTint (glass_color, "#RRGGBB"): the color at the top of the blurred glass, "" = the
        // dark slate it always had (#3A4150). The bottom and the solid glass are made from it in
        // the same proportions as the slate's own (#12151B, #2B303A to #14171D), so "#3A4150" gives
        // what "" gives. A dark color keeps white words readable; a light one does not.
        public static string GlassTint = "";

        static string Shade(Color top, double share)
        {
            return ((int)Math.Round(top.R * share)).ToString("X2") + ((int)Math.Round(top.G * share)).ToString("X2") + ((int)Math.Round(top.B * share)).ToString("X2");
        }

        public static Brush GlassFill(string kind)
        {
            Color tint = ColorOr(GlassTint, Color.FromRgb(0x3A, 0x41, 0x50));
            bool own = GlassTint != null && GlassTint.Length > 0 && tint != Color.FromRgb(0x3A, 0x41, 0x50);
            string solidTop = own ? Shade(tint, 0.74) : "2B303A", solidBottom = own ? Shade(tint, 0.35) : "14171D";
            string blurTop = own ? Shade(tint, 1) : "3A4150", blurBottom = own ? Shade(tint, 0.32) : "12151B";
            if (kind == "solid") return Gradient(new Point(0, 0), new Point(0, 1), "#FF" + solidTop, "#FF" + solidBottom);
            if (kind == "none") return Gradient(new Point(0, 0), new Point(0, 1), "#EB" + solidTop, "#EB" + solidBottom);
            double c = Clamp(GlassClear / 100);
            double top = c <= 0.5 ? 0xEB + (0x8C - 0xEB) * c * 2 : 0x8C + (0x33 - 0x8C) * (c - 0.5) * 2;
            double bottom = c <= 0.5 ? 0xEB + (0xA6 - 0xEB) * c * 2 : 0xA6 + (0x4D - 0xA6) * (c - 0.5) * 2;
            return Gradient(new Point(0, 0), new Point(0, 1), "#" + ((int)Math.Round(top)).ToString("X2") + blurTop,
                            "#" + ((int)Math.Round(bottom)).ToString("X2") + blurBottom);
        }

        public static void SetStateColors(Dictionary<string, object> msg)
        {
            if (msg.ContainsKey("working_color")) Working = ColorOr(Overlay.Str(msg, "working_color"), Color.FromRgb(0x4F, 0xC3, 0xF7));
            if (msg.ContainsKey("needs_you_color")) Amber = ColorOr(Overlay.Str(msg, "needs_you_color"), Color.FromRgb(0xFF, 0xB3, 0x00));
            if (msg.ContainsKey("done_color")) Done = ColorOr(Overlay.Str(msg, "done_color"), Color.FromRgb(0x66, 0xBB, 0x6A));
            if (msg.ContainsKey("failed_color")) Failed = ColorOr(Overlay.Str(msg, "failed_color"), Color.FromRgb(0xEF, 0x53, 0x50));
            if (msg.ContainsKey("idle_color")) Idle = ColorOr(Overlay.Str(msg, "idle_color"), Color.FromRgb(0xB0, 0xB6, 0xC0));
            if (msg.ContainsKey("glass_color")) GlassTint = Overlay.Str(msg, "glass_color");
            var edge = new SolidColorBrush(Amber);
            edge.Freeze();
            AmberEdge = edge;
        }

        public static readonly Brush GlassEdge = Gradient(new Point(0, 0), new Point(1, 1), "#99FFFFFF", "#2EFFFFFF", "#52FFFFFF");
        public static Brush AmberEdge = Paint("#FFFFB300");
        public static readonly Brush BrightEdge = Paint("#D0FFFFFF");
    }

    // How loud the voice is over time. The hub listens to the speakers while a line plays and
    // sends the loudness a few values at a time; this keeps the last seconds of it.
    class Wave
    {
        readonly List<double> times = new List<double>(), levels = new List<double>();
        double step = 0.04;
        public const double Lag = 0.05;  // drawn this far behind, so the newest value has arrived
        public bool Synthetic;  // the hub cannot hear the voice, so make up a plausible motion
        public double Since = double.MaxValue;  // when the current line started

        public void Add(double start, double every, double[] values)
        {
            step = every;
            int old = 0;
            while (old < times.Count && times[old] < Ui.Now - 6) old++;
            times.RemoveRange(0, old);
            levels.RemoveRange(0, old);
            // Values arrive in small bursts; line them up one after another so the motion is even.
            if (times.Count > 0 && start < times[times.Count - 1] + step) start = times[times.Count - 1] + step;
            for (int i = 0; i < values.Length; i++) { times.Add(start + i * step); levels.Add(values[i]); }
        }

        public void Clear() { times.Clear(); levels.Clear(); Since = double.MaxValue; }

        public double At(double t)
        {
            if (Synthetic)
            {
                if (t < Since) return 0;
                double syllable = Math.Abs(Math.Sin(t * 9.1)) * (0.55 + 0.45 * Math.Sin(t * 2.3 + 1.0));
                return Math.Max(0.08, Math.Min(1, 0.15 + 0.85 * syllable * (0.6 + 0.4 * Math.Sin(t * 0.9))));
            }
            for (int i = times.Count - 1; i >= 0; i--)
            {
                if (times[i] > t) continue;
                double after = t - times[i];
                if (i + 1 < times.Count && times[i + 1] - times[i] < 3 * step) return levels[i] + (levels[i + 1] - levels[i]) * after / (times[i + 1] - times[i]);
                return after < 0.2 ? levels[i] * (1 - after / 0.2) : 0;  // the newest value fades if nothing follows
            }
            return 0;
        }
    }

    // The round status light of one session. It pops when the state changes, sends out a ring
    // when a turn ends or needs you, grows a little under the mouse, and becomes five bars that
    // follow the voice while the session speaks. It can also carry push-to-talk's sign: your
    // own voice as bars while it listens, then dots, a paper plane, or a struck-out microphone.
    class Orb : FrameworkElement
    {
        public const double Size = 36;
        static readonly double[] Weights = { 0.5, 0.8, 1.0, 0.8, 0.5 };
        public string State = "idle", Sign = "";  // Sign: where push-to-talk stands, while it is about this session and shown here
        public bool Speaking;
        public int Waiting;  // how many messages of yours are held for this session until it can take them
        public bool Muted;  // its own voice is off: a struck-out speaker in the lower right corner
        public bool Seen;  // done, and you have seen how it ended: the check settles to an outline (`seen_done`: how firm)
        public double WaitingSince = -10;  // when the last of them joined
        public bool Covers = true;  // that one shows itself across the whole light before it goes to the corner
        bool inside;  // this frame, the waiting words are said inside the light (or held back), not at its corner
        public Wave Wave, Listening;  // Listening: your own voice, while you hold the talk key for this session
        public double Born = Ui.Now, Changed = -10, Hot, SignSince;
        public double Context = -1;  // how full its context is, in percent; below 0 = not known or not shown
        double contextFrom, contextSince = -10;
        const double GaugeAt = 16.5, GaugeGrows = 0.6;  // the arc's radius, and the seconds it takes to reach a new figure

        public void SetContext(double percent)
        {
            if (Math.Abs(percent - Context) < 0.05) return;
            contextFrom = Math.Max(0, ContextNow(Ui.Now));  // from where the arc is right now
            contextSince = Ui.Now;
            Context = percent;
        }

        double ContextNow(double t)
        {
            double k = Ui.Motionless ? 1 : Ui.EaseOut((t - contextSince) / GaugeGrows);
            return contextFrom + (Context - contextFrom) * k;
        }

        public Orb() { Width = Height = Size; IsHitTestVisible = false; }

        public void ShowSign(string kind)
        {
            if (kind == Sign) return;
            Sign = kind;
            SignSince = Ui.Now;
        }

        // While you speak the bars already say it; every later step takes the light over.
        bool Signed { get { return Sign.Length > 0 && Sign != "mic" && Listening == null; } }

        // Whether it has to be drawn again, at every frame of the screen (Quick) or 32 times a
        // second (Steady): the calm working arc, the needs-you pulse and the waiting clock move
        // under a pixel a frame there, and every frame of a 200 Hz screen cost 14.5% of a core.
        public bool Quick
        {
            get
            {
                double t = Ui.Now;
                if (Signed && (Sign == "dots" || t - SignSince < 0.5)) return true;
                if (Waiting > 0 && Ui.WaitingMark == "number" && t - WaitingSince < Ui.WaitingHold + MarkMove + 0.1) return true;
                if (Context >= 0 && t - contextSince < GaugeGrows + 0.1) return true;
                return Speaking || Listening != null || (State == "working" && !Ui.WorkingCalm && !Ui.StillLights) || t - Changed < 0.8 || t - Born < 0.45;
            }
        }

        public bool Steady
        {
            get { return (Signed && Sign == "wait") || (Waiting > 0 && Ui.WaitingMark != "number") || (!Ui.StillLights && (State == "working" || State == "needs_you")); }
        }

        protected override void OnRender(DrawingContext dc)
        {
            double t = Ui.Now, age = t - Changed;
            var c = new Point(Size / 2, Size / 2);
            bool signed = Signed;
            inside = false;
            Color tint = signed ? (Sign == "sent" ? Ui.Tint("done") : Sign == "failed" || Sign == "stop" ? Ui.Tint("failed") : Ui.Mic) : Listening != null ? Ui.Mic : Ui.Tint(State);
            Wave wave = Listening ?? Wave;
            double bump = age < 0.4 ? 0.2 * Math.Sin(Math.PI * age / 0.4) : 0;
            double scale = Ui.Overshoot((t - Born) / 0.4) * (1 + bump + 0.14 * Hot);
            dc.PushTransform(new ScaleTransform(scale, scale, c.X, c.Y));
            Gauge(dc, c, t);
            if (age < 0.8 && Listening == null && (signed || (!Speaking && State != "idle" && State != "working")))
            {
                double ring = Ui.EaseOut(age / 0.8);  // a ring that spreads and fades
                dc.DrawEllipse(null, Ui.Line(tint, 0.7 * (1 - ring), 2), c, 13 + 9 * ring, 13 + 9 * ring);
            }
            if (signed)
            {
                dc.DrawEllipse(Ui.Alpha(tint, 0.30), Ui.Line(tint, 0.95, 1.5), c, 13, 13);
                Badge.Draw(dc, Sign, c.X, c.Y, t, t - SignSince, true);
                if (Sign != "wait") Mark(dc, c, t);  // the clock says it already
                else MutedMark(dc, c);
                dc.Pop();
                return;
            }
            if (Speaking || Listening != null)
            {
                double level = wave.At(t - Wave.Lag);
                dc.DrawEllipse(Ui.Alpha(tint, 0.10 + 0.22 * level), null, c, 13.5 + 4 * level, 13.5 + 4 * level);
                dc.DrawEllipse(Ui.Alpha(tint, 0.30), Ui.Line(tint, 0.95, 1.5), c, 13, 13);
                for (int i = 0; i < 5; i++)
                {
                    double h = 3 + 17 * Weights[i] * wave.At(t - Wave.Lag - Math.Abs(i - 2) * 0.07);
                    dc.DrawRoundedRectangle(Brushes.White, null, new Rect(c.X + (i - 2) * 4.4 - 1.3, c.Y - h / 2, 2.6, h), 1.3, 1.3);
                }
                Mark(dc, c, t);
                dc.Pop();
                return;
            }
            switch (State)
            {
                case "working":
                {
                    dc.DrawEllipse(Ui.Alpha(tint, 0.14), Ui.Line(tint, 0.28, 2), c, 12, 12);
                    // The arc runs round. Calm: once in five seconds, at one length, the dot at rest, so
                    // that the pulse of "needs you" is the only thing on the bar that moves fast. Lively
                    // (as it was until 2026-11-25): once in 1.4 s, as fast as that pulse, breathing
                    // between short and long, the dot beating.
                    bool calm = Ui.WorkingCalm || Ui.StillLights;
                    // Reduce Motion: a whole still circle, as a still piece of arc would look stuck.
                    if (Ui.StillLights) dc.DrawEllipse(null, Ui.Line(tint, 1, 2.2), c, 12, 12);
                    double a = calm ? t * 2 * Math.PI / 5 : t * 4.6, b = a + (calm ? 1.6 : 1.5 + 0.9 * Math.Sin(t * 2.1));
                    var arc = new StreamGeometry();
                    using (StreamGeometryContext g = arc.Open())
                    {
                        g.BeginFigure(new Point(c.X + 12 * Math.Cos(a), c.Y + 12 * Math.Sin(a)), false, false);
                        g.ArcTo(new Point(c.X + 12 * Math.Cos(b), c.Y + 12 * Math.Sin(b)), new Size(12, 12), 0, false, SweepDirection.Clockwise, true, false);
                    }
                    if (!Ui.StillLights) dc.DrawGeometry(null, Ui.Line(tint, 1, 2.2), arc);
                    double beat = calm ? 3 : 3 + 0.5 * Math.Sin(t * 4.2);
                    if (Ui.WaitingInside && Ui.WaitingMark == "number" && Waiting > 0)
                    {
                        inside = true;
                        string count = Waiting > 9 ? "9+" : Waiting.ToString(CultureInfo.InvariantCulture);
                        Number(dc, count, c, count.Length > 1 ? 10 : 13);
                    }
                    else dc.DrawEllipse(Ui.Alpha(tint, 0.95), null, c, beat, beat);
                    break;
                }
                case "needs_you":
                {
                    double pulse = Ui.StillLights ? 0.5 : 0.5 + 0.5 * Math.Sin(t * 4.5);
                    dc.DrawEllipse(Ui.Alpha(tint, 0.14 * pulse), null, c, 13 + 4.5 * pulse, 13 + 4.5 * pulse);
                    dc.DrawEllipse(Ui.Alpha(tint, 0.38 + 0.30 * pulse), Ui.Line(tint, 1, 1.5), c, 13, 13);
                    dc.DrawLine(Ui.Line(Colors.White, 1, 2.6), new Point(c.X, c.Y - 6.5), new Point(c.X, c.Y + 1.5));
                    dc.DrawEllipse(Brushes.White, null, new Point(c.X, c.Y + 6.3), 1.6, 1.6);
                    inside = Ui.WaitingInside && Ui.WaitingMark == "number";  // the number comes back once it is answered
                    break;
                }
                case "done":
                {
                    if (Seen) dc.DrawEllipse(null, Ui.SeenFirm ? Ui.Line(tint, 0.8, 1.5) : Ui.Line(tint, 0.5, 1.2), c, 13, 13);
                    else dc.DrawEllipse(Ui.Alpha(tint, 0.26), Ui.Line(tint, 0.95, 1.5), c, 13, 13);
                    // The check is drawn stroke by stroke when the turn ends.
                    double drawn = Ui.EaseOut(age / 0.35), first = Math.Min(1, drawn / 0.4), second = Ui.Clamp((drawn - 0.4) / 0.6);
                    Pen pen = !Seen ? Ui.Line(Colors.White, 0.95, 2.3) : Ui.SeenFirm ? Ui.Line(Colors.White, 0.8, 1.7) : Ui.Line(tint, 0.75, 1.5);
                    double k = Seen ? 0.85 : 1;
                    Point p0 = new Point(c.X - 5.6 * k, c.Y + 0.4 * k), p1 = new Point(c.X - 1.8 * k, c.Y + 4.4 * k), p2 = new Point(c.X + 5.8 * k, c.Y - 4.2 * k);
                    dc.DrawLine(pen, p0, new Point(p0.X + (p1.X - p0.X) * first, p0.Y + (p1.Y - p0.Y) * first));
                    if (second > 0) dc.DrawLine(pen, p1, new Point(p1.X + (p2.X - p1.X) * second, p1.Y + (p2.Y - p1.Y) * second));
                    break;
                }
                case "background":
                {
                    // Its turn is over and its work runs on: the blue of work, but still, and three
                    // dots where "done" has its check.
                    dc.DrawEllipse(Ui.Alpha(tint, 0.26), Ui.Line(tint, 0.95, 1.5), c, 13, 13);
                    for (int i = -1; i <= 1; i++) dc.DrawEllipse(Brushes.White, null, new Point(c.X + 5 * i, c.Y), 1.7, 1.7);
                    break;
                }
                case "failed":
                {
                    dc.DrawEllipse(Ui.Alpha(tint, 0.30), Ui.Line(tint, 0.95, 1.5), c, 13, 13);
                    double reach = 4.6 * Ui.EaseOut(age / 0.3);
                    Pen pen = Ui.Line(Colors.White, 0.95, 2.3);
                    dc.DrawLine(pen, new Point(c.X - reach, c.Y - reach), new Point(c.X + reach, c.Y + reach));
                    dc.DrawLine(pen, new Point(c.X + reach, c.Y - reach), new Point(c.X - reach, c.Y + reach));
                    break;
                }
                default:
                    dc.DrawEllipse(Ui.Alpha(tint, 0.08), Ui.Line(tint, 0.65, 1.5), c, 12, 12);
                    dc.DrawEllipse(Ui.Alpha(tint, 0.65), null, c, 2.5, 2.5);
                    break;
            }
            Mark(dc, c, t);
            dc.Pop();
        }

        // How full the session's context is: a thin arc just outside the light that fills
        // clockwise from the top, over a faint ring that shows where full would be.
        void Gauge(DrawingContext dc, Point c, double t)
        {
            if (Context < 0) return;
            double share = Ui.Clamp(ContextNow(t) / 100);
            Color ink = Ui.ContextWarn > 0 && Context >= Ui.ContextWarn ? Ui.ContextFull : Ui.Context;
            dc.DrawEllipse(null, Ui.Line(Colors.White, 0.12, 2), c, GaugeAt, GaugeAt);
            if (share >= 0.995) { dc.DrawEllipse(null, Ui.Line(ink, 0.85, 2), c, GaugeAt, GaugeAt); return; }
            double a = -Math.PI / 2, b = a + 2 * Math.PI * Math.Max(share, 0.004);
            var arc = new StreamGeometry();
            using (StreamGeometryContext g = arc.Open())
            {
                g.BeginFigure(new Point(c.X + GaugeAt * Math.Cos(a), c.Y + GaugeAt * Math.Sin(a)), false, false);
                g.ArcTo(new Point(c.X + GaugeAt * Math.Cos(b), c.Y + GaugeAt * Math.Sin(b)), new Size(GaugeAt, GaugeAt), 0, share > 0.5, SweepDirection.Clockwise, true, false);
            }
            dc.DrawGeometry(null, Ui.Line(ink, 0.85, 2), arc);
        }

        // Words are waiting for this session. By default (waiting_mark "number") the number of
        // messages, white on red: it first covers the whole light, as the words are taken in,
        // then shrinks and glides to the upper right, where it stays for as long as they wait;
        // it does that again each time another message joins. "clock" is a small clock whose
        // hand goes round (with the number from two on), "dot" a plain breathing dot.
        void Mark(DrawingContext dc, Point c, double t)
        {
            MutedMark(dc, c);
            if (Waiting <= 0 || inside) return;
            var corner = new Point(c.X + 10.5, c.Y - 10.5);
            string count = Waiting > 9 ? "9+" : Waiting.ToString(CultureInfo.InvariantCulture);
            if (Ui.WaitingMark == "number")
            {
                // Whole light for a moment, then on its way to the corner; or, for a message that
                // joins others, a small jump where it is.
                double age = t - WaitingSince, k = Ui.Motionless || !Covers ? 1 : Ui.Clamp((age - Ui.WaitingHold) / MarkMove);
                k = k * k * (3 - 2 * k);  // leaves and lands softly
                double pop = Ui.Motionless ? 1 : Covers ? Ui.Overshoot(age / 0.3) : 1 + (age < 0.4 ? 0.4 * Math.Sin(Math.PI * age / 0.4) : 0);
                var at = new Point(c.X + (corner.X - c.X) * k, c.Y + (corner.Y - c.Y) * k);
                // In its corner the disc is as large as a face needs to be read (waiting_size),
                // and the number's disc is the same size; it sits a little further in for it.
                double r = (13.5 + (Ui.WaitingSize - 13.5) * k) * pop, inward = Math.Max(0, Ui.WaitingSize - 7.7) * k;
                at = new Point(at.X - inward, at.Y + inward);
                if (Waiting > 9 && Ui.WaitingMany == "face") { Dismayed(dc, at, r); return; }
                dc.DrawEllipse(Ui.Alpha(Ui.Waiting, 0.97), null, at, r, r);
                Number(dc, count, at, (count.Length > 1 ? 0.95 : 1.25) * r);
                return;
            }
            Brush rim = Ui.Alpha(Color.FromRgb(0x14, 0x14, 0x18), 0.9);
            if (Ui.WaitingMark == "dot")
            {
                double breath = 0.5 + 0.5 * Math.Sin(t * 3.2);
                dc.DrawEllipse(Ui.Alpha(Ui.Waiting, 0.22 * breath), null, corner, 5.2 + 2 * breath, 5.2 + 2 * breath);
                dc.DrawEllipse(rim, null, corner, 5.2, 5.2);
                dc.DrawEllipse(Ui.Alpha(Ui.Waiting, 0.85 + 0.15 * breath), null, corner, 3.8, 3.8);
                return;
            }
            if (Waiting > 9)  // two signs do not fit the small clock: the face as with the number, or a disc with room for "9+"
            {
                double big = Math.Max(Ui.WaitingSize, 8.4), inward = big - 6.4;
                var at = new Point(corner.X - inward, corner.Y + inward);
                if (Ui.WaitingMany == "face") { Dismayed(dc, at, big); return; }
                dc.DrawEllipse(rim, null, at, big + 1.6, big + 1.6);
                dc.DrawEllipse(Ui.Alpha(Ui.Waiting, 0.95), Ui.Line(Colors.White, 0.9, 1.1), at, big, big);
                Number(dc, count, at, 0.95 * big);
                return;
            }
            dc.DrawEllipse(rim, null, corner, 8, 8);
            dc.DrawEllipse(Ui.Alpha(Ui.Waiting, 0.95), Ui.Line(Colors.White, 0.9, 1.1), corner, 6.4, 6.4);
            if (Waiting > 1)
            {
                Number(dc, count, corner, 9.5);
                return;
            }
            double turn = t * 1.8;
            Pen hand = Ui.Line(Colors.White, 1, 1.3);
            dc.DrawLine(hand, corner, new Point(corner.X, corner.Y - 4));
            dc.DrawLine(hand, corner, new Point(corner.X + 3 * Math.Sin(turn), corner.Y - 3 * Math.Cos(turn)));
        }

        // This session's voice is off while the others speak: a struck-out speaker on a dark
        // disc in the lower right corner, across from the number of waiting words, so a closed
        // bar says which lights are silent.
        static readonly Brush MutedDisc = Ui.Alpha(Color.FromRgb(0x14, 0x14, 0x18), 0.94), MutedInk = Ui.Alpha(Colors.White, 0.92);

        void MutedMark(DrawingContext dc, Point c)
        {
            if (!Muted || !Ui.MutedSessionMark) return;
            const double side = 12, r = 8;
            var at = new Point(c.X + 10, c.Y + 10);
            dc.DrawEllipse(MutedDisc, null, at, r, r);
            dc.PushTransform(new TranslateTransform(at.X - side / 2 - 0.3, at.Y - side / 2));
            MutedSpeaker.Draw(dc, side, MutedInk, true);
            dc.Pop();
        }

        const double MarkMove = 0.55;  // seconds the number takes from the middle of the light to its corner
        static readonly Typeface MarkFace = new Typeface(new FontFamily("Segoe UI"), FontStyles.Normal, FontWeights.Bold, FontStretches.Normal);

        // More than nine messages: a dismayed face in the yellow of a smiley: brows raised in
        // the middle, oval eyes with a line under each, and a wavy mouth turned down ("so
        // many, what are you doing?").
        static readonly Brush FaceSkin = Ui.Alpha(Color.FromRgb(0xFF, 0xCE, 0x4A), 1), FaceInk = Ui.Alpha(Color.FromRgb(0x5E, 0x40, 0x0A), 1);

        static void Dismayed(DrawingContext dc, Point at, double r)
        {
            dc.DrawEllipse(FaceSkin, null, at, r, r);
            var thick = new Pen(FaceInk, Math.Max(1.1, 0.12 * r)) { StartLineCap = PenLineCap.Round, EndLineCap = PenLineCap.Round, LineJoin = PenLineJoin.Round };
            var thin = new Pen(FaceInk, Math.Max(0.9, 0.08 * r)) { StartLineCap = PenLineCap.Round, EndLineCap = PenLineCap.Round };
            var lines = new StreamGeometry();
            using (StreamGeometryContext g = lines.Open())
            {
                // Brows: from the outside in, rising to a small hook over the nose.
                g.BeginFigure(P(at, r, -0.70, -0.28), false, false);
                g.QuadraticBezierTo(P(at, r, -0.34, -0.30), P(at, r, -0.24, -0.52), true, true);
                g.BeginFigure(P(at, r, 0.66, -0.28), false, false);
                g.QuadraticBezierTo(P(at, r, 0.28, -0.30), P(at, r, 0.18, -0.54), true, true);
                // The mouth: up from the left, a dip, and down again on the right.
                g.BeginFigure(P(at, r, -0.36, 0.66), false, false);
                g.QuadraticBezierTo(P(at, r, -0.26, 0.44), P(at, r, -0.04, 0.47), true, true);
                g.QuadraticBezierTo(P(at, r, 0.14, 0.50), P(at, r, 0.22, 0.42), true, true);
                g.QuadraticBezierTo(P(at, r, 0.38, 0.36), P(at, r, 0.42, 0.60), true, true);
            }
            dc.DrawGeometry(null, thick, lines);
            dc.DrawEllipse(FaceInk, null, P(at, r, -0.36, -0.06), 0.13 * r, 0.17 * r);
            dc.DrawEllipse(FaceInk, null, P(at, r, 0.36, -0.06), 0.13 * r, 0.17 * r);
            dc.DrawLine(thin, P(at, r, -0.46, 0.14), P(at, r, -0.24, 0.10));  // the lines under the eyes
            dc.DrawLine(thin, P(at, r, 0.22, 0.10), P(at, r, 0.52, 0.09));
        }

        static Point P(Point at, double r, double x, double y) { return new Point(at.X + x * r, at.Y + y * r); }

        static void Number(DrawingContext dc, string text, Point at, double size)
        {
            var drawn = new FormattedText(text, CultureInfo.InvariantCulture, FlowDirection.LeftToRight, MarkFace, Math.Max(1, size), Brushes.White);
            // The middle of the strokes themselves goes on the middle of the disc. The line a
            // digit stands in has room below for letters that hang down, so set by its line
            // a digit sits low (half a pixel to a pixel here, measured in pictures).
            Geometry ink = drawn.BuildGeometry(new Point(0, 0));
            Rect box = ink.Bounds;
            if (box.IsEmpty) return;
            dc.PushTransform(new TranslateTransform(at.X - (box.X + box.Width / 2), at.Y - (box.Y + box.Height / 2)));
            dc.DrawGeometry(Brushes.White, null, ink);
            dc.Pop();
        }
    }

    // The box in front of a choice that can be ticked. Drawn as one shape, not taken from a font
    // (whose ticked and unticked boxes differ in size, so the words beside them moved) and not
    // made of a border around a filling (a seam shows between the two): unticked it is an
    // outline, ticked it is one filled square with the tick in its middle.
    // The small sign in front of a line of the history: how the turn it closed had ended. A
    // check for done, a cross for failed, "!" for something asked of you, a ring for a word
    // on the way, a small speech bubble for an answer on the side.
    class EndMark : FrameworkElement
    {
        readonly string kind;
        readonly bool missed;  // never heard to its end: a white dot at the mark's upper right

        public EndMark(string kind, bool missed)
        {
            this.kind = kind;
            this.missed = missed;
            Width = 14; Height = 16; Margin = new Thickness(0, 0, 5, 0);
            VerticalAlignment = VerticalAlignment.Top;
            IsHitTestVisible = false;
        }

        protected override void OnRender(DrawingContext dc)
        {
            switch (kind)
            {
                case "done":
                {
                    Pen pen = Ui.Line(Ui.Tint("done"), 1, 1.7);
                    dc.DrawLine(pen, new Point(2.5, 8.6), new Point(5.1, 11.2));
                    dc.DrawLine(pen, new Point(5.1, 11.2), new Point(10.4, 5.4));
                    break;
                }
                case "failed":
                {
                    Pen pen = Ui.Line(Ui.Tint("failed"), 1, 1.7);
                    dc.DrawLine(pen, new Point(3.4, 5.4), new Point(9.4, 11.4));
                    dc.DrawLine(pen, new Point(9.4, 5.4), new Point(3.4, 11.4));
                    break;
                }
                case "needs_you":
                    dc.DrawLine(Ui.Line(Ui.Amber, 1, 1.8), new Point(6.4, 4.6), new Point(6.4, 9.2));
                    dc.DrawEllipse(Ui.Alpha(Ui.Amber, 1), null, new Point(6.4, 12.2), 1.1, 1.1);
                    break;
                case "progress":
                    dc.DrawEllipse(null, Ui.Line(Ui.Tint("working"), 1, 1.5), new Point(6.4, 8.4), 3.1, 3.1);
                    break;
                case "aside":
                {
                    Pen pen = Ui.Line(Colors.White, 0.7, 1.3);
                    dc.DrawRoundedRectangle(null, pen, new Rect(2.2, 4.4, 8.6, 6.2), 2, 2);
                    dc.DrawLine(pen, new Point(4.6, 10.6), new Point(3.6, 12.8));
                    break;
                }
                default:
                    dc.DrawEllipse(Ui.Alpha(Colors.White, 0.45), null, new Point(6.4, 8.4), 1.6, 1.6);
                    break;
            }
            if (missed) dc.DrawEllipse(Brushes.White, new Pen(Ui.Alpha(Color.FromRgb(0x20, 0x24, 0x2C), 1), 1.2), new Point(11.2, 3.6), 2.7, 2.7);
        }
    }

    class TickMark : FrameworkElement
    {
        const double Side = 14;
        readonly bool on;

        public TickMark(bool on)
        {
            this.on = on;
            Width = Height = Side;
            Margin = new Thickness(0, 2, 0, 2);
            IsHitTestVisible = false;
        }

        protected override void OnRender(DrawingContext dc)
        {
            if (!on)
            {
                dc.DrawRoundedRectangle(null, new Pen(Ui.AmberEdge, 1.5), new Rect(0.75, 0.75, Side - 1.5, Side - 1.5), 3, 3);
                return;
            }
            dc.DrawRoundedRectangle(Ui.AmberEdge, null, new Rect(0, 0, Side, Side), 3.5, 3.5);
            // The tick's own box is 6.8 by 5 and sits in the middle of the square.
            var pen = new Pen(new SolidColorBrush(Color.FromRgb(0x14, 0x14, 0x18)), 1.9) { StartLineCap = PenLineCap.Round, EndLineCap = PenLineCap.Round, LineJoin = PenLineJoin.Round };
            var tick = new StreamGeometry();
            using (StreamGeometryContext g = tick.Open())
            {
                g.BeginFigure(new Point(3.6, 7.1), false, false);
                g.LineTo(new Point(6.0, 9.5), true, true);
                g.LineTo(new Point(10.4, 4.5), true, true);
            }
            dc.DrawGeometry(null, pen, tick);
        }
    }

    // The last few seconds of the voice as bars flowing behind the text, newest next to the orb.
    class WaveStrip : FrameworkElement
    {
        public Wave Wave;
        public bool NewestRight;
        public Color Tint = Colors.White;

        public WaveStrip() { IsHitTestVisible = false; }

        protected override void OnRender(DrawingContext dc)
        {
            double w = ActualWidth, h = ActualHeight, t = Ui.Now;
            int count = (int)(w / 6);
            if (count < 2 || h < 12) return;
            for (int k = 0; k < count; k++)
            {
                double level = Wave.At(t - Wave.Lag - k * 0.055);
                if (level <= 0.01) continue;
                double tall = 2 + level * (h - 14), x = NewestRight ? w - 5 - k * 6 : 2 + k * 6;
                dc.DrawRoundedRectangle(Ui.Alpha(Tint, 0.34 * (1 - k / (double)count)), null, new Rect(x, (h - tall) / 2, 3, tall), 1.5, 1.5);
            }
        }
    }

    // A ring turning while something is under way (the clear's banner).
    class SpinMark : FrameworkElement
    {
        readonly RotateTransform turn = new RotateTransform();

        public SpinMark(double size)
        {
            Width = Height = size;
            IsHitTestVisible = false;
            RenderTransformOrigin = new Point(0.5, 0.5);
            RenderTransform = turn;
            if (!Ui.Motionless)
                turn.BeginAnimation(RotateTransform.AngleProperty, new DoubleAnimation(0, 360, TimeSpan.FromSeconds(0.9)) { RepeatBehavior = RepeatBehavior.Forever });
        }

        public void Stop() { turn.BeginAnimation(RotateTransform.AngleProperty, null); }  // it would go on, unseen

        protected override void OnRender(DrawingContext dc)
        {
            double c = Width / 2, r = c - 1.2;
            dc.DrawEllipse(null, Ui.Line(Colors.White, 0.16, 1.7), new Point(c, c), r, r);
            var arc = new StreamGeometry();
            using (StreamGeometryContext g = arc.Open())
            {
                g.BeginFigure(new Point(c, c - r), false, false);
                g.ArcTo(new Point(c + r, c), new Size(r, r), 0, false, SweepDirection.Clockwise, true, false);
            }
            dc.DrawGeometry(null, Ui.Line(Ui.Tint("working"), 1, 1.7), arc);
        }
    }

    // A small sign for where push-to-talk stands: a microphone while it listens, three moving
    // dots while the words are worked out or wait to go, a paper plane once they are sent, a
    // cross when nothing went out. Drawn inside the session's light (see Orb), or by this
    // element at the right of the session's line (the "talk_sign" setting). A speaker with a
    // slash across it: the voice is off. Drawn, not taken from a font (the font's struck-out
    // speaker cannot be made out at the size of a line), in a box of `Side`, the slash cut
    // out of the speaker by a gap.
    class MutedSpeaker : FrameworkElement
    {
        public double Side = 16;
        public Brush Ink = Ui.Dim;
        public bool Struck = true;  // false: the same speaker sounding, for "Voice is on"

        public MutedSpeaker(double size)
        {
            Side = size;
            Width = Height = size;
            IsHitTestVisible = false;
        }

        protected override void OnRender(DrawingContext dc) { Draw(dc, Side, Ink, Struck); }

        // The same drawing in a box of `side` at the origin, for whoever draws for itself (a light's corner).
        public static void Draw(DrawingContext dc, double side, Brush Ink, bool Struck)
        {
            double k = side / 16.0;
            var speaker = new StreamGeometry();
            using (StreamGeometryContext g = speaker.Open())
            {
                g.BeginFigure(new Point(1.5 * k, 5.6 * k), true, true);
                g.LineTo(new Point(4.6 * k, 5.6 * k), true, false);
                g.LineTo(new Point(8.6 * k, 2.0 * k), true, false);
                g.LineTo(new Point(8.6 * k, 14.0 * k), true, false);
                g.LineTo(new Point(4.6 * k, 10.4 * k), true, false);
                g.LineTo(new Point(1.5 * k, 10.4 * k), true, false);
            }
            var wave = new StreamGeometry();
            using (StreamGeometryContext g = wave.Open())
            {
                g.BeginFigure(new Point(10.9 * k, 5.4 * k), false, false);
                g.ArcTo(new Point(10.9 * k, 10.6 * k), new Size(3.4 * k, 3.4 * k), 0, false, SweepDirection.Clockwise, true, false);
                g.BeginFigure(new Point(12.6 * k, 3.2 * k), false, false);
                g.ArcTo(new Point(12.6 * k, 12.8 * k), new Size(5.6 * k, 5.6 * k), 0, false, SweepDirection.Clockwise, true, false);
            }
            var line = new Pen(Ink, 1.3 * k) { StartLineCap = PenLineCap.Round, EndLineCap = PenLineCap.Round };
            if (!Struck)
            {
                dc.DrawGeometry(Ink, null, speaker);
                dc.DrawGeometry(null, line, wave);
                return;
            }
            // Everything but a band along the slash, so the slash stands apart from what it crosses.
            var band = new LineGeometry(new Point(1.2 * k, 1.2 * k), new Point(14.8 * k, 14.8 * k)).GetWidenedPathGeometry(new Pen(Brushes.Black, 3.6 * k));
            var keep = new CombinedGeometry(GeometryCombineMode.Exclude, new RectangleGeometry(new Rect(-2 * k, -2 * k, 20 * k, 20 * k)), band);
            dc.PushClip(keep);
            dc.DrawGeometry(Ink, null, speaker);
            dc.DrawGeometry(null, line, wave);
            dc.Pop();
            dc.DrawLine(new Pen(Ink, 1.5 * k) { StartLineCap = PenLineCap.Round, EndLineCap = PenLineCap.Round },
                        new Point(1.8 * k, 1.8 * k), new Point(14.2 * k, 14.2 * k));
        }
    }

    class Badge : FrameworkElement
    {
        public string Kind = "";  // "", mic, dots, sent, wait, failed, stop
        public double Since;

        public Badge() { Width = 20; Height = 18; IsHitTestVisible = false; VerticalAlignment = VerticalAlignment.Center; HorizontalAlignment = HorizontalAlignment.Right; }

        public void Show(string kind)
        {
            if (kind == Kind) return;
            Kind = kind;
            Since = Ui.Now;
            settled = false;
            Visibility = kind.Length > 0 ? Visibility.Visible : Visibility.Collapsed;
            InvalidateVisual();
        }

        bool settled;  // drawn at least once after its entrance was over

        // Whether it has to be drawn again on the next frame; the clock's hand only 32 times a second (Steady).
        public bool Moving { get { return Kind == "mic" || Kind == "dots" || Kind == "wait" || (Kind.Length > 0 && !settled); } }
        public bool Steady { get { return Kind == "wait" && settled; } }

        protected override void OnRender(DrawingContext dc)
        {
            double age = Ui.Now - Since;
            settled = age >= 0.45;
            Draw(dc, Kind, Width / 2, Height / 2, Ui.Now, age, false);
        }

        // The sign itself, around (cx, cy). At the right of a line it is in color; inside a
        // session's light, which has the color already, it is white and a little smaller, and
        // "nothing went out" is a struck-out microphone, since a plain cross there means that
        // the session failed.
        public static void Draw(DrawingContext dc, string kind, double cx, double cy, double t, double age, bool inLight)
        {
            double pop = Ui.Overshoot(age / 0.35) * (inLight ? 0.9 : 1);
            dc.PushTransform(new ScaleTransform(pop, pop, cx, cy));
            switch (kind)
            {
                case "mic":
                {
                    double beat = 0.75 + 0.25 * Math.Sin(t * 5);
                    Microphone(dc, cx, cy, Ui.Alpha(inLight ? Colors.White : Ui.MicLine, beat));
                    break;
                }
                case "dots":
                    for (int i = 0; i < 3; i++)
                    {
                        double up = Math.Max(0, Math.Sin(t * 6 - i * 0.9));
                        dc.DrawEllipse(Ui.Alpha(Colors.White, 0.45 + 0.5 * up), null, new Point(cx + (i - 1) * 6, cy + 2 - 4 * up), 2, 2);
                    }
                    break;
                case "sent":
                {
                    // A paper plane that flies in from behind. Its three corners are equally far
                    // from the middle and it is the same on both sides of its line of flight, so
                    // it sits in the middle of a round light.
                    double back = (1 - Ui.EaseOut(age / 0.4)) * -9;
                    Color ink = inLight ? Colors.White : Ui.Tint("done");
                    Point nose = Aim(cx, cy, 9 + back, 0), notch = Aim(cx, cy, -2.6 + back, 0);
                    var plane = new StreamGeometry();
                    using (StreamGeometryContext g = plane.Open())
                    {
                        g.BeginFigure(nose, true, true);
                        g.LineTo(Aim(cx, cy, -6.2 + back, -6.5), true, true);
                        g.LineTo(notch, true, true);
                        g.LineTo(Aim(cx, cy, -6.2 + back, 6.5), true, true);
                    }
                    dc.DrawGeometry(Ui.Alpha(ink, 0.35), Ui.Line(ink, 1, 1.5), plane);
                    dc.DrawLine(Ui.Line(ink, 1, 1.5), notch, nose);
                    break;
                }
                case "stop":
                {
                    // The square of a stop button: the session's turn is being ended.
                    Brush ink = inLight ? Brushes.White : (Brush)Ui.Alpha(Ui.Tint("failed"), 1);
                    dc.DrawRoundedRectangle(ink, null, new Rect(cx - 5, cy - 5, 10, 10), 2, 2);
                    break;
                }
                case "wait":
                {
                    // A clock with one hand going round: the words are held until the session
                    // has finished what it is doing.
                    Color ink = inLight ? Colors.White : Ui.MicLine;
                    double turn = t * 1.8;
                    dc.DrawEllipse(null, Ui.Line(ink, 0.95, 1.6), new Point(cx, cy), 7.2, 7.2);
                    dc.DrawLine(Ui.Line(ink, 1, 1.7), new Point(cx, cy), new Point(cx, cy - 4.8));
                    dc.DrawLine(Ui.Line(ink, 1, 1.7), new Point(cx, cy), new Point(cx + 3.6 * Math.Sin(turn), cy - 3.6 * Math.Cos(turn)));
                    break;
                }
                case "failed":
                {
                    if (inLight)
                    {
                        Microphone(dc, cx, cy, Ui.Alpha(Colors.White, 0.6));
                        double reach = 7.5 * Ui.EaseOut(age / 0.3);  // the stroke through it is drawn last
                        dc.DrawLine(Ui.Line(Ui.Tint("failed"), 1, 5), new Point(cx - reach, cy - reach), new Point(cx + reach, cy + reach));
                        dc.DrawLine(Ui.Line(Colors.White, 1, 2), new Point(cx - reach, cy - reach), new Point(cx + reach, cy + reach));
                        break;
                    }
                    Pen pen = Ui.Line(Ui.Tint("failed"), 1, 2);
                    dc.DrawLine(pen, new Point(cx - 4.5, cy - 4.5), new Point(cx + 4.5, cy + 4.5));
                    dc.DrawLine(pen, new Point(cx + 4.5, cy - 4.5), new Point(cx - 4.5, cy + 4.5));
                    break;
                }
            }
            dc.Pop();
        }

        // A point given along and across the paper plane's line of flight, which goes up to the right.
        static Point Aim(double cx, double cy, double along, double across)
        {
            const double Cos = 0.8192, Sin = -0.5736;  // 35 degrees up
            return new Point(cx + along * Cos - across * Sin, cy + along * Sin + across * Cos);
        }

        static void Microphone(DrawingContext dc, double cx, double cy, Brush ink)
        {
            var pen = new Pen(ink, 1.6) { StartLineCap = PenLineCap.Round, EndLineCap = PenLineCap.Round };
            dc.DrawRoundedRectangle(ink, null, new Rect(cx - 2.6, cy - 8, 5.2, 9.5), 2.6, 2.6);  // the capsule
            var cup = new StreamGeometry();
            using (StreamGeometryContext g = cup.Open())
            {
                g.BeginFigure(new Point(cx - 5.2, cy - 1.5), false, false);
                g.ArcTo(new Point(cx + 5.2, cy - 1.5), new Size(5.2, 5.2), 0, false, SweepDirection.Counterclockwise, true, false);
            }
            dc.DrawGeometry(null, pen, cup);
            dc.DrawLine(pen, new Point(cx, cy + 3.7), new Point(cx, cy + 7));
            dc.DrawLine(pen, new Point(cx - 3, cy + 7), new Point(cx + 3, cy + 7));
        }
    }

    // One see-through piece of the overlay. Windows blurs what is behind a whole window and rounds
    // its corners, and cannot do that for a free shape, so every piece of glass is its own window
    // exactly as big as what it shows. Clicks pass through and it never takes focus.
    //
    // A piece made with a width "unfolds": its height is moved, frame by frame, between nothing
    // and the height of what it holds. The blur cannot fade (it is all or nothing), so growing the
    // window is what makes the glass appear smoothly. Its top left corner stays put while it
    // grows, which is the only way a see-through window resizes without a flicker.
    // A session's character beside the bubble (hub/characters.py draws its sheet): one cell of the
    // sheet at a time, picked by the moment (idle, working, speaking, needs, done, failed, listen),
    // the time since it began and, while the session speaks, how loud the voice is. Needs and done
    // play their first part once, then repeat their last.
    class Sprite
    {
        static readonly Dictionary<string, BitmapSource> sheets = new Dictionary<string, BitmapSource>();
        static readonly Dictionary<string, BitmapSource> cells = new Dictionary<string, BitmapSource>();
        public static int Cell = 40, Fps = 8, RowCount = 1;  // Cell: the pixel styles' cell, which sizes every figure on screen
        public static readonly Dictionary<string, int[]> Rows = new Dictionary<string, int[]>();  // name -> its row, how many frames
        public readonly Image Image = new Image { Stretch = Stretch.Fill, IsHitTestVisible = false };
        string path = "", moment = "", shown = "";
        double since;
        public double Lead;  // seconds its working row is ahead: copies of one figure side by side do not move as one
        int drawnAt;  // the cell size of the sheet shown last, so the scaling follows it

        public bool Size(double size)
        {
            if (Image.Width != size) Image.Width = Image.Height = size;
            return true;
        }

        public Sprite(double size)
        {
            Image.Width = Image.Height = size;
            RenderOptions.SetBitmapScalingMode(Image, BitmapScalingMode.NearestNeighbor);
        }

        public static void Layout(Dictionary<string, object> layout)
        {
            if (layout.ContainsKey("cell")) Cell = (int)Convert.ToDouble(layout["cell"], CultureInfo.InvariantCulture);
            if (layout.ContainsKey("fps")) Fps = Math.Max(1, (int)Convert.ToDouble(layout["fps"], CultureInfo.InvariantCulture));
            var rows = layout.ContainsKey("rows") ? layout["rows"] as Dictionary<string, object> : null;
            if (rows == null) return;
            Rows.Clear();
            RowCount = 1;
            foreach (var r in rows)
            {
                var v = r.Value as object[];
                if (v != null && v.Length == 2) Rows[r.Key] = new[] { (int)Convert.ToDouble(v[0], CultureInfo.InvariantCulture), (int)Convert.ToDouble(v[1], CultureInfo.InvariantCulture) };
                if (v != null && v.Length == 2) RowCount = Math.Max(RowCount, Rows[r.Key][0] + 1);
            }
        }

        static BitmapSource Sheet(string file)
        {
            BitmapSource sheet;
            if (sheets.TryGetValue(file, out sheet)) return sheet;
            try
            {
                var image = new BitmapImage();
                image.BeginInit();
                image.CacheOption = BitmapCacheOption.OnLoad;  // read now, so the file is not held open
                image.UriSource = new Uri(file);
                image.EndInit();
                image.Freeze();
                sheet = image;
            }
            catch (Exception) { sheet = null; }  // not there (yet): nothing is drawn
            sheets[file] = sheet;
            return sheet;
        }

        // Draws the cell for now; false when there is nothing to draw.
        public bool Show(string file, string state, double loudness, double now, bool still)
        {
            if (file.Length == 0 || Rows.Count == 0) { Image.Source = null; shown = ""; return false; }
            // A moment's first part (needs you waving, done cheering) plays when the session's moment
            // changes, not when another session's figure takes this place: that one shows the rest.
            if (state != moment || file != path) { since = file != path && path.Length > 0 && state == moment ? now - 3600 : now; moment = state; path = file; }
            double age = now - since + (state == "working" ? Lead : 0), a = age;
            string row = state;
            if (state == "speaking") row = "speaking" + (loudness < 0.12 ? 0 : loudness < 0.4 ? 1 : loudness < 0.7 ? 2 : 3);
            int[] first;
            if ((state == "needs" || state == "done") && Rows.TryGetValue(state, out first) && (still || a * Fps >= first[1]))
            {
                row = state + "_hold";
                a = still ? 0 : a - first[1] / (double)Fps;
            }
            int[] r;
            if (!Rows.TryGetValue(row, out r)) return false;
            int column = still ? 0 : (int)Math.Floor(a * Fps) % r[1];
            string key = file + "|" + r[0] + "|" + column;
            if (key != shown)
            {
                BitmapSource sheet = Sheet(file), cell;
                if (sheet == null) return false;
                // A style's cell size is its sheet's height over its rows: the pixel styles' are
                // Cell, doubled on screen with hard edges; the pencil sketch's are larger, drawn
                // with smooth edges, and only ever made smaller.
                int size = sheet.PixelHeight / RowCount;
                if ((r[0] + 1) * size > sheet.PixelHeight || (column + 1) * size > sheet.PixelWidth) return false;
                if (size != drawnAt)
                {
                    drawnAt = size;
                    RenderOptions.SetBitmapScalingMode(Image, size > Cell ? BitmapScalingMode.HighQuality : BitmapScalingMode.NearestNeighbor);
                }
                if (!cells.TryGetValue(key, out cell))
                {
                    cell = new CroppedBitmap(sheet, new Int32Rect(column * size, r[0] * size, size, size));
                    cell.Freeze();
                    cells[key] = cell;
                }
                Image.Source = cell;
                shown = key;
            }
            // No jump of its own when the moment or the session changes (it cut the figure off at
            // the bottom); a jump the drawing has, as done's, stays in its cell.
            return true;
        }
    }

    // A subagent of the session whose character stands on an edge (overlay.character_agents): a
    // half-size copy of that character beside it, at work until its subagent has finished, then
    // cheering until the hub leaves it out.
    class Companion
    {
        public readonly Sprite Sprite = new Sprite(40);
        public string Id = "", Task = "", State = "working";
        public bool Leaving;  // fading away: no longer one of the session's

        public Companion()
        {
            Sprite.Image.VerticalAlignment = VerticalAlignment.Bottom;
            Sprite.Image.Margin = new Thickness(0, 0, 0, 1);  // a cell's last row is empty: 1 pixel here, 2 under the large figure, so their feet are on one line
        }
    }

    class Glass : Window
    {
        const int GWL_EXSTYLE = -20, GWL_STYLE = -16, WS_MINIMIZEBOX = 0x20000, WS_SYSMENU = 0x80000;
        const int WS_EX_TRANSPARENT = 0x20, WS_EX_TOOLWINDOW = 0x80, WS_EX_NOACTIVATE = 0x08000000;
        const uint SWP_NOSIZE = 1, SWP_NOMOVE = 2, SWP_NOACTIVATE = 0x10;
        const int WCA_ACCENT_POLICY = 19, DWMWA_WINDOW_CORNER_PREFERENCE = 33;
        static readonly IntPtr HWND_TOPMOST = new IntPtr(-1);

        [DllImport("user32.dll")] static extern int GetWindowLong(IntPtr hwnd, int index);
        [DllImport("user32.dll")] static extern int SetWindowLong(IntPtr hwnd, int index, int value);
        [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr hwnd, IntPtr after, int x, int y, int cx, int cy, uint flags);
        [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr hwnd, out WindowRect rect);
        [StructLayout(LayoutKind.Sequential)] struct WindowRect { public int Left, Top, Right, Bottom; }
        [StructLayout(LayoutKind.Sequential)] struct AccentPolicy { public int State, Flags, Color, Animation; }
        [StructLayout(LayoutKind.Sequential)] struct CompositionData { public int Attribute; public IntPtr Data; public int Size; }
        [DllImport("user32.dll")] static extern int SetWindowCompositionAttribute(IntPtr hwnd, ref CompositionData data);
        [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr hwnd, int attribute, ref int value, int size);

        public readonly Border Panel = new Border();
        public readonly IntPtr Handle;
        public readonly bool Unfolds;
        public double Goal, Tall, Full;  // unfolding: the height wanted, the height now, the last open height
        bool settled;  // it has been fully open since it last opened: a new height is a resize, not an opening
        // How an open window takes a new height (overlay.resize): instant = at once; quick = it grows
        // at once, so nothing is cut off, and shrinks in about a tenth of a second.
        public static string Resize = "quick";
        // How it folds away (overlay.close_motion): swift = in FoldTakes seconds from whatever
        // height it has, gently at first and with no slow last pixels | spring = on a spring
        // without a bounce, as until 2026-11-26. Measured on 125 px of details, that spring took
        // 430 ms, 290 of them as an empty strip of glass under 23 px tall, the last 2 px for 130.
        public static string Fold = "swift";
        public const double FoldTakes = 0.18;
        public double Away;  // seconds it has been folding away; 0 while it is wanted
        double foldFrom;  // the height it began to fold away from
        FrameworkElement body;
        double speed, baseWidth;

        public Glass(double unfoldingWidth) : this(unfoldingWidth, false) { }

        // `takesInput`: a window to click and type in (the settings), not one to look through.
        public Glass(double unfoldingWidth, bool takesInput)
        {
            Unfolds = unfoldingWidth > 0;
            WindowStyle = WindowStyle.None;
            AllowsTransparency = true;
            Background = Brushes.Transparent;
            // The lights stay above everything. A window that takes input is a program's window
            // like any other: it can go behind others, has its place in the taskbar and in
            // Alt+Tab, and can be put away there.
            Topmost = !takesInput;
            ShowInTaskbar = takesInput;
            ShowActivated = takesInput;
            Focusable = takesInput;
            IsHitTestVisible = takesInput;
            // CanMinimize is what lets a click on its place in the taskbar put it away: Windows
            // only does that for a window that says it can be minimized.
            ResizeMode = takesInput ? ResizeMode.CanMinimize : ResizeMode.NoResize;
            baseWidth = unfoldingWidth;
            if (Unfolds) { Width = unfoldingWidth; Height = 1; MinHeight = 0; Panel.ClipToBounds = true; }
            else SizeToContent = SizeToContent.WidthAndHeight;
            WindowStartupLocation = WindowStartupLocation.Manual;
            Left = -10000;  // off screen until it is placed
            Top = -10000;
            FontFamily = new FontFamily("Segoe UI");
            FontSize = 13;
            Foreground = Brushes.White;
            Panel.BorderThickness = new Thickness(1);
            Panel.BorderBrush = Ui.GlassEdge;
            Content = Panel;
            Handle = new WindowInteropHelper(this).EnsureHandle();
            // Click-through, no taskbar or Alt+Tab entry, never takes focus from the app in front.
            // One that takes input is none of those.
            if (!takesInput) SetWindowLong(Handle, GWL_EXSTYLE, GetWindowLong(Handle, GWL_EXSTYLE) | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE);
            else SetWindowLong(Handle, GWL_STYLE, GetWindowLong(Handle, GWL_STYLE) | WS_MINIMIZEBOX | WS_SYSMENU);  // WPF leaves the second out of a window without a frame
        }

        public FrameworkElement Body
        {
            get { return body; }
            set { body = value; body.VerticalAlignment = VerticalAlignment.Top; Panel.Child = body; }
        }

        // The whole of what it holds drawn bigger or smaller (overlay.size), its edge kept one
        // pixel; an unfolding window is as much wider.
        double scale = 1;

        public void Widen(double width)
        {
            if (!Unfolds || width == baseWidth) return;
            baseWidth = width;
            Width = Math.Round(baseWidth * scale);
        }

        public void Zoom(double scale)
        {
            this.scale = scale;
            var inside = Panel.Child as FrameworkElement;
            if (inside != null) inside.LayoutTransform = scale == 1 ? Transform.Identity : new ScaleTransform(scale, scale);
            if (Unfolds) Width = Math.Round(baseWidth * scale);
        }

        // As wide as at this scale, what it holds still drawn at its own.
        public void WideAs(double scale)
        {
            if (Unfolds) Width = Math.Round(baseWidth * scale);
        }

        // How tall the window is when fully open: what it holds, plus the edge.
        public double Natural()
        {
            body.UpdateLayout();  // so a change made a moment ago (new text, a hidden section) counts
            body.Measure(new Size(Width - 2, double.PositiveInfinity));
            return Math.Ceiling(body.DesiredSize.Height) + 2;
        }

        // One step of unfolding or folding away; true while it is still moving. It opens like a
        // soft spring (it starts gently, arrives quickly, goes a touch too far and settles) and
        // folds away without the bounce, in a set time (Fold).
        public bool Step(double dt, bool instantly)
        {
            if (Goal > 0) Full = Goal;
            if (Goal > 0 && !IsVisible) { Tall = Math.Min(Tall, Goal); speed = 0; Height = Math.Max(1, Tall); Show(); }
            bool moving = Math.Abs(Goal - Tall) >= 0.4 || Math.Abs(speed) > 5;
            if (Goal == 0) settled = false;
            if (Goal > 0) Away = 0;
            else if (moving) { if (Away == 0) foldFrom = Tall; Away += dt; }
            // Opening: a soft spring of about half a second. Already open, a new height (the
            // history of another session under the mouse) is taken at once: with the soft spring it
            // never caught up while the mouse went from row to row and what was below the old
            // height stayed cut off. Under a tenth of a second reads as at once, and an animation
            // must not hold the words back; so quick grows at once and only the shrinking moves.
            bool resizing = settled && Goal > 0;
            if (!moving || instantly || (resizing && (Resize == "instant" || Goal > Tall))) { Tall = Goal; speed = 0; if (Goal > 0) settled = true; }
            else if (resizing)
            {
                Tall += (Goal - Tall) * (1 - Math.Exp(-dt / 0.03));  // 95% of the way in 90 ms; a new goal takes over from wherever it is
                speed = 0;
                if (Math.Abs(Goal - Tall) < 0.4) Tall = Goal;
            }
            else if (Goal == 0 && Fold == "swift")
            {
                // Slow, fast, slow, and over when the time is: a spring's last pixels take as long
                // as all the rest. Opened again half way, the spring below goes on from this height.
                double share = Ui.Clamp(Away / FoldTakes);
                Tall = share >= 1 ? 0 : foldFrom * (1 - share * share * (3 - 2 * share));
                speed = 0;
            }
            else
            {
                double pull = Goal > 0 ? 230 : 420, drag = Goal > 0 ? 22 : 41;
                for (double left = dt; left > 0; left -= 0.004)
                {
                    double h = Math.Min(0.004, left);
                    speed += ((Goal - Tall) * pull - speed * drag) * h;
                    Tall += speed * h;
                    if (Tall < 0) { Tall = 0; speed = 0; }
                }
            }
            if (Math.Abs(Height - Math.Max(1, Tall)) > 0.01) Height = Math.Max(1, Tall);
            if (Goal == 0 && Tall == 0 && IsVisible) Hide();
            return moving && !instantly;
        }

        // How far open it is, from 0 to 1.
        public double Open { get { return Full > 0 ? Ui.Clamp(Tall / Full) : 0; } }

        // kind: blur (Windows blurs what is behind), acrylic (a heavier blur), none (plain dark
        // glass), solid (nothing shows through; for taking pictures of it).
        public void Look(string kind)
        {
            int state = kind == "blur" ? 3 : kind == "acrylic" ? 4 : 0;
            try
            {
                var policy = new AccentPolicy { State = state, Color = 0x01000000 };
                int size = Marshal.SizeOf(policy);
                IntPtr memory = Marshal.AllocHGlobal(size);
                Marshal.StructureToPtr(policy, memory, false);
                var data = new CompositionData { Attribute = WCA_ACCENT_POLICY, Data = memory, Size = size };
                SetWindowCompositionAttribute(Handle, ref data);
                Marshal.FreeHGlobal(memory);
            }
            catch (Exception) { if (state != 0) kind = "none"; }  // a Windows without it
            int corners = kind == "solid" ? 1 : 2;  // 2 = rounded by Windows 11; older versions refuse and stay square
            bool rounded = false;
            try { rounded = DwmSetWindowAttribute(Handle, DWMWA_WINDOW_CORNER_PREFERENCE, ref corners, 4) == 0 && corners == 2; }
            catch (Exception) { }
            Panel.CornerRadius = new CornerRadius(rounded ? 8 : 0);
            Panel.Background = Ui.GlassFill(kind);
        }

        public void CatchMouse(bool on)
        {
            IsHitTestVisible = on;
            int style = GetWindowLong(Handle, GWL_EXSTYLE);
            SetWindowLong(Handle, GWL_EXSTYLE, on ? style & ~WS_EX_TRANSPARENT : style | WS_EX_TRANSPARENT);
        }

        public void Raise() { if (IsVisible) SetWindowPos(Handle, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE); }

        // Left, top, width, height in screen pixels, as Windows has it (WPF's own numbers run ahead
        // of the window while it is being resized).
        public int[] Area()
        {
            return AreaOf(Handle);
        }

        public static int[] AreaOf(IntPtr handle)
        {
            WindowRect r;
            GetWindowRect(handle, out r);
            return new[] { r.Left, r.Top, r.Right - r.Left, r.Bottom - r.Top };
        }
    }

    // The tool's mark: a disc in the author's blue (#006896) with five white voice bars of uneven
    // heights on its middle line, their ends cut on the slant. Drawn here and nowhere kept as a
    // picture, so the window, its place in the taskbar and the files for the README (`logo`
    // message) are all the same drawing. What was tried before it: docs/dev/name-and-logo.md.
    static class Logo
    {
        static readonly double[] Bars = { 0.26, 0.50, 0.36, 0.62, 0.30 };  // each bar's height, as a share of the side

        // In a square of side `s`, from its corner. (`tile` is from when the taskbar had a
        // drawing of its own; there is one drawing now.)
        public static void Draw(DrawingContext dc, double s, bool tile)
        {
            // #006896 at the lower right; a lighter step of it at the upper left.
            var ink = new LinearGradientBrush(Color.FromRgb(0x2E, 0x9C, 0xC9), Color.FromRgb(0x00, 0x68, 0x96), new Point(0.15, 0), new Point(0.85, 1));
            ink.Freeze();
            dc.DrawEllipse(ink, null, new Point(s / 2, s / 2), s / 2, s / 2);
            // Each bar is cut on the slant at both ends, higher at its right: what makes the mark
            // less anonymous than plain round-ended bars.
            double wide = s * 0.094, apart = s * 0.148, cut = s * 0.04;
            var all = new StreamGeometry();
            using (StreamGeometryContext g = all.Open())
                for (int i = 0; i < Bars.Length; i++)
                {
                    double high = Bars[i] * s, x = s / 2 + (i - 2) * apart, top = s / 2 - high / 2, foot = s / 2 + high / 2;
                    g.BeginFigure(new Point(x - wide / 2, top + cut), true, true);
                    g.LineTo(new Point(x + wide / 2, top - cut), true, false);
                    g.LineTo(new Point(x + wide / 2, foot - cut), true, false);
                    g.LineTo(new Point(x - wide / 2, foot + cut), true, false);
                }
            all.Freeze();
            dc.DrawGeometry(Brushes.White, null, all);
        }

        public static BitmapSource Picture(int side, bool tile)
        {
            var visual = new DrawingVisual();
            using (DrawingContext dc = visual.RenderOpen()) Draw(dc, side, tile);
            var picture = new RenderTargetBitmap(side, side, 96, 96, PixelFormats.Pbgra32);
            picture.Render(visual);
            picture.Freeze();
            return picture;
        }

        public static void Save(string path, int side, bool tile)
        {
            var png = new PngBitmapEncoder();
            png.Frames.Add(BitmapFrame.Create(Picture(side, tile)));
            using (FileStream file = File.Create(path)) png.Save(file);
        }
    }

    class LogoMark : FrameworkElement
    {
        public LogoMark(double side) { Width = Height = side; }
        protected override void OnRender(DrawingContext dc) { Logo.Draw(dc, Width, false); }
    }

    // A switch: on or off.
    class Toggle : FrameworkElement
    {
        readonly bool on;
        public bool On { get { return on; } }

        public Toggle(bool on)
        {
            this.on = on;
            Width = 36; Height = 20;
            Cursor = Cursors.Hand;
            VerticalAlignment = VerticalAlignment.Center;
        }

        protected override void OnRender(DrawingContext dc)
        {
            dc.DrawRoundedRectangle(on ? Ui.Alpha(SettingsWindow.Accent, 0.95) : Ui.Paint("#33FFFFFF"), null, new Rect(0, 0, 36, 20), 10, 10);
            dc.DrawEllipse(on ? Brushes.White : Ui.Paint("#E6FFFFFF"), null, new Point(on ? 26 : 10, 10), 7.5, 7.5);
        }
    }

    // A number chosen by sliding: a thin track, filled up to a round knob. It reports every
    // value it passes (Moved, for the figure beside it) and the one it is let go at (Chosen).
    class Slide : FrameworkElement
    {
        const double Edge = 8;
        readonly double min, max, step;
        public double Value;
        public Action<double> Moved, Chosen;
        bool sliding;

        public Slide(double min, double max, double step, double value)
        {
            this.min = min; this.max = max; this.step = step > 0 ? step : 1;
            Value = Math.Max(min, Math.Min(max, value));
            Width = 150; Height = 22;
            Cursor = Cursors.Hand;
            VerticalAlignment = VerticalAlignment.Center;
        }

        protected override void OnRender(DrawingContext dc)
        {
            dc.DrawRectangle(Brushes.Transparent, null, new Rect(0, 0, Width, Height));  // all of it takes the mouse
            double share = max > min ? (Value - min) / (max - min) : 0, at = Edge + share * (Width - 2 * Edge);
            dc.DrawRoundedRectangle(Ui.Paint("#2EFFFFFF"), null, new Rect(Edge, 9, Width - 2 * Edge, 4), 2, 2);
            if (at > Edge) dc.DrawRoundedRectangle(Ui.Alpha(SettingsWindow.Accent, 0.95), null, new Rect(Edge, 9, at - Edge, 4), 2, 2);
            dc.DrawEllipse(Brushes.White, null, new Point(at, 11), sliding ? 7.5 : 6.5, sliding ? 7.5 : 6.5);
        }

        void Take(double x)
        {
            double share = Ui.Clamp((x - Edge) / (Width - 2 * Edge));
            double value = Math.Max(min, Math.Min(max, Math.Round((min + share * (max - min)) / step) * step));
            if (Math.Abs(value - Value) < 1e-9) return;
            Value = value;
            InvalidateVisual();
            if (Moved != null) Moved(value);
        }

        protected override void OnMouseLeftButtonDown(MouseButtonEventArgs e)
        {
            sliding = true;
            CaptureMouse();
            Take(e.GetPosition(this).X);
            InvalidateVisual();
            e.Handled = true;
        }

        protected override void OnMouseMove(MouseEventArgs e) { if (sliding) Take(e.GetPosition(this).X); }

        protected override void OnMouseLeftButtonUp(MouseButtonEventArgs e)
        {
            if (!sliding) return;
            sliding = false;
            ReleaseMouseCapture();
            InvalidateVisual();
            if (Chosen != null) Chosen(Value);
            e.Handled = true;
        }
    }

    // Any color, chosen by eye: a square of the hue's shades, white to the right's full color
    // across and down to black, and a bar of the hues under it. A drag in either moves its
    // mark; Moved hears each color on the way.
    class ColorPlane : FrameworkElement
    {
        const double Square = 112, Gap = 10, Bar = 12;
        double hue, sat, val;
        int dragging;  // 0 none, 1 the square, 2 the bar
        public Action<Color> Moved;

        public ColorPlane(Color start)
        {
            ToHsv(start, out hue, out sat, out val);
            Width = 144; Height = Square + Gap + Bar;
            Cursor = Cursors.Hand;
        }

        public Color Now { get { return FromHsv(hue, sat, val); } }

        static void ToHsv(Color c, out double h, out double s, out double v)
        {
            double r = c.R / 255.0, g = c.G / 255.0, b = c.B / 255.0;
            double most = Math.Max(r, Math.Max(g, b)), least = Math.Min(r, Math.Min(g, b)), span = most - least;
            h = 0;
            if (span > 0)
            {
                if (most == r) h = 60 * (((g - b) / span) % 6);
                else if (most == g) h = 60 * ((b - r) / span + 2);
                else h = 60 * ((r - g) / span + 4);
                if (h < 0) h += 360;
            }
            s = most > 0 ? span / most : 0;
            v = most;
        }

        public static Color FromHsv(double h, double s, double v)
        {
            double c = v * s, x = c * (1 - Math.Abs((h / 60) % 2 - 1)), m = v - c;
            double r = 0, g = 0, b = 0;
            if (h < 60) { r = c; g = x; } else if (h < 120) { r = x; g = c; } else if (h < 180) { g = c; b = x; }
            else if (h < 240) { g = x; b = c; } else if (h < 300) { r = x; b = c; } else { r = c; b = x; }
            return Color.FromRgb((byte)Math.Round((r + m) * 255), (byte)Math.Round((g + m) * 255), (byte)Math.Round((b + m) * 255));
        }

        protected override void OnRender(DrawingContext dc)
        {
            dc.DrawRectangle(Brushes.Transparent, null, new Rect(0, 0, Width, Height));
            var plane = new Rect(0, 0, Width, Square);
            dc.DrawRoundedRectangle(new LinearGradientBrush(Colors.White, FromHsv(hue, 1, 1), 0), null, plane, 6, 6);
            dc.DrawRoundedRectangle(new LinearGradientBrush(Color.FromArgb(0, 0, 0, 0), Colors.Black, 90), new Pen(Ui.Paint("#38FFFFFF"), 1), plane, 6, 6);
            var at = new Point(sat * Width, (1 - val) * Square);
            dc.DrawEllipse(null, new Pen(Ui.Paint("#80000000"), 1), at, 7.5, 7.5);
            dc.DrawEllipse(new SolidColorBrush(Now), new Pen(Brushes.White, 2), at, 6, 6);

            var hues = new LinearGradientBrush { StartPoint = new Point(0, 0), EndPoint = new Point(1, 0) };
            for (int i = 0; i <= 6; i++) hues.GradientStops.Add(new GradientStop(FromHsv(i * 60 % 360, 1, 1), i / 6.0));
            double top = Square + Gap;
            dc.DrawRoundedRectangle(hues, new Pen(Ui.Paint("#38FFFFFF"), 1), new Rect(0, top, Width, Bar), Bar / 2, Bar / 2);
            var mark = new Point(Bar / 2 + hue / 360 * (Width - Bar), top + Bar / 2);
            dc.DrawEllipse(null, new Pen(Ui.Paint("#80000000"), 1), mark, 8, 8);
            dc.DrawEllipse(new SolidColorBrush(FromHsv(hue, 1, 1)), new Pen(Brushes.White, 2), mark, 6.5, 6.5);
        }

        void Take(Point p)
        {
            if (dragging == 1)
            {
                sat = Ui.Clamp(p.X / Width);
                val = 1 - Ui.Clamp(p.Y / Square);
            }
            else if (dragging == 2) hue = Ui.Clamp((p.X - Bar / 2) / (Width - Bar)) * 359.99;
            InvalidateVisual();
            if (Moved != null) Moved(Now);
        }

        protected override void OnMouseLeftButtonDown(MouseButtonEventArgs e)
        {
            Point p = e.GetPosition(this);
            dragging = p.Y <= Square + Gap / 2 ? 1 : 2;
            CaptureMouse();
            Take(p);
            e.Handled = true;
        }

        protected override void OnMouseMove(MouseEventArgs e) { if (dragging != 0) Take(e.GetPosition(this)); }

        protected override void OnMouseLeftButtonUp(MouseButtonEventArgs e)
        {
            if (dragging == 0) return;
            dragging = 0;
            ReleaseMouseCapture();
            e.Handled = true;
        }
    }

    // The settings window: sections down the left, the settings of one section on the right.
    // The only window of the overlay that takes the mouse and the keyboard. Like the rest it
    // decides nothing: the hub says what there is to set and what each thing is now (sections
    // of items: key, kind, name, help, value, and options or a range), a click sends back
    // "this key, this value", and the hub answers with how things stand, which is drawn.
    class SettingsWindow
    {
        public static readonly Color Accent = Color.FromRgb(0x00, 0x68, 0x96);  // the color of the tool's mark, the author's choice
        const double High = 560, Broad = 790, NavWidth = 176;
        // Resized from any edge or corner, and maximized. Maximized, the settings keep a width
        // they read well at (ListMost), in the middle of the right side.
        const double MinBroad = 700, MinHigh = 400, Edge = 6, ListMost = 760;
        bool maxed;
        Rect before;  // where it was before it was maximized
        Border maxButton;
        public readonly Glass Window = new Glass(0, true);
        readonly Action<string, object> choose;  // a setting was chosen
        readonly Action closed;                  // the window was closed from here
        readonly Action<bool> typingKey;         // a hotkey is being typed: the overlay's own hotkeys must let the keys through
        // A slider being moved, before it is let go: the overlay shows what that value looks like
        // at once, and the hub is told only on release.
        public Action<string, double> Previewing;
        public Action<string, string> PreviewingColor;  // a color being dragged in the picker
        readonly StackPanel nav = new StackPanel { Margin = new Thickness(10, 2, 10, 12) };
        readonly StackPanel list = new StackPanel { Margin = new Thickness(18, 0, 22, 20) };
        readonly ScrollViewer scroll = new ScrollViewer { VerticalScrollBarVisibility = ScrollBarVisibility.Hidden, HorizontalScrollBarVisibility = ScrollBarVisibility.Disabled, Focusable = false };
        readonly Border thumb = new Border { Width = 3, CornerRadius = new CornerRadius(1.5), Background = Ui.Paint("#4DFFFFFF"), HorizontalAlignment = HorizontalAlignment.Right, VerticalAlignment = VerticalAlignment.Top, Margin = new Thickness(0, 0, 7, 0), Visibility = Visibility.Collapsed, IsHitTestVisible = false };
        readonly TextBlock title = new TextBlock { Text = "Sidetone" };  // the tool's name, as the hub gives it
        object[] sections = new object[0];
        string current = "", capturing = "";
        bool placed;

        public SettingsWindow(Action<string, object> choose, Action closed, Action<bool> typingKey)
        {
            this.choose = choose; this.closed = closed; this.typingKey = typingKey;
            Window.SizeToContent = SizeToContent.Manual;
            Window.Width = Broad; Window.Height = High;
            Window.Title = "Sidetone settings";
            Window.Icon = Logo.Picture(256, true);

            // Two columns over the whole height: the sections at the left on a darker ground of
            // their own, what one section holds at the right. The window is moved by the top of
            // either.
            var root = new Grid();
            root.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(NavWidth) });
            root.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            // Maximized, a press only remembers where it was: the window comes back to its size
            // once the mouse moves with the button held, as a title bar does. Restoring at the
            // press itself moved it under the mouse, so a double click to restore left it at the
            // top of the screen instead of where it was (found with the real mouse, 2026-11-22).
            Point pressAt = new Point(), pressIn = new Point();
            MouseButtonEventHandler move = delegate(object sender, MouseButtonEventArgs e)
            {
                if (e.ClickCount == 2) { ToggleMax(); return; }  // as a window's title bar does
                if (maxed)
                {
                    pressAt = OnScreen(e); pressIn = e.GetPosition(Window);
                    ((UIElement)sender).CaptureMouse();
                    return;
                }
                try { Window.DragMove(); } catch (InvalidOperationException) { }
            };
            MouseEventHandler pull = delegate(object sender, MouseEventArgs e)
            {
                var held = (UIElement)sender;
                if (!held.IsMouseCaptured) return;
                Point now = OnScreen(e);
                if (!maxed || e.LeftButton != MouseButtonState.Pressed) { held.ReleaseMouseCapture(); return; }
                if (Math.Abs(now.X - pressAt.X) < SystemParameters.MinimumHorizontalDragDistance
                    && Math.Abs(now.Y - pressAt.Y) < SystemParameters.MinimumVerticalDragDistance) return;
                held.ReleaseMouseCapture();
                double share = pressIn.X / Math.Max(1, Window.Width);  // back to its size, under the mouse where it was held
                ToggleMax();
                Window.Left = now.X - share * Window.Width;
                Window.Top = now.Y - pressIn.Y;
                try { Window.DragMove(); } catch (InvalidOperationException) { }
            };
            MouseButtonEventHandler letGo = delegate(object sender, MouseButtonEventArgs e) { ((UIElement)sender).ReleaseMouseCapture(); };

            var side = new Grid();
            side.RowDefinitions.Add(new RowDefinition { Height = new GridLength(54) });
            side.RowDefinitions.Add(new RowDefinition { Height = new GridLength(1, GridUnitType.Star) });
            side.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
            // The tool's mark and name head the menu (the author: not "Settings" there, the name).
            var brand = new StackPanel { Orientation = Orientation.Horizontal, VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(20, 8, 0, 0) };
            brand.Children.Add(new LogoMark(24) { VerticalAlignment = VerticalAlignment.Center });
            title.FontSize = 15; title.FontWeight = FontWeights.SemiBold; title.VerticalAlignment = VerticalAlignment.Center; title.Margin = new Thickness(9, 0, 0, 1);
            brand.Children.Add(title);
            var name = new Border { Background = Brushes.Transparent, Child = brand };
            name.MouseLeftButtonDown += move; name.MouseMove += pull; name.MouseLeftButtonUp += letGo;
            side.Children.Add(name);
            Grid.SetRow(nav, 1);
            side.Children.Add(nav);
            root.Children.Add(new Border { Background = Ui.Paint("#47000000"), BorderBrush = Ui.Paint("#14FFFFFF"), BorderThickness = new Thickness(0, 0, 1, 0), Child = side });

            var main = new Grid();
            main.RowDefinitions.Add(new RowDefinition { Height = new GridLength(44) });
            main.RowDefinitions.Add(new RowDefinition { Height = new GridLength(1, GridUnitType.Star) });
            var head = new Grid { Background = Brushes.Transparent };
            head.MouseLeftButtonDown += move; head.MouseMove += pull; head.MouseLeftButtonUp += letGo;
            var buttons = new StackPanel { Orientation = Orientation.Horizontal, HorizontalAlignment = HorizontalAlignment.Right, VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(0, 4, 10, 0) };
            buttons.Children.Add(HeadButton("M0,5 L9,5", delegate { Window.WindowState = WindowState.Minimized; }));
            maxButton = HeadButton(MaxSign, delegate { ToggleMax(); });
            buttons.Children.Add(maxButton);
            buttons.Children.Add(HeadButton("M0,0 L9,9 M9,0 L0,9", delegate { Close(); }));
            head.Children.Add(buttons);
            main.Children.Add(head);
            scroll.Content = list;
            scroll.ScrollChanged += delegate { ShowThumb(); };
            Grid.SetRow(scroll, 1);
            main.Children.Add(scroll);
            Grid.SetRow(thumb, 1);
            main.Children.Add(thumb);
            Grid.SetColumn(main, 1);
            root.Children.Add(main);

            list.MaxWidth = ListMost;
            // Stretched, so every section is as wide as the window lets it be (up to ListMost, then
            // in the middle), whether its lines are long or short.
            list.HorizontalAlignment = HorizontalAlignment.Stretch;
            var frame = new Grid();
            frame.Children.Add(root);
            AddGrips(frame);
            Window.Panel.Child = frame;
            Window.PreviewKeyDown += OnKey;
            Window.Deactivated += delegate { if (capturing.Length > 0) StopTyping(); };
        }

        const string MaxSign = "M0.5,0.5 L8.5,0.5 L8.5,8.5 L0.5,8.5 Z", RestoreSign = "M2.5,0.5 L8.5,0.5 L8.5,6.5 M0.5,2.5 L6.5,2.5 L6.5,8.5 L0.5,8.5 Z";

        // Maximized to the work area of the screen it is on, or back to where it was.
        void ToggleMax()
        {
            if (maxed)
            {
                maxed = false;
                Window.Left = before.Left; Window.Top = before.Top; Window.Width = before.Width; Window.Height = before.Height;
            }
            else
            {
                before = new Rect(Window.Left, Window.Top, Window.Width, Window.Height);
                System.Drawing.Rectangle area = System.Windows.Forms.Screen.FromHandle(Window.Handle).WorkingArea;
                Matrix fromDevice = HwndSource.FromHwnd(Window.Handle).CompositionTarget.TransformFromDevice;
                Point a = fromDevice.Transform(new Point(area.Left, area.Top)), b = fromDevice.Transform(new Point(area.Right, area.Bottom));
                Window.Left = a.X; Window.Top = a.Y; Window.Width = b.X - a.X; Window.Height = b.Y - a.Y;
                maxed = true;
            }
            ((System.Windows.Shapes.Path)maxButton.Child).Data = Geometry.Parse(maxed ? RestoreSign : MaxSign);
            scroll.UpdateLayout();
            ShowThumb();
        }

        // Where the mouse is, in the units the window is placed in.
        Point OnScreen(MouseEventArgs e)
        {
            Point device = Window.PointToScreen(e.GetPosition(Window));
            return HwndSource.FromHwnd(Window.Handle).CompositionTarget.TransformFromDevice.Transform(device);
        }

        // A thin strip along each edge and a square at each corner, which the window is resized by.
        // The corners come last, so they are on top of the strips.
        void AddGrips(Grid frame)
        {
            foreach (string side in new[] { "W", "E", "N", "S", "NW", "NE", "SW", "SE" })
            {
                bool west = side.Contains("W"), east = side.Contains("E"), north = side.Contains("N"), south = side.Contains("S");
                var grip = new Border { Background = Brushes.Transparent };
                grip.HorizontalAlignment = west ? HorizontalAlignment.Left : east ? HorizontalAlignment.Right : HorizontalAlignment.Stretch;
                grip.VerticalAlignment = north ? VerticalAlignment.Top : south ? VerticalAlignment.Bottom : VerticalAlignment.Stretch;
                if (west || east) grip.Width = side.Length == 2 ? Edge * 2 : Edge;
                if (north || south) grip.Height = side.Length == 2 ? Edge * 2 : Edge;
                grip.Cursor = (west && north) || (east && south) ? Cursors.SizeNWSE : (east && north) || (west && south) ? Cursors.SizeNESW
                    : west || east ? Cursors.SizeWE : Cursors.SizeNS;
                Point start = new Point();
                Rect from = Rect.Empty;
                grip.MouseLeftButtonDown += delegate(object sender, MouseButtonEventArgs e)
                {
                    e.Handled = true;
                    if (maxed) return;
                    start = OnScreen(e);
                    from = new Rect(Window.Left, Window.Top, Window.Width, Window.Height);
                    grip.CaptureMouse();
                };
                grip.MouseMove += delegate(object sender, MouseEventArgs e)
                {
                    if (!grip.IsMouseCaptured) return;
                    Point now = OnScreen(e);
                    double dx = now.X - start.X, dy = now.Y - start.Y, left = from.Left, top = from.Top, wide = from.Width, high = from.Height;
                    if (east) wide = Math.Max(MinBroad, from.Width + dx);
                    if (south) high = Math.Max(MinHigh, from.Height + dy);
                    if (west) { wide = Math.Max(MinBroad, from.Width - dx); left = from.Right - wide; }
                    if (north) { high = Math.Max(MinHigh, from.Height - dy); top = from.Bottom - high; }
                    Window.Left = left; Window.Top = top; Window.Width = wide; Window.Height = high;
                    ShowThumb();
                };
                grip.MouseLeftButtonUp += delegate { grip.ReleaseMouseCapture(); };
                frame.Children.Add(grip);
            }
        }

        // One of the small buttons at the top right: a sign drawn with a few strokes.
        static Border HeadButton(string strokes, Action pressed)
        {
            var sign = new System.Windows.Shapes.Path { Data = Geometry.Parse(strokes), Stroke = Ui.Dim, StrokeThickness = 1.4, StrokeStartLineCap = PenLineCap.Round, StrokeEndLineCap = PenLineCap.Round, Width = 9, Height = 9, HorizontalAlignment = HorizontalAlignment.Center, VerticalAlignment = VerticalAlignment.Center };
            var button = new Border { Width = 30, Height = 30, CornerRadius = new CornerRadius(7), Margin = new Thickness(2, 0, 0, 0), Cursor = Cursors.Hand, Child = sign };
            Lit(button, "#00FFFFFF", "#24FFFFFF");
            button.MouseLeftButtonDown += delegate(object sender, MouseButtonEventArgs e) { e.Handled = true; };  // not the start of a move
            button.MouseLeftButtonUp += delegate { pressed(); };
            return button;
        }

        public bool IsOpen { get { return Window.IsVisible; } }

        // In front of you, to be typed in: not behind another program, not put away.
        public bool InFront { get { return Window.IsVisible && Window.IsActive && Window.WindowState != WindowState.Minimized; } }

        public void Look(string kind)
        {
            Window.Look(kind);
            // Denser than the lights: this is read for minutes, over whatever is behind it.
            if (kind != "solid") Window.Panel.Background = Ui.Paint(kind == "none" ? "#F51A1D24" : "#E01A1D24");
        }

        // `area`: the part of the screen it may open in the middle of.
        // `quiet`: shown without taking the keyboard (for pictures of it).
        public void Show(object[] sections, string section, Rect area, bool quiet, string name)
        {
            this.sections = sections;
            if (name.Length > 0) { title.Text = name; Window.Title = name + " settings"; }
            var names = new List<string>();
            foreach (object o in sections) names.Add(Overlay.Str((Dictionary<string, object>)o, "name"));
            if (section.Length > 0 && names.Contains(section)) { if (section != current) scroll.ScrollToVerticalOffset(0); current = section; }
            if (!names.Contains(current)) current = names.Count > 0 ? names[0] : "";
            Fill();
            if (!Window.IsVisible)
            {
                if (!placed)
                {
                    Window.Left = area.Left + Math.Max(0, (area.Width - Broad) / 2);
                    Window.Top = area.Top + Math.Max(0, (area.Height - High) / 2);
                    placed = true;
                }
                Window.ShowActivated = !quiet;
                Window.Show();
            }
            if (quiet) return;
            if (Window.WindowState == WindowState.Minimized) Window.WindowState = WindowState.Normal;
            // Asked for with the command and not the key, Windows does not let it take the
            // keyboard from the program in front, and it opened behind that program,
            // unseen. Being on top for a moment brings it up.
            Window.Topmost = true;
            Window.Topmost = false;
            Window.Activate();
        }

        // A click at a place in the window, as the mouse would make it, without the mouse: for
        // checking from outside that what is drawn there answers to it.
        public void Click(double x, double y)
        {
            Window.UpdateLayout();
            HitTestResult hit = VisualTreeHelper.HitTest(Window.Panel, new Point(x, y));
            var under = hit == null ? null : hit.VisualHit as UIElement;
            if (under == null) return;
            foreach (RoutedEvent step in new[] { Mouse.MouseDownEvent, Mouse.MouseUpEvent })
                under.RaiseEvent(new MouseButtonEventArgs(Mouse.PrimaryDevice, Environment.TickCount, MouseButton.Left) { RoutedEvent = step });
        }

        // The same in a list that has dropped down (tests/overlay_check.py), at a place in it.
        public void ClickList(double x, double y)
        {
            if (List == null || !List.IsOpen || List.Child == null) return;
            List.Child.UpdateLayout();
            HitTestResult hit = VisualTreeHelper.HitTest(List.Child, new Point(x, y));
            var under = hit == null ? null : hit.VisualHit as UIElement;
            if (under == null) return;
            foreach (RoutedEvent step in new[] { Mouse.MouseDownEvent, Mouse.MouseUpEvent })
                under.RaiseEvent(new MouseButtonEventArgs(Mouse.PrimaryDevice, Environment.TickCount, MouseButton.Left) { RoutedEvent = step });
        }

        public void Hide()
        {
            if (List != null) List.IsOpen = false;  // a color's list is a window of its own: it would stay
            if (capturing.Length > 0) StopTyping();
            ForgetPlaces(null);
            if (Under(current).Length > 0) current = Under(current);  // opened again, it starts on the page this one is under
            if (Window.IsVisible) Window.Hide();
        }

        // The section a page such as Clone a Voice is opened from, or "" for one in the list.
        string Under(string name)
        {
            foreach (object o in sections)
            {
                var s = (Dictionary<string, object>)o;
                if (Overlay.Str(s, "name") == name) return Overlay.Str(s, "under");
            }
            return "";
        }

        void Open(string name)
        {
            if (capturing.Length > 0) StopTyping();
            current = name;
            scroll.ScrollToVerticalOffset(0);
            Fill();
        }

        void Close()
        {
            Hide();
            closed();
        }

        void StopTyping()
        {
            capturing = "";
            typingKey(false);
            Fill();
        }

        // A background that answers to the mouse being on it.
        static void Lit(Border box, string rest, string under)
        {
            Brush plain = Ui.Paint(rest), bright = Ui.Paint(under);
            box.Background = plain;
            box.MouseEnter += delegate { box.Background = bright; };
            box.MouseLeave += delegate { box.Background = plain; };
        }

        static bool Same(object a, object b)
        {
            return Convert.ToString(a, CultureInfo.InvariantCulture) == Convert.ToString(b, CultureInfo.InvariantCulture);
        }

        void ShowThumb()
        {
            bool more = scroll.ExtentHeight > scroll.ViewportHeight + 1;
            thumb.Visibility = more ? Visibility.Visible : Visibility.Collapsed;
            if (!more) return;
            thumb.Height = Math.Max(24, scroll.ViewportHeight * scroll.ViewportHeight / scroll.ExtentHeight);
            double room = scroll.ViewportHeight - thumb.Height, far = scroll.ExtentHeight - scroll.ViewportHeight;
            thumb.Margin = new Thickness(0, far > 0 ? room * scroll.VerticalOffset / far : 0, 7, 0);
        }

        // Draws the sections at the left and the settings of the one that is chosen.
        void Fill()
        {
            if (List != null) List.IsOpen = false;  // its box is about to be drawn anew
            nav.Children.Clear();
            list.Children.Clear();
            string up = Under(current);
            foreach (object o in sections)
            {
                var section = (Dictionary<string, object>)o;
                string name = Overlay.Str(section, "name");
                bool on = name == current, lit = on || name == up;
                if (Overlay.Str(section, "under").Length == 0)
                {
                    var entry = new Border { CornerRadius = new CornerRadius(7), Padding = new Thickness(12, 7, 12, 8), Margin = new Thickness(0, 1, 0, 1), Cursor = Cursors.Hand };
                    entry.Child = new TextBlock { Text = name, FontSize = 13, FontWeight = lit ? FontWeights.SemiBold : FontWeights.Normal, Foreground = lit ? Brushes.White : Ui.Dim };
                    if (lit) entry.Background = Ui.Paint("#24FFFFFF");
                    else Lit(entry, "#00FFFFFF", "#12FFFFFF");
                    if (!on) entry.MouseLeftButtonUp += delegate { Open(name); };
                    nav.Children.Add(entry);
                }
                if (!on) continue;

                var heading = new TextBlock { Text = name, FontSize = 19, FontWeight = FontWeights.SemiBold, VerticalAlignment = VerticalAlignment.Center };
                if (up.Length == 0) { heading.Margin = new Thickness(6, 0, 0, 12); list.Children.Add(heading); }
                else  // a page: a back arrow before its title, both a way back
                {
                    var back = new System.Windows.Shapes.Path { Data = Geometry.Parse("M5,0 L0,5.5 L5,11"), Stroke = Ui.Dim, StrokeThickness = 1.8, StrokeStartLineCap = PenLineCap.Round, StrokeEndLineCap = PenLineCap.Round, StrokeLineJoin = PenLineJoin.Round, Width = 6, Height = 12, VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(0, 1, 12, 0) };
                    var row = new StackPanel { Orientation = Orientation.Horizontal, Children = { back, heading } };
                    var link = new Border { Child = row, Background = Brushes.Transparent, Cursor = Cursors.Hand, HorizontalAlignment = HorizontalAlignment.Left, Margin = new Thickness(6, 0, 0, 12), ToolTip = "Back to " + up + " (Esc)" };
                    link.MouseEnter += delegate { back.Stroke = Brushes.White; };
                    link.MouseLeave += delegate { back.Stroke = Ui.Dim; };
                    string parent = up;
                    link.MouseLeftButtonUp += delegate { Open(parent); };
                    list.Children.Add(link);
                }
                object[] items = section.ContainsKey("items") && section["items"] is object[] ? (object[])section["items"] : new object[0];
                // The voices of each language that are ticked, in their order: what a drag reorders.
                ticked.Clear();
                foreach (object i in items)
                {
                    var item = (Dictionary<string, object>)i;
                    if (Overlay.Str(item, "kind") != "voice" || Folded(item)) continue;
                    string group = Overlay.Str(item, "group");
                    if (!ticked.ContainsKey(group)) ticked[group] = new List<string>();
                    ticked[group].Add(Overlay.Str(item, "voice"));
                }
                items = KeepPlaces(items);
                StackPanel lines = null, inset = null;
                string inGroup = "";
                int hidden = 0, folded = 0;
                bool shut = false, folding = false;
                // A card ends at a heading or at the end: with a line to unfold what it keeps folded.
                Action endCard = delegate
                {
                    if (lines == null) return;
                    string group = inGroup;
                    if (folded > 0)
                    {
                        bool open = hidden == 0;
                        if (lines.Children.Count > 0) lines.Children.Add(new Border { Height = 1, Background = Ui.Paint("#14FFFFFF"), Margin = new Thickness(16, 0, 0, 0) });
                        var more = new Border { Padding = new Thickness(16, 9, 14, 10), Cursor = Cursors.Hand, CornerRadius = new CornerRadius(0, 0, 10, 10) };
                        more.Child = new TextBlock { Text = open ? "Fewer Voices" : "More Voices (" + hidden + ")", FontSize = 12, Foreground = Ui.Dim };
                        Lit(more, "#00FFFFFF", "#0FFFFFFF");
                        more.MouseLeftButtonUp += delegate { if (open) unfolded.Remove(group); else unfolded.Add(group); Fill(); };
                        lines.Children.Add(more);
                    }
                    list.Children.Add(new Border { CornerRadius = new CornerRadius(10), Background = Ui.Paint("#12FFFFFF"), Child = lines, Margin = new Thickness(0, 0, 0, folding ? 8 : 4) });
                    // 8 under an open language's card, as under a closed heading: with 4 the gap to
                    // the next language was half the others.
                    lines = null; inset = null;
                };
                foreach (object i in items)
                {
                    var item = (Dictionary<string, object>)i;
                    if (Overlay.Str(item, "kind") == "intro")  // a sentence for the whole page, under its title, or under a heading
                    {
                        if (shut) continue;
                        list.Children.Add(new TextBlock { Text = Overlay.Str(item, "help"), FontSize = 11.5, Foreground = Ui.Faint, TextWrapping = TextWrapping.Wrap, Margin = new Thickness(6, -6, 0, 14) });
                        continue;
                    }
                    if (Overlay.Str(item, "kind") == "heading")
                    {
                        endCard();
                        inGroup = Overlay.Str(item, "key").Replace("heading.", "");
                        hidden = folded = 0;
                        shut = false;
                        folding = item.ContainsKey("fold") && Convert.ToBoolean(item["fold"], CultureInfo.InvariantCulture);
                        if (item.ContainsKey("fold") && Convert.ToBoolean(item["fold"], CultureInfo.InvariantCulture))
                        {
                            bool spoken = !item.ContainsKey("spoken") || Convert.ToBoolean(item["spoken"], CultureInfo.InvariantCulture);
                            if (item.ContainsKey("open") && Convert.ToBoolean(item["open"], CultureInfo.InvariantCulture) && openedOnce.Add(inGroup)) openGroups.Add(inGroup);
                            shut = !spoken || !openGroups.Contains(inGroup);
                            if (Overlay.Str(item, "install").Length > 0)  // a language not installed: its size and Install
                            {
                                shut = !openGroups.Contains(inGroup);  // opens to its voices, heard before Install
                                list.Children.Add(PackHead(item, inGroup, !shut));
                                continue;
                            }
                            list.Children.Add(FoldHead(inGroup, Overlay.Str(item, "name"), Overlay.Str(item, "summary"), !shut,
                                Overlay.Str(item, "speak"), spoken, item.ContainsKey("last") && Convert.ToBoolean(item["last"], CultureInfo.InvariantCulture)));
                            continue;
                        }
                        bool first = list.Children.Count == 1;
                        list.Children.Add(new TextBlock { Text = Overlay.Str(item, "name"), FontSize = 14, FontWeight = FontWeights.SemiBold, Margin = new Thickness(6, first ? 0 : 22, 0, 2) });
                        string about = Overlay.Str(item, "help");
                        if (about.Length > 0) list.Children.Add(new TextBlock { Text = about, FontSize = 11.5, Foreground = Ui.Faint, TextWrapping = TextWrapping.Wrap, Margin = new Thickness(6, 0, 0, 9) });
                        continue;
                    }
                    bool always = item.ContainsKey("always") && Convert.ToBoolean(item["always"], CultureInfo.InvariantCulture);
                    if (shut && !always) continue;  // under a closed heading, unless it is shown there too
                    if (Overlay.Str(item, "kind") == "pack")  // under a language's card, or its heading while it is off: Remove
                    {
                        endCard();
                        list.Children.Add(RemoveButton(Overlay.Str(item, "key"), Overlay.Str(item, "name"), Overlay.Str(item, "help")));
                        continue;
                    }
                    if (lines == null) lines = new StackPanel();
                    if (item.ContainsKey("inset"))  // rows that make a list of their own: on a darker ground, in line with the step's words
                    {
                        if (inset == null)
                        {
                            inset = new StackPanel();
                            lines.Children.Add(new Border { Background = Ui.Paint("#2E000000"), CornerRadius = new CornerRadius(8), Margin = new Thickness(50, 0, 14, 10), Child = inset });
                        }
                        else inset.Children.Add(new Border { Height = 1, Background = Ui.Paint("#14FFFFFF"), Margin = new Thickness(12, 0, 0, 0) });
                        inset.Children.Add(Line(item, inset));
                        continue;
                    }
                    bool afterInset = inset != null;
                    inset = null;
                    if (Folded(item) && !Kept(item))
                    {
                        folded++;
                        if (!unfolded.Contains(Overlay.Str(item, "group"))) { hidden++; continue; }
                    }
                    // Before a row under a step, the line starts where its words do: the step's rows read as one.
                    if (lines.Children.Count > 0 && !afterInset) lines.Children.Add(new Border { Height = 1, Background = Ui.Paint("#14FFFFFF"), Margin = new Thickness(item.ContainsKey("indent") ? 50 : 16, 0, 0, 0) });
                    lines.Children.Add(Line(item, lines));
                }
                endCard();
                if (section.ContainsKey("resettable") && Convert.ToBoolean(section["resettable"], CultureInfo.InvariantCulture))
                    list.Children.Add(ResetButton(name, section.ContainsKey("changed") && Convert.ToBoolean(section["changed"], CultureInfo.InvariantCulture)));
            }
            scroll.UpdateLayout();
            ShowThumb();
        }

        // Under a section's card: its settings back as a new install has them. Faint while
        // nothing differs; the first click asks, the second within 4 s resets.
        string confirming = "";
        UIElement ResetButton(string section, bool changed)
        {
            bool asking = changed && confirming == section;
            var button = new Border { CornerRadius = new CornerRadius(7), Padding = new Thickness(13, 6, 13, 7), Margin = new Thickness(0, 14, 0, 0), HorizontalAlignment = HorizontalAlignment.Left };
            button.Child = new TextBlock { Text = asking ? "Click Again to Reset" : "Reset", FontSize = 12, FontWeight = asking ? FontWeights.SemiBold : FontWeights.Normal, Foreground = changed ? (asking ? Brushes.White : Ui.Dim) : Ui.Faint };
            if (!changed)
            {
                button.Background = Ui.Paint("#08FFFFFF");
                button.ToolTip = "Everything here is as it comes";
                return button;
            }
            button.Cursor = Cursors.Hand;
            if (asking) button.Background = new SolidColorBrush(Color.FromArgb(0xB0, Accent.R, Accent.G, Accent.B));
            else Lit(button, "#12FFFFFF", "#22FFFFFF");
            button.MouseLeftButtonUp += delegate
            {
                if (confirming == section) { confirming = ""; choose("reset", section); return; }
                Confirm(section);
            };
            return button;
        }

        // A first click that asks: the second within 4 s does it. One wait at a time: an earlier
        // ask's would end a later ask of the same thing early.
        DispatcherTimer confirmWait;
        void Confirm(string what)
        {
            confirming = what;
            if (confirmWait != null) confirmWait.Stop();
            var wait = confirmWait = new DispatcherTimer { Interval = TimeSpan.FromSeconds(4) };
            wait.Tick += delegate { wait.Stop(); if (confirming == what) { confirming = ""; Fill(); } };
            wait.Start();
            Fill();
        }

        // Voices: which groups show what they keep folded, and the ticked voices of each in order.
        readonly HashSet<string> unfolded = new HashSet<string>();
        readonly Dictionary<string, List<string>> ticked = new Dictionary<string, List<string>>();

        static bool Folded(Dictionary<string, object> item)
        {
            return item.ContainsKey("more") && Convert.ToBoolean(item["more"], CultureInfo.InvariantCulture);
        }

        // A voice unticked while its language is open stays where it was, without its tick, until
        // the language or the window is closed; only then does it go under More Voices. `places`
        // is, by language, the order of the voices at the top of its card (the ticked and those
        // kept) since the first untick; `kept` the voices unticked meanwhile.
        readonly Dictionary<string, List<string>> places = new Dictionary<string, List<string>>();
        readonly HashSet<string> kept = new HashSet<string>();

        bool Kept(Dictionary<string, object> item)
        {
            return kept.Contains(Overlay.Str(item, "group") + "/" + Overlay.Str(item, "voice"));
        }

        void ForgetPlaces(string group)  // null: every language
        {
            if (group == null) { places.Clear(); kept.Clear(); return; }
            places.Remove(group);
            kept.RemoveWhere(delegate(string k) { return k.StartsWith(group + "/", StringComparison.Ordinal); });
        }

        // The voices at the top of a language's card, in the order shown: what a drag moves among.
        List<string> Block(string group)
        {
            List<string> now, was;
            if (!ticked.TryGetValue(group, out now)) now = new List<string>();
            if (!places.TryGetValue(group, out was)) return new List<string>(now);
            var block = new List<string>();
            foreach (string v in was) if (now.Contains(v) || kept.Contains(group + "/" + v)) block.Add(v);
            foreach (string v in now) if (!block.Contains(v)) block.Add(v);  // ticked from More Voices since
            return block;
        }

        // The hub lists the ticked first and the rest after; a language with kept voices is put
        // back in the order of its block, the others after it as the hub has them.
        object[] KeepPlaces(object[] items)
        {
            if (places.Count == 0) return items;
            var result = new List<object>();
            int i = 0;
            while (i < items.Length)
            {
                var item = (Dictionary<string, object>)items[i];
                string group = Overlay.Str(item, "group");
                if (Overlay.Str(item, "kind") != "voice" || !places.ContainsKey(group)) { result.Add(item); i++; continue; }
                var run = new List<Dictionary<string, object>>();
                while (i < items.Length && Overlay.Str((Dictionary<string, object>)items[i], "kind") == "voice" && Overlay.Str((Dictionary<string, object>)items[i], "group") == group)
                    run.Add((Dictionary<string, object>)items[i++]);
                foreach (string v in Block(group))
                    foreach (var r in run) if (Overlay.Str(r, "voice") == v) result.Add(r);
                List<string> block = Block(group);
                foreach (var r in run) if (!block.Contains(Overlay.Str(r, "voice"))) result.Add(r);
            }
            return result.ToArray();
        }

        // A tick clicked. Unticked, the voice keeps its place; ticked again, it goes back to it.
        void Tick(string key, string group, string voice, bool on)
        {
            string id = group + "/" + voice;
            List<string> now;
            if (on)
            {
                if (ticked.TryGetValue(group, out now) && now.Count > 1)  // the last one cannot go
                {
                    if (!places.ContainsKey(group)) places[group] = Block(group);
                    kept.Add(id);
                }
                choose(key, false);
                return;
            }
            if (!kept.Remove(id)) { choose(key, true); return; }
            var order = new List<string>();
            if (!ticked.TryGetValue(group, out now)) now = new List<string>();
            foreach (string v in places[group])
                if (v == voice || now.Contains(v)) order.Add(v);
            foreach (string v in now) if (!order.Contains(v)) order.Add(v);
            choose("voices_order." + group, order.ToArray());
        }

        // Which headings that open and close are open: all closed at first, so every language
        // can be seen at once (the author, 2026-11-21).
        readonly HashSet<string> openGroups = new HashSet<string>();
        readonly HashSet<string> openedOnce = new HashSet<string>();  // folds the hub asked open, once: closed again, they stay closed

        // A heading that opens and closes the card under it: a chevron, its name, and at the
        // right while it is closed what it holds ("4 selected"); open, the card below says it.
        // With `speak`, a switch at the far right for whether you speak the language: off, the
        // heading is dim and does not open; the last one on cannot go off.
        UIElement FoldHead(string group, string name, string summary, bool open, string speak, bool spoken, bool last)
        {
            var row = new Grid();
            row.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
            row.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
            row.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            row.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
            var chevron = new System.Windows.Shapes.Path { Data = Geometry.Parse(open ? "M0,0 L4.5,4.5 L9,0" : "M0,0 L4.5,4.5 L0,9"), Stroke = Ui.Dim, StrokeThickness = 1.5, StrokeStartLineCap = PenLineCap.Round, StrokeEndLineCap = PenLineCap.Round, StrokeLineJoin = PenLineJoin.Round, Width = 10, Height = 10, VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(0, open ? 3 : 0, 12, 0) };
            row.Children.Add(chevron);
            var title = new TextBlock { Text = name, FontSize = 14, FontWeight = FontWeights.SemiBold, VerticalAlignment = VerticalAlignment.Center };
            Grid.SetColumn(title, 1);
            row.Children.Add(title);
            var holds = new TextBlock { Text = summary, Visibility = open ? Visibility.Collapsed : Visibility.Visible, FontSize = 12, Foreground = Ui.Faint, TextTrimming = TextTrimming.CharacterEllipsis, HorizontalAlignment = HorizontalAlignment.Right, VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(18, 0, 0, 0) };
            Grid.SetColumn(holds, 2);
            row.Children.Add(holds);
            var head = new Border { CornerRadius = new CornerRadius(10), Padding = new Thickness(16, 12, 16, 12), Margin = new Thickness(0, 0, 0, open ? 6 : 8), Cursor = Cursors.Hand, Child = row };
            if (speak.Length > 0)
            {
                var toggle = new Toggle(spoken) { Margin = new Thickness(16, -2, -2, -2),  // -2: in line with the voices' switches below (measured)
                    Opacity = last ? 0.45 : 1,
                    ToolTip = last ? "Push-to-talk needs at least one language" : spoken ? "You speak it: push-to-talk listens for it" : "Turn on if you speak it" };
                ToolTipService.SetShowOnDisabled(toggle, true);
                toggle.MouseLeftButtonUp += delegate(object sender, MouseButtonEventArgs e) { e.Handled = true; if (!last) choose(speak, !spoken); };
                toggle.MouseLeftButtonDown += delegate(object sender, MouseButtonEventArgs e) { e.Handled = true; };
                Grid.SetColumn(toggle, 3);
                row.Children.Add(toggle);
            }
            if (!spoken)  // not spoken: dim, and nothing to open
            {
                chevron.Opacity = title.Opacity = 0.4;
                head.Cursor = Cursors.Arrow;
                head.Background = Ui.Paint("#0AFFFFFF");
                return head;
            }
            Lit(head, open ? "#1AFFFFFF" : "#12FFFFFF", "#22FFFFFF");
            head.MouseLeftButtonUp += delegate { if (open) { openGroups.Remove(group); ForgetPlaces(group); } else openGroups.Add(group); Fill(); };
            return head;
        }

        // The heading of a language that is not installed: dim like a language that is off, with
        // what it takes at the right and an Install button where the switch is; while it comes, a
        // bar and how far; if it failed, why, and Try Again.
        UIElement PackHead(Dictionary<string, object> item, string group, bool open)
        {
            string state = Overlay.Str(item, "pack"), key = Overlay.Str(item, "install");
            var row = new Grid();
            row.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
            row.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
            row.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            row.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
            var chevron = new System.Windows.Shapes.Path { Data = Geometry.Parse(open ? "M0,0 L4.5,4.5 L9,0" : "M0,0 L4.5,4.5 L0,9"), Stroke = Ui.Dim, StrokeThickness = 1.5, StrokeStartLineCap = PenLineCap.Round, StrokeEndLineCap = PenLineCap.Round, StrokeLineJoin = PenLineJoin.Round, Width = 10, Height = 10, VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(0, open ? 3 : 0, 12, 0) };
            row.Children.Add(chevron);
            var title = new TextBlock { Text = Overlay.Str(item, "name"), FontSize = 14, FontWeight = FontWeights.SemiBold, VerticalAlignment = VerticalAlignment.Center, Opacity = 0.4 };
            Grid.SetColumn(title, 1);
            row.Children.Add(title);
            var holds = new TextBlock { Text = Overlay.Str(item, "summary"), FontSize = 12, Foreground = state == "failed" ? Ui.Paint("#FFE8A0A0") : Ui.Faint, TextTrimming = TextTrimming.CharacterEllipsis, HorizontalAlignment = HorizontalAlignment.Right, VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(18, 0, 0, 0), ToolTip = Overlay.Str(item, "summary") };
            Grid.SetColumn(holds, 2);
            row.Children.Add(holds);
            FrameworkElement control;
            if (state == "installing")
            {
                double done = item.ContainsKey("progress") ? Convert.ToDouble(item["progress"], CultureInfo.InvariantCulture) : 0;
                var track = new Grid { Width = 96, Height = 6, VerticalAlignment = VerticalAlignment.Center };
                track.Children.Add(new Border { CornerRadius = new CornerRadius(3), Background = Ui.Paint("#26FFFFFF") });
                track.Children.Add(new Border { CornerRadius = new CornerRadius(3), Background = Ui.Alpha(Accent, 0.95), HorizontalAlignment = HorizontalAlignment.Left, Width = Math.Max(6, 96 * Math.Max(0, Math.Min(1, done))) });
                control = track;
            }
            else
            {
                // The word, not an icon: the window's other one-time buttons, Reset and Remove, are
                // words too.
                var button = new Border { CornerRadius = new CornerRadius(7), Padding = new Thickness(13, 4, 13, 5), Cursor = Cursors.Hand,
                    Background = Ui.Alpha(Accent, 0.85),
                    Child = new TextBlock { Text = state == "failed" ? "Try Again" : "Install", FontSize = 12, FontWeight = FontWeights.SemiBold, Foreground = Brushes.White } };
                button.MouseEnter += delegate { button.Background = Ui.Alpha(Accent, 1.0); };
                button.MouseLeave += delegate { button.Background = Ui.Alpha(Accent, 0.85); };
                button.MouseLeftButtonDown += delegate(object sender, MouseButtonEventArgs e) { e.Handled = true; };
                button.MouseLeftButtonUp += delegate(object sender, MouseButtonEventArgs e) { e.Handled = true; choose(key, true); };
                control = button;
            }
            control.Margin = new Thickness(16, -3, -2, -3);
            Grid.SetColumn(control, 3);
            row.Children.Add(control);
            // It opens and closes like an installed language's heading: its voices, to hear before
            // Install. The name stays dim, as it is not installed.
            var head = new Border { CornerRadius = new CornerRadius(10), Padding = new Thickness(16, 12, 16, 12), Margin = new Thickness(0, 0, 0, open ? 6 : 8), Cursor = Cursors.Hand, Child = row };
            Lit(head, open ? "#12FFFFFF" : "#0AFFFFFF", "#1AFFFFFF");
            head.MouseLeftButtonUp += delegate { if (open) openGroups.Remove(group); else openGroups.Add(group); Fill(); };
            return head;
        }

        // Under an installed language's card: Remove, which frees its files. Asks first, the way
        // Reset does: the first click asks, a second within 4 s removes.
        UIElement RemoveButton(string key, string name, string help)
        {
            bool asking = confirming == key;
            var row = new StackPanel { Orientation = Orientation.Horizontal, Margin = new Thickness(0, 6, 0, 14) };
            var button = new Border { CornerRadius = new CornerRadius(7), Padding = new Thickness(13, 6, 13, 7), Cursor = Cursors.Hand, HorizontalAlignment = HorizontalAlignment.Left };
            button.Child = new TextBlock { Text = asking ? "Click Again to Remove" : name, FontSize = 12, FontWeight = asking ? FontWeights.SemiBold : FontWeights.Normal, Foreground = asking ? Brushes.White : Ui.Dim };
            if (asking) button.Background = new SolidColorBrush(Color.FromArgb(0xB0, Accent.R, Accent.G, Accent.B));
            else Lit(button, "#12FFFFFF", "#22FFFFFF");
            button.MouseLeftButtonUp += delegate
            {
                if (confirming == key) { confirming = ""; choose(key, true); return; }
                Confirm(key);
            };
            row.Children.Add(button);
            row.Children.Add(new TextBlock { Text = help, FontSize = 11.5, Foreground = Ui.Faint, VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(12, 0, 0, 0) });
            return row;
        }

        // A round button with a triangle: the voice says a sentence, and nothing is changed. While
        // that sentence plays it shows a square, and a click on it stops it.
        Border PlayButton(string voice, bool playing)
        {
            var sign = new System.Windows.Shapes.Path { Data = Geometry.Parse(playing ? "M0,0 L8,0 L8,8 L0,8 Z" : "M0,0 L7,4.5 L0,9 Z"), Fill = playing ? Brushes.White : Ui.Dim, Width = playing ? 8 : 7, Height = playing ? 8 : 9, HorizontalAlignment = HorizontalAlignment.Center, VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(playing ? 0 : 2, 0, 0, 0) };
            var button = new Border { Width = 28, Height = 28, CornerRadius = new CornerRadius(14), Cursor = Cursors.Hand, Child = sign, ToolTip = playing ? "Stop" : "Hear It" };
            if (playing) button.Background = Ui.Alpha(Accent, 0.85);
            else Lit(button, "#17FFFFFF", "#2EFFFFFF");
            button.MouseLeftButtonDown += delegate(object sender, MouseButtonEventArgs e) { e.Handled = true; };
            button.MouseLeftButtonUp += delegate(object sender, MouseButtonEventArgs e) { e.Handled = true; choose(playing ? "stop_preview" : "play", voice); };
            return button;
        }

        // A round button with a cross, the size of the play button beside it: takes the row out of
        // a list. Red under the mouse.
        Border RemoveButton(string key, string tip)
        {
            // No ground at rest, unlike the play button beside it: the two are told apart before the mouse comes.
            var cross = new System.Windows.Shapes.Path { Data = Geometry.Parse("M0,0 L9,9 M9,0 L0,9"), Stroke = Ui.Dim, StrokeThickness = 1.5, StrokeStartLineCap = PenLineCap.Round, StrokeEndLineCap = PenLineCap.Round,
                Width = 9, Height = 9, HorizontalAlignment = HorizontalAlignment.Center, VerticalAlignment = VerticalAlignment.Center };
            var button = new Border { Width = 28, Height = 28, CornerRadius = new CornerRadius(14), Cursor = Cursors.Hand, Child = cross, ToolTip = tip, Background = Brushes.Transparent };
            button.MouseEnter += delegate { button.Background = Ui.Paint("#D9C0443E"); cross.Stroke = Brushes.White; };
            button.MouseLeave += delegate { button.Background = Brushes.Transparent; cross.Stroke = Ui.Dim; };
            button.MouseLeftButtonDown += delegate(object sender, MouseButtonEventArgs e) { e.Handled = true; };
            button.MouseLeftButtonUp += delegate(object sender, MouseButtonEventArgs e) { e.Handled = true; choose(key, true); };
            return button;
        }

        // Six dots at the left of a ticked voice, where it is held to be dragged.
        static Border Grip()
        {
            var dots = new Canvas { Width = 8, Height = 12 };
            for (int r = 0; r < 3; r++)
                for (int c = 0; c < 2; c++)
                {
                    var dot = new System.Windows.Shapes.Ellipse { Width = 2.6, Height = 2.6, Fill = Ui.Faint };
                    Canvas.SetLeft(dot, c * 5); Canvas.SetTop(dot, r * 4.6);
                    dots.Children.Add(dot);
                }
            return new Border { Background = Brushes.Transparent, Padding = new Thickness(0, 6, 12, 6), Cursor = Cursors.SizeNS, VerticalAlignment = VerticalAlignment.Center, Child = dots, ToolTip = "Drag to Change the Order" };
        }

        // A ticked voice dragged up or down among the ticked voices of its language: the others
        // make room as it passes, and where it is let go is its new place, sent to the hub.
        void Drag(Border grip, Grid line, StackPanel card, string group, string voice)
        {
            double startY = 0, pitch = 0;
            int from = -1, to = -1;
            var rows = new List<FrameworkElement>();
            grip.MouseLeftButtonDown += delegate(object sender, MouseButtonEventArgs e)
            {
                e.Handled = true;
                List<string> order = Block(group);
                if (order.Count < 2) return;
                rows.Clear();
                foreach (UIElement child in card.Children)
                    if (child is Grid) rows.Add((FrameworkElement)child);
                rows = rows.GetRange(0, Math.Min(order.Count, rows.Count));  // the ticked (and the kept) come first
                from = to = rows.IndexOf(line);
                if (from < 0) return;
                pitch = line.ActualHeight + line.Margin.Top + line.Margin.Bottom + 1;  // a line and the rule under it
                startY = e.GetPosition(card).Y;
                Panel.SetZIndex(line, 5);
                grip.CaptureMouse();
            };
            grip.MouseMove += delegate(object sender, MouseEventArgs e)
            {
                if (!grip.IsMouseCaptured || from < 0) return;
                double dy = e.GetPosition(card).Y - startY;
                dy = Math.Max(-from * pitch, Math.Min((rows.Count - 1 - from) * pitch, dy));
                line.RenderTransform = new TranslateTransform(0, dy);
                to = Math.Max(0, Math.Min(rows.Count - 1, from + (int)Math.Round(dy / pitch)));
                for (int k = 0; k < rows.Count; k++)
                {
                    if (k == from) continue;
                    double shift = from < to && k > from && k <= to ? -pitch : from > to && k < from && k >= to ? pitch : 0;
                    rows[k].RenderTransform = new TranslateTransform(0, shift);
                }
            };
            grip.MouseLeftButtonUp += delegate
            {
                if (!grip.IsMouseCaptured) return;
                grip.ReleaseMouseCapture();
                foreach (FrameworkElement row in rows) row.RenderTransform = null;
                Panel.SetZIndex(line, 0);
                if (from < 0 || to == from) return;
                var order = Block(group);
                order.Remove(voice);
                order.Insert(to, voice);
                if (places.ContainsKey(group)) places[group] = new List<string>(order);
                var now = ticked[group];
                order.RemoveAll(delegate(string v) { return !now.Contains(v); });  // the kept are not sent
                ticked[group] = order;
                choose("voices_order." + group, order.ToArray());
            };
        }

        // A small rounded word with an i in a circle, which says what it means when the mouse rests
        // on it.
        static Border Tag(string word, string meaning)
        {
            var inside = new StackPanel { Orientation = Orientation.Horizontal };
            inside.Children.Add(new TextBlock { Text = word, FontSize = 10.5, Foreground = Ui.Dim, VerticalAlignment = VerticalAlignment.Center });
            var info = new Grid { Width = 11, Height = 11, Margin = new Thickness(5, 0, 0, 0), VerticalAlignment = VerticalAlignment.Center };
            info.Children.Add(new System.Windows.Shapes.Ellipse { Stroke = Ui.Dim, StrokeThickness = 1 });
            info.Children.Add(new TextBlock { Text = "i", FontSize = 8, FontWeight = FontWeights.SemiBold, Foreground = Ui.Dim, HorizontalAlignment = HorizontalAlignment.Center, VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(0, 0, 0, 1) });
            inside.Children.Add(info);
            var tip = new ToolTip { Content = new TextBlock { Text = meaning, TextWrapping = TextWrapping.Wrap, MaxWidth = 280 } };
            var pill = new Border { CornerRadius = new CornerRadius(5), Padding = new Thickness(6, 1, 5, 2), Margin = new Thickness(8, 0, 0, 0), Background = Ui.Paint("#1AFFFFFF"), Child = inside, Cursor = Cursors.Help, ToolTip = tip, VerticalAlignment = VerticalAlignment.Center };
            ToolTipService.SetInitialShowDelay(pill, 150);
            // Down a pixel: centered, its word sat 1 px above the description's line (measured in a
            // picture).
            pill.RenderTransform = new TranslateTransform(0, 1);
            return pill;
        }

        // One setting: its name and a sentence about it at the left, what sets it at the right.
        UIElement Line(Dictionary<string, object> item, StackPanel card)
        {
            string key = Overlay.Str(item, "key"), kind = Overlay.Str(item, "kind"), help = Overlay.Str(item, "help");
            object value = item.ContainsKey("value") ? item["value"] : null;
            object[] options = item.ContainsKey("options") && item["options"] is object[] ? (object[])item["options"] : new object[0];
            bool typing = kind == "key" && capturing == key;
            bool step = kind == "step", indent = item.ContainsKey("indent"), inset = item.ContainsKey("inset");
            // Under a step: in line with the step's title, past its number (16 + 22 + 12). In an
            // inset list, which starts there itself: 12 in from its edge.
            var line = new Grid { Margin = inset ? new Thickness(12, 8, 10, 9) : new Thickness(indent ? 50 : 16, step ? 13 : 10, 14, step ? 13 : 11) };
            line.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            line.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
            var words = new StackPanel { VerticalAlignment = VerticalAlignment.Center };
            // A voice of a language not installed is only heard: no switch, nothing to drag.
            bool switchable = kind != "voice" || !item.ContainsKey("switch") || Convert.ToBoolean(item["switch"], CultureInfo.InvariantCulture);
            if (kind == "voice" && switchable && (!Folded(item) || Kept(item)))  // a ticked voice, or one just unticked: dragged by its grip
            {
                line.ColumnDefinitions.Insert(0, new ColumnDefinition { Width = GridLength.Auto });
                var grip = Grip();
                line.Children.Add(grip);
                Grid.SetColumn(words, 1);
                Drag(grip, line, card, Overlay.Str(item, "group"), Overlay.Str(item, "voice"));
            }
            if (step)  // a step of a few: its number in a circle, blue on the one to do now
            {
                bool now = item.ContainsKey("now") && Convert.ToBoolean(item["now"], CultureInfo.InvariantCulture);
                bool done = item.ContainsKey("done") && Convert.ToBoolean(item["done"], CultureInfo.InvariantCulture);
                line.ColumnDefinitions.Insert(0, new ColumnDefinition { Width = GridLength.Auto });
                UIElement mark = done  // a step behind you: a check in place of its number
                    ? (UIElement)new System.Windows.Shapes.Path { Data = Geometry.Parse("M0,4 L3.2,7.2 L9,1"), Stroke = Brushes.White, StrokeThickness = 1.6, StrokeStartLineCap = PenLineCap.Round, StrokeEndLineCap = PenLineCap.Round, StrokeLineJoin = PenLineJoin.Round,
                        Width = 10, Height = 9, HorizontalAlignment = HorizontalAlignment.Center, VerticalAlignment = VerticalAlignment.Center }
                    : new TextBlock { Text = Overlay.Str(item, "step"), FontSize = 11.5, FontWeight = FontWeights.SemiBold, Foreground = now ? Brushes.White : Ui.Dim,
                        HorizontalAlignment = HorizontalAlignment.Center, VerticalAlignment = VerticalAlignment.Center };
                var number = new Border { Width = 22, Height = 22, CornerRadius = new CornerRadius(11), Margin = new Thickness(0, 0, 12, 0), VerticalAlignment = VerticalAlignment.Center,
                    Background = now ? Ui.Alpha(Accent, 0.95) : done ? Ui.Alpha(Accent, 0.35) : Ui.Paint("#1FFFFFFF"), Child = mark };
                line.Children.Add(number);
                Grid.SetColumn(words, 1);
            }
            if (kind == "text" && item.ContainsKey("inline") && renaming == key) words.Children.Add(NameBox(key, Overlay.Str(item, "name")));
            else words.Children.Add(new TextBlock { Text = Overlay.Str(item, "name"), FontSize = 13, FontWeight = step ? FontWeights.SemiBold : FontWeights.Normal, TextTrimming = TextTrimming.CharacterEllipsis });
            bool warn = item.ContainsKey("warn") && Convert.ToBoolean(item["warn"], CultureInfo.InvariantCulture);
            if (typing) help = "Press the new keys. Esc keeps the old ones, Delete leaves it without a key.";
            string tag = Overlay.Str(item, "tag");
            if (tag.Length > 0)  // a voice's description with a word after it that explains itself under the mouse
            {
                var row = new StackPanel { Orientation = Orientation.Horizontal, Margin = new Thickness(0, 2, 0, 0) };
                if (help.Length > 0) row.Children.Add(new TextBlock { Text = help, FontSize = 11.5, Foreground = Ui.Faint, VerticalAlignment = VerticalAlignment.Center });
                row.Children.Add(Tag(tag, Overlay.Str(item, "tag_help")));
                words.Children.Add(row);
            }
            else if (help.Length > 0) words.Children.Add(new TextBlock { Text = help, FontSize = 11.5, Foreground = warn ? Ui.Paint("#FFE8A0A0") : typing ? Ui.Dim : Ui.Faint, TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, 2, 0, 0) });
            string idle = Overlay.Str(item, "idle");
            if (idle.Length > 0)  // it changes nothing as things are set: faint, and when it would
            {
                words.Children.Add(new TextBlock { Text = idle, FontSize = 11.5, Foreground = Ui.Faint, Margin = new Thickness(0, 2, 0, 0) });
                line.Opacity = 0.45;
            }
            line.Children.Add(words);

            FrameworkElement control;
            if (kind == "switch")
            {
                bool on = value != null && Convert.ToBoolean(value, CultureInfo.InvariantCulture);
                control = new Toggle(on);
                control.MouseLeftButtonUp += delegate { choose(key, !on); };
            }
            else if (kind == "number") control = Number(key, item, value);
            else if (kind == "key") control = KeyBox(key, Convert.ToString(value, CultureInfo.InvariantCulture) ?? "", typing);
            else if (kind == "pick") control = Pick(key, options, value);
            else if (kind == "color") control = ColorBox(key, item, value);
            else if (kind == "voice" && !switchable) control = new Border { Width = 36, Height = 20 };
            else if (kind == "voice") control = new Toggle(value != null && Convert.ToBoolean(value, CultureInfo.InvariantCulture));
            else if (kind == "button")
            {
                bool primary = item.ContainsKey("primary") && Convert.ToBoolean(item["primary"], CultureInfo.InvariantCulture);
                string page = Overlay.Str(item, "page");
                control = page.Length > 0 ? WordButton(Overlay.Str(item, "button"), delegate { Open(page); }, primary)
                                          : RowButton(key, Overlay.Str(item, "button"), primary);
            }
            else if (step) control = StepControls(key, item, value);
            else if (kind == "remove") control = RemoveButton(key, Overlay.Str(item, "tip"));
            else if (kind == "text" && item.ContainsKey("button"))  // a voice of one's own: Rename (here, in place) and Remove
            {
                var both = new StackPanel { Orientation = Orientation.Horizontal };
                var rename = WordButton("Rename", delegate { renaming = key; Fill(); });
                rename.Margin = new Thickness(0, 0, 6, 0);
                both.Children.Add(rename);
                string forget = Overlay.Str(item, "button_key");  // nothing brings a removed voice back: the first click asks
                bool asking = confirming == forget;
                both.Children.Add(WordButton(asking ? "Click Again to Remove" : Overlay.Str(item, "button"),
                    delegate { if (confirming == forget) { confirming = ""; choose(forget, true); } else Confirm(forget); }, false, asking));
                control = both;
            }
            else if (kind == "text") control = TextField(key, Convert.ToString(value, CultureInfo.InvariantCulture) ?? "", Overlay.Str(item, "placeholder"));
            else if (kind == "file") control = FileButton(key, Overlay.Str(item, "button"), Overlay.Str(item, "filter"), Overlay.Str(item, "folder"),
                item.ContainsKey("primary") && Convert.ToBoolean(item["primary"], CultureInfo.InvariantCulture));
            else control = Segments(key, options, value);
            if (kind == "voice" && switchable)
            {
                bool on = ((Toggle)control).On;
                string group = Overlay.Str(item, "group"), voice = Overlay.Str(item, "voice");
                control.MouseLeftButtonUp += delegate { Tick(key, group, voice, on); };
            }
            string heard = kind == "voice" || item.ContainsKey("voice") ? Overlay.Str(item, "voice") : item.ContainsKey("play") && Convert.ToBoolean(item["play"], CultureInfo.InvariantCulture) ? Convert.ToString(value, CultureInfo.InvariantCulture) : "";
            if (heard != null && heard.Length > 0)  // a voice: a button to hear it beside what sets it
            {
                var both = new StackPanel { Orientation = Orientation.Horizontal };
                // A voice not downloaded yet has nothing to play: room the size of the button, so the switches line up.
                bool hearable = !item.ContainsKey("preview") || Convert.ToBoolean(item["preview"], CultureInfo.InvariantCulture);
                FrameworkElement play = hearable ? (FrameworkElement)PlayButton(heard, item.ContainsKey("playing") && Convert.ToBoolean(item["playing"], CultureInfo.InvariantCulture))
                                                 : new Border { Width = 28, Height = 28 };
                play.Margin = new Thickness(0, 0, kind == "remove" ? 14 : 10, 0);
                if (kind == "pick") control.Width = 214;  // one width for every session's voice, so the buttons line up
                both.Children.Add(play);
                both.Children.Add(control);
                control.VerticalAlignment = VerticalAlignment.Center;
                control = both;
            }
            control.Margin = new Thickness(18, 0, 0, 0);
            control.VerticalAlignment = VerticalAlignment.Center;
            Grid.SetColumn(control, line.ColumnDefinitions.Count - 1);
            line.Children.Add(control);
            return line;
        }

        // A name typed over where it stands (a voice of one's own, after Rename): Enter or a click
        // elsewhere renames it, Esc or an empty box puts it back.
        string renaming = "";
        FrameworkElement NameBox(string key, string name)
        {
            var box = new TextBox {
                Text = name, MaxLength = 32, FontSize = 13, MinWidth = 40, HorizontalAlignment = HorizontalAlignment.Left, Margin = new Thickness(-2, 0, 0, 0),
                Background = Brushes.Transparent, BorderThickness = new Thickness(0, 0, 0, 1), BorderBrush = Brushes.Transparent, Padding = new Thickness(0),
                Foreground = Brushes.White, CaretBrush = Brushes.White, SelectionBrush = Ui.Alpha(Accent, 1),
            };
            box.Loaded += delegate { box.Focus(); box.SelectAll(); };
            bool done = false;
            box.MouseEnter += delegate { if (!box.IsKeyboardFocused) box.BorderBrush = Ui.Paint("#40FFFFFF"); };
            box.MouseLeave += delegate { if (!box.IsKeyboardFocused) box.BorderBrush = Brushes.Transparent; };
            box.PreviewMouseLeftButtonDown += delegate { Window.Activate(); };
            box.GotKeyboardFocus += delegate { box.BorderBrush = Ui.Paint("#80FFFFFF"); };
            box.LostKeyboardFocus += delegate
            {
                box.BorderBrush = Brushes.Transparent;
                string text = box.Text.Trim();
                if (done) return;
                done = true;
                renaming = "";
                if (text.Length == 0 || text == name) box.Dispatcher.BeginInvoke(new Action(Fill));
                else choose(key, text);
            };
            box.KeyDown += delegate(object sender, KeyEventArgs e)
            {
                if (e.Key == Key.Escape) box.Text = name;
                if (e.Key == Key.Enter || e.Key == Key.Escape) { Keyboard.ClearFocus(); Window.Focus(); e.Handled = true; }
            };
            return box;
        }

        // A box to type a few words in. Each change is sent as it is typed: the hub keeps it
        // without drawing the window again, so the caret stays where it is.
        FrameworkElement TextField(string key, string text, string placeholder)
        {
            var hint = new TextBlock { Text = placeholder, FontSize = 12.5, Foreground = Ui.Faint, IsHitTestVisible = false, VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(2, 0, 0, 0),
                Visibility = text.Length == 0 ? Visibility.Visible : Visibility.Collapsed };
            var box = new TextBox {
                Text = text, MaxLength = 32, FontSize = 12.5, VerticalAlignment = VerticalAlignment.Center,
                Background = Brushes.Transparent, BorderThickness = new Thickness(0), Padding = new Thickness(0),
                Foreground = Brushes.White, CaretBrush = Brushes.White, SelectionBrush = Ui.Alpha(Accent, 1),
            };
            var inside = new Grid();
            inside.Children.Add(box);
            inside.Children.Add(hint);
            var frame = new Border { CornerRadius = new CornerRadius(6), Width = 190, Padding = new Thickness(7, 3, 7, 4), VerticalAlignment = VerticalAlignment.Center, Background = Ui.Paint("#14FFFFFF"),
                BorderBrush = Ui.Paint("#30FFFFFF"), BorderThickness = new Thickness(1), Child = inside, Cursor = Cursors.IBeam };
            frame.MouseLeftButtonUp += delegate { box.Focus(); };
            box.PreviewMouseLeftButtonDown += delegate { Window.Activate(); };
            box.GotKeyboardFocus += delegate { frame.BorderBrush = Ui.Alpha(Accent, 1); };
            box.LostKeyboardFocus += delegate { frame.BorderBrush = Ui.Paint("#30FFFFFF"); };
            box.TextChanged += delegate
            {
                hint.Visibility = box.Text.Length == 0 ? Visibility.Visible : Visibility.Collapsed;
                choose(key, box.Text);
            };
            box.KeyDown += delegate(object sender, KeyEventArgs e)
            {
                if (e.Key == Key.Enter) { Keyboard.ClearFocus(); Window.Focus(); e.Handled = true; }
            };
            return frame;
        }

        // A word button that opens Windows' own Open dialog; the files picked are sent as a list.
        // `folder`: where the dialog opens ("" for wherever Windows last left it).
        FrameworkElement FileButton(string key, string label, string filter, string folder, bool primary)
        {
            var button = new Border { CornerRadius = new CornerRadius(6), Padding = new Thickness(11, 4, 11, 5), Cursor = Cursors.Hand,
                Child = new TextBlock { Text = label, FontSize = 12, FontWeight = primary ? FontWeights.SemiBold : FontWeights.Normal, Foreground = Brushes.White } };
            if (primary) Lit(button, "#D9006896", "#FF006896");  // the accent, as WordButton's primary
            else Lit(button, "#1FFFFFFF", "#33FFFFFF");
            button.MouseLeftButtonDown += delegate(object sender, MouseButtonEventArgs e) { e.Handled = true; };
            button.MouseLeftButtonUp += delegate(object sender, MouseButtonEventArgs e)
            {
                e.Handled = true;
                var dialog = new Microsoft.Win32.OpenFileDialog { Multiselect = true, Filter = filter.Length > 0 ? filter : "All files|*.*" };
                if (folder.Length > 0) dialog.InitialDirectory = folder;
                if (dialog.ShowDialog(Window) == true) choose(key, dialog.FileNames);
            };
            return button;
        }

        // A word button in a row: Open. `primary`: blue, the next thing to press, as Install is.
        FrameworkElement RowButton(string key, string label, bool primary = false)
        {
            return WordButton(label, delegate { choose(key, true); }, primary);
        }

        // `danger`: red, for the second click of one that takes something away (blue is the next step).
        FrameworkElement WordButton(string label, Action pressed, bool primary = false, bool danger = false)
        {
            var button = new Border { CornerRadius = new CornerRadius(6), Padding = new Thickness(11, 4, 11, 5), Cursor = Cursors.Hand, VerticalAlignment = VerticalAlignment.Center,
                Child = new TextBlock { Text = label, FontSize = 12, FontWeight = primary ? FontWeights.SemiBold : FontWeights.Normal, Foreground = Brushes.White } };
            if (primary)
            {
                button.Background = Ui.Alpha(Accent, 0.85);
                button.MouseEnter += delegate { button.Background = Ui.Alpha(Accent, 1.0); };
                button.MouseLeave += delegate { button.Background = Ui.Alpha(Accent, 0.85); };
            }
            else if (danger) Lit(button, "#B0B8433F", "#E0B8433F");
            else Lit(button, "#1FFFFFFF", "#33FFFFFF");
            button.MouseLeftButtonDown += delegate(object sender, MouseButtonEventArgs e) { e.Handled = true; };
            button.MouseLeftButtonUp += delegate(object sender, MouseButtonEventArgs e) { e.Handled = true; pressed(); };
            return button;
        }

        // What a step has at the right: how much there is (a bar and its words), a box to type
        // in, a button; any of them.
        FrameworkElement StepControls(string key, Dictionary<string, object> item, object value)
        {
            var row = new StackPanel { Orientation = Orientation.Horizontal };
            if (item.ContainsKey("meter"))
            {
                double done = Convert.ToDouble(item["meter"], CultureInfo.InvariantCulture);
                bool low = item.ContainsKey("warn") && Convert.ToBoolean(item["warn"], CultureInfo.InvariantCulture);
                row.Children.Add(new TextBlock { Text = Overlay.Str(item, "meter_text"), FontSize = 12, Foreground = low ? Ui.Paint("#FFE8A0A0") : Ui.Dim, VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(0, 0, 10, 0) });
                var track = new Grid { Width = 110, Height = 6, VerticalAlignment = VerticalAlignment.Center };
                track.Children.Add(new Border { CornerRadius = new CornerRadius(3), Background = Ui.Paint("#26FFFFFF") });
                if (done > 0) track.Children.Add(new Border { CornerRadius = new CornerRadius(3), HorizontalAlignment = HorizontalAlignment.Left, Width = Math.Max(6, 110 * Math.Min(1, done)),
                    Background = low ? Ui.Paint("#FFE8A0A0") : Ui.Paint("#A6FFFFFF") });  // not blue: blue is the next button
                row.Children.Add(track);
            }
            if (item.ContainsKey("field"))
            {
                var field = TextField(key, Convert.ToString(value, CultureInfo.InvariantCulture) ?? "", Overlay.Str(item, "placeholder"));
                field.Margin = new Thickness(0, 0, 8, 0);
                row.Children.Add(field);
            }
            if (item.ContainsKey("button"))
            {
                bool primary = item.ContainsKey("primary") && Convert.ToBoolean(item["primary"], CultureInfo.InvariantCulture);
                var button = (Border)RowButton(item.ContainsKey("button_key") ? Overlay.Str(item, "button_key") : key, Overlay.Str(item, "button"), primary);
                string widest = Overlay.Str(item, "widest");
                if (widest.Length > 0)  // as wide as its widest word, so it does not jump as its word changes
                {
                    var label = (TextBlock)button.Child;
                    label.HorizontalAlignment = HorizontalAlignment.Center;
                    button.Child = null;
                    button.Child = new Grid { Children = { new TextBlock { Text = widest, FontSize = 12, FontWeight = FontWeights.SemiBold, Visibility = Visibility.Hidden }, label } };
                }
                if (item.ContainsKey("busy") && Convert.ToBoolean(item["busy"], CultureInfo.InvariantCulture)) { button.Opacity = 0.55; button.IsHitTestVisible = false; }
                row.Children.Add(button);
            }
            return row;
        }

        // A few choices side by side, the chosen one raised.
        FrameworkElement Segments(string key, object[] options, object value)
        {
            var row = new StackPanel { Orientation = Orientation.Horizontal };
            foreach (object o in options)
            {
                var pair = o as object[];
                if (pair == null || pair.Length < 2) continue;
                object mine = pair[0];
                bool on = Same(mine, value);
                var part = new Border { CornerRadius = new CornerRadius(6), Padding = new Thickness(11, 4, 11, 5), Cursor = Cursors.Hand };
                part.Child = new TextBlock { Text = Convert.ToString(pair[1], CultureInfo.InvariantCulture), FontSize = 12, FontWeight = on ? FontWeights.SemiBold : FontWeights.Normal, Foreground = on ? Brushes.White : Ui.Dim };
                if (on) part.Background = Ui.Paint("#3DFFFFFF");
                else
                {
                    Lit(part, "#00FFFFFF", "#1AFFFFFF");
                    part.MouseLeftButtonUp += delegate { choose(key, mine); };
                }
                row.Children.Add(part);
            }
            return new Border { CornerRadius = new CornerRadius(8), Background = Ui.Paint("#17FFFFFF"), Padding = new Thickness(2), Child = row };
        }

        FrameworkElement Number(string key, Dictionary<string, object> item, object value)
        {
            double min = Convert.ToDouble(item["min"], CultureInfo.InvariantCulture), max = Convert.ToDouble(item["max"], CultureInfo.InvariantCulture);
            double step = Convert.ToDouble(item["step"], CultureInfo.InvariantCulture);
            string unit = Overlay.Str(item, "unit");
            // "scale": the figure shown is the value times this, as 0.9 shown as 90%.
            double scale = item.ContainsKey("scale") ? Convert.ToDouble(item["scale"], CultureInfo.InvariantCulture) : 1;
            string places = step * scale >= 1 ? "0" : step * scale >= 0.1 ? "0.0" : "0.00";
            var slide = new Slide(min, max, step, value == null ? min : Convert.ToDouble(value, CultureInfo.InvariantCulture));
            var figure = new TextBlock { FontSize = 12, FontWeight = FontWeights.SemiBold, Foreground = Ui.Dim, Width = 46, TextAlignment = TextAlignment.Right, VerticalAlignment = VerticalAlignment.Center };
            figure.Text = (slide.Value * scale).ToString(places, CultureInfo.InvariantCulture) + unit;
            slide.Moved = delegate(double now)
            {
                figure.Text = (now * scale).ToString(places, CultureInfo.InvariantCulture) + unit;
                if (Previewing != null) Previewing(key, now);
            };
            slide.Chosen = delegate(double now) { choose(key, now); };
            var row = new StackPanel { Orientation = Orientation.Horizontal };
            row.Children.Add(slide);
            row.Children.Add(figure);
            return row;
        }

        // One key of a hotkey. Not amber like the keys of a request: nothing here asks for you.
        static Border Cap(string key)
        {
            return new Border {
                CornerRadius = new CornerRadius(4), BorderThickness = new Thickness(1), Padding = new Thickness(6, 1, 6, 2), Margin = new Thickness(0, 0, 4, 0), MinWidth = 22,
                BorderBrush = Ui.Paint("#52FFFFFF"), Background = Ui.Paint("#1FFFFFFF"),
                Child = new TextBlock { Text = Ui.KeyLabel(key), FontSize = 11.5, FontWeight = FontWeights.SemiBold, HorizontalAlignment = HorizontalAlignment.Center },
            };
        }

        // A hotkey as its keys. A click on it waits for new ones.
        FrameworkElement KeyBox(string key, string combo, bool typing)
        {
            var box = new Border { CornerRadius = new CornerRadius(8), BorderThickness = new Thickness(1), Padding = new Thickness(7, 5, 3, 5), Cursor = Cursors.Hand, MinHeight = 32 };
            if (typing)
            {
                box.Background = Ui.Alpha(Accent, 0.16);
                box.BorderBrush = Ui.Alpha(Accent, 0.9);
                box.Padding = new Thickness(10, 5, 10, 5);
                box.Child = new TextBlock { Text = "Press the keys", FontSize = 12, FontWeight = FontWeights.SemiBold, VerticalAlignment = VerticalAlignment.Center };
            }
            else
            {
                box.BorderBrush = Ui.Paint("#00FFFFFF");
                Lit(box, "#00FFFFFF", "#14FFFFFF");
                if (combo.Trim().Length == 0)
                {
                    box.Padding = new Thickness(10, 5, 10, 5);
                    box.Child = new TextBlock { Text = "No key", FontSize = 12, Foreground = Ui.Faint, VerticalAlignment = VerticalAlignment.Center };
                }
                else
                {
                    var caps = new StackPanel { Orientation = Orientation.Horizontal, VerticalAlignment = VerticalAlignment.Center };
                    foreach (string part in combo.Split('+')) if (part.Trim().Length > 0) caps.Children.Add(Cap(part.Trim()));
                    box.Child = caps;
                }
            }
            box.MouseLeftButtonUp += delegate
            {
                bool start = capturing != key;
                capturing = start ? key : "";
                typingKey(start);
                Fill();
                Window.Activate();
                Window.Focus();
            };
            return box;
        }

        // One of many: what is chosen, and a list that drops down from it.
        FrameworkElement Pick(string key, object[] options, object value)
        {
            string shown = Convert.ToString(value, CultureInfo.InvariantCulture) ?? "";
            var menu = new StackPanel();
            var popup = new Drop { Placement = System.Windows.Controls.Primitives.PlacementMode.Bottom, StaysOpen = false, AllowsTransparency = true, VerticalOffset = 4 };
            foreach (object o in options)
            {
                var pair = o as object[];
                if (pair == null || pair.Length < 2) continue;
                object mine = pair[0];
                bool on = Same(mine, value);
                if (on) shown = Convert.ToString(pair[1], CultureInfo.InvariantCulture);
                var entry = new Border { CornerRadius = new CornerRadius(5), Padding = new Thickness(10, 4, 10, 5), Cursor = Cursors.Hand };
                entry.Child = new TextBlock { Text = Convert.ToString(pair[1], CultureInfo.InvariantCulture), FontSize = 12, FontWeight = on ? FontWeights.SemiBold : FontWeights.Normal, Foreground = on ? Brushes.White : Ui.Dim };
                Lit(entry, on ? "#2EFFFFFF" : "#00FFFFFF", "#24FFFFFF");
                entry.MouseLeftButtonUp += delegate { popup.IsOpen = false; if (!on) choose(key, mine); };
                menu.Children.Add(entry);
            }
            popup.Child = new Border {
                CornerRadius = new CornerRadius(9), Background = Ui.Paint("#FA20242C"), BorderBrush = Ui.Paint("#38FFFFFF"), BorderThickness = new Thickness(1), Padding = new Thickness(4), MinWidth = 160,
                Child = new ScrollViewer { MaxHeight = 264, VerticalScrollBarVisibility = ScrollBarVisibility.Hidden, Focusable = false, Content = menu },
            };
            var face = new Grid();
            face.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            face.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
            face.Children.Add(new TextBlock { Text = shown, FontSize = 12, VerticalAlignment = VerticalAlignment.Center });
            var arrow = new System.Windows.Shapes.Path { Data = Geometry.Parse("M0,0 L4,4 L8,0"), Stroke = Ui.Dim, StrokeThickness = 1.4, StrokeStartLineCap = PenLineCap.Round, StrokeEndLineCap = PenLineCap.Round, StrokeLineJoin = PenLineJoin.Round, VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(10, 2, 0, 0) };
            Grid.SetColumn(arrow, 1);
            face.Children.Add(arrow);
            var box = new Border { CornerRadius = new CornerRadius(8), BorderBrush = Ui.Paint("#24FFFFFF"), BorderThickness = new Thickness(1), Padding = new Thickness(11, 5, 10, 6), MinWidth = 160, Cursor = Cursors.Hand, Child = face };
            Lit(box, "#17FFFFFF", "#26FFFFFF");
            popup.PlacementTarget = box;
            // A second click on the box closes the list. The list already shuts on the press of
            // that click, as any click outside it does, so the release must not open it again. The
            // moment it shut is taken when IsOpen turns false, not from Closed, which comes later:
            // with a quick tap (press and release together, as a touchpad gives) the release was
            // handled before Closed and opened the list again.
            DateTime shut = DateTime.MinValue;
            popup.Toggled = delegate { if (!popup.IsOpen) shut = DateTime.UtcNow; };
            box.MouseLeftButtonUp += delegate
            {
                if (popup.IsOpen) popup.IsOpen = false;
                else if ((DateTime.UtcNow - shut).TotalMilliseconds > 400) popup.IsOpen = true;
            };
            return box;
        }

        // A color: a dot of it and its code, which can be typed over (Enter or a click elsewhere
        // takes it, Esc puts it back). A click on the dot or the arrow drops down the ready
        // colors, the setting's own first, and Reset. The code is typed here in the window and
        // not in the list, so that the keys go where the window's other keys go. "" (the glass's
        // own slate) is drawn as the item's "empty" color, its code faint.
        FrameworkElement ColorBox(string key, Dictionary<string, object> item, object value)
        {
            string now = (Convert.ToString(value, CultureInfo.InvariantCulture) ?? "").ToUpperInvariant();
            string empty = Overlay.Str(item, "empty", "#3A4150").ToUpperInvariant();
            object[] swatches = item.ContainsKey("swatches") && item["swatches"] is object[] ? (object[])item["swatches"] : new object[0];
            string first = swatches.Length > 0 ? (Convert.ToString(swatches[0], CultureInfo.InvariantCulture) ?? "") : now;
            Color seen = Ui.ColorOr(now.Length > 0 ? now : empty, Colors.Gray);
            string code = (now.Length > 0 ? now : empty).TrimStart('#');

            var shown = new System.Windows.Shapes.Ellipse { Width = 16, Height = 16, Fill = new SolidColorBrush(seen), Stroke = Ui.Paint("#52FFFFFF"), StrokeThickness = 1, VerticalAlignment = VerticalAlignment.Center };
            var typed = new TextBox {
                Text = code, MaxLength = 7, Width = 58, Margin = new Thickness(-2, 0, 0, 0), FontSize = 12, CharacterCasing = CharacterCasing.Upper, VerticalAlignment = VerticalAlignment.Center,
                Background = Brushes.Transparent, BorderThickness = new Thickness(0), Padding = new Thickness(0),
                Foreground = now.Length > 0 ? Brushes.White : Ui.Faint, CaretBrush = Brushes.White, SelectionBrush = Ui.Alpha(Accent, 1),
            };
            var popup = new Drop { Placement = System.Windows.Controls.Primitives.PlacementMode.Bottom, StaysOpen = false, AllowsTransparency = true, VerticalOffset = 4 };
            var grid = new WrapPanel { Width = 5 * 30 };
            foreach (object o in swatches)
            {
                string mine = (Convert.ToString(o, CultureInfo.InvariantCulture) ?? "").ToUpperInvariant();
                bool on = mine == now;
                var dot = new Border {
                    Width = 24, Height = 24, CornerRadius = new CornerRadius(12), Margin = new Thickness(3), Cursor = Cursors.Hand,
                    Background = new SolidColorBrush(Ui.ColorOr(mine.Length > 0 ? mine : empty, Colors.Gray)),
                    BorderBrush = on ? Brushes.White : Ui.Paint("#38FFFFFF"), BorderThickness = new Thickness(on ? 2 : 1),
                    ToolTip = mine.Length > 0 ? mine : "As it was",
                };
                dot.MouseLeftButtonUp += delegate { popup.IsOpen = false; if (!on) choose(key, mine); };
                grid.Children.Add(dot);
            }
            // The last place: any color, by eye. It swaps the ready colors for the picker; what is
            // dragged shows at once in the box and on the overlay, and is chosen when the list shuts.
            var menu = new StackPanel();
            var wheel = new Border {
                Width = 24, Height = 24, CornerRadius = new CornerRadius(12), Margin = new Thickness(3), Cursor = Cursors.Hand,
                Background = HueWheel(), BorderBrush = Ui.Paint("#38FFFFFF"), BorderThickness = new Thickness(1), ToolTip = "Any color",
            };
            string picked = null;
            wheel.MouseLeftButtonUp += delegate
            {
                var plane = new ColorPlane(seen) { Margin = new Thickness(3, 3, 3, 4) };
                plane.Moved = delegate(Color c)
                {
                    picked = "#" + c.R.ToString("X2") + c.G.ToString("X2") + c.B.ToString("X2");
                    shown.Fill = new SolidColorBrush(c);
                    typed.Text = picked.Substring(1);
                    typed.Foreground = Brushes.White;
                    if (PreviewingColor != null) PreviewingColor(key, picked);
                };
                menu.Children.RemoveAt(0);
                menu.Children.Insert(0, plane);
            };
            grid.Children.Add(wheel);
            menu.Children.Add(grid);
            if (now != first.ToUpperInvariant())
            {
                var back = new Border { CornerRadius = new CornerRadius(5), Padding = new Thickness(8, 4, 8, 5), Margin = new Thickness(0, 4, 0, 0), Cursor = Cursors.Hand,
                    Child = new TextBlock { Text = "Reset", FontSize = 12, Foreground = Ui.Dim } };
                Lit(back, "#00FFFFFF", "#24FFFFFF");
                back.MouseLeftButtonUp += delegate { popup.IsOpen = false; choose(key, first); };
                menu.Children.Add(back);
            }
            popup.Child = new Border {
                CornerRadius = new CornerRadius(9), Background = Ui.Paint("#FA20242C"), BorderBrush = Ui.Paint("#38FFFFFF"), BorderThickness = new Thickness(1), Padding = new Thickness(5),
                Child = menu,
            };

            var face = new StackPanel { Orientation = Orientation.Horizontal };
            var opener = new StackPanel { Orientation = Orientation.Horizontal, Background = Brushes.Transparent, Cursor = Cursors.Hand };
            opener.Children.Add(shown);
            var hash = new TextBlock { Text = "#", FontSize = 12, Foreground = Ui.Faint, Margin = new Thickness(9, 0, 0, 0), VerticalAlignment = VerticalAlignment.Center };
            bool done = false;
            Action take = delegate
            {
                if (done) return;
                string text = typed.Text.Trim().TrimStart('#').ToUpperInvariant();
                bool color = text.Length == 6;
                foreach (char c in text) color &= Uri.IsHexDigit(c);
                if (!color || text == code) { typed.Text = code; return; }
                done = true;
                choose(key, "#" + text);
            };
            typed.PreviewMouseLeftButtonDown += delegate { Window.Activate(); };
            typed.GotKeyboardFocus += delegate { typed.Dispatcher.BeginInvoke(new Action(typed.SelectAll)); };
            typed.LostKeyboardFocus += delegate { take(); };
            typed.KeyDown += delegate(object sender, KeyEventArgs e)
            {
                if (e.Key == Key.Enter) { take(); e.Handled = true; }
            };
            var arrow = new System.Windows.Shapes.Path { Data = Geometry.Parse("M0,0 L4,4 L8,0"), Stroke = Ui.Dim, StrokeThickness = 1.4, StrokeStartLineCap = PenLineCap.Round, StrokeEndLineCap = PenLineCap.Round, StrokeLineJoin = PenLineJoin.Round, VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(6, 2, 0, 0) };
            face.Children.Add(opener);
            face.Children.Add(hash);
            face.Children.Add(typed);
            var arrowHit = new Border { Background = Brushes.Transparent, Cursor = Cursors.Hand, Child = arrow, Padding = new Thickness(0, 4, 0, 4) };
            face.Children.Add(arrowHit);
            var box = new Border { CornerRadius = new CornerRadius(8), BorderBrush = Ui.Paint("#24FFFFFF"), BorderThickness = new Thickness(1), Padding = new Thickness(9, 5, 10, 6), Child = face };
            Lit(box, "#17FFFFFF", "#26FFFFFF");
            popup.PlacementTarget = box;
            // As in Pick: a second click closes the list, which has already shut on the press.
            DateTime shut = DateTime.MinValue;
            popup.Toggled = delegate
            {
                if (!popup.IsOpen)
                {
                    shut = DateTime.UtcNow;
                    // The picker's color is chosen as the list shuts; next time it opens on the ready colors.
                    if (picked != null && picked != "#" + code) { done = true; choose(key, picked); }
                    picked = null;
                    if (!(menu.Children[0] is WrapPanel)) { menu.Children.RemoveAt(0); menu.Children.Insert(0, grid); }
                }
                List = popup.IsOpen ? popup : null;
            };
            MouseButtonEventHandler open = delegate
            {
                if (popup.IsOpen) popup.IsOpen = false;
                else if ((DateTime.UtcNow - shut).TotalMilliseconds > 400)
                {
                    // Its right edge under the box's, so it does not reach past the window's side.
                    popup.Child.Measure(new Size(double.PositiveInfinity, double.PositiveInfinity));
                    popup.HorizontalOffset = box.ActualWidth - popup.Child.DesiredSize.Width;
                    popup.IsOpen = true;
                }
            };
            opener.MouseLeftButtonUp += open;
            arrowHit.MouseLeftButtonUp += open;
            return box;
        }

        // The picker's mark among the ready colors: the hues all around, as a color wheel.
        static Brush HueWheel()
        {
            var drawing = new DrawingGroup();
            const int parts = 36;
            for (int i = 0; i < parts; i++)
            {
                double a = i * 2 * Math.PI / parts - Math.PI / 2, b = (i + 1.05) * 2 * Math.PI / parts - Math.PI / 2;
                var figure = new PathFigure { StartPoint = new Point(12, 12), IsClosed = true };
                figure.Segments.Add(new LineSegment(new Point(12 + 12 * Math.Cos(a), 12 + 12 * Math.Sin(a)), false));
                figure.Segments.Add(new ArcSegment(new Point(12 + 12 * Math.Cos(b), 12 + 12 * Math.Sin(b)), new Size(12, 12), 0, false, SweepDirection.Clockwise, false));
                var geometry = new PathGeometry();
                geometry.Figures.Add(figure);
                drawing.Children.Add(new GeometryDrawing(new SolidColorBrush(ColorPlane.FromHsv(i * 360.0 / parts, 1, 1)), null, geometry));
            }
            // Paler toward the middle, as a wheel of shades is.
            var middle = new RadialGradientBrush(Color.FromArgb(0xE0, 0xFF, 0xFF, 0xFF), Color.FromArgb(0, 0xFF, 0xFF, 0xFF));
            drawing.Children.Add(new GeometryDrawing(middle, null, new EllipseGeometry(new Point(12, 12), 12, 12)));
            var brush = new DrawingBrush(drawing) { Stretch = Stretch.Fill };
            brush.Freeze();
            return brush;
        }

        // A list that has dropped down, for the pictures of tests/overlay_check.py: it is a window
        // of its own, and its place is reported with the settings window's.
        System.Windows.Controls.Primitives.Popup List;

        public int[] ListArea()
        {
            if (List == null || !List.IsOpen || List.Child == null) return null;
            var source = PresentationSource.FromVisual(List.Child) as HwndSource;
            return source == null ? null : Glass.AreaOf(source.Handle);
        }

        // Esc closes the window. While a hotkey is being typed every key is for that: the keys
        // held and one more make the new hotkey. While a color's code is being typed, Esc puts
        // the code back and leaves the box instead.
        void OnKey(object sender, KeyEventArgs e)
        {
            Key key = e.Key == Key.System ? e.SystemKey : e.Key;
            if (capturing.Length == 0)
            {
                var typed = Keyboard.FocusedElement as TextBox;
                if (typed != null && key == Key.Escape)
                {
                    typed.Text = "";  // not a color: the box puts its own code back as it loses the keyboard
                    Keyboard.ClearFocus();
                    Window.Focus();
                    e.Handled = true;
                    return;
                }
                if (key == Key.Escape) { if (Under(current).Length > 0) Open(Under(current)); else Close(); e.Handled = true; }
                return;
            }
            e.Handled = true;
            if (key == Key.LeftCtrl || key == Key.RightCtrl || key == Key.LeftAlt || key == Key.RightAlt || key == Key.LeftShift
                || key == Key.RightShift || key == Key.LWin || key == Key.RWin || key == Key.None || key == Key.ImeProcessed) return;
            ModifierKeys held = Keyboard.Modifiers;
            if (key == Key.Escape && held == ModifierKeys.None) { StopTyping(); return; }
            string combo = "";
            if (!(key == Key.Delete && held == ModifierKeys.None))
            {
                // A key by itself would be taken from every program while you type; the F keys are the exception.
                if (held == ModifierKeys.None && !(key >= Key.F1 && key <= Key.F24)) return;
                if ((held & ModifierKeys.Control) != 0) combo += "Ctrl+";
                if ((held & ModifierKeys.Alt) != 0) combo += "Alt+";
                if ((held & ModifierKeys.Shift) != 0) combo += "Shift+";
                if ((held & ModifierKeys.Windows) != 0) combo += "Win+";
                combo += Ui.NameOfKey(key);
            }
            string which = capturing;
            capturing = "";
            typingKey(false);
            choose(which, combo);
        }
    }

    // A drop-down list of the settings window that says at once when it opens or shuts (Closed
    // comes later). Not DependencyPropertyDescriptor.AddValueChanged: WPF keeps every list given
    // to it for good, about 200 KB at each refresh of the window.
    class Drop : System.Windows.Controls.Primitives.Popup
    {
        public Action Toggled = delegate { };

        protected override void OnPropertyChanged(DependencyPropertyChangedEventArgs e)
        {
            base.OnPropertyChanged(e);
            if (e.Property == IsOpenProperty) Toggled();
        }
    }

    // One session: its status light in the bar, and its line in the panel (name, a short title,
    // and what it is doing or saying).
    class Row
    {
        public const double High = 44;
        public readonly Grid Light = new Grid { Width = High, Height = High };
        public readonly Orb Orb = new Orb();
        public readonly Grid Text = new Grid { MinHeight = High };
        public readonly WaveStrip Strip = new WaveStrip();
        public readonly Wave Wave;
        public readonly TranslateTransform Slide = new TranslateTransform();
        // While sessions are being reordered: how far the light is moved along the bar (the one
        // held follows the mouse, the others make room). The one held keeps its size (the
        // author did not like it growing).
        public readonly TranslateTransform Shift = new TranslateTransform();
        public readonly TranslateTransform TextShift = new TranslateTransform();  // its row, level with it in the bar layout
        readonly Border glow = new Border { CornerRadius = new CornerRadius(6), Background = Ui.Paint("#FFFFFF"), Opacity = 0 };
        readonly Grid row2 = new Grid();
        readonly StackPanel words = new StackPanel { VerticalAlignment = VerticalAlignment.Center };
        readonly TextBlock line1 = new TextBlock(), line2 = new TextBlock(), meta = new TextBlock();
        public bool Speaking, Focus;
        public bool Muted;  // its own voice is off (the key mute_session): its lines are shown, not said
        readonly MutedSpeaker quiet = new MutedSpeaker(14) { Margin = new Thickness(6, 1, 0, 0), VerticalAlignment = VerticalAlignment.Center, Visibility = Visibility.Collapsed };
        public bool Chosen;  // in the Selected Session view: the one row shown, the card's session
        public readonly Border Pip = new Border {  // a dash of its color under the light, where rows are not beside their lights
            Width = 16, Height = 3, CornerRadius = new CornerRadius(1.5), VerticalAlignment = VerticalAlignment.Bottom,
            Margin = new Thickness(0, 0, 0, 1), Visibility = Visibility.Collapsed,
        };
        // In the bar: a tick of its color at the bar's edge, on the side the details come out, so
        // that a closed bar says which session a light is (`session_tick`). The color of its name
        // in the details and of its terminal's tint. Clear of the frame round the light in focus.
        public readonly Border Tick = new Border {
            Width = 3, Height = 18, CornerRadius = new CornerRadius(1.5), VerticalAlignment = VerticalAlignment.Center,
            Visibility = Visibility.Collapsed, IsHitTestVisible = false,
        };
        public string Sprite = "";  // the sheet of its character, "" for none
        public object[] Agents = new object[0];  // its subagents as small companions: [id, task, "working" or "done"] each
        public int AgentsMore;  // and how many there are beyond those
        // Its character in the details: beside its words in All Sessions (32 px), and in the one row
        // of Selected Session when the character stands inside (48 px).
        public readonly Sprite Mini = new Sprite(32);
        public string Name = "", Color = "", Title = "", Mode = "", State = "", FlashText, TalkKind, TalkText = "";  // TalkKind: null unless push-to-talk is about this session
        public readonly Badge Badge = new Badge { Visibility = Visibility.Collapsed };
        Brush talkInk = Brushes.White;  // white for your words, dim for a note, the microphone's color for what to do
        public double FlashUntil, Hot, Lit;
        string rowText = "", metaText = "";
        public object[] Details = new object[0];  // its figures for the line under the rows: [what it is, the figure] each

        public Row(bool right, Wave wave)
        {
            Wave = Orb.Wave = Strip.Wave = wave;
            Strip.NewestRight = right;
            Light.Children.Add(Orb);
            Light.Children.Add(Pip);
            Tick.HorizontalAlignment = right ? HorizontalAlignment.Left : HorizontalAlignment.Right;
            Tick.Margin = right ? new Thickness(-2, 0, 0, 0) : new Thickness(0, 0, -2, 0);
            Light.Children.Add(Tick);
            Light.RenderTransform = Shift;
            Text.RenderTransform = TextShift;
            Strip.Margin = right ? new Thickness(8, 0, 0, 0) : new Thickness(0, 0, 8, 0);
            words.Margin = new Thickness(12, 5, 12, 6);
            words.RenderTransform = Slide;
            line1.TextTrimming = line2.TextTrimming = TextTrimming.CharacterEllipsis;
            line2.FontSize = meta.FontSize = 12;
            meta.Foreground = Ui.Faint;
            meta.FontFamily = Ui.Symbols;
            meta.Margin = new Thickness(8, 0, 0, 0);
            row2.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            row2.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
            Grid.SetColumn(meta, 1);
            row2.Children.Add(line2);
            row2.Children.Add(meta);
            var row1 = new Grid();  // the name and title, and at the right the push-to-talk sign
            row1.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            row1.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
            row1.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
            Grid.SetColumn(quiet, 1);
            Grid.SetColumn(Badge, 2);
            row1.Children.Add(line1);
            row1.Children.Add(quiet);
            row1.Children.Add(Badge);
            words.Children.Add(row1);
            words.Children.Add(row2);
            Text.Children.Add(glow);
            Text.Children.Add(Strip);
            Mini.Image.HorizontalAlignment = HorizontalAlignment.Left;
            Mini.Image.VerticalAlignment = VerticalAlignment.Center;
            Mini.Image.Margin = new Thickness(6, 0, 0, 0);
            Mini.Image.Visibility = Visibility.Collapsed;
            Text.Children.Add(Mini.Image);
            Text.Children.Add(words);
        }

        // Shows its character beside its words (size 0: none), and makes room for it.
        public void Figure(double size, string state, double loudness, double now, bool still)
        {
            bool on = size > 0 && Mini.Size(size) && Mini.Show(Sprite, state, loudness, now, still);
            Mini.Image.Visibility = on ? Visibility.Visible : Visibility.Collapsed;
            double left = on ? 12 + size + 2 : 12;
            if (words.Margin.Left != left) words.Margin = new Thickness(left, 5, 12, 6);
        }

        public void Update(Dictionary<string, object> s)
        {
            bool was = Speaking;
            string before = State;
            Name = Overlay.Str(s, "name");
            Color = Overlay.Str(s, "color");
            Pip.Background = Tick.Background = Ui.Named(Color);
            Title = Overlay.Str(s, "title");
            Mode = Overlay.Str(s, "mode");
            State = Orb.State = Overlay.Str(s, "state", "idle");
            Speaking = Orb.Speaking = s.ContainsKey("speaking") && Convert.ToBoolean(s["speaking"]);
            Focus = s.ContainsKey("target") && Convert.ToBoolean(s["target"]);
            Muted = Orb.Muted = s.ContainsKey("muted") && Convert.ToBoolean(s["muted"]);
            Orb.Seen = s.ContainsKey("seen") && Convert.ToBoolean(s["seen"]);
            quiet.Visibility = Muted ? Visibility.Visible : Visibility.Collapsed;
            int waits = s.ContainsKey("waiting") ? (int)Convert.ToDouble(s["waiting"], CultureInfo.InvariantCulture) : 0;
            if (waits > Orb.Waiting)  // another message joined: the number shows itself again
            {
                Orb.WaitingSince = Ui.Now;
                Orb.Covers = Ui.WaitingCover == "each" || (Ui.WaitingCover == "first" && Orb.Waiting == 0);
            }
            Orb.Waiting = waits;
            Orb.SetContext(s.ContainsKey("context") && s["context"] != null ? Convert.ToDouble(s["context"], CultureInfo.InvariantCulture) : -1);
            if (before.Length > 0 && (before != State || was != Speaking)) Orb.Changed = Ui.Now;  // the light pops
            Wave.Synthetic = s.ContainsKey("synth") && Convert.ToBoolean(s["synth"]);
            Sprite = Overlay.Str(s, "sprite");
            Agents = s.ContainsKey("agents") && s["agents"] is object[] ? (object[])s["agents"] : new object[0];
            AgentsMore = s.ContainsKey("agents_more") ? (int)Convert.ToDouble(s["agents_more"], CultureInfo.InvariantCulture) : 0;
            if (Speaking && !was) Wave.Since = Ui.Now;
            if (!Speaking && was) Wave.Clear();
            Overlay.Heading(line1, Name, Title, Color, Mode);
            string text = Overlay.Str(s, "text");
            if (text != rowText && rowText.Length > 0 && !Saying)  // what it is doing changed: the new words fade in
                line2.BeginAnimation(UIElement.OpacityProperty, new DoubleAnimation(0.15, 1, TimeSpan.FromMilliseconds(260)));
            rowText = text;
            metaText = Overlay.Str(s, "meta");
            Details = s.ContainsKey("details") && s["details"] is object[] ? (object[])s["details"] : new object[0];
            Refresh();
            Orb.InvalidateVisual();
        }

        public bool Saying { get { return FlashText != null && (Speaking || Ui.Now < FlashUntil); } }

        // Something to read about it right now: what it says, or what you are saying to it.
        public bool Showing { get { return TalkKind != null || Saying; } }

        // Push-to-talk is about this session (which sign to show, the words under the name, and
        // whether those words are only a hint), or no longer (kind is null).
        public void SetTalk(string kind, string text, Brush ink, Wave mic)
        {
            bool changed = kind != TalkKind || text != TalkText || (Orb.Listening != null) != (mic != null);
            TalkKind = kind;
            TalkText = text ?? "";
            talkInk = ink;
            Orb.Listening = mic;
            changed |= (Ui.SignInLight ? Orb.Sign : Badge.Kind) != (kind ?? "");  // the sign moved between light and line
            Orb.ShowSign(Ui.SignInLight ? kind ?? "" : "");
            Badge.Show(Ui.SignInLight ? "" : kind ?? "");
            if (changed) { Orb.Changed = Ui.Now; Refresh(); }
        }

        // The second line is the sentence being spoken (or just shown) while there is one,
        // otherwise what the session is doing.
        public void Refresh()
        {
            bool saying = Showing, talk = TalkKind != null;
            line2.Text = talk ? TalkText : saying ? FlashText : rowText;
            bool whole = Ui.OnlyFocus && Chosen;  // the one session shown: all of its sentence
            line2.TextWrapping = whole || (saying && Ui.RowLines > 1) ? TextWrapping.Wrap : TextWrapping.NoWrap;
            line2.MaxHeight = whole ? 16.7 * 10 : 16.7 * Ui.RowLines;
            bool live = talkInk == Ui.MicInk || talkInk == Ui.LiveInk;
            if (talk && live) Ui.GlintFor(TalkText);
            line2.Foreground = talk ? (live ? Ui.MicLive : talkInk) : saying ? Brushes.White : Ui.Dim;
            line2.FontWeight = talk && talkInk == Ui.MicInk ? FontWeights.SemiBold : FontWeights.Normal;
            meta.Text = metaText;
            meta.Visibility = saying || metaText.Length == 0 ? Visibility.Collapsed : Visibility.Visible;
            row2.Visibility = line2.Text.Length == 0 && meta.Visibility != Visibility.Visible ? Visibility.Collapsed : Visibility.Visible;
            Strip.Wave = Orb.Listening ?? Wave;
            Strip.Tint = Orb.Listening != null ? Ui.MicLine : Ui.Tint(State);
            Strip.Visibility = Speaking || Orb.Listening != null ? Visibility.Visible : Visibility.Collapsed;
        }

        // The soft highlight behind the line: under the mouse, while it is being said, and
        // (fainter) on the session in focus, the one a spoken follow-up goes to.
        public bool Glow(double dt)
        {
            bool moving = Ui.Approach(ref Lit, Math.Max(Hot > 0.5 ? 0.11 : 0, Math.Max(Showing ? 0.085 : 0, Focus ? 0.06 : 0)), 14, dt);
            glow.Opacity = Lit;
            return moving;
        }
    }

    // Other programs' sound, lowered while the voice speaks (other_volume). Windows keeps a stream
    // per program on each output (an audio session) with a level of its own, the one the Volume
    // Mixer shows, and remembers it after the program ends: so each level is given back, and one
    // moved by hand meanwhile is left where it was put. The voice comes from WSL as a stream of
    // msrdc.exe, which is left alone. Listing the streams takes about 2 ms (11 ms the first time).
    static class Duck
    {
        [ComImport, Guid("BCDE0395-E52F-467C-8E3D-C4579291692E")] class DeviceEnumerator { }
        [ComImport, Guid("A95664D2-9614-4F35-A746-DE8DB63617E6"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
        interface IMMDeviceEnumerator { [PreserveSig] int EnumAudioEndpoints(int flow, int mask, out IMMDeviceCollection devices); }
        [ComImport, Guid("0BD7A1BE-7A1A-44DB-8397-CC5392387B5E"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
        interface IMMDeviceCollection
        {
            [PreserveSig] int GetCount(out int count);
            [PreserveSig] int Item(int index, out IMMDevice device);
        }
        [ComImport, Guid("D666063F-1587-4E43-81F1-B948E807363F"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
        interface IMMDevice { [PreserveSig] int Activate(ref Guid iid, int context, IntPtr parameters, [MarshalAs(UnmanagedType.IUnknown)] out object found); }
        [ComImport, Guid("77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
        interface IAudioSessionManager2
        {
            [PreserveSig] int GetAudioSessionControl(IntPtr a, int b, out IntPtr c);
            [PreserveSig] int GetSimpleAudioVolume(IntPtr a, int b, out IntPtr c);
            [PreserveSig] int GetSessionEnumerator(out IAudioSessionEnumerator sessions);
        }
        [ComImport, Guid("E2F5BB11-0570-40CA-ACDD-3AA01277DEE8"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
        interface IAudioSessionEnumerator
        {
            [PreserveSig] int GetCount(out int count);
            [PreserveSig] int GetSession(int index, [MarshalAs(UnmanagedType.IUnknown)] out object session);
        }
        [ComImport, Guid("bfb7ff88-7239-4fc9-8fa2-07c950be9c6d"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
        interface IAudioSessionControl2
        {
            [PreserveSig] int GetState(out int state);
            [PreserveSig] int GetDisplayName(out IntPtr name);
            [PreserveSig] int SetDisplayName(IntPtr a, IntPtr b);
            [PreserveSig] int GetIconPath(out IntPtr path);
            [PreserveSig] int SetIconPath(IntPtr a, IntPtr b);
            [PreserveSig] int GetGroupingParam(out Guid group);
            [PreserveSig] int SetGroupingParam(IntPtr a, IntPtr b);
            [PreserveSig] int RegisterAudioSessionNotification(IntPtr a);
            [PreserveSig] int UnregisterAudioSessionNotification(IntPtr a);
            [PreserveSig] int GetSessionIdentifier(out IntPtr id);
            [PreserveSig] int GetSessionInstanceIdentifier([MarshalAs(UnmanagedType.LPWStr)] out string id);
        }
        [ComImport, Guid("87CE5498-68D6-44E5-9215-6DA47EF883D8"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
        interface ISimpleAudioVolume
        {
            [PreserveSig] int SetMasterVolume(float level, ref Guid context);
            [PreserveSig] int GetMasterVolume(out float level);
        }

        class Stream { public ISimpleAudioVolume Volume; public float Was, Set; }

        // The streams lowered here, by the name Windows gives each: output, program's path, process.
        static readonly Dictionary<string, Stream> lowered = new Dictionary<string, Stream>();
        static double share = 1, target = 1;  // of each program's own level
        static DispatcherTimer fade;

        // `level`, 0 to 1 of each program's own level, is reached in steps; 1 gives the levels back.
        public static void To(double level)
        {
            target = Math.Max(0, Math.Min(1, level));
            if (target < 1) Collect();
            if (fade == null)
            {
                fade = new DispatcherTimer(DispatcherPriority.Send);
                fade.Interval = TimeSpan.FromMilliseconds(30);
                fade.Tick += delegate { Step(); };
            }
            fade.Start();
        }

        public static void Restore()  // at once: the overlay is closing
        {
            share = target = 1;
            Apply();
            lowered.Clear();
        }

        // Down within 0.15 s, before the voice's first word, and back up in about 0.4 s: a line
        // that follows another at once finds the others still low.
        static void Step()
        {
            share = share > target ? Math.Max(target, share - 0.2) : Math.Min(target, share + 0.075);
            Apply();
            if (share != target) return;
            fade.Stop();
            if (share >= 1) lowered.Clear();
        }

        static void Apply()
        {
            Guid none = Guid.Empty;
            foreach (string id in new List<string>(lowered.Keys))
            {
                Stream s = lowered[id];
                float now;
                if (s.Volume.GetMasterVolume(out now) != 0 || Math.Abs(now - s.Set) > 0.005)
                {
                    lowered.Remove(id);  // moved by hand, or its output is gone: no longer ours to set
                    continue;
                }
                s.Set = (float)(s.Was * share);
                s.Volume.SetMasterVolume(s.Set, ref none);
            }
        }

        // Every stream on every output in use that is not lowered yet: one that began to play
        // during a line joins at the next.
        static void Collect()
        {
            Guid iid = typeof(IAudioSessionManager2).GUID;
            IMMDeviceCollection all;
            if (((IMMDeviceEnumerator)new DeviceEnumerator()).EnumAudioEndpoints(0, 1, out all) != 0) return;  // playback, active
            int count;
            all.GetCount(out count);
            for (int i = 0; i < count; i++)
            {
                IMMDevice device;
                object found;
                IAudioSessionEnumerator sessions;
                int n;
                if (all.Item(i, out device) != 0 || device.Activate(ref iid, 23, IntPtr.Zero, out found) != 0) continue;
                if (((IAudioSessionManager2)found).GetSessionEnumerator(out sessions) != 0) continue;
                sessions.GetCount(out n);
                for (int j = 0; j < n; j++)
                {
                    object session;
                    string id;
                    float was;
                    if (sessions.GetSession(j, out session) != 0) continue;
                    if (((IAudioSessionControl2)session).GetSessionInstanceIdentifier(out id) != 0 || id == null || lowered.ContainsKey(id)) continue;
                    if (id.IndexOf("\\msrdc.exe", StringComparison.OrdinalIgnoreCase) >= 0) continue;  // the voice itself
                    var volume = (ISimpleAudioVolume)session;
                    if (volume.GetMasterVolume(out was) != 0) continue;
                    lowered[id] = new Stream { Volume = volume, Was = was, Set = was };
                }
            }
        }
    }

    public class Overlay
    {
        const int WM_HOTKEY = 0x0312;
        const uint MOD_ALT = 1, MOD_CONTROL = 2, MOD_SHIFT = 4, MOD_WIN = 8, MOD_NOREPEAT = 0x4000;
        const uint MOUSEEVENTF_LEFTDOWN = 2, MOUSEEVENTF_LEFTUP = 4;
        const int VK_LBUTTON = 1, VK_RBUTTON = 2, SM_SWAPBUTTON = 23;
        const int WH_KEYBOARD_LL = 13, WM_KEYDOWN = 0x0100, WM_SYSKEYDOWN = 0x0104, WM_KEYUP = 0x0101, WM_SYSKEYUP = 0x0105;
        const int WH_MOUSE_LL = 14, WM_MOUSEWHEEL = 0x020A, VK_SHIFT = 0x10, VK_CONTROL = 0x11, VK_MENU = 0x12, VK_LWIN = 0x5B, VK_RWIN = 0x5C, VK_RMENU = 0xA5;
        const int VK_LSHIFT = 0xA0, VK_RSHIFT = 0xA1, VK_LCONTROL = 0xA2, VK_RCONTROL = 0xA3, VK_LMENU = 0xA4;
        const double PanelWidth = 380, BubbleWidth = 380, Gap = 6, Wide = PanelWidth - 32;

        [DllImport("user32.dll")] static extern bool RegisterHotKey(IntPtr hwnd, int id, uint modifiers, uint vk);
        [DllImport("user32.dll")] static extern bool UnregisterHotKey(IntPtr hwnd, int id);
        [DllImport("user32.dll")] static extern short GetAsyncKeyState(int key);
        [DllImport("user32.dll")] static extern bool GetCursorPos(out CursorPoint point);
        [StructLayout(LayoutKind.Sequential)] struct CursorPoint { public int X; public int Y; }
        [DllImport("user32.dll")] static extern int GetSystemMetrics(int index);
        [DllImport("user32.dll")] static extern void keybd_event(byte key, byte scan, uint flags, UIntPtr extra);
        delegate IntPtr HookProc(int code, IntPtr wParam, IntPtr lParam);
        [DllImport("user32.dll")] static extern IntPtr SetWindowsHookEx(int kind, HookProc proc, IntPtr module, uint thread);
        [DllImport("user32.dll")] static extern bool UnhookWindowsHookEx(IntPtr hook);
        [DllImport("user32.dll")] static extern IntPtr CallNextHookEx(IntPtr hook, int code, IntPtr wParam, IntPtr lParam);
        [DllImport("kernel32.dll")] static extern IntPtr GetModuleHandle(string name);
        [StructLayout(LayoutKind.Sequential)] struct MouseHookData { public CursorPoint Point; public uint Data, Flags, Time; public IntPtr Extra; }
        [DllImport("user32.dll")] static extern void mouse_event(uint flags, uint dx, uint dy, uint data, UIntPtr extra);
        delegate bool WindowProc(IntPtr hwnd, IntPtr unused);
        [DllImport("user32.dll")] static extern bool EnumWindows(WindowProc proc, IntPtr unused);
        [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetWindowText(IntPtr hwnd, StringBuilder text, int max);
        [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr hwnd);
        [DllImport("user32.dll")] static extern bool IsIconic(IntPtr hwnd);
        [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr hwnd, int how);
        [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr hwnd);
        [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
        [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr hwnd, out uint pid);

        readonly JavaScriptSerializer json = new JavaScriptSerializer();
        readonly TextWriter output;
        // The bar of lights, the panel that unfolds beside it, and the speech bubble.
        readonly Glass rail = new Glass(0), panel = new Glass(PanelWidth), bubble = new Glass(BubbleWidth);
        // While the voice is off, a small piece of glass with a struck-out speaker just past the
        // far end of the bar (overlay.muted_mark, off by default). A window of its own, so the
        // lights and rows stay put.
        readonly Glass muteChip = new Glass(0);
        // The session's character: on the bubble's top edge in a window of its own with nothing
        // but the figure (so the bubble keeps its size), or inside the bubble beside the words,
        // smaller (`character`, `character_place`).
        readonly Glass perch = new Glass(0);
        readonly Sprite edgeSprite = new Sprite(80), innerSprite = new Sprite(60);
        // Subagents as small companions beside the figure on an edge, the count of those that do
        // not fit, and the tag with the task of the one under the mouse.
        readonly StackPanel perchRow = new StackPanel { Orientation = Orientation.Horizontal };
        readonly List<Companion> companions = new List<Companion>();
        readonly TextBlock moreText = new TextBlock { FontSize = 11, FontWeight = FontWeights.SemiBold, Foreground = Brushes.White };
        readonly Border moreChip = new Border { CornerRadius = new CornerRadius(9), Background = Ui.Paint("#E6262A33"), BorderBrush = Ui.GlassEdge, BorderThickness = new Thickness(1), Padding = new Thickness(6, 1, 6, 2), VerticalAlignment = VerticalAlignment.Bottom, Margin = new Thickness(5, 0, 2, 10), Visibility = Visibility.Collapsed };
        readonly Glass tag = new Glass(0);
        readonly TextBlock tagText = new TextBlock { FontSize = 12, Margin = new Thickness(9, 4, 9, 5), MaxWidth = 360, TextTrimming = TextTrimming.CharacterEllipsis };
        Companion tagged;  // the one whose task the tag shows
        string companionsOf = "";  // the session they belong to
        bool perchMirrored;  // the figure at the right end, its companions to its left
        int forcedTag = -1;  // a tag shown without a mouse, for a picture
        int companionsMade;  // how many there have been: each keeps the lead it was given
        readonly DispatcherTimer spriteTimer = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(40) };
        string character = "none", characterPlace = "edge";
        bool characterDetails = true;  // also in the details: on their edge in Selected Session, beside each row in All Sessions
        const double InnerRoom = 56;  // what the bubble grows by, and its words move right by, with a character inside
        const double ChipSize = 32, ChipGap = 4;
        bool muted, mutedMark;
        readonly StackPanel lights = new StackPanel { Margin = new Thickness(3) };
        // A soft frame that slides to the light of the session in focus.
        readonly Border selector = new Border {
            Width = 40, Height = 40, CornerRadius = new CornerRadius(11), Background = Ui.Paint("#26FFFFFF"), BorderBrush = Ui.Paint("#70FFFFFF"),
            BorderThickness = new Thickness(1), VerticalAlignment = VerticalAlignment.Top, Opacity = 0, IsHitTestVisible = false,
        };
        readonly TranslateTransform selectorAt = new TranslateTransform();
        readonly HookProc wheelProc, keyProc;
        IntPtr wheelHook, keyHook;
        int[] wheelKeys = { VK_CONTROL, VK_MENU };  // held together with the wheel to change the focus
        // Held to take hold of the bar with the mouse (drag it, turn the wheel on it). Without
        // them the mouse goes straight through the bar to what is underneath. Empty: any time.
        int[] dragKeys = new int[0];  // "": a plain drag moves the bar
        string dragKeysName = "";
        int[] reorderKeys = { VK_CONTROL, VK_MENU };  // held while a light is dragged: it goes to another place in the bar
        Row lifted;  // the light being dragged to another place, while `dragging`
        double liftGrab;  // where along the bar it was taken hold of, in the bar's units
        bool undecided;  // pressed, and not moved far enough yet to say whether a light or the bar is dragged
        double pressAlong;
        double reorderHeldAt = -1;  // when the reorder keys were last seen held, over the bar
        int wheelTurned;
        double wheelUntil, selectorY, selectorShown, heldSince;
        bool wheeling, keysOpen;
        readonly Grid spare = new Grid { Width = Row.High, Height = Row.High };  // a dim light shown when there is no session
        readonly StackPanel sections = new StackPanel { Margin = new Thickness(3) };
        readonly StackPanel rowsPanel = new StackPanel();
        readonly StackPanel requestBox = new StackPanel(), bannerBox = new StackPanel(), historyBox = new StackPanel();
        // "Voice is muted" in the details while the voice is off (overlay.muted_line).
        readonly StackPanel mutedBox = new StackPanel();
        readonly TextBlock mutedText = new TextBlock();
        // Under it, the same row for sessions muted by themselves ("web-app is muted", the key
        // that turns it on): the hub's words (`quiet` in the state), shown with muted_line too.
        readonly StackPanel quietBox = new StackPanel();
        readonly TextBlock quietText = new TextBlock { TextWrapping = TextWrapping.Wrap };
        string quietWords = "", quietHint = "";
        bool mutedLine = true;
        readonly StackPanel historyLines = new StackPanel();
        // The figures of one session, each with its name in front, under the rows: the session
        // the mouse is on, else the one in focus. The hub says which figures (`details` of a row).
        readonly TextBlock metricsLine = new TextBlock { FontSize = 12, TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, 1, 0, 2) };
        // The same as a card (details_style "tiles", the default): one tile for each figure, its
        // name small above it, the figure large, and under it a thin bar where the figure is a
        // share of a whole. Every figure keeps its place whether it is known or not, so the eye
        // learns where each one is.
        readonly Border metricsCard = new Border { CornerRadius = new CornerRadius(8), Background = Ui.Paint("#12FFFFFF"), Padding = new Thickness(11, 7, 11, 8), Margin = new Thickness(-3, 2, -3, -3) };
        readonly StackPanel metricsBody = new StackPanel();
        // While the voice is off, a struck-out speaker in the card's top right corner (the
        // author's idea, overlay.muted_icon), laid over the card so nothing in it moves.
        readonly MutedSpeaker mutedIcon = new MutedSpeaker(17)
        {
            HorizontalAlignment = HorizontalAlignment.Right, VerticalAlignment = VerticalAlignment.Top,
            Margin = new Thickness(0, 0, -2, 0), Visibility = Visibility.Collapsed,
        };
        bool mutedIconOn = true, mutedCardIcon;  // the bubble's; the card's (taken out again on the author's word)
        // ... and in the top right of the bubble that pops out beside a light when a session's
        // line comes (the author keeps the details away, so that is where they look).
        readonly MutedSpeaker bubbleMuted = new MutedSpeaker(16) { Margin = new Thickness(8, 1, 0, 0), VerticalAlignment = VerticalAlignment.Top, Visibility = Visibility.Collapsed };
        string detailsStyle = "tiles";
        bool detailsBars;  // a thin bar under a tile's figure where it is a share of a whole
        bool choiceCaps;  // the number in front of a question's choice drawn as a key cap, not as a plain number
        readonly TextBlock requestTitle = new TextBlock(), requestDetail = new TextBlock(), requestKeys = new TextBlock();
        // What the keys do, each key drawn as a small cap: quicker to take in than a line of text.
        readonly WrapPanel requestCaps = new WrapPanel { Margin = new Thickness(0, 2, 0, 0) };
        // The choices of a question, one row each, and how many more requests wait behind this one.
        readonly StackPanel requestChoices = new StackPanel { Margin = new Thickness(0, 4, 0, 4), MaxHeight = 190, ClipToBounds = true };
        readonly TextBlock requestMore = new TextBlock { Foreground = Ui.Faint, FontSize = 12 };
        readonly FontFamily requestMono = new FontFamily("Consolas");
        readonly TextBlock bannerTitle = new TextBlock(), bannerHint = new TextBlock();
        readonly TextBlock emptyLine = new TextBlock { Text = "No Claude sessions", Foreground = Ui.Faint, Margin = new Thickness(12, 13, 12, 13) };
        readonly TextBlock bubbleLine1 = new TextBlock(), bubbleLine2 = new TextBlock();
        readonly StackPanel bubbleWords = new StackPanel { Margin = new Thickness(14, 8, 14, 10) };
        readonly TranslateTransform bubbleSlide = new TranslateTransform();
        readonly TranslateTransform leave = new TranslateTransform();  // the details' contents on their way out
        const double LeaveTakes = 0.09, LeaveBy = 12;
        readonly WaveStrip bubbleStrip = new WaveStrip();
        readonly Badge bubbleBadge = new Badge { Visibility = Visibility.Collapsed };
        readonly Dictionary<string, Row> rows = new Dictionary<string, Row>();
        readonly List<Row> order = new List<Row>();  // the rows from top to bottom
        readonly Dictionary<string, Wave> waves = new Dictionary<string, Wave>();
        readonly Dictionary<string, KeyValuePair<string, double>> flashes = new Dictionary<string, KeyValuePair<string, double>>();
        readonly DispatcherTimer hoverTimer = new DispatcherTimer();
        readonly DispatcherTimer moveTimer = new DispatcherTimer();
        readonly DispatcherTimer bannerTimer = new DispatcherTimer();
        SpinMark bannerSpin;
        readonly DispatcherTimer holdTimer = new DispatcherTimer();
        readonly DispatcherTimer steadyTimer = new DispatcherTimer(DispatcherPriority.Render) { Interval = TimeSpan.FromMilliseconds(25) };
        readonly DispatcherTimer topTimer = new DispatcherTimer();
        readonly Dictionary<int, string> hotkeys = new Dictionary<int, string>();        // registered id -> name
        readonly Dictionary<int, uint> hotkeyKeys = new Dictionary<int, uint>();         // registered id -> key
        readonly Dictionary<string, string> wantedKeys = new Dictionary<string, string>(); // name -> "Ctrl+Alt+L"
        readonly HashSet<string> liveKeys = new HashSet<string>();  // names claimed only while they can act
        readonly HashSet<string> complained = new HashSet<string>();  // hotkey problems already reported
        uint heldKey;
        uint talkKey, talkMods;  // the talk hotkey as claimed: its key, and its Ctrl/Alt/Shift/Win as MOD_ flags
        string keepTalk = "held";  // when the key hook is in: held (while those other keys are down) | always | off
        bool holding;  // the talk key is being held
        bool taken;  // the press that began this hold was kept from Windows, so its release must be too
        bool repeated;  // the held key has repeated, so its repeats can tell us it is still down
        double lastRepeat;
        // While you talk, the Ctrl and Alt of the talk hotkey are hidden from other programs (see MaskKeys).
        bool freeKeys = true;  // overlay.talk_frees_keys
        bool shareTaken = true;  // overlay.share_taken_keys
        // Hotkeys another program had reserved first: name -> key and MOD_ flags. The keyboard hook
        // watches for them and lets them through, so the other program acts on them as well.
        readonly Dictionary<string, uint[]> shared = new Dictionary<string, uint[]>();
        readonly HashSet<uint> sharedDown = new HashSet<uint>();  // so a held key acts once, not on every repeat
        // AltGr is down on a layout that has it. Windows reports AltGr as Ctrl+Alt, so a Ctrl+Alt
        // hotkey would swallow the character it types (Italian "]" is AltGr and the Plus key);
        // while it is down those hotkeys are given back. Right Alt on a layout without AltGr is
        // plain Alt and does not set this.
        bool altGr;
        bool ctrlAltKeys;  // a Ctrl+Alt hotkey is wanted, so the hook stays in to see AltGr
        const uint AltGrCtrl = 0x21D;  // the scan code of the Left Ctrl that Windows sends ahead of AltGr, never of a real Ctrl
        readonly HashSet<int> masked = new HashSet<int>();  // those keys: still held as far as we know, though Windows was told they are up
        double maskedUntil;  // once talking is over, how long we go on believing that without a sign of it
        const double MaskGrace = 3;
        const long Ours = 0x43535031;  // marks the key events the overlay sends itself
        readonly Dictionary<string, uint[]> claims = new Dictionary<string, uint[]>();  // hotkey name -> its key and MOD_ flags
        readonly IntPtr hwnd;
        SettingsWindow settings;  // made when it is first asked for
        bool typingKey;  // a hotkey is being typed into the settings: our own hotkeys are let go meanwhile

        object[] sessions = new object[0];
        object[] history = new object[0];
        bool usageRows = true;  // each bar of the plan's usage on a line of its own (`usage_layout`)
        bool historyAll;  // the history shows every session's lines, not only those of the one under the mouse
        // The mouse alone on the bar brings the details out. `hover: keys` turns that off, for a
        // bar that must not answer to a mouse passing over it in a game: then only holding
        // Ctrl+Alt brings them out.
        bool hoverOpens = true;
        // With the details kept out (the list key), a drag on them moves the whole overlay, and
        // the panel goes along instead of folding away; a click on them still goes to what is
        // behind.
        bool panelDrag = true;
        bool panelHeld, panelCatching;
        object[] usage = new object[0];  // the plan's usage, from the hub: [what, percent, "warn" or "", when it resets] each
        string focusWas = "";  // the session in focus as of the last state, to notice when it moves
        string historyOf = "";  // the session whose lines the history shows: the one the mouse was on last
        bool focusHistory = true;  // Selected Session: the history is in the card without the mouse resting (`focus_history: always`)
        bool focusLevel = true;  // Selected Session: its row level with its own light (`focus_row: level`), not at the foot
        bool levelUp;  // that row's card goes above it: there is no room under it
        bool stacked;  // the order Stack last gave the panel: from the far end (as under a bar at the bottom)
        int historyTicks = 3;  // looks of 30 ms the mouse rests on the details before the history shows (`history_after`)
        int monitor, insideTicks, outsideTicks;  // monitor: 0 = primary, 1.. = the others in Windows' order
        bool moving, dragging, catching, hover, peek, peekForced, opaque, hasRequest, hasBanner, running, slow, still, stillAsked;
        double zoom = 1;  // the bar, the details and the bubble drawn this much bigger or smaller: overlay.size, or less (Fit)
        double asked = 1;  // overlay.size as it was set
        double bubbleScale = 1;  // the bubble's size: always the one asked for
        bool sessionTick = false;  // `session_tick`: each light in the bar has a tick of its session's color

        // A new size, in percent; true if it changed anything.
        bool SetZoom(double percent)
        {
            asked = Math.Max(0.5, Math.Min(2, percent / 100));
            return Fit();
        }

        // The size in use: the one asked for, or as much smaller as it takes for every light to be
        // on the screen (a bar ran off its end past 21 sessions on a 1080p screen at 100 %). The
        // details shrink with the bar, so rows stay level with their lights; the bubble and a
        // request keep the size asked for (`FitRequest`), as their words are read. Beside
        // a bar the room must hold the card of the details too (`CardRoom`), which stands past the
        // rows' end: counted without it, the details were pushed along the bar and each name stood
        // two lights from its own. A request or the history can be taller and still push them.
        // Never under 40 %. It counts lights of the usual height (`row_lines` 1). True if it
        // changed anything.
        const double CardRoom = 104;  // the card with its four figures and the room around it, at 100 % (measured: 102)
        bool Fit()
        {
            double size = asked;
            if (order.Count > 0 && hwnd != IntPtr.Zero)
            {
                Rect work = WorkArea();
                double natural = order.Count * Row.High + 8 + (Island ? 0 : CardRoom);  // the lights, the bar's own edge, the card; at 100 %
                double room = Island ? work.Width - 8 : work.Height - offsetY - 4;
                if (natural * size > room) size = Math.Max(Math.Min(0.4, asked), room / natural);
                if (hasRequest && !Island)  // a request, at the size asked for, takes the card's room or more
                {
                    requestBox.LayoutTransform = Transform.Identity;
                    requestBox.Measure(new Size(double.PositiveInfinity, double.PositiveInfinity));
                    double rows = order.Count * Row.High + 8, request = (requestBox.DesiredSize.Height + 10) * asked;  // and the panel's edges: 6 px short at 60 % without
                    if (rows * size + request > room) size = Math.Max(Math.Min(0.4, asked), Math.Min(size, (room - request) / rows));
                }
            }
            if (size == zoom && bubbleScale == asked) return false;
            zoom = size;
            bubbleScale = asked;
            foreach (Glass g in new[] { rail, panel, muteChip, perch, tag }) g.Zoom(zoom);
            bubble.Zoom(asked);
            return true;
        }

        // A request is drawn at the size asked for inside details drawn smaller, which are then as
        // wide as that size would make them.
        void FitRequest()
        {
            double keep = hasRequest ? asked / zoom : 1;
            requestBox.LayoutTransform = keep == 1 ? Transform.Identity : new ScaleTransform(keep, keep);
            panel.WideAs(hasRequest ? asked : zoom);
        }
        string mode = "dots", corner = "top-right", glass = "blur", bubbleShows = "";
        double offsetX = 12, offsetY = 96, idleOpacity = 1.0, listOpacity = 1.0, lastFade = -1;
        double lastFrame, openedAt, bubbleAt, passUntil;
        int grabX, grabY;  // where on the bar the mouse took hold
        int frames;
        bool inFrame;
        int[] grabbedAt = new int[4];
        Row talker, hot;  // the session the speech bubble belongs to; the one under the mouse
        // How the sessions are laid out: "bar" (a column of lights at the side of the screen, with
        // the details beside it) or "island" (a row of lights at the top middle of the screen, with
        // everything else dropping down from it).
        string layout = "bar";
        bool Island { get { return layout == "island"; } }
        // The island keeps its own place: where its middle is across the screen (0 to 1), and how
        // far down from the top. In the lower half of the screen everything opens upward from it.
        double islandX = 0.5, islandY = 10;
        bool islandLow;
        bool Low { get { return Island ? islandLow : corner.StartsWith("bottom"); } }
        bool handling;
        readonly Queue<string> waiting = new Queue<string>();
        // Push-to-talk: what is going on (listening, transcribing, sent, ...), for which session,
        // the words, and your own voice as the microphone hears it.
        readonly Wave mic = new Wave();
        string talkState = "", talkName = "", talkText = "", talkHint = "";
        bool talkQuiet;  // the step is news from the hub, not something you are doing: it leaves the bubble to a session that is speaking
        double talkUntil;

        Overlay(TextWriter output)
        {
            this.output = output;
            hwnd = rail.Handle;
            spare.Children.Add(new Orb());
            selector.RenderTransform = selectorAt;
            var layers0 = new Grid();
            layers0.Children.Add(selector);
            layers0.Children.Add(lights);
            rail.Panel.Child = layers0;
            muteChip.Panel.Child = new Border { Width = ChipSize - 2, Height = ChipSize - 2, Child = new MutedSpeaker(18) };
            wheelProc = OnMouse;  // kept in a field so it stays alive while Windows holds it
            keyProc = OnKey;
            rail.MouseWheel += delegate(object sender, MouseWheelEventArgs e) { Wheel(e.Delta); };
            rail.Cursor = Cursors.Arrow;

            requestTitle.TextWrapping = requestKeys.TextWrapping = requestDetail.TextWrapping = TextWrapping.Wrap;
            requestTitle.MaxHeight = 54;
            requestTitle.TextTrimming = requestDetail.TextTrimming = TextTrimming.CharacterEllipsis;
            requestDetail.FontFamily = requestMono;
            requestDetail.Foreground = Ui.Dim;
            requestDetail.Margin = new Thickness(0, 4, 0, 4);
            requestKeys.Foreground = Ui.AmberEdge;
            Section(requestBox, requestTitle, requestDetail, requestChoices, requestKeys, requestCaps, requestMore);
            bannerTitle.TextWrapping = bannerHint.TextWrapping = TextWrapping.Wrap;
            bannerHint.Foreground = Ui.Faint;
            bannerHint.Margin = new Thickness(0, 2, 0, 0);
            Section(bannerBox, bannerTitle, bannerHint);
            Section(mutedBox, mutedText);
            Section(quietBox, quietText);
            var cardLayers = new Grid();
            cardLayers.Children.Add(metricsBody);
            cardLayers.Children.Add(mutedIcon);
            metricsCard.Child = cardLayers;
            Section(historyBox, metricsLine, metricsCard, historyLines);
            panel.Body = sections;
            sections.RenderTransform = leave;
            Stack();

            // The speech bubble: who is talking, the sentence, and the voice flowing behind it.
            bubbleLine1.TextTrimming = bubbleLine2.TextTrimming = TextTrimming.CharacterEllipsis;
            bubbleLine2.TextWrapping = TextWrapping.Wrap;
            bubbleLine2.MaxHeight = 68;  // four lines
            bubbleLine2.Margin = new Thickness(0, 2, 0, 0);
            bubbleWords.RenderTransform = bubbleSlide;
            var bubbleRow1 = new Grid();
            bubbleRow1.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            bubbleRow1.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
            bubbleRow1.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
            Grid.SetColumn(bubbleBadge, 1);
            Grid.SetColumn(bubbleMuted, 2);
            bubbleRow1.Children.Add(bubbleLine1);
            bubbleRow1.Children.Add(bubbleBadge);
            bubbleRow1.Children.Add(bubbleMuted);
            bubbleWords.Children.Add(bubbleRow1);
            bubbleWords.Children.Add(bubbleLine2);
            var layers = new Grid();
            layers.Children.Add(bubbleStrip);
            layers.Children.Add(bubbleWords);
            innerSprite.Image.HorizontalAlignment = HorizontalAlignment.Left;
            innerSprite.Image.VerticalAlignment = VerticalAlignment.Center;
            innerSprite.Image.Margin = new Thickness(6, -4, 0, -4);
            innerSprite.Image.Visibility = Visibility.Collapsed;
            layers.Children.Add(innerSprite.Image);
            bubble.Body = layers;
            perch.Panel.BorderThickness = new Thickness(0);
            perch.Panel.Background = Brushes.Transparent;
            edgeSprite.Image.VerticalAlignment = VerticalAlignment.Bottom;
            moreChip.Child = moreText;
            perchRow.Children.Add(edgeSprite.Image);
            perch.Body = perchRow;
            tag.Body = tagText;
            spriteTimer.Tick += delegate { UpdateSprite(); };
            steadyTimer.Tick += Frame;

            rail.SizeChanged += delegate { Place(); };
            bannerTimer.Tick += delegate { bannerTimer.Stop(); StopSpin(); hasBanner = false; Render(); };
            // Clicks pass through, so "the mouse is on me" is found by watching where the cursor is.
            hoverTimer.Interval = TimeSpan.FromMilliseconds(30);
            hoverTimer.Tick += delegate { WatchWheelKeys(); WatchTalkKeys(); WatchCursor(); WatchCompanions(); };
            moveTimer.Tick += delegate { EndMove(); };
            rail.MouseLeftButtonDown += delegate(object sender, MouseButtonEventArgs e) { Press(e.GetPosition(rail)); };
            panel.MouseLeftButtonDown += delegate(object sender, MouseButtonEventArgs e) { PressPanel(e.GetPosition(panel)); };
            // Hold-to-talk: a hotkey only reports the press, so watch the key until it comes back up.
            holdTimer.Interval = TimeSpan.FromMilliseconds(30);
            holdTimer.Tick += delegate { if (!Down((int)heldKey)) EndHold(); };
            // Other always-on-top windows (and some games) push us down; climb back regularly.
            topTimer.Interval = TimeSpan.FromSeconds(2);
            topTimer.Tick += delegate { rail.Raise(); panel.Raise(); bubble.Raise(); muteChip.Raise(); perch.Raise(); tag.Raise(); };

            HwndSource.FromHwnd(hwnd).AddHook(WndProc);
            // The room Windows leaves for windows changed (a taskbar moved, hidden or shown; another
            // resolution; a monitor gone): the bar goes to its place in the new room. Once Windows'
            // other listeners have heard it too, as `WorkArea` reads what one of them keeps.
            Action again = delegate { Render(); Place(); };
            Microsoft.Win32.SystemEvents.UserPreferenceChanged += delegate(object sender, Microsoft.Win32.UserPreferenceChangedEventArgs e) {
                if (e.Category == Microsoft.Win32.UserPreferenceCategory.Desktop) rail.Dispatcher.BeginInvoke(DispatcherPriority.Background, again);
            };
            Microsoft.Win32.SystemEvents.DisplaySettingsChanged += delegate { rail.Dispatcher.BeginInvoke(DispatcherPriority.Background, again); };
            SetGlass();
            topTimer.Start();
            hoverTimer.Start();
        }

        [STAThread]
        public static void Main()
        {
            try { Run(); }
            catch (Exception e)
            {
                Console.Out.WriteLine("{\"type\":\"error\",\"message\":\"" + e.Message.Replace('"', '\'').Replace('\\', '/') + "\"}");
                Environment.Exit(1);
            }
        }

        public static void Run()
        {
            var output = new StreamWriter(Console.OpenStandardOutput(), new UTF8Encoding(false));
            output.AutoFlush = true;
            var app = new Application();
            app.ShutdownMode = ShutdownMode.OnExplicitShutdown;
            var overlay = new Overlay(output);
            app.DispatcherUnhandledException += delegate(object sender, DispatcherUnhandledExceptionEventArgs e) {
                overlay.Error(e.Exception.Message);
                e.Handled = true;
            };
            var reader = new Thread(overlay.ReadLoop);
            reader.IsBackground = true;
            reader.Start();
            overlay.Send("ready", null, null);
            app.Run();
            overlay.HoldKey(0);  // the hub is gone: no key stays held by us
            Duck.Restore();  // and no program stays lowered
        }

        // --- input from the hub -------------------------------------------------------------------

        void ReadLoop()
        {
            var reader = new StreamReader(Console.OpenStandardInput(), new UTF8Encoding(false));
            string line;
            while ((line = reader.ReadLine()) != null)
            {
                if (line.Trim().Length == 0) continue;
                string captured = line;
                rail.Dispatcher.BeginInvoke(new Action(delegate { Handle(captured); }));
            }
            // The hub is gone (pipe closed): nothing left to show.
            rail.Dispatcher.BeginInvoke(new Action(delegate { Application.Current.Shutdown(); }));
        }

        // Creating or showing a window can let the next message in before this one is done,
        // which would change the list of sessions under the feet of whoever is walking it.
        // So a message that arrives meanwhile waits its turn.
        void Handle(string line)
        {
            if (handling) { waiting.Enqueue(line); return; }
            handling = true;
            try
            {
                HandleOne(line);
                while (waiting.Count > 0) HandleOne(waiting.Dequeue());
            }
            finally { handling = false; }
        }

        void HandleOne(string line)
        {
            Dictionary<string, object> msg;
            try { msg = (Dictionary<string, object>)json.DeserializeObject(line); }
            catch (Exception e) { Error("bad message: " + e.Message); return; }

            switch (Str(msg, "type"))
            {
                case "config":
                    string was = corner;
                    corner = Str(msg, "corner", corner);
                    offsetX = Num(msg, "offset_x", offsetX);
                    offsetY = Num(msg, "offset_y", offsetY);
                    idleOpacity = Num(msg, "opacity", idleOpacity);
                    listOpacity = Num(msg, "list_opacity", listOpacity);
                    monitor = (int)Num(msg, "monitor", monitor);
                    opaque = msg.ContainsKey("opaque") && Convert.ToBoolean(msg["opaque"]);
                    // `still`: no motion, asked for (overlay.still) or by Windows ("Animation effects" off).
                    stillAsked = msg.ContainsKey("still") && Convert.ToBoolean(msg["still"]);
                    still = Ui.Motionless = stillAsked || !SystemParameters.ClientAreaAnimation;
                    Ui.StillLights = msg.ContainsKey("still_lights") ? Convert.ToBoolean(msg["still_lights"]) : still;
                    SetZoom(Num(msg, "size", 100));
                    if (msg.ContainsKey("working_motion")) Ui.WorkingCalm = Str(msg, "working_motion") != "lively";
                    if (msg.ContainsKey("session_tick")) sessionTick = Convert.ToBoolean(msg["session_tick"]);
                    if (msg.ContainsKey("character")) character = Str(msg, "character");
                    if (msg.ContainsKey("character_details")) characterDetails = Convert.ToBoolean(msg["character_details"]);
                    if (msg.ContainsKey("character_place")) characterPlace = Str(msg, "character_place") == "inside" ? "inside" : "edge";
                    bubbleShows = "";  // the bubble is laid out again, with or without room for a character
                    if (msg.ContainsKey("talk_text")) Ui.TalkText = Str(msg, "talk_text");
                    if (msg.ContainsKey("talk_text_color")) Ui.SetTalkColor(Str(msg, "talk_text_color"));
                    if (msg.ContainsKey("waiting_color")) Ui.SetWaitingColor(Str(msg, "waiting_color"));
                    if (msg.ContainsKey("mic_color")) Ui.Mic = Ui.ColorOr(Str(msg, "mic_color"), Ui.Mic);
                    Ui.SetStateColors(msg);
                    if (msg.ContainsKey("details_style")) detailsStyle = Str(msg, "details_style") == "line" ? "line" : "tiles";
                    if (msg.ContainsKey("details_bars")) detailsBars = Convert.ToBoolean(msg["details_bars"]);
                    if (msg.ContainsKey("choice_caps")) choiceCaps = Convert.ToBoolean(msg["choice_caps"]);
                    Ui.ContextWarn = Num(msg, "context_warn", Ui.ContextWarn);
                    if (msg.ContainsKey("context_color")) Ui.Context = Ui.ColorOr(Str(msg, "context_color"), Colors.White);
                    if (msg.ContainsKey("context_warn_color")) Ui.ContextFull = Ui.ColorOr(Str(msg, "context_warn_color"), Ui.ContextFull);
                    if (msg.ContainsKey("usage_full_color")) Ui.UsageFull = Ui.ColorOr(Str(msg, "usage_full_color"), Ui.UsageFull);
                    Ui.WaitingHold = Math.Max(0, Num(msg, "waiting_hold", Ui.WaitingHold));
                    Ui.WaitingSize = Math.Max(5, Math.Min(13, Num(msg, "waiting_size", Ui.WaitingSize)));
                    if (msg.ContainsKey("waiting_many")) Ui.WaitingMany = Str(msg, "waiting_many") == "number" ? "number" : "face";
                    if (msg.ContainsKey("waiting_cover"))
                    {
                        string cover = Str(msg, "waiting_cover");
                        Ui.WaitingCover = cover == "each" || cover == "first" ? cover : "never";
                    }
                    if (msg.ContainsKey("seen_done")) Ui.SeenFirm = Str(msg, "seen_done") == "firmer";
                    if (msg.ContainsKey("waiting_place")) Ui.WaitingInside = Str(msg, "waiting_place") != "corner";
                    if (msg.ContainsKey("waiting_mark"))
                    {
                        string mark = Str(msg, "waiting_mark");
                        Ui.WaitingMark = mark == "dot" || mark == "clock" ? mark : "number";
                    }
                    glass = Str(msg, "glass", glass);
                    Ui.GlassClear = Num(msg, "glass_clear", Ui.GlassClear);
                    islandX = Num(msg, "island_x", islandX);
                    islandY = Num(msg, "island_y", islandY);
                    string wanted = Str(msg, "layout", layout);
                    if (wanted != "island") wanted = "bar";
                    if (wanted != layout) { layout = wanted; ApplyLayout(); RegisterHotkeys(); }  // other arrow keys now
                    if (msg.ContainsKey("focus_wheel")) wheelKeys = Keys(Str(msg, "focus_wheel"));
                    if (msg.ContainsKey("drag_keys")) { dragKeys = Keys(Str(msg, "drag_keys")); dragKeysName = Str(msg, "drag_keys"); }
                    if (msg.ContainsKey("reorder_keys")) reorderKeys = Keys(Str(msg, "reorder_keys"));
                    Ui.RowLines = Math.Max(1, Math.Min(3, (int)Num(msg, "row_lines", Ui.RowLines)));
                    if (msg.ContainsKey("talk_sign")) Ui.SignInLight = Str(msg, "talk_sign") != "line";
                    keepTalk = Str(msg, "keep_talk_key", keepTalk);
                    if (msg.ContainsKey("history")) historyAll = Str(msg, "history") == "all";
                    if (msg.ContainsKey("focus_history")) focusHistory = Str(msg, "focus_history") != "rest";
                    if (msg.ContainsKey("focus_row")) { focusLevel = Str(msg, "focus_row") != "foot"; Stack(); }
                    if (msg.ContainsKey("usage_layout")) usageRows = Str(msg, "usage_layout") != "line";
                    historyTicks = (int)Math.Max(1, Math.Round(Num(msg, "history_after", historyTicks * 0.03) / 0.03));
                    if (msg.ContainsKey("hover")) hoverOpens = Str(msg, "hover") != "keys";
                    if (msg.ContainsKey("panel_drag")) panelDrag = Convert.ToBoolean(msg["panel_drag"]);
                    if (msg.ContainsKey("resize")) Glass.Resize = Str(msg, "resize", "quick");
                    if (msg.ContainsKey("close_motion")) Glass.Fold = Str(msg, "close_motion", "swift");
                    if (msg.ContainsKey("talk_frees_keys")) freeKeys = Convert.ToBoolean(msg["talk_frees_keys"]);
                    if (msg.ContainsKey("share_taken_keys")) shareTaken = Convert.ToBoolean(msg["share_taken_keys"]);
                    if (msg.ContainsKey("muted_mark")) mutedMark = Convert.ToBoolean(msg["muted_mark"]);
                    if (msg.ContainsKey("muted_line")) mutedLine = Convert.ToBoolean(msg["muted_line"]);
                    if (msg.ContainsKey("muted_icon")) mutedIconOn = Convert.ToBoolean(msg["muted_icon"]);
                    if (msg.ContainsKey("muted_card_icon")) mutedCardIcon = Convert.ToBoolean(msg["muted_card_icon"]);
                    if (msg.ContainsKey("muted_session_mark") && Convert.ToBoolean(msg["muted_session_mark"]) != Ui.MutedSessionMark)
                    {
                        Ui.MutedSessionMark = !Ui.MutedSessionMark;
                        foreach (Row row in order) row.Orb.InvalidateVisual();
                    }
                    SetGlass();
                    if (was != corner) { ForgetRows(); Stack(); }  // the panel changes sides, or its order
                    if (msg.ContainsKey("hotkeys"))
                    {
                        wantedKeys.Clear();
                        foreach (KeyValuePair<string, object> entry in (Dictionary<string, object>)msg["hotkeys"])
                            wantedKeys[entry.Key] = Convert.ToString(entry.Value);
                        RegisterHotkeys();
                    }
                    if (msg.ContainsKey("mode")) { mode = Str(msg, "mode", mode); Ui.OnlyFocus = mode == "focus"; }
                    Render();
                    Place();
                    break;
                case "state":
                    sessions = msg.ContainsKey("sessions") ? (object[])msg["sessions"] : new object[0];
                    history = msg.ContainsKey("history") ? (object[])msg["history"] : new object[0];
                    usage = msg.ContainsKey("usage") && msg["usage"] is object[] ? (object[])msg["usage"] : new object[0];
                    muted = msg.ContainsKey("muted") && Convert.ToBoolean(msg["muted"]);
                    var quiet = msg.ContainsKey("quiet") ? msg["quiet"] as Dictionary<string, object> : null;
                    quietWords = quiet == null ? "" : Str(quiet, "text");
                    quietHint = quiet == null ? "" : Str(quiet, "hint");
                    if (msg.ContainsKey("sprite_layout") && msg["sprite_layout"] is Dictionary<string, object>) Sprite.Layout((Dictionary<string, object>)msg["sprite_layout"]);
                    // The focus moved to another session (arrows, wheel, another terminal, or it
                    // spoke): the card and the history are about that one now, not about the one
                    // the mouse was on last. A mouse that is on a row right now still has its say.
                    string inFocus = "";
                    foreach (object o in sessions)
                    {
                        var row = (Dictionary<string, object>)o;
                        if (row.ContainsKey("target") && Convert.ToBoolean(row["target"])) inFocus = Str(row, "name");
                    }
                    if (inFocus != focusWas) { focusWas = inFocus; if (inFocus.Length > 0) historyOf = inFocus; }
                    Render();
                    break;
                case "flash":
                    Flash(msg);
                    break;
                case "wave":
                    AddWave(msg);
                    break;
                case "talk":
                    Talk(msg);
                    break;
                case "mic":
                    AddLevels(mic, msg);
                    break;
                case "request":
                    ShowRequest(msg);
                    break;
                case "banner":
                    ShowBanner(msg);
                    break;
                case "raise":
                    Raise(Str(msg, "name", ""));
                    break;
                case "keys":
                    liveKeys.Clear();
                    if (msg.ContainsKey("live")) foreach (object name in (object[])msg["live"]) liveKeys.Add(Convert.ToString(name));
                    RegisterHotkeys();
                    break;
                case "mode":
                    SetMode(Str(msg, "mode", "toggle"));
                    break;
                case "move":
                    if (msg.ContainsKey("on") && !Convert.ToBoolean(msg["on"])) EndMove(); else BeginMove();
                    break;
                case "peek":  // open the panel and the history without a mouse (for checking how it looks)
                    peekForced = hover = msg.ContainsKey("on") && Convert.ToBoolean(msg["on"]);
                    peek = peekForced && Listed;
                    historyOf = Str(msg, "over", "");  // as if the mouse were on that session's row
                    Render();
                    break;
                case "tag":  // a companion's task without a mouse on it (for checking how it looks)
                    forcedTag = msg.ContainsKey("agent") ? (int)Convert.ToDouble(msg["agent"], CultureInfo.InvariantCulture) : -1;
                    break;
                case "settings":  // the settings window: open with what there is to set, or closed
                    // "toggle" (the key): shut it if it is in front of you, else bring it there. Only
                    // the window knows which, now that it can lie behind other programs.
                    if (msg.ContainsKey("toggle") && Convert.ToBoolean(msg["toggle"]) && settings != null && settings.InFront)
                    {
                        settings.Hide();
                        Write(new Dictionary<string, object> { { "type", "settings" }, { "open", false } });
                    }
                    else if (msg.ContainsKey("open") && Convert.ToBoolean(msg["open"]))
                    {
                        if (settings == null)
                        {
                            settings = new SettingsWindow(
                                delegate(string key, object value) { Write(new Dictionary<string, object> { { "type", "setting" }, { "key", key }, { "value", value } }); },
                                delegate { Write(new Dictionary<string, object> { { "type", "settings" }, { "open", false } }); },
                                delegate(bool typing) { typingKey = typing; RegisterHotkeys(); });
                            settings.Previewing = delegate(string key, double value)
                            {
                                if (key == "overlay.glass_clear") { Ui.GlassClear = value; SetGlass(); }
                                // The overlay follows the size slider while it is dragged, not only
                                // once it is let go.
                                if (key == "overlay.size" && SetZoom(value)) { Render(); Place(); }
                            };
                            // A color dragged in the picker shows on the overlay while it is dragged.
                            settings.PreviewingColor = delegate(string key, string value)
                            {
                                if (!key.StartsWith("overlay.")) return;
                                string name = key.Substring(8);
                                if (name == "mic_color") Ui.Mic = Ui.ColorOr(value, Ui.Mic);
                                else Ui.SetStateColors(new Dictionary<string, object> { { name, value } });
                                if (name == "glass_color") SetGlass();
                                Render();
                            };
                            settings.Look(opaque ? "solid" : glass);
                        }
                        settings.Show(msg.ContainsKey("sections") && msg["sections"] is object[] ? (object[])msg["sections"] : new object[0], Str(msg, "section"), WorkArea(), msg.ContainsKey("quiet") && Convert.ToBoolean(msg["quiet"]), Str(msg, "title"));
                    }
                    else if (settings != null) settings.Hide();
                    if (settings != null && msg.ContainsKey("click") && msg["click"] is object[])
                    {
                        var at = (object[])msg["click"];
                        settings.Click(Convert.ToDouble(at[0], CultureInfo.InvariantCulture), Convert.ToDouble(at[1], CultureInfo.InvariantCulture));
                    }
                    if (settings != null && msg.ContainsKey("click_list") && msg["click_list"] is object[])
                    {
                        var at = (object[])msg["click_list"];
                        settings.ClickList(Convert.ToDouble(at[0], CultureInfo.InvariantCulture), Convert.ToDouble(at[1], CultureInfo.InvariantCulture));
                    }
                    break;
                case "logo":  // the tool's mark, written to a file as a picture
                    try { Logo.Save(Str(msg, "path"), (int)Num(msg, "size", 256), msg.ContainsKey("tile") && Convert.ToBoolean(msg["tile"])); Send("logo", "saved", Str(msg, "path")); }
                    catch (Exception e) { Error("logo not saved: " + e.Message); }
                    break;
                case "hold_key":  // held down while you talk, for another program's push-to-mute; "" lets go
                    uint held = 0;
                    string keyName = Str(msg, "key", "");
                    if (keyName.Length > 0)
                        try { held = (uint)KeyInterop.VirtualKeyFromKey(Ui.KeyNamed(keyName)); }
                        catch (Exception) { Error("key to hold not understood: " + keyName); }
                    HoldKey(held);
                    break;
                case "duck":  // the other programs' sound while the voice speaks, 0 to 1 of their own level; 1 gives it back
                    try { Duck.To(Num(msg, "level", 1)); }
                    catch (Exception e) { Error("other programs' sound not lowered: " + e.Message); }
                    break;
                case "bounds":
                    ReportBounds();
                    break;
                case "quit":
                    Application.Current.Shutdown();
                    break;
            }
        }

        // --- drawing --------------------------------------------------------------------------------

        void SetGlass()
        {
            string kind = opaque ? "solid" : Ui.GlassClear <= 0 ? "none" : glass;
            rail.Look(kind);
            panel.Look(kind);
            bubble.Look(kind);
            muteChip.Look(kind);
            tag.Look(kind);
            if (settings != null) settings.Look(kind);
        }

        // A different layout: start again from nothing, so every light lands in its new home.
        void ApplyLayout()
        {
            ForgetRows();
            lights.Orientation = Island ? Orientation.Horizontal : Orientation.Vertical;
            selector.HorizontalAlignment = Island ? HorizontalAlignment.Left : HorizontalAlignment.Center;
            selector.VerticalAlignment = Island ? VerticalAlignment.Center : VerticalAlignment.Top;
            selectorAt.X = selectorAt.Y = 0;
            selectorShown = 0;
            hover = peek = false;
            if (catching) { catching = false; rail.CatchMouse(false); }
            if (panelCatching) { panelCatching = false; panel.CatchMouse(false); }
            if (rail.IsVisible) rail.Hide();
            Edge();
        }

        // A block of text in the panel, with a hairline between it and the rows.
        static void Section(StackPanel box, params UIElement[] children)
        {
            var body = new StackPanel { Margin = new Thickness(12, 8, 12, 9), Width = Wide };
            foreach (UIElement child in children) body.Children.Add(child);
            box.Children.Add(new Border { Height = 1, Background = Ui.Paint("#30FFFFFF"), Margin = new Thickness(8, 0, 8, 0) });
            box.Children.Add(body);
        }

        // The rows sit level with their lights, so everything else goes below them, or above
        // them when the bar hangs from the bottom of the screen.
        void Stack()
        {
            bool bottom = stacked = LevelRow() != null ? levelUp : Low;
            // The voice off for everyone reads first, then who is muted alone, whichever way the panel grows.
            var parts = bottom ? new List<UIElement> { rowsPanel, emptyLine, quietBox, mutedBox, requestBox, bannerBox, historyBox }
                               : new List<UIElement> { rowsPanel, emptyLine, mutedBox, quietBox, requestBox, bannerBox, historyBox };
            if (bottom) parts.Reverse();
            sections.Children.Clear();
            foreach (UIElement part in parts) sections.Children.Add(part);
            foreach (StackPanel box in new[] { mutedBox, quietBox, requestBox, bannerBox, historyBox })
            {
                UIElement line = Hairline(box);
                box.Children.Remove(line);
                if (bottom) box.Children.Add(line); else box.Children.Insert(0, line);
            }
        }

        static UIElement Hairline(StackPanel box) { return box.Children[0] is Border ? box.Children[0] : box.Children[1]; }

        // "name   title": the name in bold and in the session's own color, the title in white.
        internal static void Heading(TextBlock line, string name, string title, string color, string permission = "")
        {
            line.Inlines.Clear();
            line.Inlines.Add(new Run(name) { FontWeight = FontWeights.SemiBold, Foreground = Ui.Named(color) });
            if (permission.Length > 0) line.Inlines.Add(new InlineUIContainer(ModeLabel(permission)) { BaselineAlignment = BaselineAlignment.Center });
            if (title.Length > 0) line.Inlines.Add(new Run("   " + title) { Foreground = Ui.Dim });
        }

        // A session's permission mode when it is not the default ("Plan", "Edits", "Auto", "Bypass"):
        // a small tag in that mode's own color, as Claude Code colors it in the terminal.
        static Border ModeLabel(string label)
        {
            string hex = label == "Plan" ? "#5FB3A8" : label == "Edits" ? "#B392F0" : label == "Bypass" ? "#FF6B6B" : "#E3B341";
            return new Border {
                Background = Ui.Alpha(((SolidColorBrush)Ui.Paint(hex)).Color, 0.16), CornerRadius = new CornerRadius(4),
                Padding = new Thickness(5, 0, 5, 1), Margin = new Thickness(7, 0, 0, 0),
                Child = new TextBlock { Text = label, FontSize = 11, FontWeight = FontWeights.SemiBold, Foreground = Ui.Paint(hex) },
            };
        }

        // The panel (names, titles, what each session is doing) is out in list mode, under the
        // mouse, while Ctrl+Alt is held, and while there is something to ask or show. Otherwise
        // there are only the lights. The details key is a zoom of three views: "dots" the lights
        // alone (the details come out under the mouse), "list" every session's row on one line, and
        // "focus" the card and only the row of the session it is about, with its sentence in full.
        // One view never grows and the other has a single row, so no row stretches with a long
        // sentence.
        bool Listed { get { return mode == "list" || mode == "focus"; } }

        bool IsOpen() { return (!BarHeld || panelHeld) && (Listed || hover || moving || hasRequest || hasBanner || keysOpen || Ui.Now < wheelUntil); }

        // Brings everything in line with what there is to show. What moves is then moved by Frame.
        void Render()
        {
            bool isList = Listed, open = IsOpen();
            SyncRows();
            requestBox.Visibility = hasRequest ? Visibility.Visible : Visibility.Collapsed;  // before Fit, which measures it
            Fit();  // a session more or less, the bar in another place: every light on the screen
            FitRequest();
            bannerBox.Visibility = hasBanner ? Visibility.Visible : Visibility.Collapsed;
            emptyLine.Visibility = sessions.Length == 0 ? Visibility.Visible : Visibility.Collapsed;
            bool showHistory = isList && (peek || (mode == "focus" && focusHistory)) && history.Length > 0;
            historyLines.Children.Clear();
            // The figures show whenever the details were asked for (not when the panel is only
            // out for a request or to be moved); the history, as before, in list mode at rest.
            bool asked = !BarHeld && !moving && (isList || hover || keysOpen || Ui.Now < wheelUntil);
            // One session's lines go into its card, under its figures. All sessions' lines mixed
            // (history "all"), or lines with no card to go into, stand below it as before.
            bool inCard = showHistory && detailsStyle != "line" && !historyAll;
            bool showMetrics = asked && BuildMetrics(inCard);
            if (showHistory && !(inCard && showMetrics)) BuildHistory();
            metricsLine.Visibility = showMetrics && detailsStyle == "line" ? Visibility.Visible : Visibility.Collapsed;
            metricsCard.Visibility = showMetrics && detailsStyle != "line" ? Visibility.Visible : Visibility.Collapsed;
            if (metricsCard.Visibility != Visibility.Visible) { stood.Clear(); gliding.Clear(); }  // the bars fill from nothing when it comes up again
            // The card's own background sets it apart from the rows; a hairline as well is one edge too many.
            bool cardOut = metricsCard.Visibility == Visibility.Visible;
            Hairline(historyBox).Visibility = cardOut ? Visibility.Collapsed : Visibility.Visible;
            // The same room above the card as below it (10 px), whichever of the two is the
            // panel's edge and whichever the dividing line; more when the history follows.
            historyBox.Visibility = showMetrics || historyLines.Children.Count > 0 ? Visibility.Visible : Visibility.Collapsed;
            mutedIcon.Visibility = muted && mutedCardIcon ? Visibility.Visible : Visibility.Collapsed;
            if (muted && mutedLine && asked && !hasBanner)  // with the details, and not twice while "Voice off" is up
            {
                string key;
                VoiceRow(mutedText, true, "Voice is muted",
                         wantedKeys.TryGetValue("mute", out key) && key.Trim().Length > 0 ? key + " turns it on" : "");
                mutedBox.Visibility = Visibility.Visible;
            }
            else mutedBox.Visibility = Visibility.Collapsed;
            if (quietWords.Length > 0 && mutedLine && asked && !hasBanner)  // as above: not twice while the key's own notice is up
            {
                VoiceRow(quietText, true, quietWords, quietHint);
                quietBox.Visibility = Visibility.Visible;
            }
            else quietBox.Visibility = Visibility.Collapsed;
            bool talking = talkState.Length > 0;
            foreach (Row row in order)
                if (talking && row.Name == talkName) row.SetTalk(TalkKind(), TalkWords(), TalkInk(), talkState == "listening" ? mic : null);
                else row.SetTalk(null, "", Brushes.White, null);
            bool show = isList || hasRequest || hasBanner || moving || talking || sessions.Length > 0;
            if (show && !rail.IsVisible) rail.Show();
            else if (!show && rail.IsVisible) rail.Hide();
            ShowMuteChip();

            // Selected Session: the other rows are left out, so the glass holds the card and this
            // row only, and the lights keep their own spacing. Before the panel is measured:
            // measured first, it kept the room of the rows just left out until the next redraw,
            // which with Ctrl+Alt still held did not come.
            Row chosen = mode == "focus" ? Chosen() : null;
            foreach (Row row in order)
            {
                bool shown = chosen == null || row == chosen;
                if (row.Chosen != (row == chosen)) { row.Chosen = row == chosen; row.Refresh(); }
                row.Text.Visibility = shown ? Visibility.Visible : Visibility.Collapsed;
            }
            if (stacked != (LevelRow() != null ? levelUp : Low)) Stack();  // into Selected Session's order, or out of it
            Edges();
            double goal = open && show ? panel.Natural() : 0;
            if (goal > 0 && panel.Goal == 0) openedAt = Ui.Now;  // the rows come in one after another from now
            panel.Goal = goal;
            // A row that says a long sentence is taller than a light; keep the two level (where
            // rows and lights sit side by side).
            foreach (Row row in order)
            {
                row.Pip.Visibility = Island ? Visibility.Visible : Visibility.Collapsed;
                row.Tick.Visibility = !Island && sessionTick ? Visibility.Visible : Visibility.Collapsed;
                row.Light.Height = !Island && goal > 0 && chosen == null && row.Text.DesiredSize.Height > Row.High + 4 ? row.Text.DesiredSize.Height : Row.High;
            }
            UpdateBubble(show);
            UpdateSprite();
            // A figure it has just put inside a row makes that row taller than was measured above.
            if (character != "none" && panel.Goal > 0) panel.Goal = panel.Natural();
            PlaceSides();
            Fade();
            Run(true);
        }

        // The hairlines and the card's room go by the order the details are stacked in (`stacked`),
        // which in Selected Session is not always the one of the bar's end of the screen.
        void Edges()
        {
            bool cardOut = metricsCard.Visibility == Visibility.Visible;
            // Nor does a section that stands between the rows and the card (a key's notice, the
            // muted line, a request): only the hairline next to the rows goes.
            bool nearest = true;
            foreach (StackPanel box in stacked ? new[] { quietBox, mutedBox, requestBox, bannerBox } : new[] { mutedBox, quietBox, requestBox, bannerBox })
            {
                Hairline(box).Visibility = cardOut && nearest ? Visibility.Collapsed : Visibility.Visible;
                if (box.Visibility == Visibility.Visible) nearest = false;
            }
            bool linesFollow = historyLines.Children.Count > 0;
            // Beside another section the card's edge stands where the hairline it hides would, so
            // that section's line has the same room on both sides (its body's 8 and 9 px).
            bool beside = mutedBox.Visibility == Visibility.Visible || quietBox.Visibility == Visibility.Visible || hasRequest || hasBanner;
            metricsCard.Margin = stacked ? new Thickness(-3, -1, -3, linesFollow ? 6 : beside ? -9 : 1)
                                         : new Thickness(-3, beside ? -8 : 2, -3, linesFollow ? 6 : -3);
        }

        // Keeps one row per session, in the hub's order, without rebuilding the ones that stay.
        void SyncRows()
        {
            bool right = corner.EndsWith("right");
            var names = new HashSet<string>();
            order.Clear();
            foreach (object o in sessions)
            {
                var s = (Dictionary<string, object>)o;
                string name = Str(s, "name");
                Row row;
                if (!rows.TryGetValue(name, out row))
                {
                    row = rows[name] = new Row(right, WaveOf(name));
                    KeyValuePair<string, double> flash;
                    if (flashes.TryGetValue(name, out flash)) { row.FlashText = flash.Key; row.FlashUntil = flash.Value; }
                }
                row.Update(s);
                order.Add(row);
                names.Add(name);
            }
            foreach (string gone in new List<string>(rows.Keys))
                if (!names.Contains(gone)) { rows.Remove(gone); waves.Remove(gone); flashes.Remove(gone); }
            if (hot != null && !rows.ContainsValue(hot)) hot = null;
            bool same = rowsPanel.Children.Count == order.Count && lights.Children.Count == Math.Max(1, order.Count);
            for (int i = 0; same && i < order.Count; i++) same = rowsPanel.Children[i] == order[i].Text && lights.Children[i] == order[i].Light;
            if (same) return;
            rowsPanel.Children.Clear();
            lights.Children.Clear();
            foreach (Row row in order) { rowsPanel.Children.Add(row.Text); lights.Children.Add(row.Light); }
            if (order.Count == 0) lights.Children.Add(spare);
        }

        void ForgetRows()
        {
            rows.Clear();
            order.Clear();
            rowsPanel.Children.Clear();
            lights.Children.Clear();
            talker = hot = null;
        }

        Wave WaveOf(string name)
        {
            Wave wave;
            if (!waves.TryGetValue(name, out wave)) wave = waves[name] = new Wave();
            return wave;
        }

        // While the panel is away, the session that is talking (or was just shown) gets a bubble
        // next to its light with the sentence and the voice.
        void UpdateBubble(bool barShown)
        {
            Row found = null;
            bool talking = talkState.Length > 0, away = !IsOpen() && barShown && !BarHeld;
            // Words that waited and are now handed over show as a sign on their session's light.
            // They do not take the bubble from a line that is being said: it jumped to the other
            // session and back in the middle of a sentence.
            bool hushed = false;
            if (talking && talkQuiet)
                foreach (Row row in order) if (row.Speaking) hushed = true;
            if (hushed) talking = false;
            if (away)
                foreach (Row row in order)
                {
                    if (row.TalkKind != null && !hushed) { found = row; break; }  // what you are saying comes first
                    if (row.Saying && (found == null || row.Speaking || (!found.Speaking && row.FlashUntil > found.FlashUntil))) found = row;
                }
            bool orphan = away && talking && (found == null || found.TalkKind == null);  // push-to-talk with no session to show it on
            if (found == null && !orphan) { bubble.Goal = 0; UpdateSprite(); return; }
            talker = orphan ? null : found;
            // The first line is always the session's name and title; push-to-talk shows as a sign
            // at its right and as words underneath.
            bool mine = orphan || (found.TalkKind != null && !hushed), listening = mine && talkState == "listening";
            string head = orphan ? TalkWords() : found.Name, sub = orphan ? "" : found.Title, body = orphan ? "" : mine ? TalkWords() : found.FlashText;
            string kind = mine ? TalkKind() : "";
            bubbleMuted.Visibility = (muted || (found != null && found.Muted)) && mutedIconOn && !mine ? Visibility.Visible : Visibility.Collapsed;  // a line shown, not said
            string shows = head + "\n" + sub + "\n" + body + "\n" + (orphan ? "" : found.State + found.Color + found.Mode) + listening + kind + Ui.SignInLight + Ui.TalkText;
            if (shows != bubbleShows)
            {
                bubbleShows = shows;
                Heading(bubbleLine1, head, sub, orphan ? "" : found.Color, orphan ? "" : found.Mode);
                bubbleBadge.Show(Ui.SignInLight && !orphan ? "" : kind);  // with no session there is no light to put it in
                bubbleLine2.Text = body;
                bubbleLine2.Visibility = body.Length > 0 ? Visibility.Visible : Visibility.Collapsed;
                Brush ink = TalkInk();
                bool live = mine && (ink == Ui.MicInk || ink == Ui.LiveInk);
                if (live) Ui.GlintFor(body);
                bubbleLine2.Foreground = !mine ? Brushes.White : live ? Ui.MicLive : ink;
                bubbleLine2.FontWeight = mine && talkState == "listening" ? FontWeights.SemiBold : FontWeights.Normal;
                bubbleStrip.Wave = listening ? mic : orphan ? mic : found.Wave;
                bubbleStrip.Tint = mine ? Ui.MicLine : Ui.Tint(found.State);
                bubbleStrip.NewestRight = corner.EndsWith("right");
            }
            if (bubble.Goal == 0) bubbleAt = Ui.Now;
            bool inside = character != "none" && characterPlace == "inside" && talker != null && talker.Sprite.Length > 0;
            bubble.Widen(inside ? BubbleWidth + InnerRoom : BubbleWidth);
            bubbleWords.Margin = new Thickness(inside ? 14 + InnerRoom : 14, 8, 14, 10);
            bubble.Goal = bubble.Natural();
            UpdateSprite();
        }

        // What a session's character acts now: listening while you talk to it and until your words
        // go out, working once they have (its prompt has not reached Claude yet), speaking, else its state.
        string Moment(Row r)
        {
            if (r.TalkKind != null && (talkState == "listening" || talkState == "transcribing" || talkState == "ready")) return "listen";
            if (r.TalkKind != null && talkState == "sent") return "working";
            if (r.Speaking) return "speaking";
            return r.State == "needs_you" ? "needs" : r.State == "background" ? "done" : r.State == "done" || r.State == "failed" || r.State == "working" ? r.State : "idle";
        }

        // The characters: on the bubble's top edge or inside it (the session it is about); with the
        // details out, on their top edge in Selected Session (the session shown) or beside each row.
        // Idle and working ones hold still: only a session with news moves.
        void UpdateSprite()
        {
            double now = Ui.Now;
            bool on = character != "none", edge = characterPlace == "edge";
            bool details = on && characterDetails && panel.Goal > 0, focus = mode == "focus";
            Row r = talker, chosen = details && focus ? Chosen() : null;
            bool bubbleWants = on && r != null && r.Sprite.Length > 0 && bubble.Goal > 0;  // the bubble may not be on screen yet: the timer looks again
            // Who stands on an edge, and on which window's.
            Glass under = null;
            Row standing = null;
            if (bubbleWants && edge) { under = bubble; standing = r; }
            else if (chosen != null && edge && chosen.Sprite.Length > 0) { under = panel; standing = chosen; }
            edgeSprite.Size(2 * Sprite.Cell);  // two screen pixels for each of its own
            innerSprite.Size(1.5 * Sprite.Cell);
            bool onEdge = false;
            if (standing != null && under.IsVisible && under.Open > 0.85)
            {
                string state = Moment(standing);
                onEdge = edgeSprite.Show(standing.Sprite, state, standing.Speaking ? standing.Wave.At(now - Wave.Lag) : 0, now, still);
            }
            bool inside = bubbleWants && !edge && innerSprite.Show(r.Sprite, Moment(r), r.Speaking ? r.Wave.At(now - Wave.Lag) : 0, now, still);
            innerSprite.Image.Visibility = inside ? Visibility.Visible : Visibility.Collapsed;
            bool rowsMove = false;
            foreach (Row row in order)
            {
                double size = !details || row.Sprite.Length == 0 ? 0 : focus ? (row == chosen && !edge ? 1.2 * Sprite.Cell : 0) : 0.8 * Sprite.Cell;
                string state = Moment(row);
                bool calm = state == "idle" || state == "working";
                row.Figure(size, state, row.Speaking ? row.Wave.At(now - Wave.Lag) : 0, now, still || calm);
                rowsMove |= size > 0 && !calm;
            }
            bool mirrored = !(corner.EndsWith("right") || Island);
            Companions(onEdge ? standing : null, mirrored, now);
            if (onEdge)
            {
                // At its end away from the bar, its feet (two rows above the cell's bottom) on the edge;
                // its companions stand on from there, towards the bar.
                double tall = 2 * Sprite.Cell * zoom, foot = 2 * tall / Sprite.Cell;
                double wide = companions.Count > 0 ? perchRow.DesiredSize.Width : tall;
                perch.Left = !mirrored ? under.Left + 6 * zoom : under.Left + under.Width - wide - 6 * zoom;
                perch.Top = under.Top - tall + foot + 1;  // past the screen's top it is cut off rather than pushed down onto the bubble
                if (!perch.IsVisible) { perch.Show(); perch.Raise(); }
            }
            else if (perch.IsVisible) perch.Hide();
            if (bubbleWants || standing != null || rowsMove) { if (!spriteTimer.IsEnabled) spriteTimer.Start(); }  // standing: its window may still be opening
            else if (spriteTimer.IsEnabled) spriteTimer.Stop();
        }

        // The small companions beside the figure on an edge: one for each subagent the hub names for
        // that session. A new one fades in, one that is no longer named fades away and the others
        // close up; another session's figure on the edge brings its own at once.
        void Companions(Row standing, bool mirrored, double now)
        {
            object[] wanted = standing != null ? standing.Agents : new object[0];
            int more = standing != null ? standing.AgentsMore : 0;
            string owner = standing != null ? standing.Name : "";
            bool swap = owner != companionsOf, changed = swap || mirrored != perchMirrored;
            companionsOf = owner;
            perchMirrored = mirrored;
            if (swap) companions.Clear();
            foreach (Companion c in companions.ToArray())
            {
                if (c.Leaving || Named(wanted, c.Id) != null) continue;
                c.Leaving = true;
                if (still) { companions.Remove(c); changed = true; continue; }
                Companion gone = c;
                var fade = new DoubleAnimation(0, TimeSpan.FromSeconds(0.25));
                fade.Completed += delegate { if (companions.Remove(gone)) { PerchOrder(); UpdateSprite(); } };
                c.Sprite.Image.BeginAnimation(UIElement.OpacityProperty, fade);
            }
            foreach (object a in wanted)
            {
                var one = a as object[];
                if (one == null || one.Length < 3) continue;
                string id = Convert.ToString(one[0]);
                Companion c = companions.Find(delegate(Companion x) { return x.Id == id && !x.Leaving; });
                if (c == null)
                {
                    c = new Companion { Id = id };
                    c.Sprite.Lead = companionsMade++ % 3 * 0.67;  // a third of the working row's two seconds from the one before, and its own for good: closing up moves nobody's motion
                    companions.Add(c);
                    changed = true;
                    if (!swap && !still) c.Sprite.Image.BeginAnimation(UIElement.OpacityProperty, new DoubleAnimation(0, 1, TimeSpan.FromSeconds(0.25)) { FillBehavior = FillBehavior.Stop });
                }
                c.Task = Convert.ToString(one[1]);
                c.State = Convert.ToString(one[2]);
            }
            foreach (Companion c in companions)
            {
                c.Sprite.Size(Sprite.Cell);  // one screen pixel for each of its own: half the figure it stands beside
                c.Sprite.Show(standing != null ? standing.Sprite : "", c.State == "done" ? "done" : "working", 0, now, still);
            }
            string count = more > 0 ? "+" + more : "";
            if (moreText.Text != count) { moreText.Text = count; moreChip.Visibility = more > 0 ? Visibility.Visible : Visibility.Collapsed; changed = true; }
            if (changed) PerchOrder();
        }

        static object[] Named(object[] agents, string id)
        {
            foreach (object a in agents) { var one = a as object[]; if (one != null && one.Length >= 3 && Convert.ToString(one[0]) == id) return one; }
            return null;
        }

        // The figure, its companions in the order they started, the count: left to right, or the
        // other way round where the figure stands at the right end.
        void PerchOrder()
        {
            var row = new List<UIElement> { edgeSprite.Image };
            foreach (Companion c in companions) row.Add(c.Sprite.Image);
            row.Add(moreChip);
            if (perchMirrored) row.Reverse();
            perchRow.Children.Clear();
            foreach (UIElement e in row) perchRow.Children.Add(e);
            // A figure has more empty room at its sides than a companion, and more at its right than
            // at its left (it is drawn two of its pixels left of its cell's middle): 9 closer, or 5
            // where the companions are at its left, the gap between the figure and the first is that
            // between two companions and before the count (14 to 17 px, measured at both corners).
            edgeSprite.Image.Margin = companions.Count == 0 ? new Thickness(0) : perchMirrored ? new Thickness(-5, 0, 0, 0) : new Thickness(0, 0, -9, 0);
            moreChip.Margin = perchMirrored ? new Thickness(2, 0, 9, 10) : new Thickness(5, 0, 2, 10);
            perchRow.Measure(new Size(double.PositiveInfinity, double.PositiveInfinity));  // its new width now, so that it is placed by it in the same step
        }

        // The mouse on a small companion shows its subagent's task in a tag above it: over its
        // middle where that does not reach the figure, which is never covered, and the other
        // companions are dimmed meanwhile, so that it is plain whose task it is.
        void WatchCompanions()
        {
            Companion under = null;
            CursorPoint cursor;
            if (!perch.IsVisible) under = null;
            else if (forcedTag >= 0) under = forcedTag < companions.Count ? companions[forcedTag] : null;
            else if (companions.Count > 0 && GetCursorPos(out cursor))
                foreach (Companion c in companions)
                {
                    Image image = c.Sprite.Image;
                    if (c.Leaving || !image.IsVisible || PresentationSource.FromVisual(image) == null) continue;
                    Point from = image.PointToScreen(new Point(0, 0)), to = image.PointToScreen(new Point(image.ActualWidth, image.ActualHeight));
                    if (cursor.X >= from.X && cursor.X < to.X && cursor.Y >= from.Y && cursor.Y < to.Y) under = c;
                }
            if (under != null && (under.Leaving || under.Task.Length == 0)) under = null;
            if (under == tagged && (under == null || tagText.Text == under.Task)) return;
            tagged = under;
            foreach (Companion c in companions) c.Sprite.Image.Opacity = under == null || c == under ? 1 : 0.45;
            if (under == null) { tag.Hide(); return; }
            tagText.Text = under.Task;
            tagText.Measure(new Size(double.PositiveInfinity, double.PositiveInfinity));  // the words themselves: what holds them is not measured again until it is drawn
            Rect work = WorkArea();
            Point at = under.Sprite.Image.TranslatePoint(new Point(0, 0), perch);
            double wide = tagText.DesiredSize.Width + 2, high = tagText.DesiredSize.Height + 2, small = under.Sprite.Image.ActualWidth * zoom;
            Companion first = companions.Find(delegate(Companion c) { return !c.Leaving; });  // the one next to the figure
            double edge = first.Sprite.Image.TranslatePoint(new Point(0, 0), perch).X + (perchMirrored ? small : 0);
            double middle = at.X + (small - wide) / 2;
            double left = perch.Left + (perchMirrored ? Math.Min(middle, edge - wide) : Math.Max(middle, edge));
            tag.Left = Math.Max(work.Left, Math.Min(left, work.Right - wide));
            tag.Top = Math.Max(work.Top, perch.Top + at.Y - high - 2 * zoom);
            if (!tag.IsVisible) { tag.Show(); tag.Raise(); }
        }

        // --- motion ---------------------------------------------------------------------------------

        // Frames are drawn in step with the screen, and only while something moves; while only the
        // steady motion of a light moves, from a timer instead (Pace).
        void Run(bool on) { Pace(on, false); }

        // Asking 25 ms of Windows' 15.6 ms timer gives a step every second tick, 32 a second
        // (measured). Merely listening to CompositionTarget.Rendering keeps WPF drawing at the
        // screen's rate, about 4% of a core even when nothing is drawn, so the timer replaces it.
        void Pace(bool on, bool slowly)
        {
            slowly &= on;
            if (on == running && slowly == slow) return;
            if (!running) lastFrame = Ui.Now;
            else if (slow) steadyTimer.Stop();
            else CompositionTarget.Rendering -= Frame;
            running = on;
            slow = slowly;
            if (!on) return;
            if (slow) steadyTimer.Start(); else CompositionTarget.Rendering += Frame;
        }

        // One step of everything that moves: the panel and bubble unfolding, rows sliding in,
        // lights popping and spinning, the highlight under the mouse, and the voice wave.
        void Frame(object sender, EventArgs e)
        {
            // Showing or resizing a window makes WPF draw at once, which lands back here; without
            // this guard the steps pile up inside each other and the motion freezes for a moment.
            // The screen's refresh paces this only while the display is on: asleep, WPF called it
            // over 2,000 times a second, a whole core while a session worked (measured). 3 ms
            // skips no frame of a screen up to 240 Hz.
            if (inFrame || Ui.Now - lastFrame < 0.003) return;
            inFrame = true;
            try { Step(); }
            finally { inFrame = false; }
        }

        void Step()
        {
            double now = Ui.Now, dt = Math.Min(0.05, now - lastFrame);
            lastFrame = now;
            frames++;
            bool again = false, steady = false, expired = false, right = corner.EndsWith("right");  // again: at every frame of the screen
            if (dragging) { DragStep(); again = true; }
            if (talkState.Length > 0)
            {
                again = true;
                Ui.MoveMicInk(now);
                if (now >= talkUntil) { talkState = ""; expired = true; }
            }
            if (now < wheelUntil) steady = true;  // only waits for that time
            else if (wheeling) { wheeling = false; expired = true; }  // the panel that came out for the wheel goes back
            again |= MoveSelector(dt);

            again |= panel.Step(dt, still);
            again |= bubble.Step(dt, still);
            if (panel.IsVisible)
            {
                // Each row slides out from the bar and fades in, a moment after the one above it.
                // Folding away swiftly, all it holds goes first and together: fainter and a little
                // back toward the bar, gone when the glass is half folded (LeaveTakes), so the glass
                // is not left empty for long. On the spring it only fades, with the height.
                bool closing = panel.Goal == 0, swift = closing && Glass.Fold == "swift";
                double left = swift ? Ui.Clamp(panel.Away / LeaveTakes) : 0;
                sections.Opacity = swift ? 1 - left : closing ? Ui.Clamp(panel.Open * 1.6 - 0.3) : 1;
                leave.X = left * left * (right ? LeaveBy : -LeaveBy);
                for (int i = 0; i < order.Count; i++)
                {
                    double shown = still || closing ? 1 : Ui.EaseOut((now - openedAt - 0.03 * i) / 0.26);
                    order[i].Text.Opacity = shown;
                    order[i].Slide.X = (1 - shown) * (right ? 22 : -22);
                    if (shown < 1) again = true;
                }
            }
            if (bubble.IsVisible)
            {
                double shown = still || bubble.Goal == 0 ? bubble.Open : Ui.EaseOut((now - bubbleAt) / 0.3);
                bubbleWords.Opacity = shown;
                bubbleSlide.X = (1 - shown) * (right ? 18 : -18);
                if (shown < 1 && bubble.Goal > 0) again = true;
                bubbleStrip.InvalidateVisual();
                if (bubbleBadge.Moving) { bubbleBadge.InvalidateVisual(); if (bubbleBadge.Steady) steady = true; else again = true; }
            }
            foreach (Row row in order)
            {
                if (row.FlashText != null && !row.Speaking && now >= row.FlashUntil) { row.FlashText = null; row.Refresh(); expired = true; }
                bool moved = Ui.Approach(ref row.Orb.Hot, row == hot ? 1 : 0, 16, dt);
                row.Hot = row == hot ? 1 : 0;
                moved |= row.Glow(dt);
                bool quick = moved || row.Orb.Quick;
                if (quick || row.Orb.Steady)
                {
                    row.Orb.InvalidateVisual();
                    if (quick) again = true; else steady = true;
                }
                if ((row.Speaking || row.Orb.Listening != null) && panel.IsVisible) row.Strip.InvalidateVisual();
                if (row.TalkKind != null && row.Badge.Moving) { row.Badge.InvalidateVisual(); if (row.Badge.Steady) steady = true; else again = true; }
                if (row.FlashText != null) steady = true;  // so its end is noticed
            }
            if (expired) Render();  // which runs at every frame again, for whatever it started
            else Pace(again || steady, !again);
        }

        // The frame around the light in focus glides from one light to the next.
        bool MoveSelector(double dt)
        {
            double goal = 0, at = 3;
            bool found = false, held = false;
            foreach (Row row in order)
            {
                double room = Island ? Row.High : row.Light.Height;
                if (row.Focus)
                {
                    // Where the light is drawn, not only its place: while sessions are being
                    // reordered it is held, or making room, and the frame goes with it.
                    goal = at + (room - selector.Height) / 2 + (Island ? row.Shift.X : row.Shift.Y);
                    found = true;
                    held = row == lifted;
                    break;
                }
                at += room;
            }
            if (found && (selectorShown < 0.02 || held)) selectorY = goal;  // in place instead of flying in; on the light held, no lag behind it
            bool moving = Ui.Approach(ref selectorShown, found ? 1 : 0, 12, dt);
            if (found && Math.Abs(goal - selectorY) > 0.05) { selectorY += (goal - selectorY) * (1 - Math.Exp(-20 * dt)); moving = true; }
            else if (found) selectorY = goal;
            selector.Opacity = selectorShown;
            selectorAt.X = Island ? selectorY : 0;
            selectorAt.Y = Island ? 0 : selectorY;
            return moving;
        }

        // Where the bar in each place of the card stood when it was last drawn (0 when the card
        // was away), so that a bar can glide from there; and notes where it stands now. The card
        // is drawn anew whenever anything changes, also in the middle of a glide: then the bar
        // goes on from where the glide had got to, not from its end.
        readonly Dictionary<string, double> stood = new Dictionary<string, double>();
        readonly Dictionary<string, double[]> gliding = new Dictionary<string, double[]>();  // place -> from, to, since when
        const double GlideTakes = 0.34;

        double Stood(string place, double now)
        {
            double was = stood.ContainsKey(place) ? stood[place] : 0;
            if (gliding.ContainsKey(place))
            {
                double[] g = gliding[place];
                double done = (Ui.Now - g[2]) / GlideTakes;
                if (done < 1) was = g[0] + (g[1] - g[0]) * Ui.EaseOut(done);
                else gliding.Remove(place);
            }
            if (Math.Abs(was - now) > 0.005) gliding[place] = new[] { was, now, Ui.Now };
            stood[place] = now;
            return was;
        }

        // The session the card is about: whichever was chosen last, the row the mouse went onto or
        // the session the focus moved to (`historyOf` is set by both). Before either, the one in
        // focus. In the Selected Session view its row is the one shown.
        // Selected Session's one row, when it sits level with its own light (`focus_row`).
        Row LevelRow() { return mode == "focus" && focusLevel && !Island && order.Count > 0 ? Chosen() : null; }

        Row Chosen()
        {
            // In Selected Session the mouse only borrows the card: off the lights and the card, it
            // goes back to the selected session.
            if (mode == "focus" && hot != null) return hot;
            Row about = null;
            foreach (Row row in order) if (row.Name == historyOf) about = row;
            if (about == null) about = hot;
            if (about == null) foreach (Row row in order) if (row.Focus) about = row;
            if (about == null && order.Count == 1) about = order[0];
            return about;
        }

        // Writes the line of figures for the session `Chosen` names. False when there is nothing
        // to say.
        bool BuildMetrics(bool withLines)
        {
            Row about = Chosen();
            metricsLine.Inlines.Clear();
            metricsBody.Children.Clear();
            if (about == null) return false;
            // Each tile keeps 12 px to its right as the gap to the next; the last one's is taken
            // back, so that the card has the same room on both sides.
            var tiles = new System.Windows.Controls.Primitives.UniformGrid { Rows = 1, Margin = new Thickness(0, 0, -12, 0) };
            bool any = false;
            foreach (object o in about.Details)
            {
                var part = o as object[];
                if (part == null || part.Length < 2) continue;
                string name = Convert.ToString(part[0], CultureInfo.InvariantCulture), figure = Convert.ToString(part[1], CultureInfo.InvariantCulture);
                double share = part.Length > 2 && part[2] != null ? Ui.Clamp(Convert.ToDouble(part[2], CultureInfo.InvariantCulture)) : -1;
                bool warn = part.Length > 3 && Convert.ToString(part[3], CultureInfo.InvariantCulture) == "warn";
                any |= figure.Length > 0;
                if (figure.Length > 0)
                {
                    if (metricsLine.Inlines.Count > 0) metricsLine.Inlines.Add(new Run("     "));
                    metricsLine.Inlines.Add(new Run(name + " ") { Foreground = Ui.Faint });
                    metricsLine.Inlines.Add(new Run(figure) { Foreground = Brushes.White });
                }
                tiles.Children.Add(Tile(name, figure, detailsBars ? share : -2, warn, detailsBars && share >= 0 ? Stood("tile" + tiles.Children.Count, share) : -1));
            }
            if (!any) return false;
            // Whose figures they are, where there is a choice; not in Selected Session, where the
            // one row under the card says it already.
            if (order.Count > 1 && mode != "focus")
            {
                var whose = new TextBlock { FontSize = 12, Margin = new Thickness(0, 0, 0, 5), TextTrimming = TextTrimming.CharacterEllipsis };
                Heading(whose, about.Name, about.Title, about.Color, about.Mode);
                metricsBody.Children.Add(whose);
            }
            metricsBody.Children.Add(tiles);
            if (withLines)  // what it said last, in the same card, under a faint line
            {
                var said = new StackPanel();
                FillHistory(said, about.Name, 4, false);
                if (said.Children.Count > 0)
                {
                    metricsBody.Children.Add(new Border { Height = 1, Background = Ui.Paint("#22FFFFFF"), Margin = new Thickness(0, 10, 0, 6) });
                    metricsBody.Children.Add(said);
                }
            }
            if (usage.Length > 0)  // the plan's usage, which is nobody's in particular: at the foot, under a faint line
            {
                metricsBody.Children.Add(new Border { Height = 1, Background = Ui.Paint("#22FFFFFF"), Margin = new Thickness(0, 9, 0, 7) });
                // Each has a line of its own, the names in one column and the bars one length, so
                // they can be compared. `usage_layout: line` puts two side by side; three (with
                // the week of one model) never share a line: that left each bar some 25 px.
                bool stacked = usage.Length > 2 || usageRows;
                Panel plan = stacked ? (Panel)new Grid() : new System.Windows.Controls.Primitives.UniformGrid { Rows = 1, Margin = new Thickness(0, 0, -14, 0) };
                if (stacked) Grid.SetIsSharedSizeScope(plan, true);
                foreach (object o in usage)
                {
                    var part = o as object[];
                    if (part == null || part.Length < 2) continue;
                    double used = Ui.Clamp(Convert.ToDouble(part[1], CultureInfo.InvariantCulture) / 100);
                    string level = part.Length > 2 ? Convert.ToString(part[2], CultureInfo.InvariantCulture) : "";
                    bool full = level == "full", warn = full || level == "warn";
                    var cell = new Grid { Margin = stacked ? new Thickness(0, plan.Children.Count > 0 ? 5 : 0, 0, 0) : new Thickness(0, 0, 14, 0) };
                    cell.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto, SharedSizeGroup = stacked ? "planName" : null });
                    cell.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
                    cell.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto, SharedSizeGroup = stacked ? "planFigure" : null });
                    cell.Children.Add(new TextBlock { Text = Convert.ToString(part[0], CultureInfo.InvariantCulture), FontSize = 10.5, Foreground = Ui.Faint, VerticalAlignment = VerticalAlignment.Center });
                    UIElement bar = Meter(used, warn, Stood("plan" + plan.Children.Count, used), new Thickness(stacked ? 9 : 7, 1, stacked ? 9 : 7, 0), full);
                    Grid.SetColumn(bar, 1);
                    cell.Children.Add(bar);
                    var figure = new TextBlock { Text = Math.Round(used * 100) + "%", FontSize = 11.5, FontWeight = FontWeights.SemiBold, Foreground = full ? Ui.Alpha(Ui.UsageFull, 1) : warn ? Ui.Alpha(Ui.ContextFull, 1) : Ui.Dim, VerticalAlignment = VerticalAlignment.Center, HorizontalAlignment = HorizontalAlignment.Right };
                    Grid.SetColumn(figure, 2);
                    cell.Children.Add(figure);
                    string resets = part.Length > 3 ? Convert.ToString(part[3], CultureInfo.InvariantCulture) : "";
                    if (resets.Length > 0)
                    {
                        cell.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto, SharedSizeGroup = stacked ? "planResets" : null });
                        var when = new TextBlock { Text = resets, FontSize = 10.5, Foreground = Ui.Faint, Margin = new Thickness(7, 0, 0, 0), VerticalAlignment = VerticalAlignment.Center };
                        Grid.SetColumn(when, 3);
                        cell.Children.Add(when);
                    }
                    if (stacked) { ((Grid)plan).RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto }); Grid.SetRow(cell, plan.Children.Count); }
                    plan.Children.Add(cell);
                }
                metricsBody.Children.Add(plan);
            }
            return true;
        }

        // A thin bar for a share of a whole: its own color when that is nearly the whole, over
        // a faint step of the same color.
        static Grid Meter(double share, bool warn, double from, Thickness margin, bool full = false)
        {
            Color ink = full ? Ui.UsageFull : warn ? Ui.ContextFull : Colors.White;
            double shown = Math.Max(share, 0.02);
            var bar = new Grid { Height = 4, Margin = margin, VerticalAlignment = VerticalAlignment.Center };
            bar.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(shown, GridUnitType.Star) });
            bar.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(Math.Max(1 - share, 0), GridUnitType.Star) });
            var track = new Border { CornerRadius = new CornerRadius(2), Background = Ui.Alpha(ink, 0.18) };
            Grid.SetColumnSpan(track, 2);
            bar.Children.Add(track);
            var fill = new Border { CornerRadius = new CornerRadius(2), Background = Ui.Alpha(ink, warn ? 1 : 0.82) };
            bar.Children.Add(fill);
            // It glides from where the bar in this place stood before (another session's figure,
            // or nothing when the card has just come up) to where it stands now.
            if (!Ui.Motionless && from >= 0 && Math.Abs(from - share) > 0.005)
            {
                var stretch = new ScaleTransform(1, 1);
                fill.RenderTransformOrigin = new Point(0, 0.5);
                fill.RenderTransform = stretch;
                stretch.BeginAnimation(ScaleTransform.ScaleXProperty, new DoubleAnimation(from / shown, 1, TimeSpan.FromSeconds(GlideTakes)) { EasingFunction = new CubicEase { EasingMode = EasingMode.EaseOut } });
            }
            return bar;
        }

        // One figure of a session: its name, the figure, and a thin bar if it is a share of a
        // whole (the bar's own color when it is nearly the whole, over a faint step of the same).
        static UIElement Tile(string name, string figure, double share, bool warn, double from)
        {
            var tile = new StackPanel { Margin = new Thickness(0, 0, 12, 0) };
            tile.Children.Add(new TextBlock { Text = name, FontSize = 10.5, Foreground = Ui.Faint, TextTrimming = TextTrimming.CharacterEllipsis });
            var number = new TextBlock { FontSize = 16, FontWeight = FontWeights.SemiBold, Margin = new Thickness(0, 1, 0, 0) };
            int of = figure.IndexOf('/');
            if (figure.Length == 0) number.Inlines.Add(new Run("\u2013") { Foreground = Ui.Paint("#50FFFFFF"), FontWeight = FontWeights.Normal });  // not known
            else if (of > 0)  // "3/5": the part that is done stands out
            {
                number.Inlines.Add(new Run(figure.Substring(0, of)) { Foreground = Brushes.White });
                number.Inlines.Add(new Run(figure.Substring(of)) { Foreground = Ui.Faint, FontWeight = FontWeights.Normal });
            }
            else number.Inlines.Add(new Run(figure) { Foreground = warn ? Ui.Alpha(Ui.ContextFull, 1) : Brushes.White });
            tile.Children.Add(number);
            // share -2: bars are off, so no room is kept for one either
            if (share > -2) tile.Children.Add(share >= 0 ? (UIElement)Meter(share, warn, from, new Thickness(0, 4, 0, 0)) : new Border { Height = 4, Margin = new Thickness(0, 4, 0, 0) });
            return tile;
        }

        // What was said lately, shown in the panel while the cursor rests on it: the lines of the
        // session under the mouse, which stays chosen while the mouse moves on to the lines
        // themselves. Before any row was touched it is the one in focus. With `history: all` it
        // is every session's lines.
        void BuildHistory()
        {
            historyLines.Children.Clear();
            string of = null;
            if (!historyAll)
            {
                foreach (Row row in order) if (row.Name == historyOf) of = row.Name;
                if (of == null) foreach (Row row in order) if (row.Focus) of = row.Name;
                if (mode == "focus" && hot != null) of = hot.Name;  // the card's session, as in Chosen
            }
            FillHistory(historyLines, of, of != null ? 4 : 6, of == null);  // a name only where sessions are mixed
        }

        // The last lines said, newest first: of one session (`of`), or of all of them. Each
        // line has how long ago it was, a small mark for how that turn ended, the sentence (the
        // newest brightest, older ones dimmer), and at its right end what the turn used; a white
        // dot on the mark tells a line that was never heard to its end.
        void FillHistory(Panel into, string of, int most, bool named)
        {
            int n = 0;
            Grid.SetIsSharedSizeScope(into, true);
            foreach (object o in history)
            {
                var h = (Dictionary<string, object>)o;
                if (of != null && Str(h, "name") != of) continue;
                if (n >= most) break;
                var line = new Grid { Margin = new Thickness(0, 4, 0, 4) };
                // How long ago at the left, as in a log, and what the turn used at the right: one
                // figure at each end. Each as wide as its widest entry in this list, so the times
                // stand under one another and so do the tokens.
                line.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto, SharedSizeGroup = "ago" });
                line.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
                line.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
                line.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto, SharedSizeGroup = "used" });
                string said = Str(h, "ago"), used = Str(h, "tokens"), kind = Str(h, "kind");
                bool missed = h.ContainsKey("missed") && h["missed"] != null && Convert.ToBoolean(h["missed"]);
                if (said.Length > 0)
                {
                    // With the time shown, the time takes the mark's place, always green, so that
                    // each line starts with something that stands out; a line never heard to its
                    // end keeps its white dot, after the time (its room kept on every line, so the
                    // times stay lined up).
                    var ago = new StackPanel { Orientation = Orientation.Horizontal, Margin = new Thickness(0, 0, 8, 0), HorizontalAlignment = HorizontalAlignment.Right };
                    ago.Children.Add(new TextBlock { Text = said, FontSize = 12, Foreground = Ui.Alpha(Ui.Tint("done"), 1), MinWidth = AgoWidth(), TextAlignment = TextAlignment.Right });
                    ago.Children.Add(new Border { Width = 4, Height = 4, CornerRadius = new CornerRadius(2), Background = missed ? Brushes.White : Brushes.Transparent, Margin = new Thickness(2, 3, 0, 0), VerticalAlignment = VerticalAlignment.Top });
                    line.Children.Add(ago);
                }
                else
                {
                    var mark = new EndMark(kind, missed);
                    Grid.SetColumn(mark, 1);
                    line.Children.Add(mark);
                }
                var words = new TextBlock { TextWrapping = TextWrapping.Wrap, FontSize = 12, MaxHeight = 34, TextTrimming = TextTrimming.CharacterEllipsis };
                if (named) words.Inlines.Add(new Run(Str(h, "name") + "  ") { FontWeight = FontWeights.SemiBold, Foreground = Ui.Named(Str(h, "color")) });
                words.Inlines.Add(new Run(Str(h, "text")) { Foreground = Ui.Alpha(Colors.White, n == 0 ? 0.94 : n == 1 ? 0.76 : n == 2 ? 0.64 : 0.55) });
                Grid.SetColumn(words, 2);
                line.Children.Add(words);
                var spent = new TextBlock { Text = used, FontSize = 12, Foreground = Ui.Faint, Margin = new Thickness(used.Length > 0 ? 10 : 0, 0, 0, 0), HorizontalAlignment = HorizontalAlignment.Right };
                Grid.SetColumn(spent, 3);
                line.Children.Add(spent);
                into.Children.Add(line);
                n++;
            }
        }

        // As wide as the widest time the history writes ("now", "59m", "23h", "99d"), so that the
        // column has one width whatever the times are and the sentences never move.
        static double agoWidth;
        static double AgoWidth()
        {
            if (agoWidth > 0) return agoWidth;
            foreach (string text in new[] { "now", "59m", "23h", "99d", "00m" })
            {
                var probe = new TextBlock { Text = text, FontSize = 12 };
                probe.Measure(new Size(double.PositiveInfinity, double.PositiveInfinity));
                agoWidth = Math.Max(agoWidth, Math.Ceiling(probe.DesiredSize.Width));
            }
            return agoWidth;
        }

        // --- the mouse ------------------------------------------------------------------------------

        // The panel comes out when the mouse reaches the bar and goes shortly after it leaves. With
        // `hover: keys` the mouse only matters while the details are out for another reason.
        // While the mouse is on the bar, the bar takes the mouse so it can be dragged; the light
        // under it grows and its row is lit. In list mode, resting longer also shows the history.
        void WatchCursor()
        {
            CursorPoint cursor;
            if (peekForced || dragging || !rail.IsVisible || !GetCursorPos(out cursor)) return;
            int[] bar = rail.Area();
            bool onBar = Within(cursor, bar, 4);
            bool inside = onBar || (panel.IsVisible && panel.Goal > 0 && (Within(cursor, panel.Area(), 4) || Within(cursor, Between(bar, panel.Area()), 0)));
            if (inside) { insideTicks++; outsideTicks = 0; } else { outsideTicks++; insideTicks = 0; }
            bool wantHover = inside ? insideTicks >= 3 || hover : hover && outsideTicks < 9;  // 0.1 s to open, 0.3 s to close
            bool wantPeek = Listed && (inside ? insideTicks >= historyTicks || peek : peek && outsideTicks < 9);
            if (!hoverOpens) wantHover = false;  // only the keys (or the list key) bring the details out
            Row under = null;
            // Nor does a light grow under a mouse that is only passing: nothing answers until the details are out.
            if (inside && rail.ActualHeight > 0 && (onBar || !Island) && (hoverOpens || IsOpen()))
            {
                // In the bar's own units, past its edge: along it, whichever way it runs. (In the
                // bar layout the rows are level with the lights, so this also works over the panel.)
                double along = AlongBar(cursor);
                foreach (Row row in order)
                {
                    double room = Island ? Row.High : row.Light.Height;
                    if (along >= 0 && along < room) under = row;
                    along -= room;
                }
            }
            // Selected Session shows one row, so the panel's rows are not level with the lights:
            // over the panel the mouse stays on the session the card shows.
            if (inside && !onBar && mode == "focus" && (hoverOpens || IsOpen())) under = hot != null ? hot : Chosen();
            bool sorting = onBar && CanReorder();
            bool wantCatch = (moving || (onBar && (dragKeys.Length == 0 || Held(dragKeys) || sorting))) && Ui.Now > passUntil;
            if (wantCatch != catching) { catching = wantCatch; rail.CatchMouse(catching); }
            bool panelWant = panelDrag && Listed && panel.IsVisible && panel.Goal > 0 && Within(cursor, panel.Area(), 0) && Ui.Now > passUntil;
            if (panelWant != panelCatching) { panelCatching = panelWant; panel.CatchMouse(panelWant); }
            Edge();
            // The cursor says what a drag would do: arrows along the bar = put this light elsewhere,
            // the move cross = the bar is held only because its keys are. A bar that can always be
            // dragged keeps the plain arrow (the author did not like a move cursor at every pass).
            Cursor wanted = sorting && LightAt(cursor) != null ? (Island ? Cursors.SizeWE : Cursors.SizeNS)
                          : dragKeys.Length > 0 ? Cursors.SizeAll : Cursors.Arrow;
            if (rail.Cursor != wanted) rail.Cursor = wanted;
            if (under != hot)
            {
                hot = under;
                Run(true);
                if (mode == "focus") { if (IsOpen()) Render(); }  // the card follows the mouse and comes back after it
                else if (hot != null && hot.Name != historyOf) { historyOf = hot.Name; if (IsOpen()) Render(); }  // its figures, and in list mode its history
            }
            if (wantHover == hover && wantPeek == peek) return;
            hover = wantHover;
            peek = wantPeek;
            Render();
        }

        // --- the wheel ------------------------------------------------------------------------------

        // Ctrl+Alt and the mouse wheel move the focus from one session to the next, wherever
        // the mouse is. Windows only tells a program about the wheel through a mouse hook, and a
        // hook sits in the path of every mouse movement, so it is put in only while those keys
        // are down and there is more than one session to choose from.
        void WatchWheelKeys()
        {
            bool held = wheelKeys.Length > 0 && rail.IsVisible && Held(wheelKeys);
            // Holding those keys by themselves also brings the panel out. Not at once, so a quick
            // hotkey does not make it flicker, and not during push-to-talk, which has its bubble.
            if (!held) heldSince = 0;
            else if (heldSince == 0) heldSince = Ui.Now;
            bool open = held && talkState.Length == 0 && Ui.Now - heldSince >= 0.2;
            if (open != keysOpen) { keysOpen = open; Render(); }
            bool want = held && order.Count > 1;
            if (want && wheelHook == IntPtr.Zero) wheelHook = SetWindowsHookEx(WH_MOUSE_LL, wheelProc, GetModuleHandle(null), 0);
            else if (!want && wheelHook != IntPtr.Zero) { UnhookWindowsHookEx(wheelHook); wheelHook = IntPtr.Zero; wheelTurned = 0; }
        }

        bool Held(int[] keys)
        {
            foreach (int key in keys) if (!Pressed(key)) return false;
            // AltGr, used to type letters on many keyboards, reports itself as Ctrl+Alt: leave it alone.
            return (GetAsyncKeyState(VK_RMENU) & 0x8000) == 0;
        }

        // Called by Windows for every mouse event while the hook is in. The wheel is taken (the
        // app under the mouse does not scroll or zoom); everything else is passed on untouched.
        IntPtr OnMouse(int code, IntPtr wParam, IntPtr lParam)
        {
            if (code < 0 || wParam.ToInt32() != WM_MOUSEWHEEL || !Held(wheelKeys)) return CallNextHookEx(wheelHook, code, wParam, lParam);
            var data = (MouseHookData)Marshal.PtrToStructure(lParam, typeof(MouseHookData));
            int turned = (short)(data.Data >> 16);
            rail.Dispatcher.BeginInvoke(new Action(delegate { Wheel(turned); }));
            return new IntPtr(1);
        }

        // --- the held talk key ----------------------------------------------------------------------

        // A hotkey keeps a key from other programs only in part. Its press is kept, but over a
        // long hold a finger comes off Ctrl or Alt and the key then repeats into whatever has the
        // keyboard, and its release always gets through: Space paused the video the author was
        // watching, first while holding, and after that was mended, on letting go (a browser
        // acts on the release alone). So a keyboard hook takes the whole hold, press, repeats
        // and release, and the program in front never learns the key was touched.
        //
        // The release can only be kept if the press was (measured: Windows goes on thinking a
        // key is down when its release is kept from it, and never thinks it down when the press
        // was). The hook must therefore be in before the talk key goes down: it is put in as
        // soon as the hotkey's other keys (Ctrl, Alt) are down and stays for the hold. A talk
        // key pressed in the same instant as those keys still arrives as a plain hotkey; that
        // hold is handled as before, its repeats kept and its release passed on.
        // `keep_talk_key: always` keeps the hook in all the time, for a talk key without Ctrl
        // or Alt; `off` never uses it.
        void KeepKey(bool keep)
        {
            if (keep && keyHook == IntPtr.Zero) keyHook = SetWindowsHookEx(WH_KEYBOARD_LL, keyProc, GetModuleHandle(null), 0);
            else if (!keep && keyHook != IntPtr.Zero) { UnhookWindowsHookEx(keyHook); keyHook = IntPtr.Zero; }
        }

        void WatchTalkKeys()
        {
            // Talking is over and nothing has shown those keys to be held still: take Windows' word again.
            // Not while words that just went out can still be taken back: with the keys never let
            // go, Windows takes them for up, and Backspace would be a plain one for the program
            // in front. The hub's steps say how long that is; a quarter of a minute at most.
            bool unsent = (talkState == "transcribing" || talkState == "ready" || talkState == "aside" || talkState == "sent" || talkState == "queued")
                && Ui.Now < talkUntil && Ui.Now < maskedUntil + 12;
            if (!holding && masked.Count > 0 && Ui.Now > maskedUntil && !unsent) masked.Clear();
            // In from the first of the hotkey's other keys (Ctrl, say), not once all are down: with
            // all of them, a talk key pressed within one look (30 ms) of the last came as a plain
            // hotkey, and its release reached the program in front (a video paused).
            bool ahead = talkKey != 0 && (keepTalk == "always" || (keepTalk == "held" && talkMods != 0 && AnyMod(talkMods)));
            // Shared keys keep the hook in for as long as there are any: a press that came before
            // the hook would go to the other program alone.
            KeepKey((keepTalk != "off" && (holding || ahead || masked.Count > 0)) || shared.Count > 0 || ctrlAltKeys);
            // Both keys up: AltGr has been let go (Windows' own Left Ctrl comes up with it).
            if (altGr && !Down(VK_RMENU) && !Down(VK_LCONTROL)) { altGr = false; RegisterHotkeys(); }
            // Should the release ever get past us, the repeats stopping says the key is up.
            if (holding && taken && repeated && Ui.Now - lastRepeat > 1.0) EndHold();
        }

        static bool Down(int key) { return (GetAsyncKeyState(key) & 0x8000) != 0; }

        // Is the key down, counting the ones we have hidden from Windows as down?
        bool Pressed(int key)
        {
            if (Down(key)) return true;
            if (key == VK_CONTROL) return masked.Contains(VK_LCONTROL) || masked.Contains(VK_RCONTROL);
            if (key == VK_MENU) return masked.Contains(VK_LMENU);
            if (key == VK_SHIFT) return masked.Contains(VK_LSHIFT) || masked.Contains(VK_RSHIFT);
            return masked.Contains(key);
        }

        // With Ctrl and Alt down, a click is a Ctrl+Alt+click to the program under the mouse, and
        // the author could not pause a video while talking: the player ignores such a click. So
        // when a hold begins, Windows is told that the talk hotkey's Ctrl, Alt and Shift have come
        // up, though they are still held. Clicks and the wheel are then plain ones, and we go on
        // counting those keys as down ourselves (Pressed) until their real release reaches the
        // hook, so the cancel key, another press of the talk key and the other hotkeys still work
        // without letting go first. Windows is only ever told "up", never "down", so a mistake
        // here cannot leave a key stuck for other programs; at worst they miss a shortcut until
        // the keys are pressed again. AltGr is left alone, and so is the Windows key, whose
        // release alone opens the Start menu.
        void MaskKeys()
        {
            if (!freeKeys || !holding || keyHook == IntPtr.Zero || Down(VK_RMENU)) return;
            var keys = new List<int>();
            if ((talkMods & MOD_ALT) != 0 && Down(VK_LMENU)) keys.Add(VK_LMENU);
            if ((talkMods & MOD_CONTROL) != 0 && Down(VK_LCONTROL)) keys.Add(VK_LCONTROL);
            if ((talkMods & MOD_CONTROL) != 0 && Down(VK_RCONTROL)) keys.Add(VK_RCONTROL);
            if ((talkMods & MOD_SHIFT) != 0 && Down(VK_LSHIFT)) keys.Add(VK_LSHIFT);
            if ((talkMods & MOD_SHIFT) != 0 && Down(VK_RSHIFT)) keys.Add(VK_RSHIFT);
            if (keys.Contains(VK_LMENU)) { Press(0xE8, false); Press(0xE8, true); }  // a key no keyboard has: Alt coming up after it opens no menu
            foreach (int key in keys) { masked.Add(key); Press(key, true); }
        }

        // A key held down for another program while you talk: Discord's Push to Mute (push_to_mute).
        // Sent marked as ours, so the hook here lets it through to the other programs' hooks.
        uint heldDown;
        public void HoldKey(uint key)
        {
            if (heldDown == key) return;
            if (heldDown != 0) Press((int)heldDown, true);
            heldDown = key;
            if (key != 0) Press((int)key, false);
        }

        // Bring up the VS Code window whose title names this folder: hidden behind another program,
        // its timers run about once a minute, so a terminal asked of it starts only when it is shown.
        static void Raise(string name)
        {
            if (name.Length == 0) return;
            IntPtr found = IntPtr.Zero;
            EnumWindows(delegate(IntPtr hwnd, IntPtr unused) {
                if (!IsWindowVisible(hwnd) || !Titled(hwnd, name) || !IsCode(hwnd)) return true;
                found = hwnd;
                return false;
            }, IntPtr.Zero);
            if (found == IntPtr.Zero || found == GetForegroundWindow()) return;
            if (IsIconic(found)) ShowWindow(found, 9);  // SW_RESTORE
            if (SetForegroundWindow(found) && GetForegroundWindow() == found) return;
            // Windows lets the program that sent the last input set the foreground window: an Alt tap makes that us.
            Press(VK_MENU, false);
            Press(VK_MENU, true);
            SetForegroundWindow(found);
        }

        // VS Code's title is its parts joined by " - "; the folder's part is its name, then " [WSL: ...]"
        // when remote or " (Workspace)" for a workspace file.
        static bool Titled(IntPtr hwnd, string name)
        {
            StringBuilder text = new StringBuilder(512);
            GetWindowText(hwnd, text, text.Capacity);
            foreach (string part in text.ToString().Split(new string[] { " - " }, StringSplitOptions.None))
                if (part == name || part.StartsWith(name + " [") || part.StartsWith(name + " (")) return true;
            return false;
        }

        static bool IsCode(IntPtr hwnd)
        {
            uint pid;
            GetWindowThreadProcessId(hwnd, out pid);
            try { using (Process process = Process.GetProcessById((int)pid)) return process.ProcessName == "Code"; }
            catch (ArgumentException) { return false; }
        }

        static void Press(int key, bool up)
        {
            keybd_event((byte)key, 0, (up ? 2u : 0u) | (key == VK_RCONTROL ? 1u : 0u), new UIntPtr((ulong)Ours));
        }

        // What a hotkey does when it arrives, from Windows or from the hook.
        // The hub knows two ways to move the focus, whichever arrows were used.
        static string Plain(string name) { return name == "focus_left" ? "focus_prev" : name == "focus_right" ? "focus_next" : name; }

        void Hotkey(string name)
        {
            name = Plain(name);
            if (name == "toggle") SetMode("toggle");
            if (name == "focus_prev" || name == "focus_next") ShowChoice();
            Send("hotkey", "name", name);
        }

        // The focus is being moved by hand: the panel comes out for a moment so the choice can be seen.
        void ShowChoice()
        {
            wheelUntil = Ui.Now + 1.6;
            wheeling = true;
            Render();
        }

        // Are the Ctrl, Alt, Shift and Win keys of a hotkey down? With `only`, and none of the others.
        bool AnyMod(uint wanted)
        {
            return ((wanted & MOD_CONTROL) != 0 && Pressed(VK_CONTROL)) || ((wanted & MOD_ALT) != 0 && Pressed(VK_MENU))
                || ((wanted & MOD_SHIFT) != 0 && Pressed(VK_SHIFT)) || ((wanted & MOD_WIN) != 0 && (Down(VK_LWIN) || Down(VK_RWIN)));
        }

        bool Mods(uint wanted, bool only)
        {
            bool[] down = { Pressed(VK_CONTROL), Pressed(VK_MENU), Pressed(VK_SHIFT), Down(VK_LWIN) || Down(VK_RWIN) };
            uint[] flags = { MOD_CONTROL, MOD_ALT, MOD_SHIFT, MOD_WIN };
            for (int i = 0; i < 4; i++)
            {
                bool want = (wanted & flags[i]) != 0;
                if (want && !down[i]) return false;
                if (only && !want && down[i]) return false;
            }
            return true;
        }

        void EndHold()
        {
            if (!holding) return;
            holding = taken = false;
            holdTimer.Stop();
            maskedUntil = Ui.Now + MaskGrace;
            Send("hotkey", "name", "talk_end");
        }

        // Called by Windows for every key event while the hook is in. The key code is the first
        // number of what lParam points to.
        IntPtr OnKey(int code, IntPtr wParam, IntPtr lParam)
        {
            if (code < 0) return CallNextHookEx(keyHook, code, wParam, lParam);
            if (Marshal.ReadIntPtr(lParam, 16).ToInt64() == Ours) return CallNextHookEx(keyHook, code, wParam, lParam);  // sent by ourselves
            uint key = (uint)Marshal.ReadInt32(lParam);
            int message = wParam.ToInt32();
            bool down = message == WM_KEYDOWN || message == WM_SYSKEYDOWN;
            // Given back here and not later: the key typed with AltGr comes next.
            if (down && key == VK_LCONTROL && (uint)Marshal.ReadInt32(lParam, 4) == AltGrCtrl && !altGr) { altGr = true; RegisterHotkeys(); }
            if (masked.Remove((int)key))  // really let go, or pressed anew: from here on Windows is right about this key again
                return CallNextHookEx(keyHook, code, wParam, lParam);
            // A keyboard repeats only the key pressed last. Once another key goes down during a
            // hold, the talk key stops repeating though it is still held, so its repeats can no
            // longer tell us anything (an arrow pressed to move the focus ended the recording
            // a second later). From then on only its release ends the hold.
            if (holding && down && key != heldKey) repeated = false;
            if (down && masked.Count > 0)  // Windows no longer sees our hotkeys' Ctrl and Alt, so they are matched here
                foreach (KeyValuePair<string, uint[]> claim in claims)
                    if (claim.Key != "talk" && claim.Value[0] == key && Mods(claim.Value[1], true))
                    {
                        string name = claim.Key;
                        maskedUntil = Ui.Now + MaskGrace;
                        rail.Dispatcher.BeginInvoke(new Action(delegate { Hotkey(name); }));
                        return new IntPtr(1);
                    }
            if (holding && key == heldKey)
            {
                if (down) { repeated = true; lastRepeat = Ui.Now; return new IntPtr(1); }  // the held key repeating
                if (!taken) return CallNextHookEx(keyHook, code, wParam, lParam);  // Windows saw this press, so it gets the release
                rail.Dispatcher.BeginInvoke(new Action(EndHold));
                return new IntPtr(1);
            }
            if (shared.Count > 0)  // a key another program reserved first: act on it, and pass it on to that program
            {
                bool up = message == WM_KEYUP || message == WM_SYSKEYUP;
                if (up) sharedDown.Remove(key);
                else if (down && !sharedDown.Contains(key))
                    foreach (KeyValuePair<string, uint[]> claim in shared)
                        if (claim.Value[0] == key && Mods(claim.Value[1], true))
                        {
                            string name = claim.Key;
                            sharedDown.Add(key);
                            rail.Dispatcher.BeginInvoke(new Action(delegate { Hotkey(name); }));
                            break;
                        }
            }
            if (!holding && down && talkKey != 0 && key == talkKey && keepTalk != "off" && Mods(talkMods, true))
            {
                holding = taken = true;  // the hotkey, taken before Windows sees the key at all
                heldKey = key;
                repeated = false;
                rail.Dispatcher.BeginInvoke(new Action(delegate { Send("hotkey", "name", "talk"); MaskKeys(); }));
                return new IntPtr(1);
            }
            return CallNextHookEx(keyHook, code, wParam, lParam);
        }

        // One notch up is the session above, one notch down the session below. The panel comes
        // out for a moment so the choice can be seen.
        void Wheel(int turned)
        {
            if (order.Count < 2) return;
            wheelTurned += turned;
            while (Math.Abs(wheelTurned) >= 120)  // smooth wheels send a notch in small parts
            {
                Send("hotkey", "name", wheelTurned > 0 ? "focus_prev" : "focus_next");
                wheelTurned -= 120 * Math.Sign(wheelTurned);
            }
            wheelUntil = Ui.Now + 1.6;
            wheeling = true;
            Render();
        }

        // "Ctrl+Alt" -> the keys to watch. Empty turns the wheel off.
        static int[] Keys(string combo)
        {
            var keys = new List<int>();
            foreach (string raw in combo.Split('+'))
                switch (raw.Trim().ToLowerInvariant())
                {
                    case "ctrl": case "control": keys.Add(VK_CONTROL); break;
                    case "alt": keys.Add(VK_MENU); break;
                    case "shift": keys.Add(VK_SHIFT); break;
                    case "win": keys.Add(VK_LWIN); break;
                }
            return keys.ToArray();
        }

        static bool Within(CursorPoint p, int[] area, int slack)
        {
            return p.X >= area[0] - slack && p.X <= area[0] + area[2] + slack && p.Y >= area[1] - slack && p.Y <= area[1] + area[3] + slack;
        }

        // The strip between two pieces that sit side by side, so the mouse can cross it.
        static int[] Between(int[] a, int[] b)
        {
            int left = Math.Min(a[0] + a[2], b[0] + b[2]), right = Math.Max(a[0], b[0]);
            int top = Math.Min(a[1], b[1]), bottom = Math.Max(a[1] + a[3], b[1] + b[3]);
            return new[] { left, top, Math.Max(0, right - left), bottom - top };
        }

        // The left button went down on the bar: from now on it follows the mouse, frame by frame,
        // until the button comes up. The panel and bubble fold away while it travels. `at` is
        // where on the bar the button went down, as the press itself reported it; asking where
        // the cursor is now is not the same: by the time the press is handled the mouse has moved
        // on, and the bar then followed the cursor from beside it.
        void BeginDrag(Point at)
        {
            if (dragging) return;
            grabbedAt = rail.Area();
            Point held = HwndSource.FromHwnd(hwnd).CompositionTarget.TransformToDevice.Transform(at);
            grabX = (int)Math.Round(held.X);
            grabY = (int)Math.Round(held.Y);
            dragging = true;
            Edge();
            Run(true);  // the drag is followed frame by frame; with nothing else moving the frames had stopped
        }

        // The bar itself goes with the mouse: the panel and the bubble fold away while it travels.
        // Not while a light is being put elsewhere: with the details kept out, the panel folding
        // and coming back at every drop made the whole overlay look as if it had moved.
        void FoldForDrag()
        {
            hover = peek = false;
            Render();
            panel.Step(0, true);
            bubble.Step(0, true);
        }

        bool BarHeld { get { return dragging && !undecided && lifted == null; } }

        // A press on the kept-out details: the same as one on the bar, held where the bar is
        // from the cursor, except that it never puts a light elsewhere and the panel stays out.
        // Where it was pressed comes from the press, as for the bar (see BeginDrag).
        void PressPanel(Point at)
        {
            var source = PresentationSource.FromVisual(panel) as HwndSource;
            if (dragging || source == null) return;
            Point held = source.CompositionTarget.TransformToDevice.Transform(at);
            int[] box = panel.Area();
            grabbedAt = rail.Area();
            grabX = box[0] + (int)Math.Round(held.X) - grabbedAt[0];
            grabY = box[1] + (int)Math.Round(held.Y) - grabbedAt[1];
            dragging = panelHeld = undecided = true;
            Edge();
            // Without this a press on a still overlay was never followed: the drag was left
            // half begun, and every press after it was ignored.
            Run(true);
        }

        // Up while the voice is off and the bar is on screen; away while the bar travels, and
        // back in its place when it is dropped.
        void ShowMuteChip()
        {
            bool want = muted && mutedMark && rail.IsVisible && !BarHeld && !moving;
            if (want && !muteChip.IsVisible) { muteChip.Show(); PlaceSides(); }
            else if (!want && muteChip.IsVisible) muteChip.Hide();
        }

        void DragStep()
        {
            CursorPoint cursor;
            if (!GetCursorPos(out cursor)) return;
            int button = GetSystemMetrics(SM_SWAPBUTTON) != 0 ? VK_RBUTTON : VK_LBUTTON;
            if ((GetAsyncKeyState(button) & 0x8000) == 0) { EndDrag(); return; }
            if (undecided) Decide(cursor);
            if (undecided) return;
            if (lifted != null) { ReorderKeyed(); LiftStep(cursor); return; }
            Point to = HwndSource.FromHwnd(hwnd).CompositionTarget.TransformFromDevice.Transform(new Point(cursor.X - grabX, cursor.Y - grabY));
            rail.Left = to.X;
            rail.Top = to.Y;
            if (panelHeld) PlaceSides();
        }

        // Dropped. If it did not really move, the press was a plain click, and that goes to
        // whatever is underneath the bar.
        void EndDrag()
        {
            dragging = false;
            panelHeld = false;
            undecided = false;  // let go before it moved: the bar is where it was, so it was a click
            if (lifted != null) { EndLift(); return; }
            int[] now = rail.Area();
            if (Math.Abs(now[0] - grabbedAt[0]) + Math.Abs(now[1] - grabbedAt[1]) > 3)
            {
                ReportMoved();
                if (moving) { moveTimer.Stop(); moveTimer.Interval = TimeSpan.FromSeconds(2); moveTimer.Start(); }
            }
            else if (!moving) PassClick();
            insideTicks = outsideTicks = 0;
            Edge();
            Render();
            Place();
        }

        // A press that moved nothing was a plain click: it goes to whatever is underneath the bar.
        void PassClick()
        {
            passUntil = Ui.Now + 0.4;
            catching = panelCatching = false;
            rail.CatchMouse(false);
            panel.CatchMouse(false);
            mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, UIntPtr.Zero);
            mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, UIntPtr.Zero);
        }

        // --- putting sessions in another order --------------------------------------------------

        // With `reorder_keys` (Ctrl+Alt) held, a light dragged along the bar goes to another place
        // in it, and the others make room as it passes them; anywhere else a drag moves the bar.
        bool CanReorder()
        {
            return reorderKeys.Length > 0 && order.Count > 1 && !moving && Held(reorderKeys);
        }

        // How far along the bar a point on the screen is, in the bar's own units, from its first light.
        double AlongBar(CursorPoint at)
        {
            int[] bar = rail.Area();
            return (Island ? (at.X - bar[0]) * rail.ActualWidth / Math.Max(1, bar[2])
                           : (at.Y - bar[1]) * rail.ActualHeight / Math.Max(1, bar[3])) / zoom - 4;
        }

        double Room(Row row) { return Island ? Row.High : row.Light.Height; }

        Row LightAt(CursorPoint at)
        {
            double along = AlongBar(at);
            foreach (Row row in order)
            {
                if (along >= 0 && along < Room(row)) return row;
                along -= Room(row);
            }
            return null;
        }

        // A press on the bar. What it does is decided once the mouse starts to move, not at the
        // press: Windows reported Ctrl and Alt still up at presses the author made with them, as
        // the press can come a moment before the keys, and those presses moved the whole overlay.
        void Press(Point at)
        {
            if (dragging) return;
            BeginDrag(at);
            if (!dragging) return;
            undecided = true;
            pressAlong = (Island ? at.X : at.Y) / zoom - 4;
        }

        bool ReorderKeyed()
        {
            if (reorderKeys.Length == 0 || order.Count < 2 || moving) return false;
            foreach (int key in reorderKeys) if (Pressed(key)) { reorderHeldAt = Ui.Now; return true; }
            return Ui.Now - reorderHeldAt < 0.4;  // let go a moment ago
        }

        // Until the mouse has moved a few pixels nothing moves. Any of the keys by then, or a
        // moment before: the light nearest the press is taken (also from the bar's rim or between
        // two lights); none: the bar goes with the mouse from where it was taken hold of.
        void Decide(CursorPoint cursor)
        {
            if (!panelHeld && ReorderKeyed())
            {
                undecided = false;
                double start = 0;
                Row row = order[order.Count - 1];
                foreach (Row r in order)
                {
                    if (pressAlong < start + Room(r)) { row = r; break; }
                    start += Room(r);
                }
                lifted = row;
                liftGrab = pressAlong;
                Panel.SetZIndex(row.Light, 1);
                Panel.SetZIndex(row.Text, 1);
                hot = null;  // nor does it keep the size a light has under the mouse
                return;
            }
            int[] bar = rail.Area();
            double dx = cursor.X - (bar[0] + grabX), dy = cursor.Y - (bar[1] + grabY);
            if (dx * dx + dy * dy < 36) return;  // 6 px
            undecided = false;
            if (!panelHeld) FoldForDrag();
            Edge();
            Send("note", "message", (panelHeld ? "overlay moved by its details" : "bar moved by the mouse") + ": ctrl " + (Down(VK_CONTROL) ? "down" : "up") + ", alt "
                 + (Down(VK_MENU) ? "down" : "up") + ", " + order.Count + " sessions");
        }

        // Where the light held would go if let go now: its middle, past how many others' middles.
        int LiftTarget(double moved)
        {
            int from = order.IndexOf(lifted);
            double start = 0;
            for (int i = 0; i < from; i++) start += Room(order[i]);
            double middle = start + Room(lifted) / 2 + moved, at = 0;
            int target = 0;
            foreach (Row row in order)
            {
                if (row == lifted) continue;
                if (at + Room(row) / 2 < middle) target++;
                at += Room(row);
            }
            return target;
        }

        void LiftStep(CursorPoint cursor)
        {
            int from = order.IndexOf(lifted);
            if (from < 0)  // that session ended meanwhile
            {
                foreach (Row r in order) { r.Shift.X = r.Shift.Y = r.TextShift.Y = 0; }
                lifted = null;
                dragging = false;
                Render();
                return;
            }
            double length = 0;
            foreach (Row row in order) length += Room(row);
            double start = 0;
            for (int i = 0; i < from; i++) start += Room(order[i]);
            double moved = Math.Max(-start, Math.Min(length - start - Room(lifted), AlongBar(cursor) - liftGrab));
            int target = LiftTarget(moved);
            double ease = still ? 1 : 0.35;
            for (int i = 0; i < order.Count; i++)
            {
                Row row = order[i];
                double goal = row == lifted ? moved
                            : i > from && i <= target ? -Room(lifted)
                            : i < from && i >= target ? Room(lifted) : 0;
                double now = Island ? row.Shift.X : row.Shift.Y;
                double next = row == lifted ? goal : now + (goal - now) * ease;
                if (Island) row.Shift.X = next; else row.Shift.Y = row.TextShift.Y = next;
            }
        }

        // Let go: the lights take their new places for good, and the hub is told the new order,
        // which it keeps. Hardly moved at all, it was a click, which goes to what is underneath.
        void EndLift()
        {
            Row row = lifted;
            double moved = Island ? row.Shift.X : row.Shift.Y;
            int from = order.IndexOf(row), target = from < 0 ? -1 : LiftTarget(moved);  // needs `lifted`
            lifted = null;
            foreach (Row r in order) { r.Shift.X = r.Shift.Y = r.TextShift.Y = 0; }
            Panel.SetZIndex(row.Light, 0);
            Panel.SetZIndex(row.Text, 0);
            if (from >= 0 && target != from)
            {
                order.RemoveAt(from);
                order.Insert(target, row);
                rowsPanel.Children.Clear();
                lights.Children.Clear();
                foreach (Row r in order) { rowsPanel.Children.Add(r.Text); lights.Children.Add(r.Light); }
                var names = new List<object>();
                foreach (Row r in order) names.Add(r.Name);
                Send("reorder", "names", names);
            }
            else if (Math.Abs(moved) < 3) PassClick();
            insideTicks = outsideTicks = 0;
            Edge();
            Render();
            Place();
        }

        // The bar's edge shows what the mouse can do: brighter when it can be grabbed, amber while held.
        void Edge()
        {
            bool keyed = catching && ((dragKeys.Length > 0 && Held(dragKeys)) || CanReorder());  // grabbable only because keys are held
            rail.Panel.BorderBrush = BarHeld || moving ? Ui.AmberEdge : keyed ? Ui.BrightEdge : Ui.GlassEdge;
        }

        // "sidetone overlay move": the same dragging, announced, for when the bar is hard to find.
        void BeginMove()
        {
            moving = true;
            catching = true;
            rail.CatchMouse(true);
            Edge();
            bannerTimer.Stop();
            StopSpin();
            hasBanner = true;
            bannerTitle.Inlines.Clear();
            bannerTitle.Inlines.Add(new Run("Drag it to where you want it") { FontWeight = FontWeights.SemiBold });
            bannerHint.Text = dragKeys.Length == 0 ? "Any monitor. Later, just grab it with the mouse"
                                                   : "Any monitor. Later, hold " + dragKeysName + " to drag it";
            bannerHint.Visibility = Visibility.Visible;
            moveTimer.Stop(); moveTimer.Interval = TimeSpan.FromSeconds(15); moveTimer.Start();
            Render();
        }

        void EndMove()
        {
            moveTimer.Stop();
            moving = false;
            hasBanner = false;
            Edge();
            Render();
            Place();
        }

        // Where the bar was dropped, as "which monitor, which corner, how far from it", so it keeps
        // its place when its size changes.
        void ReportMoved()
        {
            int[] area = rail.Area();
            var centre = new System.Drawing.Point(area[0] + area[2] / 2, area[1] + area[3] / 2);
            System.Windows.Forms.Screen screen = System.Windows.Forms.Screen.FromPoint(centre);
            monitor = 0;
            int n = 0;
            foreach (System.Windows.Forms.Screen other in System.Windows.Forms.Screen.AllScreens)
            {
                if (other.Primary) continue;
                n++;
                if (other.DeviceName == screen.DeviceName) monitor = n;
            }
            Rect work = WorkArea();
            if (Island)
            {
                // Where its middle is across the screen, and how far down. Near the middle it snaps to it.
                islandX = Ui.Clamp((rail.Left + rail.ActualWidth / 2 - work.Left) / Math.Max(1, work.Width));
                if (Math.Abs(islandX - 0.5) < 0.02) islandX = 0.5;
                islandY = Math.Max(0, rail.Top - work.Top);
                Write(new Dictionary<string, object> {
                    { "type", "moved" }, { "monitor", monitor }, { "island_x", Math.Round(islandX, 3) }, { "island_y", Math.Round(islandY) },
                });
                return;
            }
            string was = corner;
            double left = rail.Left, top = rail.Top, wide = rail.ActualWidth, tall = rail.ActualHeight;
            bool right = left + wide / 2 > work.Left + work.Width / 2, bottom = top + tall / 2 > work.Top + work.Height / 2;
            corner = (bottom ? "bottom" : "top") + "-" + (right ? "right" : "left");
            offsetX = Math.Max(0, right ? work.Right - (left + wide) : left - work.Left);
            offsetY = Math.Max(0, bottom ? work.Bottom - (top + tall) : top - work.Top);
            if (was != corner) { ForgetRows(); Stack(); }  // the panel changes sides, or its order
            Write(new Dictionary<string, object> {
                { "type", "moved" }, { "monitor", monitor }, { "corner", corner },
                { "offset_x", Math.Round(offsetX) }, { "offset_y", Math.Round(offsetY) },
            });
        }

        // The chosen monitor's usable area, in the units WPF positions windows in.
        Rect WorkArea()
        {
            System.Windows.Forms.Screen screen = System.Windows.Forms.Screen.PrimaryScreen;
            int n = 0;
            foreach (System.Windows.Forms.Screen other in System.Windows.Forms.Screen.AllScreens)
            {
                if (other.Primary) continue;
                n++;
                if (n == monitor) screen = other;
            }
            System.Drawing.Rectangle area = screen.WorkingArea;
            Matrix fromDevice = HwndSource.FromHwnd(hwnd).CompositionTarget.TransformFromDevice;
            return new Rect(fromDevice.Transform(new Point(area.Left, area.Top)), fromDevice.Transform(new Point(area.Right, area.Bottom)));
        }

        // --- what the hub says ----------------------------------------------------------------------

        // A line about one session, shown for a few seconds (and for as long as it is being
        // spoken): in its row when the panel is out, in the bubble otherwise.
        void Flash(Dictionary<string, object> msg)
        {
            string name = Str(msg, "name"), text = Str(msg, "text");
            double until = Ui.Now + Num(msg, "seconds", 4);
            flashes[name] = new KeyValuePair<string, double>(text, until);
            Row row;
            if (rows.TryGetValue(name, out row)) { row.FlashText = text; row.FlashUntil = until; row.Refresh(); }
            Render();
        }

        void AddWave(Dictionary<string, object> msg) { AddLevels(WaveOf(Str(msg, "name")), msg); }

        void AddLevels(Wave wave, Dictionary<string, object> msg)
        {
            if (!msg.ContainsKey("levels")) return;
            var raw = (object[])msg["levels"];
            var levels = new double[raw.Length];
            for (int i = 0; i < raw.Length; i++) levels[i] = Convert.ToDouble(raw[i], CultureInfo.InvariantCulture);
            wave.Add(Ui.Now + Num(msg, "delay", 0), Math.Max(0.005, Num(msg, "step", 0.04)), levels);
            Run(true);
        }

        // Push-to-talk, step by step: listening (with your voice as a wave), transcribing, ready
        // (waiting for a go-ahead), aside (a side question being answered), sent, failed (text
        // says why), focus (a tap moved the focus).
        // It shows on the session it is about, and moves with the focus.
        void Talk(Dictionary<string, object> msg)
        {
            string state = Str(msg, "state");
            if (state == "listening" && talkState != "listening") mic.Clear();
            talkState = state;
            talkName = Str(msg, "name");
            talkText = Str(msg, "text");
            talkHint = Str(msg, "hint");
            talkQuiet = msg.ContainsKey("quiet") && Convert.ToBoolean(msg["quiet"]);
            double seconds = Num(msg, "seconds", 0);
            talkUntil = seconds > 0 ? Ui.Now + seconds : double.MaxValue;
            Render();
        }

        // The sign for each step.
        string TalkKind()
        {
            switch (talkState)
            {
                case "listening": return "mic";
                case "transcribing": case "ready": case "aside": return "dots";
                case "sent": return "sent";
                case "queued": return Ui.WaitingMark == "clock" ? "wait" : "";  // else the number on the light says it
                case "failed": return "failed";
                case "stopped": return "stop";
                default: return "";
            }
        }

        // The words under the session's name for each step.
        string TalkWords()
        {
            switch (talkState)
            {
                case "listening": return "Release to send";
                case "transcribing": return "Working out what you said\u2026";
                case "ready": case "aside": return "\u201c" + talkText + "\u201d" + (talkHint.Length > 0 ? "\n" + talkHint : "");
                case "sent": return "\u201c" + talkText + "\u201d";
                case "queued": return "\u201c" + talkText + "\u201d\nIt gets this right after its current reply";
                case "focus": return "In focus";
                default: return talkText;  // failed: the text says what happened
            }
        }

        // How those words are written: your own words are white, and the overlay's words about
        // the step (what to do, what it is doing, what went wrong) are in the moving ink, with
        // what to do in bold.
        Brush TalkInk()
        {
            if (talkState == "listening") return Ui.MicInk;
            return talkState == "ready" || talkState == "aside" || talkState == "sent" || talkState == "queued" ? Brushes.White : Ui.LiveInk;
        }

        // A permission prompt or question stays on screen until it is answered: the hotkeys act on it.
        static UIElement TickBox(bool on) { return new TickMark(on); }

        void ShowRequest(Dictionary<string, object> msg)
        {
            hasRequest = msg.ContainsKey("text");
            if (hasRequest)
            {
                requestTitle.Inlines.Clear();
                requestTitle.Inlines.Add(new Run("\u25B2  ") { Foreground = Ui.AmberEdge, FontFamily = Ui.Symbols });
                requestTitle.Inlines.Add(new Run(Str(msg, "name") + "  ") { FontWeight = FontWeights.SemiBold, Foreground = Ui.Named(Str(msg, "color")) });
                // Several questions in one dialog: which one this is, since the terminal goes on showing the first.
                if (Str(msg, "place").Length > 0) requestTitle.Inlines.Add(new Run("Question " + Str(msg, "place")) { Foreground = Ui.Dim });
                requestTitle.MaxHeight = Str(msg, "question").Length > 0 ? 74 : 54;  // the name's line and three more, or three in all
                if (Str(msg, "question").Length > 0)  // a question stands on a line of its own, under who asks it
                {
                    requestTitle.Inlines.Add(new LineBreak());
                    requestTitle.Inlines.Add(new Run(Str(msg, "question")) { Foreground = Brushes.White });
                }
                else requestTitle.Inlines.Add(new Run(Str(msg, "text")));
                object[] options = msg.ContainsKey("options") && msg["options"] != null ? (object[])msg["options"] : new object[0];
                // Several to tick: a box in front of each choice and no number (the keys go by
                // their order). One to pick: its number.
                object[] ticked = msg.ContainsKey("ticked") && msg["ticked"] != null ? (object[])msg["ticked"] : null;
                string detail = Str(msg, "detail");
                requestChoices.Children.Clear();
                if (options.Length > 0)  // a question: each choice in a row of its own, behind its number
                {
                    for (int i = 0; i < options.Length; i++)
                    {
                        UIElement mark;
                        double gap = 10;
                        if (ticked != null) mark = TickBox(i < ticked.Length && Convert.ToBoolean(ticked[i]));
                        else if (choiceCaps)  // the number as a key cap, like the keys below
                        {
                            mark = Cap((i + 1).ToString(CultureInfo.InvariantCulture), 0);
                            ((FrameworkElement)mark).Margin = new Thickness(0, 2, 0, 2);
                            gap = 7;
                        }
                        else mark = new TextBlock { Text = (i + 1).ToString(CultureInfo.InvariantCulture), FontWeight = FontWeights.SemiBold, Foreground = Ui.AmberEdge };
                        requestChoices.Children.Add(Choice(mark, Convert.ToString(options[i], CultureInfo.InvariantCulture), gap, ticked == null && choiceCaps ? 2 : 0));
                    }
                }
                else  // a permission prompt: the exact command or path
                {
                    requestDetail.MaxHeight = 70;  // about four lines; the terminal has the full command
                    requestDetail.Text = detail;
                    requestDetail.FontFamily = msg.ContainsKey("prose") ? requestTitle.FontFamily : requestMono;
                }
                requestDetail.Visibility = options.Length == 0 && detail.Length > 0 ? Visibility.Visible : Visibility.Collapsed;
                requestChoices.Visibility = options.Length > 0 ? Visibility.Visible : Visibility.Collapsed;
                requestKeys.Text = Str(msg, "keys");
                object[] hints = msg.ContainsKey("hints") && msg["hints"] is object[] ? (object[])msg["hints"] : new object[0];
                requestCaps.Children.Clear();
                if (hints.Length > 0) Caps(hints);
                requestKeys.Visibility = requestCaps.Children.Count > 0 ? Visibility.Collapsed : Visibility.Visible;
                requestCaps.Visibility = requestCaps.Children.Count > 0 ? Visibility.Visible : Visibility.Collapsed;
                // How many more wait: on a line of its own under the caps, always in the same
                // place (at the end of the caps it fitted for two keys and broke off for five).
                // Without caps the line of text about the keys says it.
                int more = (int)Num(msg, "more", 0);
                requestMore.Text = more + " more waiting";
                requestMore.Visibility = more > 0 && requestCaps.Children.Count > 0 ? Visibility.Visible : Visibility.Collapsed;
            }
            Render();
        }

        // The keys of a request as caps, all alike and all the same distance apart. Keys that
        // begin alike ("Ctrl+Alt+Y", "Ctrl+Alt+N") show that beginning once, then a plus, then
        // one cap for each with what it does: [Ctrl] [Alt] + [Y] allow  [N] deny. A run of
        // number keys is written out, [1] [2] [3], one cap for each choice in its order (as a
        // range, "1-3", it was not clear to someone who does not know the keys).
        void Caps(object[] hints)
        {
            var parts = new List<string[]>();  // the keys before the last, the last key, what it does, the last key of a run
            foreach (object o in hints)
            {
                var hint = o as object[];
                if (hint == null || hint.Length < 2) continue;
                string combo = Convert.ToString(hint[0], CultureInfo.InvariantCulture), does = Convert.ToString(hint[1], CultureInfo.InvariantCulture);
                string to = hint.Length > 2 ? Convert.ToString(hint[2], CultureInfo.InvariantCulture) : "";
                int cut = combo.LastIndexOf('+');
                string last = cut >= 0 ? combo.Substring(cut + 1) : combo;
                if (last.Length == 0) continue;
                parts.Add(new[] { cut >= 0 ? combo.Substring(0, cut) : "", last, does, to });
            }
            if (parts.Count == 0) return;
            bool alike = parts[0][0].Length > 0;
            foreach (string[] part in parts) alike &= part[0] == parts[0][0];
            if (alike)
            {
                foreach (string key in parts[0][0].Split('+')) requestCaps.Children.Add(Cap(key, CapGap));
                requestCaps.Children.Add(new TextBlock { Text = "+", Foreground = Ui.AmberEdge, Margin = new Thickness(1, 0, 1 + CapGap, 4), VerticalAlignment = VerticalAlignment.Center });
            }
            // Shared: a thin bracket, open at the top, round the answers, so [N] does not read as N alone.
            Panel answers = requestCaps;
            if (alike && parts.Count > 1)
            {
                answers = new WrapPanel();
                requestCaps.Children.Add(new Border { Child = answers, BorderBrush = Ui.Alpha(Ui.Amber, 0.55), BorderThickness = new Thickness(1, 0, 1, 1),
                    CornerRadius = new CornerRadius(0, 0, 5, 5), Padding = new Thickness(4, 1, 0, 0), Margin = new Thickness(0, 0, 0, CapGap), VerticalAlignment = VerticalAlignment.Center });
            }
            foreach (string[] part in parts)
            {
                if (!alike && part[0].Length > 0) foreach (string key in part[0].Split('+')) answers.Children.Add(Cap(key, CapGap));
                int first, last;
                if (part[3].Length > 0 && int.TryParse(part[1], out first) && int.TryParse(part[3], out last) && last > first && last - first < 9)
                    for (int n = first; n <= last; n++) answers.Children.Add(Cap(n.ToString(CultureInfo.InvariantCulture), CapGap));
                else answers.Children.Add(Cap(part[3].Length > 0 && part[3] != part[1] ? part[1] + "\u2013" + part[3] : part[1], CapGap));
                bool lastOne = part == parts[parts.Count - 1] && answers != requestCaps;
                answers.Children.Add(new TextBlock { Text = part[2], Foreground = Ui.AmberEdge, Margin = new Thickness(2, 0, lastOne ? 6 : 14, 4), VerticalAlignment = VerticalAlignment.Center });
            }
        }

        // One choice of a question: its mark (number, key cap or tick box) and then its words,
        // which wrap under their own first word and not under the mark. `down`: how far the
        // words sit below the top of the row, for a mark that is taller than a line of text.
        static Grid Choice(UIElement mark, string words, double gap, double down)
        {
            var row = new Grid();
            row.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
            row.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            var holder = new Border { Child = mark, VerticalAlignment = VerticalAlignment.Top, HorizontalAlignment = HorizontalAlignment.Left, Margin = new Thickness(0, 0, gap, 0) };
            var text = new TextBlock { Text = words, Foreground = Brushes.White, TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, down, 0, 0), VerticalAlignment = VerticalAlignment.Top };
            Grid.SetColumn(text, 1);
            row.Children.Add(holder);
            row.Children.Add(text);
            return row;
        }

        const double CapGap = 4;  // between one cap and the next

        // One key, drawn as a key: every cap has the same look. `gap`: the room to its right
        // (and under it, where a line of caps may wrap); 0 for one that stands in a line of text.
        static Border Cap(string key, double gap) { return Cap(key, gap, Ui.Amber); }

        static Border Cap(string key, double gap, Color ink)
        {
            return new Border {
                CornerRadius = new CornerRadius(4), BorderThickness = new Thickness(1), Padding = new Thickness(5, 0, 5, 1),
                Margin = new Thickness(0, 0, gap, gap), VerticalAlignment = VerticalAlignment.Center, MinWidth = 21,
                BorderBrush = Ui.Alpha(ink, 0.80), Background = Ui.Alpha(ink, 0.16),
                // Its own line height: a cap in a line of text would take that text's, and grow tall.
                Child = new TextBlock { Text = Ui.KeyLabel(key), FontSize = 11.5, FontWeight = FontWeights.SemiBold, Foreground = Brushes.White, HorizontalAlignment = HorizontalAlignment.Center, LineHeight = double.NaN },
            };
        }

        // A notice's hint that starts with a key ("Ctrl+Alt+Minus to confirm"): the key as caps,
        // as on a request but in grey, then the words. Any other hint stays words.
        static void HintRuns(InlineCollection into, string hint)
        {
            int space = hint.IndexOf(' ');
            string combo = space > 0 ? hint.Substring(0, space) : hint;
            if (combo.IndexOf('+') <= 0 || combo.EndsWith("+")) { into.Add(new Run(hint) { Foreground = Ui.Faint, FontSize = 11.5 }); return; }
            foreach (string key in combo.Split('+'))
            {
                Border cap = Cap(key, 0, Color.FromRgb(0xB0, 0xB6, 0xC0));
                cap.Margin = new Thickness(0, 0, 3, 0);
                into.Add(new InlineUIContainer(cap) { BaselineAlignment = BaselineAlignment.Center });
            }
            if (space > 0) into.Add(new Run(hint.Substring(space)) { Foreground = Ui.Faint, FontSize = 11.5 });
        }

        // The voice off or on, as one row: the speaker (struck out, or sounding in the blue of
        // "working"), the words, and the key beside them. The mute key's banner and the line in the
        // details while muted are this same row, so nothing moves when one gives way to the other,
        // and the speaker is the same drawing at the same size and gap both ways.
        void VoiceRow(TextBlock row, bool muted, string text, string hint)
        {
            row.Inlines.Clear();
            var speaker = new MutedSpeaker(15) { Struck = muted, Margin = new Thickness(0, 0, 7, -2) };
            if (!muted) speaker.Ink = Ui.Alpha(Ui.Tint("working"), 1);
            row.Inlines.Add(new InlineUIContainer(speaker) { BaselineAlignment = BaselineAlignment.Center });
            row.Inlines.Add(new Run(text) { Foreground = Ui.Dim });
            if (hint.Length > 0) { row.Inlines.Add(new Run("   ")); HintRuns(row.Inlines, hint); }
        }

        void StopSpin()
        {
            if (bannerSpin != null) bannerSpin.Stop();
            bannerSpin = null;
        }

        // Push-to-talk feedback: who is being recorded for, the transcript about to be sent, and so on.
        void ShowBanner(Dictionary<string, object> msg)
        {
            bannerTimer.Stop();
            StopSpin();
            hasBanner = msg.ContainsKey("text") && msg["text"] != null;
            if (hasBanner)
            {
                bannerTitle.Inlines.Clear();
                // The microphone (moving the bar), or a speaker struck out or sounding (the mute key).
                string icon = Str(msg, "icon", "");
                if (icon == "muted" || icon == "voice")
                {
                    VoiceRow(bannerTitle, icon == "muted", Str(msg, "text"), Str(msg, "hint"));
                    bannerHint.Text = "";
                }
                else if (icon == "clearing")  // asked for and not yet done
                {
                    bannerSpin = new SpinMark(14) { Margin = new Thickness(0, 0, 8, -2) };
                    bannerTitle.Inlines.Add(new InlineUIContainer(bannerSpin) { BaselineAlignment = BaselineAlignment.Center });
                    bannerTitle.Inlines.Add(new Run(Str(msg, "text")) { Foreground = Ui.Dim });
                    string wait = Str(msg, "hint");
                    if (wait.Length > 0) bannerTitle.Inlines.Add(new Run("   " + wait) { Foreground = Ui.Faint, FontSize = 11.5 });
                    bannerHint.Text = "";
                }
                else if (icon == "mode")  // the mode key could not switch: a dialog is open
                {
                    bannerTitle.Inlines.Add(new Run(Str(msg, "text")) { Foreground = Ui.Dim });
                    bannerHint.Text = "";
                }
                else if (icon == "cleared")
                {
                    bannerTitle.Inlines.Add(new Run("\uE73E") { FontFamily = new FontFamily("Segoe Fluent Icons, Segoe MDL2 Assets"), FontSize = 14,
                        Foreground = Ui.Alpha(Ui.Tint("done"), 1), BaselineAlignment = BaselineAlignment.Center });
                    bannerTitle.Inlines.Add(new Run("  " + Str(msg, "text")) { Foreground = Ui.Dim });
                    bannerHint.Text = "";
                }
                else if (icon == "clear" || icon == "end")  // the clear key asks, as the mute key's row says what it did, with a bin; the end key the same, with a power sign
                {
                    string sign = icon == "end" ? "\uE7E8" : "\uE74D";
                    FontFamily signs = new FontFamily("Segoe Fluent Icons, Segoe MDL2 Assets");
                    bannerTitle.Inlines.Add(new Run(sign) { FontFamily = signs, FontSize = 14,
                        Foreground = Ui.Alpha(Ui.Tint("working"), 1), BaselineAlignment = BaselineAlignment.Center });
                    bannerTitle.Inlines.Add(new Run("  " + Str(msg, "text")) { Foreground = Ui.Dim });
                    string confirm = Str(msg, "hint");
                    // "below": the key on a line of its own, under the words and starting where they
                    // start (the sign again, unseen, takes its room): for words too long to share
                    // the line with it ("sidetone has background work").
                    if (confirm.Length > 0 && msg.ContainsKey("below") && Convert.ToBoolean(msg["below"]))
                    {
                        bannerTitle.Inlines.Add(new LineBreak());
                        bannerTitle.Inlines.Add(new Run(sign) { FontFamily = signs, FontSize = 14, Foreground = Brushes.Transparent, BaselineAlignment = BaselineAlignment.Center });
                        bannerTitle.Inlines.Add(new Run("  "));
                        HintRuns(bannerTitle.Inlines, confirm);
                    }
                    else if (confirm.Length > 0) { bannerTitle.Inlines.Add(new Run("   ")); HintRuns(bannerTitle.Inlines, confirm); }
                    bannerHint.Text = "";
                }
                else
                {
                    bannerTitle.Inlines.Add(new Run("\uD83C\uDFA4  ") { Foreground = Ui.Alpha(Ui.Tint("working"), 1), FontFamily = Ui.Symbols });
                    bannerTitle.Inlines.Add(new Run(Str(msg, "text")) { FontWeight = FontWeights.SemiBold });
                    bannerHint.Text = Str(msg, "hint");
                }
                bannerHint.Visibility = bannerHint.Text.Length > 0 ? Visibility.Visible : Visibility.Collapsed;
                double seconds = Num(msg, "seconds", 0);
                if (seconds > 0) { bannerTimer.Interval = TimeSpan.FromSeconds(seconds); bannerTimer.Start(); }
            }
            Render();
        }

        void SetMode(string wanted)
        {
            mode = wanted == "toggle" ? (mode == "dots" ? "list" : mode == "list" ? "focus" : "dots")
                 : (wanted == "list" || wanted == "focus" ? wanted : "dots");
            Ui.OnlyFocus = mode == "focus";
            if (mode != "list") peek = false;
            Render();
            Send("mode", "mode", mode);
        }

        // The lights are solid while something is happening or the mouse is on them, a little
        // fainter at rest.
        void Fade()
        {
            bool busy = hasRequest || hasBanner || moving || hover || peek;
            foreach (Row row in order) busy = busy || row.Showing;
            double target = opaque || busy ? 1.0 : (Listed ? listOpacity : idleOpacity);
            if (target == lastFade) return;
            lastFade = target;
            lights.BeginAnimation(UIElement.OpacityProperty, new DoubleAnimation(target, TimeSpan.FromMilliseconds(220)));
        }

        // --- where things go ------------------------------------------------------------------------

        void Place()
        {
            if (dragging) return;
            Rect work = WorkArea();
            bool right = corner.EndsWith("right"), bottom = corner.StartsWith("bottom");
            if (Island)
            {
                // Its middle stays where it was put (the top middle of the screen unless dragged),
                // however many lights it holds.
                double wide = rail.ActualWidth, tall = rail.ActualHeight;
                rail.Left = Math.Max(work.Left, Math.Min(work.Right - wide, work.Left + work.Width * islandX - wide / 2));
                rail.Top = Math.Max(work.Top, Math.Min(work.Bottom - tall, work.Top + islandY));
                bool low = rail.Top + tall / 2 > work.Top + work.Height / 2;
                if (low != islandLow) { islandLow = low; Stack(); }
            }
            else
            {
                rail.Left = right ? work.Right - rail.ActualWidth - offsetX : work.Left + offsetX;
                rail.Top = bottom ? work.Bottom - rail.ActualHeight - offsetY : work.Top + offsetY;
            }
            PlaceSides();
        }

        // Bar: the panel and the bubble sit beside it, on the side with more room, the panel level
        // with the bar and the bubble level with the light of the session that is talking.
        // Island: both drop down from the middle of it. Their top left corners are set once per
        // opening and stay there while they unfold.
        void PlaceSides()
        {
            if (!rail.IsVisible) return;
            Rect work = WorkArea();
            bool right = corner.EndsWith("right"), bottom = Low;
            double width = rail.ActualWidth > 0 ? rail.ActualWidth : (Row.High + 8) * zoom, height = rail.ActualHeight;
            // The mute mark: past the end of the bar that is away from the screen's edge (under a
            // bar at the top, over one at the bottom), or at the right end of the island.
            double chip = ChipSize * zoom;
            if (Island) { muteChip.Left = rail.Left + width + ChipGap; muteChip.Top = rail.Top + (height - chip) / 2; }
            else
            {
                muteChip.Left = rail.Left + (width - chip) / 2;
                muteChip.Top = bottom ? rail.Top - ChipGap - chip : rail.Top + height + ChipGap;
            }
            if (Island)
            {
                double middle = rail.Left + width / 2;
                // Under its middle (over it in the lower half of the screen), kept on the screen.
                if (panel.Goal > 0)
                {
                    panel.Left = Math.Max(work.Left + 4, Math.Min(work.Right - panel.Width - 4, middle - panel.Width / 2));
                    panel.Top = bottom ? rail.Top - Gap - panel.Goal : rail.Top + height + Gap;
                }
                if (bubble.Goal > 0)
                {
                    bubble.Left = Math.Max(work.Left + 4, Math.Min(work.Right - bubble.Width - 4, middle - bubble.Width / 2));
                    bubble.Top = bottom ? rail.Top - Gap - bubble.Goal : rail.Top + height + Gap;
                }
                return;
            }
            if (panel.Goal > 0)
            {
                panel.Left = right ? rail.Left - panel.Width - Gap : rail.Left + width + Gap;
                double top = bottom ? rail.Top + height - panel.Goal : rail.Top;
                Row level = LevelRow();
                if (level != null)
                {
                    // Its row's top level with its light's: the card under it, or over it when the
                    // screen ends first.
                    double light = rail.Top;
                    try { light += level.Light.TransformToAncestor(rail).Transform(new Point(0, 0)).Y - order[0].Light.TransformToAncestor(rail).Transform(new Point(0, 0)).Y; }
                    catch (InvalidOperationException) { }  // its light is not on screen yet
                    // The two orders differ by a few pixels of room (`Edges`): once over the row it
                    // stays there until the other fits with those to spare, not back and forth.
                    bool up = light + panel.Goal > work.Bottom - 4 - (levelUp ? 12 : 0);
                    if (up != levelUp) { levelUp = up; Stack(); Edges(); panel.Goal = panel.Natural(); }
                    top = light;
                    if (up)
                    {
                        // Measured inside what the details hold, which is drawn at `zoom`.
                        try { top -= level.Text.TransformToAncestor(panel.Body).Transform(new Point(0, 0)).Y * zoom; }
                        catch (InvalidOperationException) { }
                    }
                }
                panel.Top = Math.Max(work.Top + 4, Math.Min(work.Bottom - panel.Goal - 4, top));
            }
            if (bubble.Goal > 0)
            {
                double level = height / 2;
                try { if (talker != null) level = talker.Light.TransformToAncestor(rail).Transform(new Point(0, talker.Light.ActualHeight / 2)).Y; }
                catch (InvalidOperationException) { }  // its light is not on screen yet
                bubble.Left = right ? rail.Left - bubble.Width - Gap : rail.Left + width + Gap;
                bubble.Top = Math.Max(work.Top + 4, Math.Min(work.Bottom - bubble.Goal - 4, rail.Top + level - bubble.Goal / 2));
            }
        }

        // --- hotkeys --------------------------------------------------------------------------------

        // Claims the global hotkeys. Keys that answer something (allow, deny, cancel, option1-4) are
        // claimed only while the hub says they can act, so those combinations stay free for other
        // programs the rest of the time; so are the keys that move the focus and the one that goes
        // to a session's terminal (jump). The others (toggle, talk, repeat, ...) are always claimed.
        void RegisterHotkeys()
        {
            foreach (int id in hotkeys.Keys) UnregisterHotKey(hwnd, id);
            hotkeys.Clear();
            hotkeyKeys.Clear();
            claims.Clear();
            shared.Clear();
            talkKey = talkMods = 0;
            ctrlAltKeys = false;
            if (typingKey) return;  // the keys pressed now are a new hotkey being chosen, not ours to act on
            // Each key keeps its own number, whichever of the others are claimed just now. Counted
            // over the claimed ones only, a press still on its way when that list changed was
            // taken for its neighbour: the clear key for the new-session key in the instant a
            // voice stopped and the cancel key before them was let go (found 2026-11-26).
            int next = 0;
            foreach (KeyValuePair<string, string> entry in wantedKeys)
            {
                next++;
                bool answers = entry.Key == "allow" || entry.Key == "deny" || entry.Key == "cancel" || entry.Key == "jump" || entry.Key == "clear" || entry.Key == "new_session" || entry.Key == "end_session" || entry.Key == "mute_session" || entry.Key == "mode_session" || entry.Key.StartsWith("option") || entry.Key.StartsWith("focus_");
                // The focus moves with the arrows that point the way the lights run: up and down
                // for the bar, left and right for the island. The other pair is left to other programs.
                bool sideways = entry.Key == "focus_left" || entry.Key == "focus_right";
                if (sideways != Island && entry.Key.StartsWith("focus_")) continue;
                if (answers && !liveKeys.Contains(Plain(entry.Key))) continue;
                string combo = entry.Value;
                if (combo.Trim().Length == 0) continue;  // an empty combo turns that hotkey off
                uint modifiers = MOD_NOREPEAT, vk = 0;
                try
                {
                    foreach (string raw in combo.Split('+'))
                    {
                        string part = raw.Trim();
                        switch (part.ToLowerInvariant())
                        {
                            case "ctrl": case "control": modifiers |= MOD_CONTROL; break;
                            case "alt": modifiers |= MOD_ALT; break;
                            case "shift": modifiers |= MOD_SHIFT; break;
                            case "win": modifiers |= MOD_WIN; break;
                            case "backspace": vk = (uint)KeyInterop.VirtualKeyFromKey(Key.Back); break;
                            case "esc": vk = (uint)KeyInterop.VirtualKeyFromKey(Key.Escape); break;
                            default: vk = (uint)KeyInterop.VirtualKeyFromKey(Ui.KeyNamed(part)); break;
                        }
                    }
                }
                catch (Exception) { vk = 0; }
                if (vk == 0) { if (complained.Add(combo)) Error("hotkey not understood: " + combo); continue; }
                if ((modifiers & (MOD_CONTROL | MOD_ALT)) == (MOD_CONTROL | MOD_ALT))
                {
                    ctrlAltKeys = true;
                    if (altGr) continue;
                }
                if (RegisterHotKey(hwnd, next, modifiers, vk))
                {
                    hotkeys[next] = entry.Key; hotkeyKeys[next] = vk;
                    claims[entry.Key] = new uint[] { vk, modifiers & ~MOD_NOREPEAT };
                    if (entry.Key == "talk") { talkKey = vk; talkMods = modifiers & ~MOD_NOREPEAT; }
                }
                else if (shareTaken && entry.Key != "talk")
                {
                    shared[entry.Key] = new uint[] { vk, modifiers & ~MOD_NOREPEAT };
                    if (complained.Add(combo)) Error("hotkey " + combo + " is already taken by another program; listening for it as well, so both act on it");
                }
                else if (complained.Add(combo)) Error("hotkey " + combo + " is already taken by another program");
            }
        }

        IntPtr WndProc(IntPtr window, int message, IntPtr wParam, IntPtr lParam, ref bool handled)
        {
            string name;
            if (message == WM_HOTKEY && hotkeys.TryGetValue(wParam.ToInt32(), out name))
            {
                if (name == "talk")
                {
                    // This press got past the hook (pressed in one go with Ctrl and Alt, or the hook
                    // is off): Windows has seen it, so its release is watched for and passed on.
                    if (holding) { handled = true; return IntPtr.Zero; }
                    heldKey = hotkeyKeys[wParam.ToInt32()];
                    holding = true; taken = false; repeated = false;
                    holdTimer.Start();
                    KeepKey(keepTalk != "off");
                    Send("hotkey", "name", name);
                    MaskKeys();
                }
                else Hotkey(name);
                handled = true;
            }
            return IntPtr.Zero;
        }

        // --- output to the hub ------------------------------------------------------------------

        // Where the pieces are on screen, so a check can take a picture of exactly those.
        void ReportBounds()
        {
            rail.UpdateLayout();
            var pieces = new List<object>();
            if (rail.IsVisible) pieces.Add(rail.Area());
            var reply = new Dictionary<string, object> { { "type", "bounds" }, { "visible", rail.IsVisible } };
            if (rail.IsVisible)
            {
                if (panel.IsVisible) pieces.Add(panel.Area());
                if (bubble.IsVisible) pieces.Add(bubble.Area());
                if (perch.IsVisible) pieces.Add(perch.Area());
                if (tag.IsVisible) pieces.Add(tag.Area());
                if (muteChip.IsVisible) pieces.Add(muteChip.Area());
                if (settings != null && settings.IsOpen)
                {
                    pieces.Add(settings.Window.Area());
                    int[] list = settings.ListArea();
                    if (list != null) pieces.Add(list);
                }
                int[] area = rail.Area();
                reply["x"] = area[0]; reply["y"] = area[1]; reply["w"] = area[2]; reply["h"] = area[3];
                reply["pieces"] = pieces;
                reply["layout"] = layout;
                reply["open"] = IsOpen();
                reply["opacity"] = lights.Opacity;
                reply["monitor"] = monitor;
                reply["catches_mouse"] = catching;
                reply["moving"] = running;
                reply["clock"] = Math.Round(Ui.Now, 3);  // with "frames": how many pictures a second it draws
                reply["frames"] = frames;
                reply["process"] = Process.GetCurrentProcess().Id;  // for tests/overlay_check.py, to tell its windows from others of the same place
            }
            Write(reply);
        }

        void Send(string type, string key, object value)
        {
            var msg = new Dictionary<string, object> { { "type", type } };
            if (key != null) msg[key] = value;
            Write(msg);
        }

        void Error(string message) { Send("error", "message", message); }

        void Write(Dictionary<string, object> msg)
        {
            lock (output) { output.WriteLine(json.Serialize(msg)); }
        }

        // --- small helpers ------------------------------------------------------------------------

        internal static string Str(Dictionary<string, object> d, string key) { return Str(d, key, ""); }

        internal static string Str(Dictionary<string, object> d, string key, string fallback)
        {
            object v;
            return d.TryGetValue(key, out v) && v != null ? Convert.ToString(v, CultureInfo.InvariantCulture) : fallback;
        }

        static double Num(Dictionary<string, object> d, string key, double fallback)
        {
            object v;
            return d.TryGetValue(key, out v) && v != null ? Convert.ToDouble(v, CultureInfo.InvariantCulture) : fallback;
        }
    }
}
