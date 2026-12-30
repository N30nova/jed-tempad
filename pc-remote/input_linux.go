package main

import (
	"errors"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"sync"
	"time"

	"github.com/jezek/xgb"
	"github.com/jezek/xgb/xproto"
	"github.com/jezek/xgb/xtest"
)

// Linux with X11. Wayland does not let programs press keys for other programs, so there it says so
type xInput struct {
	mu   sync.Mutex
	c    *xgb.Conn
	root xproto.Window
	scr  *xproto.ScreenInfo
	code map[uint32]xproto.Keycode
	free []xproto.Keycode
	turn int
	set  map[uint32]xproto.Keycode
	per  byte
	btn  map[byte]bool
	keys map[xproto.Keycode]bool
}

func newInput() (Input, error) {
	if os.Getenv("DISPLAY") == "" {
		return nil, errors.New("no X11 screen was found. On Linux, choose an Xorg session when you log in")
	}
	c, err := xgb.NewConn()
	if err != nil {
		return nil, err
	}
	if err = xtest.Init(c); err != nil {
		return nil, errors.New("this screen has no XTEST")
	}
	u := xproto.Setup(c)
	x := &xInput{c: c, scr: u.DefaultScreen(c), code: map[uint32]xproto.Keycode{}, set: map[uint32]xproto.Keycode{}, btn: map[byte]bool{}, keys: map[xproto.Keycode]bool{}}
	x.root = x.scr.Root
	n := byte(u.MaxKeycode - u.MinKeycode + 1)
	m, err := xproto.GetKeyboardMapping(c, u.MinKeycode, n).Reply()
	if err != nil {
		return nil, err
	}
	x.per = m.KeysymsPerKeycode
	for i := 0; i < int(n); i++ {
		// A key with the same letter in every place was left by an earlier run that could not tidy up. It is free too
		row := m.Keysyms[i*int(x.per) : (i+1)*int(x.per)]
		left := x.per > 3 && i > 80 && row[0] > 32 && (row[0] < 0xfe00 || row[0] > 0x1000000 && row[0]>>16 != 0x1008 && row[0]>>16 != 0x1005)
		for _, k := range row[:4] {
			left = left && k == row[0]
		}
		if left {
			x.free = append(x.free, u.MinKeycode+xproto.Keycode(i))
			continue
		}
		empty := true
		for j := 0; j < int(x.per); j++ {
			k := uint32(m.Keysyms[i*int(x.per)+j])
			if k != 0 {
				empty = false
				if j == 0 {
					if _, ok := x.code[k]; !ok {
						x.code[k] = u.MinKeycode + xproto.Keycode(i)
					}
				}
			}
		}
		if empty {
			x.free = append(x.free, u.MinKeycode+xproto.Keycode(i))
		}
	}
	return x, nil
}
func (x *xInput) fake(kind, detail byte, dx, dy int16) {
	xtest.FakeInput(x.c, kind, detail, 0, x.root, dx, dy, 0)
}
func (x *xInput) sync()           { xproto.GetInputFocus(x.c).Reply() }
func (x *xInput) Move(dx, dy int) { x.fake(6, 1, int16(dx), int16(dy)); x.sync() }
func (x *xInput) MoveTo(a, b float64) {
	x.fake(6, 0, int16(a*float64(x.scr.WidthInPixels-1)), int16(b*float64(x.scr.HeightInPixels-1)))
	x.sync()
}
func (x *xInput) Wheel(a, b float64) (float64, float64) {
	one := func(v float64, up, down byte) float64 {
		n := int(v / 120)
		d := up
		if n < 0 {
			d = down
		}
		for i := 0; i < n || i < -n; i++ {
			x.fake(4, d, 0, 0)
			x.fake(5, d, 0, 0)
		}
		return float64(n * 120)
	}
	p, q := one(a, 7, 6), one(b, 4, 5)
	x.sync()
	return p, q
}
func (x *xInput) Button(b string, down bool) {
	n := map[string]byte{"l": 1, "m": 2, "r": 3}[b]
	k := byte(4)
	if !down {
		k = 5
	}
	x.mu.Lock()
	x.btn[n] = down
	x.mu.Unlock()
	x.fake(k, n, 0, 0)
	x.sync()
}

var syms = map[string]uint32{"enter": 0xff0d, "back": 0xff08, "tab": 0xff09, "esc": 0xff1b, "space": 32, "del": 0xffff, "ins": 0xff63, "home": 0xff50, "end": 0xff57, "pgup": 0xff55, "pgdn": 0xff56,
	"left": 0xff51, "up": 0xff52, "right": 0xff53, "down": 0xff54, "ctrl": 0xffe3, "alt": 0xffe9, "shift": 0xffe1, "win": 0xffeb, "menu": 0xff67, "caps": 0xffe5, "print": 0xff61, "pause": 0xff13,
	"mute": 0x1008ff12, "voldown": 0x1008ff11, "volup": 0x1008ff13, "next": 0x1008ff17, "prev": 0x1008ff16, "stop": 0x1008ff15, "play": 0x1008ff14, "webback": 0x1008ff26, "webnext": 0x1008ff27}

