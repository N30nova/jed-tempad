// Jed TemPad PC Remote. (c) 2026 Jed Tan.
//
// It lets a phone or tablet that YOU paired act as the mouse and keyboard of this PC, over your own Wi-Fi.
// - Nothing goes through the internet. Every connection is encrypted (TLS) and needs a paired device.
// - It opens a normal window. Close the window and it stops. Nothing is installed. It starts with Windows only if you switch that on.
// - What a device may do is chosen on the control page, which only this PC can open.
package main

import (
	"bufio"
	"crypto/ecdsa"
	"crypto/elliptic"
	"crypto/rand"
	"crypto/sha256"
	"crypto/tls"
	"crypto/x509"
	"crypto/x509/pkix"
	"embed"
	"encoding/hex"
	"encoding/json"
	"encoding/pem"
	"errors"
	"flag"
	"fmt"
	"io"
	"log"
	"math/big"
	"net"
	"net/http"
	"net/url"
	"os"
	"path/filepath"
	"sort"
	"strings"
	"sync"
	"time"
)

const version = "1"

//go:embed web/*
var web embed.FS

// Rights are what paired devices may do. The person changes them on the control page.
type Rights struct {
	Input bool `json:"input"` // mouse and keyboard
	Clip  bool `json:"clip"`  // read and set the clipboard
	Files bool `json:"files"` // send files into Downloads
	Power bool `json:"power"` // lock, sleep, restart, shut down
	Ask   bool `json:"ask"`   // ask on this PC each time a device connects
}

type Device struct {
	ID   string `json:"id"`
	Name string `json:"name"`
	Key  string `json:"key"`
	Last int64  `json:"last"`
}

type Config struct {
	Name    string    `json:"name"`
	Cert    string    `json:"cert"`
	Priv    string    `json:"priv"`
	Rights  Rights    `json:"rights"`
	Devices []*Device `json:"devices"`
}

type Server struct {
	mu       sync.Mutex
	cfg      Config
	file     string
	fp       string
	port     int
	mport    int
	mkey     string
	code     string
	codeAt   time.Time
	wrong    int
	lockTill time.Time
	sessions map[*Session]bool
	log      []string
	in       Input
	inErr    string
	quit     chan struct{}
}

func randHex(n int) string { b := make([]byte, n); rand.Read(b); return hex.EncodeToString(b) }

const codeLetters = "ABCDEFGHJKMNPQRSTVWXYZ23456789"

func newCode() string {
	s := make([]byte, 8)
	for i := range s {
		n, _ := rand.Int(rand.Reader, big.NewInt(int64(len(codeLetters))))
		s[i] = codeLetters[n.Int64()]
	}
	return string(s)
}

func (s *Server) say(f string, a ...any) {
	t := time.Now().Format("15:04") + "  " + clean(fmt.Sprintf(f, a...), 200)
	s.mu.Lock()
	s.log = append(s.log, t)
	if len(s.log) > 60 {
		s.log = s.log[len(s.log)-60:]
	}
	s.mu.Unlock()
	fmt.Println(t)
}

// clean keeps names and lines from other devices printable and short
func clean(t string, n int) string {
	t = strings.Map(func(r rune) rune {
		if r < 32 || r == 127 || r >= 0x80 && r < 0xa0 || r >= 0x202a && r <= 0x202e || r >= 0x2066 && r <= 0x2069 {
			return -1
		}
		return r
	}, t)
	r := []rune(t)
	if len(r) > n {
		r = r[:n]
	}
	return strings.TrimSpace(string(r))
}

func (s *Server) save() { // with s.mu held
	b, _ := json.MarshalIndent(s.cfg, "", " ")
	t := s.file + ".new"
	if os.WriteFile(t, b, 0o600) == nil {
		os.Rename(t, s.file)
	}
}

func (s *Server) load(dir string) error {
	if err := os.MkdirAll(dir, 0o700); err != nil {
		return err
	}
	s.file = filepath.Join(dir, "pc-remote.json")
	if b, err := os.ReadFile(s.file); err == nil {
		if json.Unmarshal(b, &s.cfg) != nil {
			os.Rename(s.file, s.file+".broken")
			s.cfg = Config{}
		}
	}
	if s.cfg.Name == "" {
		h, _ := os.Hostname()
		if h = clean(h, 40); h == "" {
			h = "My PC"
		}
		s.cfg.Name = h
		s.cfg.Rights = Rights{Input: true, Clip: true, Files: true}
	}
	if _, err := tls.X509KeyPair([]byte(s.cfg.Cert), []byte(s.cfg.Priv)); err != nil {
		k, err := ecdsa.GenerateKey(elliptic.P256(), rand.Reader)
		if err != nil {
			return err
		}
		n, _ := rand.Int(rand.Reader, new(big.Int).Lsh(big.NewInt(1), 120))
		// 800 days: iPhones refuse certificates that last longer than 825
		c := x509.Certificate{SerialNumber: n, Subject: pkix.Name{CommonName: "Jed TemPad PC Remote"}, NotBefore: time.Now().Add(-48 * time.Hour), NotAfter: time.Now().AddDate(0, 0, 798),
			KeyUsage: x509.KeyUsageDigitalSignature, ExtKeyUsage: []x509.ExtKeyUsage{x509.ExtKeyUsageServerAuth}, BasicConstraintsValid: true, DNSNames: []string{"localhost"}, IPAddresses: ips()}
		d, err := x509.CreateCertificate(rand.Reader, &c, &c, &k.PublicKey, k)
		if err != nil {
			return err
		}
		p, err := x509.MarshalPKCS8PrivateKey(k)
		if err != nil {
			return err
		}
		s.cfg.Cert = string(pem.EncodeToMemory(&pem.Block{Type: "CERTIFICATE", Bytes: d}))
		s.cfg.Priv = string(pem.EncodeToMemory(&pem.Block{Type: "PRIVATE KEY", Bytes: p}))
	}
	s.save()
	return nil
}

