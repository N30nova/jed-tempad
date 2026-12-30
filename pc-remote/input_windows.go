package main

import (
	"errors"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"sync"
	"syscall"
	"time"
	"unicode/utf16"
	"unsafe"

	"golang.org/x/sys/windows"
	"golang.org/x/sys/windows/registry"
)

var (
	user32   = windows.NewLazySystemDLL("user32.dll")
	kernel32 = windows.NewLazySystemDLL("kernel32.dll")
	powrprof = windows.NewLazySystemDLL("powrprof.dll")
	pSend    = user32.NewProc("SendInput")
	pMapVK   = user32.NewProc("MapVirtualKeyW")
	pScan    = user32.NewProc("VkKeyScanW")
	pCursor  = user32.NewProc("GetCursorInfo")
	pLoadCur = user32.NewProc("LoadCursorW")
	pOpen    = user32.NewProc("OpenClipboard")
	pClose   = user32.NewProc("CloseClipboard")
	pEmpty   = user32.NewProc("EmptyClipboard")
	pGetC    = user32.NewProc("GetClipboardData")
	pSetC    = user32.NewProc("SetClipboardData")
	pSeq     = user32.NewProc("GetClipboardSequenceNumber")
	pLockPC  = user32.NewProc("LockWorkStation")
	pAlloc   = kernel32.NewProc("GlobalAlloc")
	pFree    = kernel32.NewProc("GlobalFree")
	pLock    = kernel32.NewProc("GlobalLock")
	pUnlock  = kernel32.NewProc("GlobalUnlock")
	pSize    = kernel32.NewProc("GlobalSize")
	pSuspend = powrprof.NewProc("SetSuspendState")
)

// The INPUT structure of Windows, 40 bytes on 64-bit
type mouseIn struct {
	kind  uint32
	_     uint32
	dx    int32
	dy    int32
	data  uint32
	flags uint32
	time  uint32
	_     uint32
	extra uintptr
}
type keyIn struct {
	kind  uint32
	_     uint32
	vk    uint16
	scan  uint16
	flags uint32
	time  uint32
	_     uint32
	extra uintptr
	_     [8]byte
}

type winInput struct {
	mu   sync.Mutex
	btn  map[string]bool
	keys map[string]bool
	beam uintptr
}

func newInput() (Input, error) {
	if unsafe.Sizeof(mouseIn{}) != 40 || unsafe.Sizeof(keyIn{}) != 40 {
		return nil, errors.New("this needs 64-bit Windows")
	}
	b, _, _ := pLoadCur.Call(0, 32513)
	return &winInput{btn: map[string]bool{}, keys: map[string]bool{}, beam: b}, nil
}

func (w *winInput) mouse(dx, dy int32, data uint32, flags uint32) {
	i := mouseIn{dx: dx, dy: dy, data: data, flags: flags}
	pSend.Call(1, uintptr(unsafe.Pointer(&i)), 40)
}
func (w *winInput) Move(dx, dy int) { w.mouse(int32(dx), int32(dy), 0, 1) }
func (w *winInput) MoveTo(x, y float64) {
	w.mouse(int32(x*65535), int32(y*65535), 0, 1|0x8000)
}
func (w *winInput) Wheel(x, y float64) (float64, float64) {
	a, b := int32(x), int32(y)
	if b != 0 {
		w.mouse(0, 0, uint32(b), 0x800)
	}
	if a != 0 {
		w.mouse(0, 0, uint32(a), 0x1000)
	}
	return float64(a), float64(b)
}
func (w *winInput) Button(b string, down bool) {
	f := map[string]uint32{"l": 2, "r": 8, "m": 0x20}[b]
	if !down {
		f *= 2
	}
	w.mu.Lock()
	w.btn[b] = down
	w.mu.Unlock()
	w.mouse(0, 0, 0, f)
}

