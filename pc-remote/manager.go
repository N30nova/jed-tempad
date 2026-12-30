package main

import (
	"encoding/json"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"sort"
	"time"

	qr "github.com/skip2/go-qrcode"
)

// The control page. It answers only this PC itself, and only with the key that is in the link of this window.
func (s *Server) manager() (string, error) {
	l, err := net.Listen("tcp4", fmt.Sprintf("127.0.0.1:%d", s.mport))
	if err != nil {
		return "", err
	}
	host := l.Addr().String()
	ok := func(r *http.Request) bool { return r.Host == host && same(r.Header.Get("X-Key"), s.mkey) }
	m := http.NewServeMux()
	m.HandleFunc("GET /{$}", func(w http.ResponseWriter, r *http.Request) {
		if r.Host != host {
			http.Error(w, "no", 403)
			return
		}
		h := w.Header()
		h.Set("Content-Type", "text/html; charset=utf-8")
		h.Set("Cache-Control", "no-store")
		h.Set("X-Frame-Options", "DENY")
		h.Set("Referrer-Policy", "no-referrer")
		h.Set("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
		b, _ := web.ReadFile("web/control.html")
		w.Write(b)
	})
	m.HandleFunc("GET /state", func(w http.ResponseWriter, r *http.Request) {
		if !ok(r) {
			http.Error(w, "no", 403)
			return
		}
		code, left := s.codeNow()
		link := s.link(code)
		pic, _ := qr.New(link, qr.Medium)
		var bits [][]bool
		if link != "" && pic != nil {
			pic.DisableBorder = true
			bits = pic.Bitmap()
		}
		var ad []string
		for _, i := range ips() {
			ad = append(ad, i.String())
		}
		au, can := autostart()
		s.mu.Lock()
		type dv struct {
			ID   string `json:"id"`
			Name string `json:"name"`
			Last int64  `json:"last"`
			On   string `json:"on"`
			Wait bool   `json:"wait"`
		}
		D := map[string]*dv{}
		for _, d := range s.cfg.Devices {
			D[d.ID] = &dv{ID: d.ID, Name: d.Name, Last: d.Last}
		}
		for x := range s.sessions {
			if D[x.dev.ID] == nil {
				D[x.dev.ID] = &dv{ID: x.dev.ID, Name: x.dev.Name}
			}
			D[x.dev.ID].On, D[x.dev.ID].Wait = x.from, x.wait
		}
		L := []*dv{}
		for _, d := range D {
			L = append(L, d)
		}
		sort.Slice(L, func(i, j int) bool {
			if (L[i].On != "") != (L[j].On != "") {
				return L[i].On != ""
			}
			return L[i].Last > L[j].Last || L[i].Last == L[j].Last && L[i].ID < L[j].ID
		})
		o := map[string]any{"v": version, "name": s.cfg.Name, "code": code[:4] + "-" + code[4:], "left": left, "qr": bits, "ips": ad, "port": s.port, "rights": s.cfg.Rights, "devices": L, "log": s.log, "warn": s.inErr, "auto": au, "canauto": can}
		s.mu.Unlock()
		w.Header().Set("Cache-Control", "no-store")
		json.NewEncoder(w).Encode(o)
	})
	m.HandleFunc("POST /do", func(w http.ResponseWriter, r *http.Request) {
		var q struct {
			A, ID, Name, K string
			On             bool
		}
		if !ok(r) || json.NewDecoder(io.LimitReader(r.Body, 5000)).Decode(&q) != nil {
			http.Error(w, "no", 403)
			return
		}
		var end []*Session
		s.mu.Lock()
		switch q.A {
		case "right":
			p := map[string]*bool{"input": &s.cfg.Rights.Input, "clip": &s.cfg.Rights.Clip, "files": &s.cfg.Rights.Files, "power": &s.cfg.Rights.Power, "ask": &s.cfg.Rights.Ask}[q.K]
			if p != nil {
				*p = q.On
				s.save()
			}
			for x := range s.sessions {
				go x.send(map[string]any{"t": "rt", "r": rightsMap(s.cfg.Rights, s.inErr == "")})
			}
			if q.K == "input" && !q.On {
				go s.in.Release()
			}
		case "name":
			if n := clean(q.Name, 40); n != "" {
				s.cfg.Name = n
				s.save()
			}
		case "code":
			s.codeAt = time.Time{}
		case "remove":
			for i, d := range s.cfg.Devices {
				if d.ID == q.ID {
					s.cfg.Devices = append(s.cfg.Devices[:i:i], s.cfg.Devices[i+1:]...)
					break
				}
			}
			s.save()
			fallthrough
		case "drop":
			for x := range s.sessions {
				if x.dev.ID == q.ID {
					end = append(end, x)
				}
			}
		case "answer":
			for x := range s.sessions {
				if x.dev.ID == q.ID && x.wait {
					select {
					case x.allow <- q.On:
					default:
					}
				}
			}
		case "auto":
			go setAutostart(q.On)
		case "stopall":
			for x := range s.sessions {
				end = append(end, x)
			}
			go s.in.Release()
		case "quit":
			go func() { time.Sleep(200 * time.Millisecond); s.stop() }()
		}
		s.mu.Unlock()
		for _, x := range end {
			x.no("removed")
			x.link.close()
		}
		w.Write([]byte("{}"))
	})
	go (&http.Server{Handler: m, ReadHeaderTimeout: 10 * time.Second, ErrorLog: log.New(io.Discard, "", 0)}).Serve(l)
	return "http://" + host + "/#" + s.mkey, nil
}