// ips lists the addresses that a phone on the same Wi-Fi can use, the likeliest first
func ips() []net.IP {
	type a struct {
		ip net.IP
		n  int
	}
	var l []a
	var main net.IP
	if c, err := net.Dial("udp4", "192.0.2.1:9"); err == nil { // sends nothing, it only asks the PC which way it would go
		main = c.LocalAddr().(*net.UDPAddr).IP
		c.Close()
	}
	fs, _ := net.Interfaces()
	for _, f := range fs {
		if f.Flags&net.FlagUp == 0 || f.Flags&net.FlagLoopback != 0 {
			continue
		}
		as, _ := f.Addrs()
		for _, x := range as {
			ip, _, err := net.ParseCIDR(x.String())
			if err != nil || ip.To4() == nil || !ip.IsPrivate() {
				continue
			}
			n, w := 0, strings.ToLower(f.Name)
			if ip.Equal(main) {
				n += 4
			}
			for _, v := range []string{"virtual", "vethernet", "vmware", "vbox", "docker", "wsl", "hyper", "tailscale", "zerotier", "br-", "veth"} {
				if strings.Contains(w, v) {
					n -= 6
				}
			}
			l = append(l, a{ip.To4(), n})
		}
	}
	sort.SliceStable(l, func(i, j int) bool { return l[i].n > l[j].n })
	var o []net.IP
	for _, x := range l {
		o = append(o, x.ip)
	}
	return o
}

// codeNow gives the pairing code. A code works once, for three minutes.
func (s *Server) codeNow() (string, int) {
	s.mu.Lock()
	defer s.mu.Unlock()
	if s.code == "" || time.Since(s.codeAt) > 3*time.Minute {
		s.code, s.codeAt, s.wrong = newCode(), time.Now(), 0
	}
	return s.code, 180 - int(time.Since(s.codeAt).Seconds())
}

func (s *Server) link(code string) string {
	l := ips()
	if len(l) == 0 {
		return ""
	}
	u := fmt.Sprintf("https://%s:%d/#c=%s&f=%s&n=%s", l[0], s.port, code, s.fp, url.QueryEscape(s.cfg.Name))
	for i, x := range l[1:] {
		if i > 1 {
			break
		}
		u += "&a=" + x.String()
	}
	return u
}

// peeked is a connection whose first bytes were already looked at
type peeked struct {
	net.Conn
	r *bufio.Reader
}

func (p peeked) Read(b []byte) (int, error) { return p.r.Read(b) }

type chanListener struct {
	c chan net.Conn
	a net.Addr
}

func (l chanListener) Accept() (net.Conn, error) { return <-l.c, nil }
func (l chanListener) Close() error              { return nil }
func (l chanListener) Addr() net.Addr            { return l.a }

// localOnly keeps everything that is not on the home network out, even if a router forwards the port
func localOnly(a net.Addr) bool {
	h, _, _ := net.SplitHostPort(a.String())
	ip := net.ParseIP(strings.Split(h, "%")[0])
	return ip != nil && (ip.IsPrivate() || ip.IsLoopback() || ip.IsLinkLocalUnicast())
}

func (s *Server) serve(l net.Listener, c tls.Certificate) {
	hc := chanListener{make(chan net.Conn), l.Addr()}
	mux := http.NewServeMux()
	mux.HandleFunc("/", s.page)
	mux.HandleFunc("/ws", s.socket)
	go (&http.Server{Handler: mux, ReadHeaderTimeout: 10 * time.Second, IdleTimeout: 60 * time.Second, ErrorLog: log.New(io.Discard, "", 0)}).Serve(hc)
	tc := &tls.Config{Certificates: []tls.Certificate{c}, MinVersion: tls.VersionTLS12, NextProtos: []string{"http/1.1"}}
	room := make(chan struct{}, 40)
	for {
		n, err := l.Accept()
		if err != nil {
			select {
			case <-s.quit:
				return
			default:
				time.Sleep(50 * time.Millisecond)
				continue
			}
		}
		if !localOnly(n.RemoteAddr()) {
			n.Close()
			continue
		}
		select {
		case room <- struct{}{}:
		default:
			n.Close()
			continue
		}
		go func() {
			defer func() { <-room }()
			if t, ok := n.(*net.TCPConn); ok {
				t.SetNoDelay(true)
				t.SetKeepAlivePeriod(10 * time.Second)
			}
			t := tls.Server(n, tc)
			t.SetDeadline(time.Now().Add(10 * time.Second))
			if t.Handshake() != nil {
				n.Close()
				return
			}
			r := bufio.NewReaderSize(t, 64<<10)
			b, err := r.Peek(5)
			if err != nil {
				t.Close()
				return
			}
			t.SetDeadline(time.Time{})
			if string(b) == "JTPR1" { // the Android app: one JSON message on each line
				r.ReadString('\n')
				s.run(&lineLink{c: t, r: r}, n.RemoteAddr())
				return
			}
			hc.c <- peeked{t, r}
		}()
	}
}