// name: virtual key, and 0x100 for the keys that Windows calls extended
var vks = map[string]uint16{"enter": 13, "back": 8, "tab": 9, "esc": 27, "space": 32, "del": 0x12e, "ins": 0x12d, "home": 0x124, "end": 0x123, "pgup": 0x121, "pgdn": 0x122,
	"left": 0x125, "up": 0x126, "right": 0x127, "down": 0x128, "ctrl": 0x11, "alt": 0x12, "shift": 0x10, "win": 0x15b, "menu": 0x15d, "caps": 0x14, "print": 0x12c, "pause": 0x13,
	"mute": 0x1ad, "voldown": 0x1ae, "volup": 0x1af, "next": 0x1b0, "prev": 0x1b1, "stop": 0x1b2, "play": 0x1b3, "webback": 0x1a6, "webnext": 0x1a7}

func (w *winInput) Key(k string, down bool) bool {
	v, ok := vks[k]
	if !ok {
		r := []rune(k)
		if len(r) == 1 && r[0] < 0x10000 {
			c, _, _ := pScan.Call(uintptr(r[0]))
			if int16(c) == -1 {
				return false
			}
			v = uint16(c & 255)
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
			v = uint16(111 + n)
		} else {
			return false
		}
	}
	w.mu.Lock()
	w.keys[k] = down
	w.mu.Unlock()
	s, _, _ := pMapVK.Call(uintptr(v&255), 0)
	i := keyIn{kind: 1, vk: v & 255, scan: uint16(s)}
	if v&0x100 != 0 {
		i.flags |= 1
	}
	if !down {
		i.flags |= 2
	}
	pSend.Call(1, uintptr(unsafe.Pointer(&i)), 40)
	return true
}

// Type enters text as text, so it works with every language and every keyboard layout
func (w *winInput) Type(t string) {
	for n, u := range utf16.Encode([]rune(t)) {
		if u == '\n' {
			w.Key("enter", true)
			w.Key("enter", false)
		} else if u == '\t' {
			w.Key("tab", true)
			w.Key("tab", false)
		} else if u >= 32 {
			i := [2]keyIn{{kind: 1, scan: u, flags: 4}, {kind: 1, scan: u, flags: 6}}
			pSend.Call(2, uintptr(unsafe.Pointer(&i[0])), 40)
		}
		if n%40 == 39 {
			time.Sleep(8 * time.Millisecond) // slow programs would lose letters
		}
	}
}
func (w *winInput) Release() {
	w.mu.Lock()
	var b, k []string
	for x, d := range w.btn {
		if d {
			b = append(b, x)
		}
	}
	for x, d := range w.keys {
		if d {
			k = append(k, x)
		}
	}
	w.mu.Unlock()
	for _, x := range b {
		w.Button(x, false)
	}
	for _, x := range k {
		w.Key(x, false)
	}
}
func (w *winInput) OnText() (bool, bool) {
	var c struct {
		size, flags uint32
		cur         uintptr
		x, y        int32
	}
	c.size = uint32(unsafe.Sizeof(c))
	r, _, _ := pCursor.Call(uintptr(unsafe.Pointer(&c)))
	return c.cur == w.beam, r != 0 && w.beam != 0
}

// ---- clipboard

var clipMu sync.Mutex

func withClip(f func() error) error {
	clipMu.Lock()
	defer clipMu.Unlock()
	runtime.LockOSThread()
	defer runtime.UnlockOSThread()
	for i := 0; i < 12; i++ {
		if r, _, _ := pOpen.Call(0); r != 0 {
			defer pClose.Call()
			return f()
		}
		time.Sleep(25 * time.Millisecond)
	}
	return errors.New("the clipboard is busy")
}
func clipGet() (t string, err error) {
	err = withClip(func() error {
		h, _, _ := pGetC.Call(13)
		if h == 0 {
			return errors.New("no text")
		}
		p, _, _ := pLock.Call(h)
		if p == 0 {
			return errors.New("no text")
		}
		defer pUnlock.Call(h)
		n, _, _ := pSize.Call(h)
		b := unsafe.Slice((*uint16)(*(*unsafe.Pointer)(unsafe.Pointer(&p))), n/2)
		for i, c := range b {
			if c == 0 {
				b = b[:i]
				break
			}
		}
		t = string(utf16.Decode(b))
		return nil
	})
	return
}
func clipSet(t string) error {
	u := append(utf16.Encode([]rune(t)), 0)
	return withClip(func() error {
		h, _, _ := pAlloc.Call(2, uintptr(len(u)*2))
		if h == 0 {
			return errors.New("no memory")
		}
		p, _, _ := pLock.Call(h)
		copy(unsafe.Slice((*uint16)(*(*unsafe.Pointer)(unsafe.Pointer(&p))), len(u)), u)
		pUnlock.Call(h)
		pEmpty.Call()
		if r, _, e := pSetC.Call(13, h); r == 0 {
			pFree.Call(h)
			return e
		}
		return nil
	})
}
func clipSeq() string { r, _, _ := pSeq.Call(); return itoa(int(r)) }

