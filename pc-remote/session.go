package main

import (
	"crypto/hmac"
	"crypto/pbkdf2"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"math"
	"net"
	"os"
	"path/filepath"
	"regexp"
	"runtime"
	"strings"
	"sync"
	"time"
)

// A Session is one connected phone or browser
type Session struct {
	link   link
	dev    *Device
	from   string
	since  time.Time
	mu     sync.Mutex
	held   bool // a button or key is down
	auto   bool // send the PC's clipboard when it changes
	allow  chan bool
	wait   bool
	file   *os.File
	fname  string
	fleft  int64
	last   time.Time
	fx, fy float64
	wx, wy float64
}

type Msg struct {
	T  string   `json:"t"`
	X  float64  `json:"x"`
	Y  float64  `json:"y"`
	B  string   `json:"b"`
	D  *int     `json:"d"`
	N  any      `json:"n"`
	K  string   `json:"k"`
	M  []string `json:"m"`
	S  string   `json:"s"`
	A  string   `json:"a"`
	ID string   `json:"id"`
	P  string   `json:"p"`
	C  string   `json:"c"`
	I  int64    `json:"i"`
	Z  int64    `json:"z"`
	On bool     `json:"on"`
}

func (m *Msg) num() float64 { f, _ := m.N.(float64); return f }
func (m *Msg) str() string  { t, _ := m.N.(string); return t }

func mac(k []byte, t string) string {
	h := hmac.New(sha256.New, k)
	h.Write([]byte(t))
	return hex.EncodeToString(h.Sum(nil))
}
func same(a, b string) bool { return a != "" && hmac.Equal([]byte(a), []byte(b)) }

func (x *Session) send(v map[string]any) error { b, _ := json.Marshal(v); return x.link.write(b) }
func (x *Session) no(why string)               { x.send(map[string]any{"t": "no", "e": why}) }

func (s *Server) rights() Rights { s.mu.Lock(); defer s.mu.Unlock(); return s.cfg.Rights }

func rightsMap(r Rights, in bool) map[string]any {
	return map[string]any{"input": r.Input && in, "clip": r.Clip, "files": r.Files, "power": r.Power}
}

var macRe = regexp.MustCompile(`^[0-9a-f]{64}$`)

