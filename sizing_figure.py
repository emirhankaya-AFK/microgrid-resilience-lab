"""Generate the sizing plot from recorded, raw-derived sizing outcomes."""
import json
from pathlib import Path
def render(rows):
    s="<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 960 320\" role=\"img\" aria-label=\"Storage sizing tradeoffs\"><rect width=\"960\" height=\"320\" fill=\"white\"/><text x=\"16\" y=\"24\" font-size=\"17\">Storage size, critical ENS and operating cost</text>"
    for j,frac in enumerate((20,50,80)):
        left=55+j*310
        s+=f'<text x="{left}" y="48" font-size="14">Initial SOC {frac}%</text><path d="M{left} 58 V250 H{left+250}" fill="none" stroke="#555"/>'
        for r in rows:
            if round(100*r["initial"]/r["capacity"])!=frac:continue
            x=left+int(250*r["capacity"]/80)+(-5 if r["policy"]=="causal_mpc" else 0)
            y=250-int(185*r["ens"]/25);radius=3+int(r["cost"])
            color="#267a5c" if r["policy"]=="causal_rule" else "#3264a8"
            stroke="#111" if r["nondominated"] else "none"
            s+=f'<circle cx="{x}" cy="{y}" r="{radius}" fill="{color}" fill-opacity=".7" stroke="{stroke}" stroke-width="2"><title>{r["policy"]}; capacity {r["capacity"]} kWh; cost {r["cost"]:.3f}; ENS {r["ens"]:.3f} kWh; nondominated {str(r["nondominated"]).lower()}</title></circle>'
        s+=f'<text x="{left}" y="270" font-size="11">0</text><text x="{left+220}" y="270" font-size="11">80 kWh</text>'
    return s+'<text x="5" y="65" font-size="11">25 kWh ENS</text><text x="8" y="250" font-size="11">0</text><text x="16" y="305" font-size="13">Green: rule · blue: MPC · radius: cost · black border: nondominated within initial-SOC group</text></svg>\n'
if __name__=="__main__":
    p=Path("docs/evidence");assert render(json.loads((p/"sizing-tradeoffs.json").read_text()))==(p/"sizing.svg").read_text()
    print("SIZING_FIGURE=PASS")