// ---- the rest

func hidden(name string, a ...string) error {
	c := exec.Command(filepath.Join(os.Getenv("SystemRoot"), "System32", name), a...)
	c.SysProcAttr = &syscall.SysProcAttr{HideWindow: true}
	return c.Run()
}
func power(a string) error {
	switch a {
	case "lock":
		if r, _, e := pLockPC.Call(); r == 0 {
			return e
		}
		return nil
	case "sleep":
		go func() { time.Sleep(600 * time.Millisecond); pSuspend.Call(0, 0, 0) }()
		return nil
	case "restart":
		return hidden("shutdown.exe", "/r", "/t", "30", "/c", "Your phone asked for a restart. To cancel, press Cancel in the remote, or run: shutdown /a")
	case "off":
		return hidden("shutdown.exe", "/s", "/t", "30", "/c", "Your phone asked for a shutdown. To cancel, press Cancel in the remote, or run: shutdown /a")
	case "cancel":
		return hidden("shutdown.exe", "/a")
	}
	return errors.New("unknown")
}
func openPage(u string) {
	p, _ := windows.UTF16PtrFromString(u)
	o, _ := windows.UTF16PtrFromString("open")
	windows.ShellExecute(0, o, p, nil, nil, 1)
}
func downloads() string {
	if d, err := windows.KnownFolderPath(windows.FOLDERID_Downloads, 0); err == nil {
		return d
	}
	h, _ := os.UserHomeDir()
	return filepath.Join(h, "Downloads")
}

// markDownloaded gives the file the same mark that a browser gives, so Windows still warns before a program from it runs
func markDownloaded(p string) {
	os.WriteFile(p+":Zone.Identifier", []byte("[ZoneTransfer]\r\nZoneId=3\r\n"), 0o644)
}

// consoleReady stops a click in the window from freezing the program, which is what Windows does by default
func consoleReady() {
	h, err := windows.GetStdHandle(windows.STD_INPUT_HANDLE)
	var m uint32
	if err == nil && windows.GetConsoleMode(h, &m) == nil {
		windows.SetConsoleMode(h, m&^0x40|0x80)
	}
	t, _ := windows.UTF16PtrFromString("Jed TemPad PC Remote")
	kernel32.NewProc("SetConsoleTitleW").Call(uintptr(unsafe.Pointer(t)))
}

// startsWithWindows is a normal entry that Task Manager, Startup, also shows. It is only set when the person asks for it
const runKey, runName = `Software\Microsoft\Windows\CurrentVersion\Run`, "Jed TemPad PC Remote"

func autostart() (bool, bool) {
	k, err := registry.OpenKey(registry.CURRENT_USER, runKey, registry.QUERY_VALUE)
	if err != nil {
		return false, true
	}
	defer k.Close()
	v, _, err := k.GetStringValue(runName)
	return err == nil && v != "", true
}
func setAutostart(on bool) error {
	k, err := registry.OpenKey(registry.CURRENT_USER, runKey, registry.SET_VALUE)
	if err != nil {
		return err
	}
	defer k.Close()
	if !on {
		return k.DeleteValue(runName)
	}
	e, err := os.Executable()
	if err != nil {
		return err
	}
	return k.SetStringValue(runName, `"`+e+`" -no-page`)
}