// enter checks who is there. A new device must know the code from this PC's screen. A known one must know its own key.
// Every proof is tied to this PC's certificate, so a stranger in the middle cannot pass one on.
func (s *Server) enter(x *Session) bool {
	nonce := randHex(16)
	s.mu.Lock()
	name := s.cfg.Name
	s.mu.Unlock()
	if x.send(map[string]any{"t": "hi", "v": 1, "n": name, "os": runtime.GOOS, "c": nonce, "f": s.fp}) != nil {
		return false
	}
	b, err := x.link.read(4 * time.Minute)
	if err != nil {
		return false
	}
	var m Msg
	if json.Unmarshal(b, &m) != nil || !macRe.MatchString(m.P) || len(m.C) < 8 || len(m.C) > 80 {
		return false
	}
	var d *Device
	var key []byte
	fresh := false
	switch m.T {
	case "in":
		s.mu.Lock()
		for _, y := range s.cfg.Devices {
			if y.ID == m.ID {
				d = y
			}
		}
		s.mu.Unlock()
		if d != nil {
			key = []byte(d.Key)
		}
		if d == nil || !same(m.P, mac(key, "in|"+nonce+"|"+m.C+"|"+s.fp)) {
			x.no("unknown")
			time.Sleep(700 * time.Millisecond)
			return false
		}
	case "pair":
		s.mu.Lock()
		code, late := s.code, s.code == "" || time.Since(s.codeAt) > 3*time.Minute
		if time.Now().Before(s.lockTill) || late {
			s.mu.Unlock()
			x.no("code")
			return false
		}
		s.mu.Unlock()
		key, _ = pbkdf2.Key(sha256.New, code, []byte(nonce), 60000, 32)
		ok := same(m.P, mac(key, "pair|"+nonce+"|"+m.C+"|"+s.fp))
		s.mu.Lock()
		if !ok || s.code != code {
			s.wrong++
			if s.wrong >= 5 { // too many guesses: a new code, and a pause
				s.code, s.wrong, s.lockTill = "", 0, time.Now().Add(30*time.Second)
			}
			s.mu.Unlock()
			x.no("code")
			time.Sleep(700 * time.Millisecond)
			return false
		}
		s.code = "" // used
		s.mu.Unlock()
		n := clean(m.str(), 40)
		if n == "" {
			n = "Phone"
		}
		d = &Device{ID: randHex(8), Name: n, Key: randHex(32)}
		fresh = true
	default:
		return false
	}
	x.mu.Lock()
	x.dev = d
	x.mu.Unlock()
	if s.rights().Ask {
		x.send(map[string]any{"t": "ask"})
		s.say("%s wants to connect. Allow it on the control page", d.Name)
		s.mu.Lock()
		x.wait = true
		s.sessions[x] = true
		s.mu.Unlock()
		yes := false
		select {
		case yes = <-x.allow:
		case <-time.After(time.Minute):
		case <-s.quit:
		}
		s.mu.Lock()
		x.wait = false
		delete(s.sessions, x)
		s.mu.Unlock()
		if !yes {
			x.no("refused")
			return false
		}
	}
	s.mu.Lock()
	if fresh {
		s.cfg.Devices = append(s.cfg.Devices, d)
		if len(s.cfg.Devices) > 30 {
			s.cfg.Devices = s.cfg.Devices[1:]
		}
	}
	d.Last = time.Now().UnixMilli()
	s.save()
	s.sessions[x] = true
	r := s.cfg.Rights
	s.mu.Unlock()
	o := map[string]any{"t": "ok", "s": mac(key, "srv|"+m.C+"|"+nonce+"|"+s.fp), "r": rightsMap(r, s.inErr == ""), "w": s.inErr}
	if fresh {
		o["id"], o["k"] = d.ID, d.Key
		s.say("Paired with %s", d.Name)
	} else {
		s.say("%s connected", d.Name)
	}
	return x.send(o) == nil
}

func (s *Server) run(l link, a net.Addr) {
	x := &Session{link: l, since: time.Now(), allow: make(chan bool, 1)}
	x.from, _, _ = net.SplitHostPort(a.String())
	defer l.close()
	if !s.enter(x) {
		return
	}
	defer func() {
		s.mu.Lock()
		delete(s.sessions, x)
		s.mu.Unlock()
		x.let(s)
		x.dropFile()
		s.say("%s disconnected", x.dev.Name)
	}()
	stop := make(chan struct{})
	defer close(stop)
	go x.guard(s, stop)
	for {
		b, err := l.read(25 * time.Second) // the phone says something every second
		if err != nil {
			return
		}
		x.mu.Lock()
		x.last = time.Now()
		x.mu.Unlock()
		var m Msg
		if json.Unmarshal(b, &m) != nil {
			return
		}
		if m.T == "bye" {
			return
		}
		s.do(x, &m)
	}
}

// guard lets go of every button when the phone goes silent, so that nothing stays pressed
func (x *Session) guard(s *Server, stop chan struct{}) {
	for {
		select {
		case <-stop:
			return
		case <-time.After(400 * time.Millisecond):
		}
		x.mu.Lock()
		late := x.held && time.Since(x.last) > 2500*time.Millisecond
		x.mu.Unlock()
		if late {
			x.let(s)
			x.send(map[string]any{"t": "rel"})
		}
	}
}

func (x *Session) let(s *Server) {
	x.mu.Lock()
	h := x.held
	x.held = false
	x.mu.Unlock()
	if h {
		s.in.Release()
	}
}

func small(f, n float64) float64 {
	if math.IsNaN(f) || math.IsInf(f, 0) {
		return 0
	}
	return math.Max(-n, math.Min(n, f))
}

