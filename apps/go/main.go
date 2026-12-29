// Task REST API in Go.
package main

import (
	"encoding/json"
	"io"
	"log"
	"net/http"
	"slices"
	"strconv"
	"strings"
	"sync"
)

type Task struct {
	ID    int    `json:"id"`
	Title string `json:"title"`
}

var (
	lock   sync.Mutex
	tasks  = map[int]Task{}
	nextID = 1
)

func send(w http.ResponseWriter, status int, data any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	json.NewEncoder(w).Encode(data)
}

func health(w http.ResponseWriter, r *http.Request) {
	send(w, 200, map[string]string{"status": "ok"})
}

func listTasks(w http.ResponseWriter, r *http.Request) {
	lock.Lock()
	defer lock.Unlock()
	list := []Task{}
	for _, task := range tasks {
		list = append(list, task)
	}
	slices.SortFunc(list, func(a, b Task) int { return a.ID - b.ID })
	send(w, 200, list)
}

func addTask(w http.ResponseWriter, r *http.Request) {
	// The body must be exactly {"title": "some text"}.
	var body map[string]any
	data, err := io.ReadAll(http.MaxBytesReader(w, r.Body, 4096))
	ok := err == nil && json.Unmarshal(data, &body) == nil && len(body) == 1
	title, _ := body["title"].(string)
	if !ok || strings.TrimSpace(title) == "" {
		send(w, 400, map[string]string{"error": "title is required"})
		return
	}
	lock.Lock()
	defer lock.Unlock()
	task := Task{ID: nextID, Title: title}
	tasks[nextID] = task
	nextID++
	send(w, 201, task)
}

// oneTask handles both GET and DELETE for /api/tasks/{id}.
func oneTask(w http.ResponseWriter, r *http.Request) {
	id, _ := strconv.Atoi(r.PathValue("id"))
	lock.Lock()
	defer lock.Unlock()
	task, found := tasks[id]
	if !found {
		send(w, 404, map[string]string{"error": "not found"})
	} else if r.Method == "DELETE" {
		delete(tasks, id)
		w.WriteHeader(204)
	} else {
		send(w, 200, task)
	}
}

func main() {
	http.HandleFunc("GET /health", health)
	http.HandleFunc("GET /api/tasks", listTasks)
	http.HandleFunc("POST /api/tasks", addTask)
	http.HandleFunc("GET /api/tasks/{id}", oneTask)
	http.HandleFunc("DELETE /api/tasks/{id}", oneTask)
	log.Fatal(http.ListenAndServe(":8080", nil))
}
