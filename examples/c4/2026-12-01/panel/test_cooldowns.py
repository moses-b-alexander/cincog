import csv
import importlib.util
import json
from pathlib import Path
import sys
from unittest.mock import MagicMock

import pytest


PROTOCOL = Path(__file__).resolve().parent
ENGINE = Path(r"C:\Users\rudig\.codex\worktrees\c4-halves-011\cincog")


@pytest.fixture
def runner(monkeypatch):
    monkeypatch.setenv("CINCOG_PANEL_ENGINE", str(ENGINE))
    spec = importlib.util.spec_from_file_location("cooldown_panel_test", PROTOCOL / "run_panel.py")
    panel = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(panel)
    clock = MagicMock()
    elapsed = [0.0]
    clock.monotonic.side_effect = lambda: elapsed[0]
    clock.sleep.side_effect = lambda seconds: elapsed.__setitem__(0, elapsed[0]+seconds)
    monkeypatch.setattr(panel, "time", clock)
    return panel


@pytest.mark.parametrize("error,delay", [("CUDA error: shared object initialization failed",300),
                                         ("invalid template",1)])
def test_retry_preserves_wire_bytes_and_lease(runner,monkeypatch,tmp_path,error,delay):
    p = runner
    row = {"row":"1","checkpoint":"source","experiment":"study"}
    binding = {"served":"alias","served_digest":"abc","expected_context_length":4096}
    model = {"name":"alias","digest":"abc","context_length":4096,"size":100,"size_vram":50}
    state = {"models":[model]}
    monkeypatch.setattr(p,"ps",lambda:state.copy())
    def http(path, body):
        assert path == "/api/generate" and body["keep_alive"] == 0
        state["models"] = []
        return {"status":200}
    monkeypatch.setattr(p,"request",http)
    calls = []
    def native(body,cold,binding,folder):
        calls.append((p.time.monotonic(),p.wire_bytes(body),cold))
        state["models"] = [model]
        response = {"status":500,"response":error} if len(calls)==1 else {"status":200,"response":"ok"}
        return response,None
    monkeypatch.setattr(p,"native_request",native)
    def admit(body,receipt):
        if receipt["status"] != 200:
            raise ValueError(receipt["response"])
        return "x",{"x":1}
    monkeypatch.setattr(p,"admit",admit)
    result=p.issue(tmp_path,row,{"model":"alias"} ,binding,"key",{"owned":True,"last":model})
    assert result["status"]=="admitted" and result["attempt"]==2
    assert calls == [(0,b'{"model": "alias"}',False),(delay,b'{"model": "alias"}',delay==300)]
    events=[json.loads(line) for line in (tmp_path/"events.jsonl").read_text().splitlines()]
    assert events[0]["gpu_fault"] == (delay==300)
    if delay==300:
        assert events[-1]["kind"]=="cooldown_end" and events[-1]["elapsed_seconds"]==300


def test_one_run_two_idle_transitions(runner,monkeypatch,tmp_path):
    p=runner
    out=tmp_path/"run"
    (out/"inputs").mkdir(parents=True)
    for name in ("schedule.csv","panel.json","bindings.json"):
        (out/"inputs"/name).write_bytes((PROTOCOL/name).read_bytes())
    with (PROTOCOL/"schedule.csv").open() as f:
        scheduled=list(csv.DictReader(f))
    rows={p.rowfile(out,r["row"]):{"status":"admitted","guess":r["host_target"]} for r in scheduled}
    read=p.read
    monkeypatch.setattr(p,"read",lambda path:rows[path] if path in rows else read(path))
    w=MagicMock()
    monkeypatch.setitem(sys.modules,"wandb",w)
    monkeypatch.setattr(p,"prepare",lambda *args:{"execution":"one-id","ollama_version":"v","sha256":{"roster.json":"hash"}})
    monkeypatch.setattr(p,"ps",lambda:{"models":[]})
    blocks=[]
    monkeypatch.setattr(p,"run_block",lambda out,rows,*args:blocks.append((rows[0]["experiment"],p.time.monotonic())))
    p.collect(out,None)
    assert len(blocks)==141 and {t for _,t in blocks}=={0,300,600}
    assert [t for _,t in blocks[::47]]==[0,300,600]
    assert w.init.call_count==1 and w.init.call_args.kwargs["id"]=="one-id"
    assert w.init.return_value.__enter__.return_value.log.call_count==3
    assert [json.loads(e)["kind"] for e in (out/"events.jsonl").read_text().splitlines()]==["cooldown_start","cooldown_end"]*2
