import json
import unittest

from framework_lab.jev import replay
from framework_lab.ollama_decision import OllamaDecision
from studies import distribution


class NativeDecisionTests(unittest.TestCase):
    def test_native_choice_preserves_full_menu_and_replays_without_credentials(self):
        model = "test-native:fixture"

        def fixture(body):
            question = body["questions"]["decision"]
            self.assertEqual(question["criteria"], dict.fromkeys(distribution.WORDS))
            self.assertEqual(body["state"]["observation"], {"fragment": "fire"})
            probs = {w: float(w == "firework") for w in question["criteria"]}
            answer = {"type": "choice", "choice": "firework", "probabilities": probs, "confidence": 1}
            return {"status": 200, "response": json.dumps({"model": model, "answers": {"decision": answer}})}

        provider = OllamaDecision(model, selection="sample", seed=4, transport=fixture)
        run = lambda p: distribution.execute({"id": "trial", "fragment": "fire"}, p)
        trace = run(provider)
        self.assertEqual(trace["result"]["guess"], "firework")
        self.assertEqual(provider.identity()["provider"], "local_ollama_systemone")
        self.assertEqual(replay(provider.identity(), provider.wire, run), trace)
