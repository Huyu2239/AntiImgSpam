UV ?= uv
PYTHON ?= python3
APP ?= hello.py
RUN_DIR ?= .run
LOG_FILE ?= $(RUN_DIR)/hoister.log
PID_FILE ?= $(RUN_DIR)/hoister.pid
UV_CACHE_DIR ?= $(CURDIR)/.uv-cache

.PHONY: help install run daemon stop restart status logs check

help:
	@printf '%s\n' \
		'make install  - install dependencies via uv sync' \
		'make run      - run the bot in foreground' \
		'make daemon   - run the bot in background and write pid/log files' \
		'make stop     - stop the background process' \
		'make restart  - restart the background process' \
		'make status   - show background process status' \
		'make logs     - tail bot logs' \
		'make check    - compile sources for a quick syntax check'

install:
	UV_CACHE_DIR="$(UV_CACHE_DIR)" $(UV) sync

run:
	@mkdir -p "$(RUN_DIR)" "$(UV_CACHE_DIR)"
	UV_CACHE_DIR="$(UV_CACHE_DIR)" $(UV) run $(APP)

daemon:
	@mkdir -p "$(RUN_DIR)" "$(UV_CACHE_DIR)"
	@if [ -f "$(PID_FILE)" ] && ps -p "$$(cat "$(PID_FILE)")" >/dev/null 2>&1; then \
		echo "already running: $$(cat "$(PID_FILE)")"; \
		exit 0; \
	fi
	@nohup env UV_CACHE_DIR="$(UV_CACHE_DIR)" $(UV) run $(APP) > "$(LOG_FILE)" 2>&1 < /dev/null & echo $$! > "$(PID_FILE)"
	@sleep 2
	@if ps -p "$$(cat "$(PID_FILE)")" >/dev/null 2>&1; then \
		echo "started: $$(cat "$(PID_FILE)")"; \
	else \
		echo "failed to start"; \
		tail -n 40 "$(LOG_FILE)" 2>/dev/null || true; \
		rm -f "$(PID_FILE)"; \
		exit 1; \
	fi

stop:
	@if [ ! -f "$(PID_FILE)" ]; then \
		echo "not running"; \
		exit 0; \
	fi
	@if ps -p "$$(cat "$(PID_FILE)")" >/dev/null 2>&1; then \
		kill "$$(cat "$(PID_FILE)")"; \
		echo "stopped: $$(cat "$(PID_FILE)")"; \
	else \
		echo "stale pid file removed"; \
	fi
	@rm -f "$(PID_FILE)"

restart: stop daemon

status:
	@if [ -f "$(PID_FILE)" ] && ps -p "$$(cat "$(PID_FILE)")" >/dev/null 2>&1; then \
		echo "running: $$(cat "$(PID_FILE)")"; \
	else \
		echo "not running"; \
	fi

logs:
	@mkdir -p "$(RUN_DIR)"
	@touch "$(LOG_FILE)"
	tail -f "$(LOG_FILE)"

check:
	$(PYTHON) -m compileall hoister hello.py