func (s *Server) do(x *Session, m *Msg) {
	r := s.rights()
	switch m.T {
	case "p":
		x.send(map[string]any{"t": "q", "i": m.I})
		return
	case "r":
		x.mu.Lock()
		x.held = false
		x.mu.Unlock()
		s.in.Release()
		return
	case "m", "a", "w", "b", "c", "k", "x":
		if !r.Input {
			x.no("input")
			return
		}
	}
	switch m.T {
	case "m":
		// Parts of a pixel are kept for the next move, so slow movements stay exact
		x.fx += small(m.X, 4000)
		x.fy += small(m.Y, 4000)
		a, b := math.Trunc(x.fx), math.Trunc(x.fy)
		if a != 0 || b != 0 {
			x.fx -= a
			x.fy -= b
			s.in.Move(int(a), int(b))
		}
	case "a":
		s.in.MoveTo(math.Max(0, small(m.X, 1)), math.Max(0, small(m.Y, 1)))
	case "w":
		x.wx += small(m.X, 4000)
		x.wy += small(m.Y, 4000)
		a, b := s.in.Wheel(x.wx, x.wy)
		x.wx -= a
		x.wy -= b
	case "b":
		if m.D == nil || m.B != "l" && m.B != "r" && m.B != "m" {
			return
		}
		if *m.D == 1 {
			x.mu.Lock()
			x.held = true
			x.mu.Unlock()
		}
		s.in.Button(m.B, *m.D == 1)
		if *m.D != 1 {
			x.text(s)
		}
	case "c":
		if m.B != "l" && m.B != "r" && m.B != "m" {
			return
		}
		for i := 0; i < int(small(m.num(), 3)); i++ {
			s.in.Button(m.B, true)
			time.Sleep(12 * time.Millisecond)
			s.in.Button(m.B, false)
			time.Sleep(12 * time.Millisecond)
		}
		if m.B == "l" {
			x.text(s)
		}
	case "k":
		if len(m.M) > 4 || len(m.K) > 20 {
			return
		}
		if m.D != nil { // hold or let go, for games
			if *m.D == 1 {
				x.mu.Lock()
				x.held = true
				x.mu.Unlock()
			}
			s.in.Key(m.K, *m.D == 1)
			return
		}
		for i, k := range m.M {
			if !isMod(k) || !s.in.Key(k, true) {
				m.M = m.M[:i]
				break
			}
		}
		if len(m.M) > 0 {
			time.Sleep(8 * time.Millisecond)
		}
		ok := s.in.Key(m.K, true)
		time.Sleep(10 * time.Millisecond)
		s.in.Key(m.K, false)
		for i := len(m.M) - 1; i >= 0; i-- {
			s.in.Key(m.M[i], false)
		}
		if !ok {
			x.no("key")
		}
	case "x":
		if len(m.S) <= 40000 {
			s.in.Type(strings.ReplaceAll(m.S, "\r\n", "\n"))
		}
	case "cg":
		if !r.Clip {
			x.no("clip")
			return
		}
		t, err := clipGet()
		if err != nil {
			x.no("clipempty")
			return
		}
		x.send(map[string]any{"t": "cl", "s": short(t), "a": "get"})
	case "cs":
		if !r.Clip {
			x.no("clip")
			return
		}
		if len(m.S) > 200000 || clipSet(m.S) != nil {
			x.no("clipset")
			return
		}
		x.send(map[string]any{"t": "cd"})
	case "ca":
		x.mu.Lock()
		x.auto = m.On && r.Clip
		x.mu.Unlock()
	case "pw":
		if !r.Power {
			x.no("power")
			return
		}
		s.say("%s: %s", x.dev.Name, map[string]string{"lock": "lock", "sleep": "sleep", "restart": "restart in 30 seconds", "off": "shut down in 30 seconds", "cancel": "cancel shutdown"}[m.A])
		if power(m.A) != nil {
			x.no("powerfail")
			return
		}
		x.send(map[string]any{"t": "pd", "a": m.A})
	case "fs", "fd", "fe":
		if !r.Files {
			x.no("files")
			return
		}
		x.take(s, m)
	}
}

func isMod(k string) bool { return k == "ctrl" || k == "alt" || k == "shift" || k == "win" }

