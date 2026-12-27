// Independent oracle for the checked-in modern, whole-minute-offset cases.
package main

import (
	"crypto/sha256"
	"encoding/json"
	"fmt"
	"os"
	"slices"
	"time"
)

type vector struct {
	Zone, Wall, Through, Gap, Fold string
	Expected                       []string
	Invalid                        bool
}

func read(path string, target any) {
	data, err := os.ReadFile(path)
	if err != nil {
		panic(err)
	}
	if err = json.Unmarshal(data, target); err != nil {
		panic(err)
	}
}

func parse(layout, s string) time.Time {
	t, err := time.Parse(layout, s)
	if err != nil {
		panic(err)
	}
	return t
}

func main() {
	var bundle struct {
		Version string
		Zones   map[string]struct {
			TZIF   []byte
			SHA256 string
		}
	}
	var cases []vector
	read("data/zones.json", &bundle)
	read("tests/vectors.json", &cases)
	if bundle.Version != "2026c" || len(cases) != 9 {
		panic("wrong release or incomplete vectors")
	}
	const format = "2006-01-02T15:04:05"
	for i, v := range cases {
		entry, ok := bundle.Zones[v.Zone]
		if !ok || fmt.Sprintf("%x", sha256.Sum256(entry.TZIF)) != entry.SHA256 {
			panic("invalid zone bytes")
		}
		loc, err := time.LoadLocationFromTZData(v.Zone, entry.TZIF)
		if err != nil {
			panic(err)
		}
		wall := parse(format, v.Wall)
		clock := parse(time.RFC3339, v.Through)
		var candidates []time.Time
		for delta := -16 * time.Hour; delta <= 16*time.Hour; delta += time.Minute {
			instant := wall.Add(delta)
			if instant.In(loc).Format(format) == v.Wall {
				candidates = append(candidates, instant)
			}
		}
		invalid := len(candidates) == 0 && v.Gap == "reject"
		var got []string
		for j, t := range candidates {
			if t.After(clock) || v.Fold == "earlier" && j != 0 || v.Fold == "later" && j != len(candidates)-1 {
				continue
			}
			got = append(got, t.Format(time.RFC3339))
		}
		if invalid != v.Invalid || !slices.Equal(got, v.Expected) {
			panic(fmt.Sprintf("vector %d mismatch: %v invalid=%v", i, got, invalid))
		}
	}
	fmt.Println(len(cases), "shared scheduling vectors passed")
}
