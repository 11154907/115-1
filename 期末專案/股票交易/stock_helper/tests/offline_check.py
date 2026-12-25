"""離線檢查：用假的API回應測程式邏輯，不送出網路請求、不花錢。
執行：在專案資料夾 python tests/offline_check.py
注意：這只證明「程式」照規格運作，不代表真實模型會答對；模型的表現要用真實API測。"""
import importlib
import json
import os
import sys
from pathlib import Path
from unittest import mock

import httpx
import openai
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["OPENAI_API_KEY"] = "test-key-not-real"
app = None   # 畫面測試跑完才匯入：先匯入會留下表單狀態，影響畫面測試

RealOpenAI = openai.OpenAI


def fake_vector(text):
    """假向量：依相鄰兩字計數，只用來讓檢索跑得起來。"""
    vector = [0.0] * 512
    for a, b in zip(text, text[1:]):
        vector[(ord(a) * 31 + ord(b)) % 512] += 1.0
    return vector


class FakeAPI:
    """依序回傳script裡的模型回應；每項是("工具名", 參數)、最後答案dict，或整數HTTP錯誤碼。"""

    def __init__(self, script):
        self.script, self.count, self.bodies = list(script), 0, []

    def __call__(self, request):
        self.count += 1
        body = json.loads(request.content)
        if request.url.path.endswith("/embeddings"):
            data = [{"object": "embedding", "index": i, "embedding": fake_vector(t)} for i, t in enumerate(body["input"])]
            return httpx.Response(200, json={"object": "list", "data": data, "model": "fake",
                                             "usage": {"prompt_tokens": 1, "total_tokens": 1}})
        self.bodies.append(body)
        item = self.script.pop(0)
        if isinstance(item, int):
            return httpx.Response(item, json={"error": {"message": "假的錯誤"}})
        if isinstance(item, tuple):
            output = [{"type": "function_call", "id": f"fc_{self.count}", "call_id": f"call_{self.count}", "name": item[0],
                       "arguments": json.dumps(item[1], ensure_ascii=False), "status": "completed"}]
        else:
            output = [{"type": "message", "id": f"m_{self.count}", "role": "assistant", "status": "completed",
                       "content": [{"type": "output_text", "text": json.dumps(item, ensure_ascii=False), "annotations": []}]}]
        return httpx.Response(200, json={
            "id": "resp_1", "object": "response", "created_at": 0, "model": "fake", "status": "completed", "output": output,
            "parallel_tool_calls": False, "tool_choice": "auto", "tools": []})

    def client(self, **kwargs):
        kwargs.pop("http_client", None)
        return RealOpenAI(**kwargs, http_client=httpx.Client(transport=httpx.MockTransport(self)))


def run(script, question="測試"):
    api = FakeAPI(script)
    library = {"chunks": app.load_chunks(ROOT / "data"), "vectors": None, "model": "fake"}
    return app.run_agent(api.client(api_key="x", max_retries=0), question, "fake", library), api


def answer(ids, status="answered"):
    return {"status": status, "answer": "測試回答", "source_ids": ids}


def search(query):
    return ("search_rules", {"query": query})


CALC = {"kind": "stock", "buy_price": 100, "sell_price": 110, "shares": 1000, "day_trade": False}


def test_trade_cost():
    r = app.trade_cost("stock", 100, 110, 1000, False)
    assert (r["買進手續費"], r["賣出手續費"], r["證交稅"], r["淨損益"]) == (142, 156, 330, 9372.0)
    assert app.trade_cost("stock", 100, 110, 1000, True)["證交稅"] == 165        # 當沖減半
    assert app.trade_cost("etf", 100, 110, 1000, False)["證交稅"] == 110          # ETF 0.1%
    assert app.trade_cost("stock", 100, 100, 10, False)["買進手續費"] == 20        # 最低20元
    assert app.trade_cost("stock", 100, 100, 1000, False)["淨損益"] < 0           # 持平仍小虧


