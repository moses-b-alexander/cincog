"""Score a finite Decision on a loopback llama.cpp server using native next-token probabilities."""
import base64
import gzip
import hashlib
from http.client import HTTPConnection, HTTPException
import json
import math
import random
import re

from .choices import UnsupportedChoiceForm, action_catalog, select_option


class UnsupportedTokenMenu(UnsupportedChoiceForm):
    """The tokenizer or slot context cannot represent this particular menu."""
    has_preflight_receipt = True


def _http(port, path, body):
    conn = HTTPConnection("127.0.0.1", port, timeout=180)
    try:
        conn.request("GET" if body is None else "POST", path,
                     None if body is None else json.dumps(body).encode(), {"Content-Type": "application/json"})
        response = conn.getresponse()
        raw = response.read()
        if path == "/completion":
            return {"status": response.status, "gzip_base64": base64.b64encode(
                gzip.compress(raw, compresslevel=1, mtime=0)).decode("ascii")}
        return {"status": response.status, "text": raw.decode("utf-8")}
    except (OSError, HTTPException, UnicodeError) as exc:
        return {"transport_error": type(exc).__name__}
    finally:
        conn.close()


def _messages(request, catalog):
    visible = {k: request[k] for k in ("role", "observation", "objective", "instruction")}
    visible["choices"] = {str(i): command for i, command in enumerate(catalog.values(), 1)}
    return [{"role": "system", "content": "Choose an offered action. Answer with its assigned decimal code alone."},
            {"role": "user", "content": json.dumps(visible, ensure_ascii=False, separators=(",", ":"))}]


def _distribution(scores, code_ids, catalog, vocab):
    labels = list(catalog)
    by_id = {tid: (labels[i], str(i + 1).encode()) for i, tid in enumerate(code_ids)}
    logps = {}
    if len(scores) != vocab:
        raise ValueError("incomplete vocabulary readout from llama.cpp")
    seen = set()
    vocabulary_weights = []
    for row in scores:
        tid = row["id"]
        if type(tid) is not int or not 0 <= tid < vocab or tid in seen:
            raise ValueError("invalid or duplicate score token ID")
        seen.add(tid)
        lp = row["logprob"]
        if type(lp) not in (float, int) or not math.isfinite(lp) or lp > 0:
            raise ValueError("invalid vocabulary log probability")
        vocabulary_weights.append(math.exp(lp))
        if tid in by_id:
            label, piece = by_id[tid]
            if row["bytes"] != list(piece):
                raise ValueError("code token bytes disagree with its decimal label")
            logps[label] = lp
    vocab_mass = math.fsum(vocabulary_weights)
    if not math.isclose(vocab_mass, 1.0, rel_tol=0, abs_tol=0.001):
        raise ValueError("reported vocabulary probabilities do not sum to one")
    if len(logps) != len(labels):
        raise ValueError("missing scores for offered actions")
    maximum = max(logps.values())
    weights = {label: math.exp(logps[label] - maximum) for label in labels}
    total = math.fsum(weights.values())
    log_mass = maximum + math.log(total)
    if log_mass > 0.001:
        raise ValueError("reported token probabilities exceed unit vocabulary mass")
    return {k: v / total for k, v in weights.items()}, log_mass, vocab_mass


