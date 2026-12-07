package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"strconv"
	"strings"
)

func readJSON(path string) map[string]any {
	data, err := os.ReadFile(path)
	var fields map[string]any
	if err != nil || json.Unmarshal(data, &fields) != nil {
		return nil
	}
	return fields
}

func claudeDirs(cwd string) ([]string, error) {
	home, err := os.UserHomeDir()
	if err != nil {
		return nil, err
	}
	dirs := []string{filepath.Join(home, ".claude")}
	if cwd != "" {
		dirs = append(dirs, filepath.Join(cwd, ".claude"))
	}
	return dirs, nil
}

func frontmatter(path string) map[string]string {
	fields := map[string]string{}
	data, err := os.ReadFile(path)
	if err != nil {
		return fields
	}
	lines := strings.Split(strings.ReplaceAll(string(data), "\r\n", "\n"), "\n")
	if strings.TrimSpace(lines[0]) != "---" {
		return fields
	}
	for _, line := range lines[1:] {
		if strings.TrimSpace(line) == "---" {
			break
		}
		key, value, ok := strings.Cut(line, ":")
		if !ok {
			continue
		}
		value = strings.TrimSpace(value)
		if len(value) >= 2 && value[0] == value[len(value)-1] && (value[0] == '\'' || value[0] == '"') {
			value = value[1 : len(value)-1]
		}
		fields[strings.TrimSpace(key)] = value
	}
	return fields
}

func styleFields(style string, dirs []string) map[string]string {
	name := style
	if index := strings.LastIndex(style, ":"); index >= 0 {
		plugin := style[:index]
		name = style[index+1:]
		root := os.Getenv("CLAUDE_PLUGIN_ROOT")
		if root == "" || readJSON(filepath.Join(root, ".claude-plugin", "plugin.json"))["name"] != plugin {
			return nil
		}
		dirs = []string{root}
	}
	var found map[string]string
	for _, dir := range dirs {
		// ReadDir sorts by filename, so the last matching style wins.
		entries, _ := os.ReadDir(filepath.Join(dir, "output-styles"))
		for _, entry := range entries {
			if !strings.HasSuffix(entry.Name(), ".md") {
				continue
			}
			fields := frontmatter(filepath.Join(dir, "output-styles", entry.Name()))
			fileName, exists := fields["name"]
			if !exists {
				fileName = strings.TrimSuffix(entry.Name(), ".md")
			}
			if fileName == name {
				found = fields
			}
		}
	}
	return found
}

func truthy(value any) bool {
	switch v := value.(type) {
	case nil:
		return false
	case bool:
		return v
	case string:
		return v != ""
	case float64:
		return v != 0
	case []any:
		return len(v) != 0
	case map[string]any:
		return len(v) != 0
	}
	return true
}

func isPrompt(row map[string]any) bool {
	if row["type"] != "user" || truthy(row["isMeta"]) {
		return false
	}
	message, _ := row["message"].(map[string]any)
	switch content := message["content"].(type) {
	case string:
		return true
	case []any:
		for _, item := range content {
			block, _ := item.(map[string]any)
			if block["type"] == "tool_result" {
				return false
			}
		}
		return true
	}
	return false
}

func assistantWords(row map[string]any) int {
	if row["type"] != "assistant" {
		return 0
	}
	message, _ := row["message"].(map[string]any)
	content, _ := message["content"].([]any)
	words := 0
	for _, item := range content {
		block, _ := item.(map[string]any)
		if block["type"] == "text" {
			text, _ := block["text"].(string)
			words += len(strings.Fields(text))
		}
	}
	return words
}

func lastReplyWords(path string, blockSize int) (int, error) {
	if path == "" {
		return 0, nil
	}
	file, err := os.Open(path)
	if os.IsNotExist(err) {
		return 0, nil
	}
	if err != nil {
		return 0, err
	}
	defer file.Close()
	info, err := file.Stat()
	if err != nil {
		return 0, err
	}
	words := 0
	err = eachLineFromEnd(file, info.Size(), blockSize, func(line []byte) (stop bool) {
		var row map[string]any
		if json.Unmarshal(line, &row) != nil {
			return false
		}
		if isPrompt(row) {
			return words > 0
		}
		words += assistantWords(row)
		return false
	})
	if err != nil {
		return 0, err
	}
	return words, nil
}

func eachLineFromEnd(file io.ReaderAt, size int64, blockSize int, visit func(line []byte) (stop bool)) error {
	buffer := make([]byte, blockSize)
	var unfinished []byte
	for position := size; position > 0; {
		length := min(int64(blockSize), position)
		position -= length
		if _, err := file.ReadAt(buffer[:length], position); err != nil {
			return err
		}
		data := append(append([]byte{}, buffer[:length]...), unfinished...)
		end := len(data)
		for {
			index := bytes.LastIndexByte(data[:end], '\n')
			if index < 0 {
				break
			}
			if visit(data[index+1 : end]) {
				return nil
			}
			end = index
		}
		unfinished = data[:end]
	}
	visit(unfinished)
	return nil
}

func pastLimit(words int, limit string) bool {
	if limit == "" || strings.IndexFunc(limit, func(r rune) bool { return r < '0' || r > '9' }) >= 0 {
		return false
	}
	threshold, err := strconv.Atoi(limit)
	return err == nil && words > threshold
}

func handle(payload map[string]any) (any, error) {
	if payload["hook_event_name"] != "UserPromptSubmit" {
		return nil, nil
	}
	cwd, _ := payload["cwd"].(string)
	dirs, err := claudeDirs(cwd)
	if err != nil {
		return nil, err
	}
	var selected any
	for _, dir := range dirs {
		for _, name := range []string{"settings.json", "settings.local.json"} {
			if value := readJSON(filepath.Join(dir, name))["outputStyle"]; truthy(value) {
				selected = value
			}
		}
	}
	if !truthy(selected) {
		return nil, nil
	}
	style, ok := selected.(string)
	if !ok {
		return nil, fmt.Errorf("outputStyle must be a string")
	}
	fields := styleFields(style, dirs)
	if fields["nudge"] == "" {
		return nil, nil
	}
	transcript, _ := payload["transcript_path"].(string)
	words, err := lastReplyWords(transcript, 64*1024)
	if err != nil {
		return nil, err
	}
	if words > 0 && !pastLimit(words, fields["nudge-after-words"]) {
		return nil, nil
	}
	name, exists := fields["name"]
	if !exists {
		name = style
	}
	text := fmt.Sprintf("The user's output style is %s. Reminder from it (added by the output-style-nudge hook):\n%s", name, fields["nudge"])
	return map[string]any{"hookSpecificOutput": map[string]string{"hookEventName": "UserPromptSubmit", "additionalContext": text}}, nil
}

func run() error {
	data, err := io.ReadAll(os.Stdin)
	if err != nil {
		return err
	}
	var payload map[string]any
	if err := json.Unmarshal(data, &payload); err != nil {
		return fmt.Errorf("invalid stdin JSON")
	}
	if payload == nil {
		return fmt.Errorf("stdin JSON must be an object")
	}
	result, err := handle(payload)
	if err != nil || result == nil {
		return err
	}
	encoded, err := json.Marshal(result)
	if err == nil {
		_, err = os.Stdout.Write(encoded)
	}
	return err
}

func main() {
	if err := run(); err != nil {
		fmt.Fprintln(os.Stderr, "output-style-nudge:", strings.Join(strings.Fields(err.Error()), " "))
		os.Exit(1)
	}
}