def test_search_then_calc():
    record, api = run([search("手續費與證交稅"), ("calc_trade", CALC), answer(["r1", "c1"])])
    assert record["stop"] == "answered" and record["requests"] == api.count == 4
    assert record["calcs"][0]["淨損益"] == 9372.0
    assert "9372" in json.dumps(api.bodies[-1]["input"], ensure_ascii=False)      # 試算結果有交回模型


def test_source_ids_stay_unique():
    record, _ = run([("calc_trade", CALC), search("手續費"), answer(["c1", "r1"])])
    assert record["stop"] == "answered" and [k for k in record["sources"]][:2] == ["c1", "r1"]


def test_limits_and_repeat():
    record, api = run([search("零股"), search("零股"), answer(["r1"])])
    assert record["steps"][1]["blocked"] == "repeated_action" and api.bodies[-1]["tools"] == []
    record, _ = run([search("一"), search("二"), search("三"), search("四"), answer([], "insufficient")])
    assert record["steps"][3]["blocked"] == "tool_limit" and record["requests"] == 8
    calls = [("calc_trade", {**CALC, "sell_price": p}) for p in (101, 102, 103)]
    record, _ = run(calls + [answer(["c1"])])
    assert record["steps"][2]["blocked"] == "tool_limit" and len(record["calcs"]) == 2


def test_odd_lot_day_trade():
    record, _ = run([("calc_trade", {**CALC, "shares": 50, "day_trade": True}), answer([], "insufficient")])
    assert "error" in record["steps"][0]["result"] and record["calcs"] == []


def test_bad_arguments():
    for change in ({"shares": 0}, {"shares": "1000"}, {"shares": True}, {"buy_price": -1}, {"sell_price": float("nan")},
                   {"kind": "bond"}, {"day_trade": "yes"}):
        record, _ = run([("calc_trade", {**CALC, **change})])
        assert record["stop"] == "invalid" and record["calcs"] == [], change
    assert run([("place_order", {})])[0]["stop"] == "invalid"                      # 不存在的工具


def test_bad_answer_and_api_error():
    assert run([answer(["r9"])])[0]["stop"] == "invalid"                           # 引用沒查到的代號
    assert run([answer([])])[0]["stop"] == "invalid"                               # answered卻沒有引用
    record, api = run([429])
    assert record["stop"] == "api_error" and api.count == 1                       # 不自動重試


def page(script, question, used=0, key="test-key-not-real"):
    api = FakeAPI(script)
    with mock.patch.object(openai, "OpenAI", api.client), mock.patch.dict(os.environ, {"OPENAI_API_KEY": key}):
        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30)
        at.session_state["used"] = used
        at.run()
        at.text_input[0].set_value(question)
        at.button[0].click().run()
        assert not at.exception, at.exception
        if script:
            before = api.count
            at.run()                                                               # 重跑畫面不可再送請求
            assert api.count == before
    return at, api


def test_page():
    at, api = page([search("手續費與證交稅"), ("calc_trade", CALC), answer(["r1", "c1"])], "賺多少")
    assert api.count == 4 and any("測試回答" in m.value for m in at.markdown)
    assert any("費用試算 c1" in s.value for s in at.subheader)
    assert "test-key-not-real" not in json.dumps(at.session_state["record"], ensure_ascii=False)
    at, api = page([], "  ")
    assert api.count == 0 and "請先輸入問題" in at.warning[0].value
    at, api = page([], "問題", used=33)
    assert api.count == 0 and "上限" in at.warning[0].value
    at, api = page([], "問題", key="")
    assert api.count == 0 and "缺少OPENAI_API_KEY" in at.error[0].value


if __name__ == "__main__":
    test_page()
    print("通過 test_page")
    app = importlib.import_module("app")
    for name, test in [(n, f) for n, f in list(globals().items()) if n.startswith("test_") and n != "test_page"]:
        test()
        print("通過", name)
    chunks = app.load_chunks(ROOT / "data")
    print(f"資料：{len({c['source'] for c in chunks})}個檔、{len(chunks)}段")