func short(t string) string {
	if len(t) > 200000 {
		t = strings.ToValidUTF8(t[:200000], "")
	}
	return t
}

// text tells the phone that the pointer is over a place for typing, so that it can offer the keyboard
func (x *Session) text(s *Server) {
	time.AfterFunc(130*time.Millisecond, func() {
		if on, known := s.in.OnText(); known {
			x.send(map[string]any{"t": "tx", "on": on})
		}
	})
}

// ---- files go into Downloads/Jed TemPad. A file is never opened, and never replaces another one

var badName = regexp.MustCompile(`[<>:"/\\|?*\x00-\x1f]`)
var devName = regexp.MustCompile(`(?i)^(con|prn|aux|nul|com\d|lpt\d)(\..*)?$`)

func safeName(n string) string {
	n = strings.Trim(badName.ReplaceAllString(clean(n, 120), "_"), ". ")
	if n == "" || devName.MatchString(n) {
		n = "file " + n
	}
	return strings.TrimSpace(n)
}

func (x *Session) dropFile() {
	if x.file != nil {
		p := x.file.Name()
		x.file.Close()
		os.Remove(p)
		x.file = nil
	}
}

func (x *Session) take(s *Server, m *Msg) {
	switch m.T {
	case "fs":
		x.dropFile()
		if m.Z < 0 || m.Z > 2<<30 {
			x.no("filebig")
			return
		}
		d := filepath.Join(downloads(), "Jed TemPad")
		if os.MkdirAll(d, 0o755) != nil {
			x.no("filefail")
			return
		}
		f, err := os.CreateTemp(d, "receiving-*.part")
		if err != nil {
			x.no("filefail")
			return
		}
		x.file, x.fname, x.fleft = f, safeName(m.str()), m.Z
		x.send(map[string]any{"t": "fg"})
	case "fd":
		if x.file == nil {
			return
		}
		b, err := base64.StdEncoding.DecodeString(m.S)
		if err != nil || int64(len(b)) > x.fleft {
			x.dropFile()
			x.no("filefail")
			return
		}
		if _, err = x.file.Write(b); err != nil {
			x.dropFile()
			x.no("filefail")
			return
		}
		x.fleft -= int64(len(b))
		x.send(map[string]any{"t": "fg"})
	case "fe":
		if x.file == nil {
			return
		}
		p, d := x.file.Name(), filepath.Dir(x.file.Name())
		x.file.Close()
		x.file = nil
		if x.fleft != 0 {
			os.Remove(p)
			x.no("filefail")
			return
		}
		ext := filepath.Ext(x.fname)
		base := strings.TrimSuffix(x.fname, ext)
		n := x.fname
		for i := 2; i < 1000; i++ {
			if _, err := os.Lstat(filepath.Join(d, n)); os.IsNotExist(err) {
				break
			}
			n = base + " (" + itoa(i) + ")" + ext
		}
		if os.Rename(p, filepath.Join(d, n)) != nil {
			os.Remove(p)
			x.no("filefail")
			return
		}
		markDownloaded(filepath.Join(d, n))
		s.say("%s sent the file %s", x.dev.Name, n)
		x.send(map[string]any{"t": "fk", "n": n})
	}
}

// watchClip sends new clipboard text to the devices that asked for it
func (s *Server) watchClip() {
	last := clipSeq()
	for {
		select {
		case <-s.quit:
			return
		case <-time.After(700 * time.Millisecond):
		}
		var l []*Session
		s.mu.Lock()
		if s.cfg.Rights.Clip {
			for x := range s.sessions {
				x.mu.Lock()
				if x.auto && !x.wait {
					l = append(l, x)
				}
				x.mu.Unlock()
			}
		}
		s.mu.Unlock()
		if len(l) == 0 {
			last = ""
			continue
		}
		q := clipSeq()
		if last == "" {
			last = q
		}
		if q == last {
			continue
		}
		last = q
		if t, err := clipGet(); err == nil && t != "" {
			for _, x := range l {
				x.send(map[string]any{"t": "cl", "s": short(t), "a": "auto"})
			}
		}
	}
}