class LlamaCppDecision:
    """Use one coded, finite readout for any public Decision's role, spec and tool forms."""

    def __init__(self, model, *, port=8080, selection="argmax", seed=61101, transport=None):
        if not isinstance(model, str) or not model.strip() or type(port) is not int or not 1 <= port <= 65535:
            raise ValueError("supply a model alias and a loopback server port")
        if selection not in ("argmax", "sample") or type(seed) is not int:
            raise ValueError("expected argmax or sample and an integer seed")
        self.model = model
        self.port = port
        self.selection = selection
        self.seed = seed
        self.rng = random.Random(seed)
        self.transport = transport or (lambda path, body: _http(self.port, path, body))
        self.wire = []
        self.runtime = None

    def identity(self):
        return {"provider": "local_llama_next_token", "model": self.model, "port": self.port,
                "selection": self.selection, "selection_seed": self.seed if self.selection == "sample" else None}

    def __call__(self, request):
        catalog = action_catalog(request["schema"])
        wire = {"calls": []}
        self.wire.append(wire)

        def query(path, body=None):
            receipt = self.transport(path, body)
            wire["calls"].append({"path": path, "body": body, "receipt": receipt})
            if receipt.get("status") != 200:
                raise ConnectionError(f"llama.cpp {path} failed: {receipt.get('status', receipt.get('transport_error'))}")
            if "gzip_base64" in receipt:
                return json.loads(gzip.decompress(base64.b64decode(receipt["gzip_base64"], validate=True)))
            return json.loads(receipt["text"])

        try:
            probs, log_mass, vocab_mass = self._score(query, request, catalog, wire)
        except UnsupportedTokenMenu as exc:
            wire["preflight_error"] = str(exc)
            raise
        except (ValueError, TypeError, KeyError, IndexError) as exc:
            wire["invalid_response"] = str(exc)
            return ""
        maximum = max(catalog, key=probs.__getitem__)
        selected = select_option(catalog, probs, maximum, self.selection, self.rng)
        wire.update(resolved_model=self.model, probabilities=probs, menu_mass=math.exp(log_mass),
                    log_menu_mass=log_mass, vocabulary_mass=vocab_mass, selected_option=selected)
        return json.dumps(catalog[selected], separators=(",", ":"))

    def _score(self, query, request, catalog, wire):
        models = query("/v1/models")["data"]
        model = next((m for m in models if m["id"] == self.model), None)
        if len(models) != 1 or model is None:
            raise ValueError("expected a single loaded llama.cpp model matching the specified alias")
        vocab = model["meta"]["n_vocab"]
        props = query("/props")
        ctx = props["default_generation_settings"]["n_ctx"]
        if type(vocab) is not int or vocab < 1 or type(ctx) is not int or ctx < 2:
            raise ValueError("server did not provide its vocabulary and slot context sizes")
        model_path = props["model_path"]
        blob = re.search(r"(?:^|[/\\\\])sha256-([a-fA-F0-9]{64})$", model_path)
        runtime = {"model_path": model_path, "blob_digest_from_name": blob[1] if blob else None,
                   "model_metadata": model["meta"], "build": props["build_info"],
                   "template_sha256": hashlib.sha256(props["chat_template"].encode()).hexdigest()}
        wire["runtime"] = runtime
        if self.runtime is None:
            self.runtime = runtime
        elif self.runtime != runtime:
            raise ValueError("model or tokenizer binding changed within this participant")
        prompt = query("/apply-template", {"messages": _messages(request, catalog)})["prompt"]
        if not isinstance(prompt, str) or not prompt:
            raise ValueError("server returned no rendered prompt")

        def tokenize(text):
            return query("/tokenize", {"content": text, "add_special": True, "parse_special": True})["tokens"]

        prefix = tokenize(prompt)
        if (not isinstance(prefix, list) or not prefix
                or any(type(t) is not int or not 0 <= t < vocab for t in prefix)):
            raise ValueError("invalid prompt token IDs")
        if len(prefix) + 1 > ctx:
            raise UnsupportedTokenMenu("decision exceeds the model's slot context")
        code_ids = []
        for i in range(1, len(catalog) + 1):
            joined = tokenize(prompt + str(i))
            if not isinstance(joined, list) or any(type(t) is not int or not 0 <= t < vocab for t in joined):
                raise ValueError("invalid tokenization reply")
            if len(joined) != len(prefix) + 1 or joined[:-1] != prefix:
                raise UnsupportedTokenMenu(f"code {i} is not a single token at the answer position")
            code_ids.append(joined[-1])
        if len(set(code_ids)) != len(code_ids):
            raise UnsupportedTokenMenu("codes must map to distinct vocabulary tokens")
        wire["code_token_ids"] = code_ids
        controls = {"n_predict": 1, "n_probs": vocab, "post_sampling_probs": False, "temperature": 1.0,
                    "top_k": 0, "top_p": 1.0, "min_p": 0.0, "repeat_penalty": 1.0,
                    "presence_penalty": 0.0, "frequency_penalty": 0.0, "dry_multiplier": 0.0,
                    "typical_p": 1.0, "mirostat": 0, "xtc_probability": 0.0,
                    "grammar": "", "logit_bias": [], "seed": 0}
        raw = query("/completion", {"prompt": prefix, **controls})
        effective = raw["generation_settings"]
        if any(k not in effective or effective[k] != v for k, v in controls.items()):
            raise ValueError("effective readout settings differ from the request")
        steps = raw["completion_probabilities"]
        if (raw["prompt"] != prompt or raw["model"] != self.model or raw["truncated"] is not False or raw["tokens_predicted"] != 1
                or raw["tokens_evaluated"] != len(prefix) or len(steps) != 1):
            raise ValueError("model, context or output position differs from the requested decision")
        return _distribution(steps[0]["top_logprobs"], code_ids, catalog, vocab)


def replay(binding, wires, run):
    """Rebuild tokenization, codebook, scores and played actions without contacting a server."""
    calls = iter(call for wire in wires for call in wire["calls"])
    mismatch = False

    def transport(path, body):
        nonlocal mismatch
        call = next(calls, None)
        if call is None or call["path"] != path or json.dumps(call["body"]) != json.dumps(body):
            mismatch = True
            raise ValueError("next-token request differs from saved receipt")
        return call["receipt"]

    participant = LlamaCppDecision(binding["model"], port=binding["port"], selection=binding["selection"],
                                   seed=binding["selection_seed"] if binding["selection"] == "sample" else 0,
                                   transport=transport)
    if participant.identity() != binding:
        raise ValueError("invalid next-token binding")
    trace = run(participant)
    if (mismatch or next(calls, None) is not None
            or json.dumps(participant.wire, sort_keys=True) != json.dumps(wires, sort_keys=True)):
        raise ValueError("next-token replay differs from saved evidence")
    return trace
