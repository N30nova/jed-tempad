package main

import "strconv"

func itoa(i int) string { return strconv.Itoa(i) }

// Input is the mouse and keyboard of one operating system
type Input interface {
	Move(dx, dy int)
	MoveTo(x, y float64)                   // 0 to 1 across the main screen
	Wheel(x, y float64) (float64, float64) // 120 is one notch. Gives back how much was used
	Button(b string, down bool)
	Key(k string, down bool) bool
	Type(t string)
	Release()             // lets go of everything that is held
	OnText() (bool, bool) // is the pointer over a place for typing, and is that known at all
}

type noInput struct{}

func (noInput) Move(int, int)                         {}
func (noInput) MoveTo(float64, float64)               {}
func (noInput) Wheel(x, y float64) (float64, float64) { return x, y }
func (noInput) Button(string, bool)                   {}
func (noInput) Key(string, bool) bool                 { return false }
func (noInput) Type(string)                           {}
func (noInput) Release()                              {}
func (noInput) OnText() (bool, bool)                  { return false, false }
