"""Compare the page's own sums and words with the tool, in a real browser.

    python scripts/check_page.py --part 1               adds a check to docs/index.html (parts: 1, 2 and open). Open the page: the heading says how many answers agree.
    python scripts/check_page.py --show "Birchwood West | Lincoln | 2021"   opens the page at one place instead, to look at it
    python scripts/make_map.py                          writes the clean page again. Always do this afterwards.

The check sets 280 areas (whole neighbourhoods, small areas put together at random, pairs far apart, and places with few others of their council to use) beside the tool, with each start year, and 200 answers of
"plan". It also chooses every council, and 700 neighbourhoods from the list, and sees that each opens.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from similar_places import tables, tool  # noqa: E402

JS = """
<script>(async()=>{while(!T)await new Promise(r=>setTimeout(r,50));const C=%s,near=(a,b)=>typeof a==='number'?Math.abs(a-b)<.0151:a===b;let ok=0,bad=[],p=0,off=[],open=0,odd=[],asked=0;map.setView=()=>map;map.fitBounds=()=>map;dots.splice(0);map.removeLayer(small);/* nothing to draw, so that the sums can be checked quickly */
for(const c of C.compare){const r=compare(new Set(c.areas),c.start),got=r.no?[r.no]:[r.name,r.finding,...r.notes,...r.years.flatMap(y=>[y.area,y.comparison,y.gap,y.limit,y.over,y.people,y.many]),...r.similar.slice(0,5).map(s=>NB[s.m][0])];if(got.length===c.want.length&&got.every((v,i)=>v===c.want[i]))ok++;else bad.push([c.start,c.areas.slice(0,3),got.map((v,i)=>[v,c.want[i]]).filter(v=>v[0]!==v[1]).slice(0,2)])}
for(const c of C.plan){const r=plan(new Set(c.areas)),got=r.no?[r.no]:[r.finding,...r.notes,...r.years.flatMap(y=>[two(y.limit),y.people,two(y.share)])];if(JSON.stringify(got)===JSON.stringify(c.want))p++;else off.push([c.areas.slice(0,3),got.map((v,i)=>[v,c.want[i]]).filter(v=>v[0]!==v[1]).slice(0,2)])}
let councils=0;for(const o of C.open?[...$('go').options].slice(1):[]){$('go').value=o.value;$('go').dispatchEvent(new Event('change'));if($('place').options.length>1&&small.getLayers().length>1)councils++;const all=[...$('place').options].slice(1);for(let k=0;k<all.length;k+=10){asked++;$('place').value=all[k].value;$('place').dispatchEvent(new Event('change'));const t=$('result').textContent;if($('where').textContent.includes(NB[+all[k].value][0])&&t.length>150&&!/NaN|undefined|Infinity|null/.test(t))open++;else odd.push([o.value,all[k].textContent,t.slice(0,80)])}}
document.querySelector('.tiles').remove();document.querySelector('h1').textContent=`${ok} of ${C.compare.length} comparisons agree, ${p} of ${C.plan.length} plans, ${councils} of ${CO.length} councils open, ${open} of ${asked} neighbourhoods open. `+JSON.stringify([bad.slice(0,3),off.slice(0,2),odd.slice(0,3)])})()</script>
"""
SHOW = """
<script>(async()=>{while(!T)await new Promise(r=>setTimeout(r,50));document.querySelector('.tiles').style.display='none';const o=document.createElement('option');o.value=%s;$('example').append(o);$('example').value=o.value;$('example').dispatchEvent(new Event('change'))})()</script>
"""


def main():
    f = ROOT / "docs/index.html"
    page = f.read_text(encoding="utf-8")
    if "of C.compare" in page or "style.display='none';const o" in page:
        raise SystemExit("the page has a check in it already. Run make_map.py first")
    if "--show" in sys.argv:
        f.write_text(page.replace("</body>", SHOW.replace("%s", json.dumps(sys.argv[sys.argv.index("--show") + 1])) + "</body>"), encoding="utf-8")
        return
    w, a, rng = tables.world(), tables.areas(), np.random.default_rng(8)
    first = tables.small_areas().query("census == 2021").reset_index().drop_duplicates("area").set_index("area").code
    xy = a[["e", "n"]].to_numpy(float)
    sets = [np.flatnonzero(w.msoa == i) for i in rng.choice(len(w.may), 160, replace=False)]
    for i in rng.choice(len(a), 100, replace=False):
        sets.append(np.argsort(((xy - xy[i]) ** 2).sum(1), kind="stable")[: rng.integers(1, 12)])
    for i, j in rng.choice(len(w.may), (10, 2), replace=False):  # two places far apart
        sets.append(np.flatnonzero((w.msoa == i) | (w.msoa == j)))
    own = [np.flatnonzero(w.msoa == i) for i in range(len(w.may))]
    free = np.array([tool.others(tool.Area(i)) for i in own])
    for k in range(5):  # few other neighbourhoods of the council to use, where the words differ. One of each for both parts
        sets += [own[i] for i in rng.choice(np.flatnonzero(free == k), 2, replace=False)]
    part = sys.argv[sys.argv.index("--part") + 1] if "--part" in sys.argv else "1"
    out = {"compare": [], "plan": [], "open": part == "open"}
    for j, s in enumerate(sets):
        if str(j % 2 + 1) != part:
            continue
        start, codes = 2015 + j % 12, first[s].tolist()
        try:
            r = tool.compare(codes, start)
            want = [r["place"]["name"], r["finding"], *r["read_this"], *(y[k] for y in r["years"] for k in ("area", "comparison", "gap", "limit", "over_the_limit", "gap_in_claimants", "made_up_with_a_gap_as_large")), *(x["name"] for x in r["similar_places"][:5])]
        except tool.CannotAnswer as e:
            want = [str(e)]
        out["compare"].append({"areas": [int(x) for x in s], "start": start, "want": want})
        if j < 200:
            try:
                r = tool.plan(codes)
                want = [r["finding"], *r["read_this"], *(y[k] for y in r["years"] for k in ("limit", "claimants", "share_of_claimants_now"))]
            except tool.CannotAnswer as e:
                want = [str(e)]
            out["plan"].append({"areas": [int(x) for x in s], "want": want})
    f.write_text(page.replace("</body>", JS.replace("%s", json.dumps(out), 1) + "</body>"), encoding="utf-8")
    no = sum(len(c["want"]) == 1 for c in out["compare"])
    print(f"the check is in docs/index.html: {len(out['compare'])} comparisons ({no} refused), {len(out['plan'])} plans. Write the clean page again afterwards")


if __name__ == "__main__":
    main()
