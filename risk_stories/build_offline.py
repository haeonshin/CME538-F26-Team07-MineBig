"""Make the single-file offline page: embeds the three JSON files into index.html.
    python build_offline.py   ->  ../deliverables/final-report/supporting-files/interactive/MineBig_Risk_Stories.html"""
import json
from pathlib import Path
D = Path(__file__).resolve().parent
html = (D / "index.html").read_text(encoding="utf-8")
data = {n: json.loads((D / n).read_text(encoding="utf-8")) for n in ["injuries.json", "mines.json", "map.json"]}
shim = ("<script>{const E=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") +
        ";const F=window.fetch.bind(window);window.fetch=(u,o)=>E[u]?Promise.resolve(new Response(JSON.stringify(E[u]))):F(u,o);}</script>")
i = html.index("<script>")
OUT = D.parent / "deliverables" / "final-report" / "supporting-files" / "interactive" / "MineBig_Risk_Stories.html"
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(html[:i] + shim + "\n" + html[i:], encoding="utf-8")
print(f"wrote {OUT}")
