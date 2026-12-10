"""Báo cáo HTML offline và JSON dùng trong CI."""
import html
import json
from collections import Counter
from pathlib import Path


def summary(rows):
    observed = [r for r in rows if r["word_errors"] is not None]
    errors = sum(r["word_errors"] for r in observed)
    words = sum(r["reference_words"] for r in observed)
    return dict(auto=dict(Counter(r["verdict"] for r in rows)),
                final=dict(Counter(r["final"] for r in rows)), cases=len(rows),
                asr_observed=len(observed), word_errors=errors, reference_words=words,
                wer=errors / words if words else None)


def render(data):
    esc = html.escape
    blocks = []
    for row in data["results"]:
        checks = []
        for c in row["checks"]:
            links = ", ".join(f'<a href="#L{n}">L{n}</a>' for n in c["lines"])
            checks.append(f'<li><b>{esc(c["stage"])} · {esc(c["status"])}</b> {esc(c["message"])} {links}</li>')
        trace = "".join(f'<li id="L{e["line"]}"><code>L{e["line"]} {esc(e["kind"])}</code> {esc(e["value"])}</li>'
                        for e in row["events"])
        review = row.get("review")
        decision = (f'<p>Người duyệt: {esc(review["reviewer"])} · {esc(review["decision"])} · {esc(review["reason"])}</p>'
                    if review else "")
        exp = row["expected"]
        actions = ", ".join(exp["actions"]) or "không thực thi"
        blocks.append(f'<details><summary><strong>{esc(row["final"])}</strong> {esc(row["id"])} · {esc(row["command"])}</summary>'
                      f'<p>Mong đợi: {esc(exp["intent"])} · {esc(actions)} · {esc(" / ".join(exp["replies"]))}</p>'
                      f'<p>Tool: {esc(row["verdict"])} · Baseline: {esc(row["baseline"])}</p>{decision}'
                      f'<ul>{"".join(checks)}</ul><ol>{trace}</ol></details>')
    table = ""
    if "benchmark" in data:
        body = "".join(f'<tr><th>{name}</th><td>{v["correct"]}/{v["cases"]}</td>'
                       f'<td>{v["caught"]}/{v["gold_fails"]}</td><td>{v["missed_as_pass"]}</td></tr>'
                       for name, v in data["benchmark"].items())
        table = ('<h2>Đối chiếu nhãn chuẩn</h2><table><tr><th>Bộ chấm</th><th>Khớp nhãn</th>'
                 '<th>Bắt đúng FAIL</th><th>FAIL bị cho PASS</th></tr>' + body + '</table>')
    s = data["summary"]
    counts = " · ".join(f'{k} {v}' for k, v in sorted(s["final"].items()))
    wer = "—" if s["wer"] is None else f'{s["wer"]:.1%}'
    return f"""<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Cabin Voice Eval | Báo cáo</title><style>
*{{box-sizing:border-box}}body{{max-width:960px;margin:auto;padding:2rem 1rem 4rem;color:#172c38;font:16px/1.55 system-ui}}
h1,h2{{line-height:1.2}}h1{{font-size:2.6rem}}summary{{cursor:pointer;padding:.8rem 0}}
details{{border-top:1px solid #c6d3d8}}strong,a{{color:#075767}}
table{{border-collapse:collapse}}td,th{{border:1px solid #b5cbd0;text-align:left;padding:.5rem}}
ol{{background:#eff5f5;padding:1rem 3rem}}li:target{{background:#fff0ab}}
</style><main><h1>Cabin Voice Eval</h1><p>{s["cases"]} lượt · {counts}</p>
<p>WER {wer} trên {s["asr_observed"]}/{s["cases"]} lượt có bản chép lời.</p>
{table}<h2>Kết quả theo lượt</h2>{''.join(blocks)}</main></html>"""


def write_report(folder, data):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=False)
    (folder / "results.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    (folder / "report.html").write_text(render(data), encoding="utf-8")
