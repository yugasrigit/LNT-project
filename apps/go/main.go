// Task REST API (Go, standard library only).
package main

import (
	"context"
	"encoding/json"
	"errors"
	"log"
	"net/http"
	"os/signal"
	"slices"
	"strconv"
	"strings"
	"sync"
	"syscall"
	"time"
)

type Task struct {
	ID    int    `json:"id"`
	Title string `json:"title"`
	Done  bool   `json:"done"`
}

var (
	mu     sync.Mutex
	tasks  = map[int]Task{}
	nextID = 1
)

func reply(w http.ResponseWriter, code int, v any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(code)
	_ = json.NewEncoder(w).Encode(v)
}

func fail(w http.ResponseWriter, code int, msg string) {
	reply(w, code, map[string]string{"error": msg})
}

func health(w http.ResponseWriter, _ *http.Request) {
	reply(w, http.StatusOK, map[string]string{"status": "ok"})
}

func list(w http.ResponseWriter, _ *http.Request) {
	mu.Lock()
	out := make([]Task, 0, len(tasks))
	for _, t := range tasks {
		out = append(out, t)
	}
	mu.Unlock()
	slices.SortFunc(out, func(a, b Task) int { return a.ID - b.ID })
	reply(w, http.StatusOK, out)
}

func create(w http.ResponseWriter, r *http.Request) {
	var in struct {
		Title string `json:"title"`
	}
	err := json.NewDecoder(http.MaxBytesReader(w, r.Body, 4096)).Decode(&in)
	if err != nil || strings.TrimSpace(in.Title) == "" {
		fail(w, http.StatusBadRequest, "title is required")
		return
	}
	mu.Lock()
	t := Task{ID: nextID, Title: in.Title}
	tasks[t.ID] = t
	nextID++
	mu.Unlock()
	reply(w, http.StatusCreated, t)
}

func get(w http.ResponseWriter, r *http.Request) {
	id, _ := strconv.Atoi(r.PathValue("id"))
	mu.Lock()
	t, ok := tasks[id]
	mu.Unlock()
	if !ok {
		fail(w, http.StatusNotFound, "not found")
		return
	}
	reply(w, http.StatusOK, t)
}

func remove(w http.ResponseWriter, r *http.Request) {
	id, _ := strconv.Atoi(r.PathValue("id"))
	mu.Lock()
	_, ok := tasks[id]
	delete(tasks, id)
	mu.Unlock()
	if !ok {
		fail(w, http.StatusNotFound, "not found")
		return
	}
	w.WriteHeader(http.StatusNoContent)
}

func main() {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /health", health)
	mux.HandleFunc("GET /api/tasks", list)
	mux.HandleFunc("POST /api/tasks", create)
	mux.HandleFunc("GET /api/tasks/{id}", get)
	mux.HandleFunc("DELETE /api/tasks/{id}", remove)

	srv := &http.Server{Addr: ":8080", Handler: mux, ReadHeaderTimeout: 5 * time.Second}
	ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
	defer stop()
	go func() {
		<-ctx.Done()
		c, cancel := context.WithTimeout(context.Background(), 5*time.Second)
		defer cancel()
		_ = srv.Shutdown(c)
	}()
	if err := srv.ListenAndServe(); !errors.Is(err, http.ErrServerClosed) {
		log.Fatal(err)
	}
}
