#!/usr/bin/env python3
"""
Tavily API Round-Robin Query Tool
Automatically rotates between multiple keys; on single key failure, switches to the next.

Configuration:
  Create tavily_keys.py in the same directory with contents:
  TAVILY_KEYS = ["tvly-YOUR_KEY_1", "tvly-YOUR_KEY_2", ...]

  Get a key: https://tavily.com/ (free tier: 1000 requests/month/key)
"""
import json
import os
import urllib.request

_DIR = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(_DIR, ".tavily_state.json")

# Load keys
try:
    from tavily_keys import TAVILY_KEYS
except ImportError:
    TAVILY_KEYS = []


def _check_keys():
    if not TAVILY_KEYS:
        raise RuntimeError(
            "Tavily API key not configured.\n"
            "Please create tavily_keys.py in the tools/ directory:\n"
            "  TAVILY_KEYS = [\"tvly-YOUR_KEY_HERE\"]\n"
            "Get a key: https://tavily.com/"
        )


def _load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f:
            return json.load(f)
    return {"current_index": 0}


def _save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f)


def tavily_search(query, search_depth="advanced", max_results=5, include_answer=True):
    """Tavily search with round-robin key rotation"""
    _check_keys()
    state = _load_state()
    start_index = state["current_index"]

    for attempt in range(len(TAVILY_KEYS)):
        idx = (start_index + attempt) % len(TAVILY_KEYS)
        key = TAVILY_KEYS[idx]
        try:
            data = json.dumps({
                "api_key": key,
                "query": query,
                "search_depth": search_depth,
                "include_answer": include_answer,
                "max_results": max_results,
            }).encode()
            req = urllib.request.Request(
                "https://api.tavily.com/search",
                data=data,
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                result = json.loads(resp.read())
            state["current_index"] = (idx + 1) % len(TAVILY_KEYS)
            _save_state(state)
            return result
        except urllib.error.HTTPError as e:
            if e.code in (429, 401):
                continue
            raise
        except Exception:
            continue

    raise RuntimeError("All Tavily API keys are exhausted or unavailable")


def tavily_extract(urls):
    """Tavily content extraction with round-robin key rotation"""
    _check_keys()
    state = _load_state()
    start_index = state["current_index"]

    for attempt in range(len(TAVILY_KEYS)):
        idx = (start_index + attempt) % len(TAVILY_KEYS)
        key = TAVILY_KEYS[idx]
        try:
            data = json.dumps({"api_key": key, "urls": urls}).encode()
            req = urllib.request.Request(
                "https://api.tavily.com/extract",
                data=data,
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                result = json.loads(resp.read())
            state["current_index"] = (idx + 1) % len(TAVILY_KEYS)
            _save_state(state)
            return result
        except urllib.error.HTTPError as e:
            if e.code in (429, 401):
                continue
            raise
        except Exception:
            continue

    raise RuntimeError("All Tavily API keys are exhausted or unavailable")
