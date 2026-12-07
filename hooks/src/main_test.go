package main

import (
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func forwardReplyWords(transcript string) int {
	turns := []int{0}
	for _, line := range strings.Split(transcript, "\n") {
		var row map[string]any
		if json.Unmarshal([]byte(line), &row) != nil {
			continue
		}
		message, _ := row["message"].(map[string]any)
		content := message["content"]
		if row["type"] == "user" && row["isMeta"] != true {
			_, typed := content.(string)
			if blocks, ok := content.([]any); ok {
				typed = true
				for _, item := range blocks {
					if block, ok := item.(map[string]any); ok && block["type"] == "tool_result" {
						typed = false
					}
				}
			}
			if typed {
				turns = append(turns, 0)
			}
		}
		if row["type"] == "assistant" {
			if blocks, ok := content.([]any); ok {
				for _, item := range blocks {
					if block, ok := item.(map[string]any); ok && block["type"] == "text" {
						text, _ := block["text"].(string)
						turns[len(turns)-1] += len(strings.Fields(text))
					}
				}
			}
		}
	}
	for i := len(turns) - 1; i >= 0; i-- {
		if turns[i] > 0 {
			return turns[i]
		}
	}
	return 0
}

func TestLastReplyWords(t *testing.T) {
	prompt := `{"type":"user","message":{"content":"question"}}`
	answer := `{"type":"assistant","message":{"content":[{"type":"text","text":"one two three"},{"type":"thinking","text":"ignored words"}]}}`
	tool := `{"type":"user","message":{"content":[{"type":"tool_result"}]}}`
	meta := `{"type":"user","isMeta":true,"message":{"content":"note"}}`
	listPrompt := `{"type":"user","message":{"content":[{"type":"text","text":"question"}]}}`
	cases := []struct {
		name      string
		lines     []string
		separator string
		want      int
	}{
		{"empty", nil, "\n", 0},
		{"no reply", []string{prompt, meta, tool}, "\n", 0},
		{"unterminated final line", []string{prompt, answer}, "\n", 3},
		{"final newline", []string{prompt, answer, ""}, "\n", 3},
		{"skip empty turns", []string{prompt, answer, prompt, prompt}, "\n", 3},
		{"latest turn", []string{prompt, answer, answer, listPrompt, answer}, "\n", 3},
		{"tools and meta stay in turn", []string{prompt, answer, tool, answer, meta, answer}, "\n", 9},
		{"crlf blank and invalid lines", []string{prompt, answer, "", "broken json", answer, ""}, "\r\n", 6},
		{"before first prompt", []string{answer, prompt}, "\n", 3},
		{"long line", []string{prompt, `{"type":"assistant","message":{"content":[{"type":"text","text":"` + strings.Repeat("word ", 100) + `"}]}}`}, "\n", 100},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			transcript := strings.Join(tc.lines, tc.separator)
			want := forwardReplyWords(transcript)
			if want != tc.want {
				t.Fatalf("forward oracle = %d, hand count = %d", want, tc.want)
			}
			path := filepath.Join(t.TempDir(), "transcript.jsonl")
			if err := os.WriteFile(path, []byte(transcript), 0600); err != nil {
				t.Fatal(err)
			}
			for _, size := range []int{1, 7, 64, 65536} {
				got, err := lastReplyWords(path, size)
				if err != nil || got != want {
					t.Fatalf("block %d: got %d, %v; want %d", size, got, err, want)
				}
			}
		})
	}
}

func TestMissingTranscript(t *testing.T) {
	for _, path := range []string{"", filepath.Join(t.TempDir(), "missing")} {
		got, err := lastReplyWords(path, 7)
		if err != nil || got != 0 {
			t.Fatalf("got %d, %v; want no reply", got, err)
		}
	}
}