// page gives the remote to iPhones and other browsers on the same Wi-Fi
func (s *Server) page(w http.ResponseWriter, r *http.Request) {
	if r.URL.Path != "/" || r.Method != "GET" {
		http.NotFound(w, r)
		return
	}
	b, _ := web.ReadFile("web/remote.html")
	h := w.Header()
	h.Set("Content-Type", "text/html; charset=utf-8")
	h.Set("Cache-Control", "no-store")
	h.Set("X-Content-Type-Options", "nosniff")
	h.Set("X-Frame-Options", "DENY")
	h.Set("Referrer-Policy", "no-referrer")
	w.Write(b)
}

// discovery answers the app when it asks the Wi-Fi which PCs are there. The answer holds the name and address only.
func (s *Server) discovery() {
	c, err := net.ListenUDP("udp4", &net.UDPAddr{Port: s.port})
	if err != nil {
		return
	}
	go func() { <-s.quit; c.Close() }()
	b := make([]byte, 200)
	for {
		n, a, err := c.ReadFromUDP(b)
		if err != nil {
			return
		}
		if string(b[:n]) == "JTPR?1" && localOnly(a) {
			s.mu.Lock()
			o, _ := json.Marshal(map[string]any{"jtpr": 1, "n": s.cfg.Name, "p": s.port, "f": s.fp})
			s.mu.Unlock()
			c.WriteToUDP(o, a)
		}
	}
}

func (s *Server) stop() {
	s.mu.Lock()
	defer s.mu.Unlock()
	select {
	case <-s.quit:
	default:
		close(s.quit)
	}
}

func main() {
	port := flag.Int("port", 47815, "port on the Wi-Fi")
	dir := flag.String("folder", "", "folder for the settings")
	quiet := flag.Bool("no-page", false, "do not open the control page")
	show := flag.Bool("print", false, "print the pairing link and the control page address")
	flag.Parse()
	consoleReady()
	s := &Server{port: *port, mport: *port + 1, mkey: randHex(16), sessions: map[*Session]bool{}, quit: make(chan struct{})}
	if *dir == "" {
		d, err := os.UserConfigDir()
		if err != nil {
			d = os.TempDir()
		}
		*dir = filepath.Join(d, "JedTemPadRemote")
	}
	fail := func(err error) {
		fmt.Println("\n  It could not start:", err)
		if !*quiet {
			fmt.Println("  Press Enter to close.")
			bufio.NewReader(os.Stdin).ReadString('\n')
		}
		os.Exit(1)
	}
	if err := s.load(*dir); err != nil {
		fail(err)
	}
	c, err := tls.X509KeyPair([]byte(s.cfg.Cert), []byte(s.cfg.Priv))
	if err != nil {
		fail(err)
	}
	sum := sha256.Sum256(c.Certificate[0])
	s.fp = hex.EncodeToString(sum[:])
	l, err := net.Listen("tcp4", fmt.Sprintf(":%d", s.port))
	if err != nil {
		fail(errors.New("port " + fmt.Sprint(s.port) + " is in use. PC Remote may already be open in another window"))
	}
	if s.in, err = newInput(); err != nil {
		s.inErr = err.Error()
		s.in = noInput{}
	}
	m, err := s.manager()
	if err != nil {
		fail(err)
	}
	go s.serve(l, c)
	go s.discovery()
	go s.watchClip()
	fmt.Printf("\n  Jed TemPad PC Remote, version %s\n\n  This PC is called: %s\n  Keep this window open while you use the remote. Close it to stop.\n  The control page shows the QR code for pairing:\n  %s\n\n", version, s.cfg.Name, m)
	if s.inErr != "" {
		s.say("Mouse and keyboard control is off: %s", s.inErr)
	}
	if *show {
		k, _ := s.codeNow()
		fmt.Println("LINK " + s.link(k))
	}
	if !*quiet {
		openPage(m)
	}
	<-s.quit
	s.mu.Lock()
	for x := range s.sessions {
		x.link.close()
	}
	s.mu.Unlock()
	time.Sleep(300 * time.Millisecond)
	s.in.Release()
}
