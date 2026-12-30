package main

import (
	"bufio"
	"crypto/sha1"
	"encoding/base64"
	"encoding/binary"
	"errors"
	"io"
	"net"
	"net/http"
	"net/url"
	"strings"
	"sync"
	"time"
)

const maxMsg = 256 << 10

// A link carries one JSON text at a time, to the Android app (lines) or to a browser (WebSocket)
type link interface {
	read(wait time.Duration) ([]byte, error)
	write([]byte) error
	close()
	native() bool
}

type lineLink struct {
	c  net.Conn
	r  *bufio.Reader
	mu sync.Mutex
}

func (l *lineLink) read(w time.Duration) ([]byte, error) {
	l.c.SetReadDeadline(time.Now().Add(w))
	var o []byte
	for {
		p, err := l.r.ReadSlice('\n')
		o = append(o, p...)
		if len(o) > maxMsg {
			return nil, errors.New("too long")
		}
		if err == bufio.ErrBufferFull {
			continue
		}
		return o, err
	}
}
func (l *lineLink) write(b []byte) error {
	l.mu.Lock()
	defer l.mu.Unlock()
	l.c.SetWriteDeadline(time.Now().Add(5 * time.Second))
	_, err := l.c.Write(append(b[:len(b):len(b)], '\n'))
	return err
}
func (l *lineLink) close()       { l.c.Close() }
func (l *lineLink) native() bool { return true }

type wsLink struct {
	c  net.Conn
	r  *bufio.Reader
	mu sync.Mutex
}

func (s *Server) socket(w http.ResponseWriter, r *http.Request) {
	// Only the page that this program itself served may connect. Another website in the same browser may not
	u, err := url.Parse(r.Header.Get("Origin"))
	k := r.Header.Get("Sec-WebSocket-Key")
	if err != nil || u.Scheme != "https" || u.Host != r.Host || k == "" || !strings.EqualFold(r.Header.Get("Upgrade"), "websocket") || r.Header.Get("Sec-WebSocket-Version") != "13" {
		http.Error(w, "no", http.StatusForbidden)
		return
	}
	h, ok := w.(http.Hijacker)
	if !ok {
		return
	}
	c, b, err := h.Hijack()
	if err != nil {
		return
	}
	c.SetDeadline(time.Time{})
	x := sha1.Sum([]byte(k + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"))
	io.WriteString(c, "HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: "+base64.StdEncoding.EncodeToString(x[:])+"\r\n\r\n")
	s.run(&wsLink{c: c, r: b.Reader}, c.RemoteAddr())
}

func (l *wsLink) read(w time.Duration) ([]byte, error) {
	var o []byte
	for {
		l.c.SetReadDeadline(time.Now().Add(w))
		var h [2]byte
		if _, err := io.ReadFull(l.r, h[:]); err != nil {
			return nil, err
		}
		op, n := h[0]&15, uint64(h[1]&127)
		if h[1]&128 == 0 || h[0]&0x70 != 0 {
			return nil, errors.New("bad frame")
		}
		if n == 126 {
			var b [2]byte
			if _, err := io.ReadFull(l.r, b[:]); err != nil {
				return nil, err
			}
			n = uint64(binary.BigEndian.Uint16(b[:]))
		} else if n == 127 {
			var b [8]byte
			if _, err := io.ReadFull(l.r, b[:]); err != nil {
				return nil, err
			}
			n = binary.BigEndian.Uint64(b[:])
		}
		if n > maxMsg || uint64(len(o))+n > maxMsg {
			return nil, errors.New("too long")
		}
		var m [4]byte
		if _, err := io.ReadFull(l.r, m[:]); err != nil {
			return nil, err
		}
		p := make([]byte, n)
		if _, err := io.ReadFull(l.r, p); err != nil {
			return nil, err
		}
		for i := range p {
			p[i] ^= m[i&3]
		}
		switch op {
		case 8:
			return nil, io.EOF
		case 9:
			if l.frame(10, p) != nil {
				return nil, io.EOF
			}
		case 10:
		case 0, 1, 2:
			o = append(o, p...)
			if h[0]&128 != 0 {
				return o, nil
			}
		default:
			return nil, errors.New("bad frame")
		}
	}
}
func (l *wsLink) frame(op byte, b []byte) error {
	l.mu.Lock()
	defer l.mu.Unlock()
	h := []byte{128 | op}
	switch n := len(b); {
	case n < 126:
		h = append(h, byte(n))
	case n < 65536:
		h = append(h, 126, byte(n>>8), byte(n))
	default:
		h = binary.BigEndian.AppendUint64(append(h, 127), uint64(n))
	}
	l.c.SetWriteDeadline(time.Now().Add(5 * time.Second))
	_, err := l.c.Write(append(h, b...))
	return err
}
func (l *wsLink) write(b []byte) error { return l.frame(1, b) }
func (l *wsLink) close()               { l.c.Close() }
func (l *wsLink) native() bool         { return false }
