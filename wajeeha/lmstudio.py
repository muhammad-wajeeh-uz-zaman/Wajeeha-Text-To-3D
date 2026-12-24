"""Tiny OpenAI-compatible client for LM Studio's local server (streaming)."""
import json
import re
import threading
import time

import requests

from . import prompts


class LMStudioError(Exception):
    pass


def normalize_base(url: str) -> str:
    url = (url or "").strip().rstrip("/")
    if not url:
        url = "http://localhost:1234"
    if not re.match(r"^https?://", url):
        url = "http://" + url
    if not url.endswith("/v1"):
        url += "/v1"
    return url


class LMStudioClient:
    def __init__(self, base_url, api_key="lm-studio", timeout=600):
        self.base = normalize_base(base_url)
        self.timeout = timeout
        self.headers = {"Content-Type": "application/json"}
        if api_key:
            self.headers["Authorization"] = "Bearer " + api_key

    # ---------------------------------------------------------------- discovery
    def list_models(self):
        try:
            r = requests.get(self.base + "/models", headers=self.headers, timeout=6)
        except requests.ConnectionError:
            raise LMStudioError(self._offline_msg())
        except requests.Timeout:
            raise LMStudioError("LM Studio did not answer in time.")
        if r.status_code != 200:
            raise LMStudioError("LM Studio answered HTTP %d: %s" % (r.status_code, r.text[:200]))
        ids = [m.get("id", "") for m in r.json().get("data", [])]
        return [i for i in ids if i and "embed" not in i.lower()]

    def ping(self):
        """-> (ok, message, models)"""
        try:
            models = self.list_models()
            return True, "Connected - %d model(s) available" % len(models), models
        except LMStudioError as exc:
            return False, str(exc), []
        except Exception as exc:
            return False, "Unexpected error: %s" % exc, []

    def model_types(self):
        """LM Studio's richer endpoint tells vision models ('vlm') from text models ('llm'). {} if unavailable."""
        try:
            r = requests.get(self.base[:-3] + "/api/v0/models", headers=self.headers, timeout=6)
            if r.status_code == 200:
                return {m.get("id"): m.get("type") for m in r.json().get("data", [])}
        except Exception:
            pass
        return {}

    def _offline_msg(self):
        return ("Can't reach LM Studio at %s.\nOpen LM Studio -> Developer tab -> Start Server "
                "(and make sure the port matches Settings)." % self.base)

    # ---------------------------------------------------------------- generation
    def generate(self, model, header, text, mode="chat", temperature=0.0, max_tokens=15000,
                 on_token=None, cancel: threading.Event = None, images=None):
        """Streams the completion. Returns (text, stats dict). Raises LMStudioError."""
        user = prompts.user_message(header, text)
        if images:
            # image input only works through the chat endpoint (LM Studio places the vision tokens itself)
            url = self.base + "/chat/completions"
            payload = {"model": model, "messages": prompts.chat_messages_images(header, images), "stream": True,
                       "temperature": temperature, "max_tokens": max_tokens}
        elif mode == "raw":
            url = self.base + "/completions"
            payload = {"model": model, "prompt": prompts.raw_prompt(user), "stream": True,
                       "temperature": temperature, "max_tokens": max_tokens, "stop": ["<|im_end|>"]}
        else:
            url = self.base + "/chat/completions"
            payload = {"model": model, "messages": prompts.chat_messages(user), "stream": True,
                       "temperature": temperature, "max_tokens": max_tokens}

        try:
            resp = requests.post(url, headers=self.headers, data=json.dumps(payload), stream=True,
                                 timeout=(8, self.timeout))
        except requests.ConnectionError:
            raise LMStudioError(self._offline_msg())
        except requests.Timeout:
            raise LMStudioError("LM Studio took too long to respond.")

        if resp.status_code != 200:
            raise LMStudioError(self._explain_http(resp, model, bool(images)))

        # Allow instant cancel even while LM Studio is still processing the prompt.
        done = threading.Event()

        def watchdog():
            while not done.is_set():
                if cancel is not None and cancel.is_set():
                    try:
                        resp.close()
                    except Exception:
                        pass
                    return
                time.sleep(0.15)

        threading.Thread(target=watchdog, daemon=True).start()

        parts, n_tok, finish = [], 0, None
        t_first = None
        t0 = time.time()
        try:
            for raw in resp.iter_lines(decode_unicode=True):
                if cancel is not None and cancel.is_set():
                    break
                if not raw or not raw.startswith("data:"):
                    continue
                data = raw[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    obj = json.loads(data)
                except ValueError:
                    continue
                if "error" in obj:
                    err = obj["error"]
                    raise LMStudioError(err.get("message", str(err)) if isinstance(err, dict) else str(err))
                ch = (obj.get("choices") or [{}])[0]
                piece = (ch.get("delta") or {}).get("content") if (mode != "raw" or images) else ch.get("text")
                if piece:
                    if t_first is None:
                        t_first = time.time()
                    parts.append(piece)
                    n_tok += 1
                    if on_token:
                        on_token(piece)
                if ch.get("finish_reason"):
                    finish = ch["finish_reason"]
        except (requests.RequestException, AttributeError, ValueError) as exc:
            if cancel is None or not cancel.is_set():
                raise LMStudioError("Connection to LM Studio was interrupted: %s" % exc)
        finally:
            done.set()
            try:
                resp.close()
            except Exception:
                pass

        dt = max(time.time() - (t_first or t0), 1e-6)
        stats = {"tokens": n_tok, "seconds": time.time() - t0, "tok_per_s": n_tok / dt if n_tok else 0.0,
                 "finish": finish, "cancelled": bool(cancel is not None and cancel.is_set())}
        return "".join(parts), stats

    def _explain_http(self, resp, model, had_images=False):
        try:
            body = resp.json()
            err = body.get("error", body)
            msg = err.get("message") if isinstance(err, dict) else str(err)
        except Exception:
            msg = resp.text[:300]
        low = (msg or "").lower()
        if had_images and any(k in low for k in ("image", "vision", "mmproj", "multimodal", "multi-modal")):
            return ("LM Studio says this model cannot take images.\n"
                    "Put the matching mmproj file (mmproj-Q8_0.gguf or mmproj-f16.gguf from the GGUF page) in the "
                    "SAME folder as the model's .gguf, reload the model in LM Studio until it shows the vision "
                    "(eye) badge, then try again.\n\nServer said: %s" % msg)
        if resp.status_code in (400, 404) and ("model" in low and ("not" in low or "found" in low or "load" in low)):
            return ("LM Studio could not find / load the model '%s'.\nLoad it in LM Studio (or enable "
                    "Just-in-Time loading) and pick the exact name in Settings -> Models.\n\nServer said: %s"
                    % (model, msg))
        return "LM Studio returned HTTP %d: %s" % (resp.status_code, msg)