func sym(r rune) uint32 {
	if r < 0x100 {
		return uint32(r)
	}
	return 0x1000000 | uint32(r)
}
func (x *xInput) press(k xproto.Keycode, down bool) {
	t := byte(2)
	if !down {
		t = 3
	}
	x.fake(t, byte(k), 0, 0)
	x.sync()
}
func (x *xInput) Key(k string, down bool) bool {
	s, ok := syms[k]
	if !ok {
		r := []rune(strings.ToLower(k))
		if len(r) == 1 {
			s = sym(r[0])
		} else if len(k) >= 2 && k[0] == 'f' {
			n := 0
			for _, c := range k[1:] {
				if c < '0' || c > '9' {
					return false
				}
				n = n*10 + int(c-'0')
			}
			if n < 1 || n > 24 {
				return false
			}
			s = 0xffbd + uint32(n)
		} else {
			return false
		}
	}
	c, ok := x.code[s]
	if !ok {
		return false
	}
	x.mu.Lock()
	x.keys[c] = down
	x.mu.Unlock()
	x.press(c, down)
	return true
}

// Type puts each letter on a key that the keyboard does not use, so that every language works
func (x *xInput) Type(t string) {
	for _, r := range t {
		if r == '\n' || r == '\t' {
			k := map[rune]string{'\n': "enter", '\t': "tab"}[r]
			x.Key(k, true)
			x.Key(k, false)
			continue
		}
		if r < 32 {
			continue
		}
		s := sym(r)
		if c, ok := x.code[s]; ok && (r >= 'a' && r <= 'z' || r >= '0' && r <= '9' || r == ' ') {
			x.press(c, true)
			x.press(c, false)
			continue
		}
		if len(x.free) == 0 {
			continue
		}
		k, ok := x.set[s]
		if !ok {
			// The spare keys take turns, so that a slow program still knows what the last letters were
			k = x.free[x.turn%len(x.free)]
			x.turn++
			for q, v := range x.set {
				if v == k {
					delete(x.set, q)
				}
			}
			x.set[s] = k
			m := make([]xproto.Keysym, x.per)
			for i := range m {
				m[i] = xproto.Keysym(s)
			}
			xproto.ChangeKeyboardMapping(x.c, 1, k, x.per, m)
			x.sync()
			time.Sleep(45 * time.Millisecond)
		}
		x.press(k, true)
		x.press(k, false)
		time.Sleep(8 * time.Millisecond)
	}
}
func (x *xInput) Release() {
	x.mu.Lock()
	b, k := x.btn, x.keys
	x.btn, x.keys = map[byte]bool{}, map[xproto.Keycode]bool{}
	x.mu.Unlock()
	for n, d := range b {
		if d {
			x.fake(5, n, 0, 0)
		}
	}
	for c, d := range k {
		if d {
			x.fake(3, byte(c), 0, 0)
		}
	}
	x.sync()
}
func (x *xInput) OnText() (bool, bool) { return false, false }

func clipGet() (string, error) {
	for _, c := range [][]string{{"xclip", "-selection", "clipboard", "-o"}, {"xsel", "-b", "-o"}} {
		if b, err := exec.Command(c[0], c[1:]...).Output(); err == nil {
			return string(b), nil
		}
	}
	return "", errors.New("install xclip to share the clipboard")
}
func clipSet(t string) error {
	for _, c := range [][]string{{"xclip", "-selection", "clipboard", "-i"}, {"xsel", "-b", "-i"}} {
		q := exec.Command(c[0], c[1:]...)
		q.Stdin = strings.NewReader(t)
		if q.Run() == nil {
			return nil
		}
	}
	return errors.New("install xclip to share the clipboard")
}
func clipSeq() string { t, _ := clipGet(); return t + "." }
func power(a string) error {
	switch a {
	case "lock":
		return exec.Command("loginctl", "lock-session").Run()
	case "sleep":
		return exec.Command("systemctl", "suspend").Run()
	case "restart":
		return exec.Command("shutdown", "-r", "+1").Run()
	case "off":
		return exec.Command("shutdown", "-h", "+1").Run()
	case "cancel":
		return exec.Command("shutdown", "-c").Run()
	}
	return errors.New("unknown")
}
func openPage(u string) { exec.Command("xdg-open", u).Start() }
func downloads() string {
	if b, err := exec.Command("xdg-user-dir", "DOWNLOAD").Output(); err == nil && strings.HasPrefix(string(b), "/") {
		return strings.TrimSpace(string(b))
	}
	h, _ := os.UserHomeDir()
	return filepath.Join(h, "Downloads")
}
func markDownloaded(string)      {}
func consoleReady()              {}
func autostart() (bool, bool)    { return false, false }
func setAutostart(on bool) error { return errors.New("not on Linux") }
