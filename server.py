"""StudyPilot local stdio MCP. Python 3.10+. No network, no writes."""
import json
import sys
from datetime import date, timedelta


def bank(rows):
    if not isinstance(rows, list):
        raise ValueError("expected array")
    result = {}
    for q in rows:
        if q.get("verified") is not True:
            continue
        if q["kind"] not in ("past", "original", "demo"):
            continue
        if q["kind"] == "past" and (type(q["year"]) != int or not 1900 <= q["year"] <= date.today().year):
            raise ValueError("year")
        if any(not isinstance(q[k], str) or not q[k].strip()
               for k in ("id", "subject", "topic", "source", "question")):
            raise ValueError("metadata")
        opts, keys = q["options"], q["answer"]
        if (not isinstance(opts, dict) or len(opts) < 2 or
            not all(k.strip() and isinstance(v, str) and v.strip() for k, v in opts.items()) or
            not isinstance(keys, list) or not keys or len(set(keys)) != len(keys)
            or not set(keys) <= opts.keys() or q["id"] in result):
            raise ValueError("invalid question or duplicate id")
        result[q["id"]] = q
    return result


S = {"type": "string", "minLength": 1}
def schema(**fields):
    return {"type": "object", "properties": fields, "required": list(fields),
            "additionalProperties": False}


spec = {
    "study_plan": ("按可用日期倒排轮换科目，日期 YYYY-MM-DD，休息日用 skip 排除",
        schema(start=S, exam=S, subjects={"type":"array","items":S,"minItems":1},
               minutes={"type":"integer","minimum":1,"maximum":1440},
               skip={"type":"array","items":S})),
    "quiz": ("从本地已标记核验的题库选题，真题优先，不返回答案",
        schema(subject=S, count={"type":"integer","minimum":1,"maximum":100})),
    "grade": ("仅明确交卷后调用。每题全对1分，空答案用空列表。day 为交卷日期",
        schema(day=S, responses={"type":"array","minItems":1,"items":
            schema(id=S, choices={"type":"array","items":S}, guessed={"type":"boolean"})}))
}


def run(data, name, args):
    def require(condition):
        if not condition:
            raise ValueError("invalid arguments")

    require(set(args) == set(spec[name][1]["required"]))
    if name == "study_plan":
        start, exam = map(date.fromisoformat, (args["start"], args["exam"]))
        n = (exam - start).days
        subjects, minutes = args["subjects"], args["minutes"]
        require(0 < n <= 730 and type(minutes) is int and 1 <= minutes <= 1440
                and isinstance(subjects, list) and subjects
                and all(isinstance(s, str) and s.strip() for s in subjects)
                and isinstance(args["skip"], list))
        skip = set(map(date.fromisoformat, args["skip"]))
        plan = []
        for i in range(n):
            day = start + timedelta(days=i)
            if day in skip:
                continue
            j = len(plan)
            phase = "学习与真题"
            if j % 7 == 6:
                phase = "周测与补漏"
            elif 1 < n-i <= 28 and j % 3 == 2:
                phase = "模拟练习"
            if n-i == 1:
                phase = "考前回顾"
            plan.append(dict(day=str(day), subject=subjects[j % len(subjects)],
                             minutes=minutes, phase=phase))
        return plan
    if name == "quiz":
        count = args["count"]
        require(type(count) is int and 1 <= count <= 100 and isinstance(args["subject"], str))
        rows = [q for q in data.values() if q["subject"] == args["subject"]]
        years = {}
        for q in rows:
            if q["kind"] == "past":
                years.setdefault(q["topic"], set()).add(q["year"])
        latest = max((y for group in years.values() for y in group), default=0)
        def rank(q):
            group = years.get(q["topic"], set())
            return (q["kind"] != "past", -len(group), -sum(y > latest-3 for y in group), q["id"])
        return [{k:q[k] for k in ("id","subject","topic","kind","question","options","year") if k in q}
                for q in sorted(rows, key=rank)[:count]]
    day = date.fromisoformat(args["day"])
    out = {}
    require(isinstance(args["responses"], list) and args["responses"])
    for r in args["responses"]:
        q = data[r["id"]]
        choices = r["choices"]
        require(r["id"] not in out and type(r["guessed"]) is bool and isinstance(choices,list)
                and len(set(choices)) == len(choices) and set(choices) <= q["options"].keys())
        right = set(choices) == set(q["answer"])
        state = ("猜对" if r["guessed"] else "独立答对") if right else ("答错" if choices else "未答")
        review = [] if state in ("独立答对","未答") else [str(day+timedelta(days=i)) for i in (3,7,21)]
        out[q["id"]] = dict(state=state, score=int(right), answer=q["answer"],
                            source=q["source"], review=review)
    return dict(items=out, score=sum(x["score"] for x in out.values()), total=len(out))


def respond(data, req):
    if not isinstance(req, dict) or req.get("jsonrpc") != "2.0" or not isinstance(req.get("method"),str):
        return {"jsonrpc":"2.0","id":None,"error":{"code":-32600,"message":"Invalid request"}}
    if "id" not in req:
        return None
    reply = {"jsonrpc":"2.0", "id":req["id"]}
    method, p = req["method"], req.get("params", {})
    if not isinstance(p, dict):
        return dict(reply,error={"code":-32602,"message":"Invalid params"})
    if method == "initialize":
        versions = ["2024-11-05","2025-03-26","2025-06-18","2025-11-25"]
        v = p.get("protocolVersion")
        result = dict(protocolVersion=v if v in versions else versions[-1],
                      capabilities={"tools":{}},serverInfo={"name":"StudyPilot","version":"1.0.0"})
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools":[dict(name=k,description=d,inputSchema=s) for k,(d,s) in spec.items()]}
    elif method == "tools/call":
        try:
            output = run(data, p["name"], p["arguments"])
            result = {"content":[{"type":"text","text":json.dumps(output,ensure_ascii=False)}]}
        except (KeyError, TypeError, ValueError, OverflowError, AttributeError):
            result = {"isError":True,"content":[{"type":"text","text":"请核对工具参数、日期和已核验题号"}]}
    else:
        return dict(reply,error={"code":-32601,"message":"Method not found"})
    return dict(reply,result=result)


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as f:
        data = bank(json.load(f))
    for line in sys.stdin:
        try:
            response = respond(data, json.loads(line))
        except (ValueError, RecursionError):
            response = {"jsonrpc":"2.0","id":None,"error":{"code":-32700,"message":"Parse error"}}
        if response:
            print(json.dumps(response,ensure_ascii=False),flush=True)
