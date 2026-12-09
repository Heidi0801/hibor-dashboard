"""把抓取结果打包为单文件交互式 HTML（内嵌 ECharts，离线可用）。

预期面板从 expectations.json 读取，手动更新该文件后重跑即可。
"""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
pkg = json.loads((BASE / "hibor_overnight_20y.json").read_text(encoding="utf-8"))
echarts = (BASE / "echarts.min.js").read_text(encoding="utf-8")
expect = json.loads((BASE / "expectations.json").read_text(encoding="utf-8"))

data = pkg["data"]
dates = [r["date"] for r in data]
vals = [r["hibor"] for r in data]
daily = [r["hibor_daily"] for r in data]
one_m = [r["hibor_1m"] for r in data]
primes = [r["prime"] for r in data]
prime_dates = [r["prime_date"] for r in data]
spreads = [r["spread_bp"] for r in data]
us_ff = [r["us_ff"] for r in data]

payload = json.dumps({
    "dates": dates, "vals": vals, "dailyVals": daily, "oneM": one_m,
    "primes": primes, "primeDates": prime_dates,
    "spreads": spreads, "usVals": us_ff,
    "source": pkg["source"], "fetched": pkg["fetched_at"],
    "start": pkg["start"], "end": pkg["end"], "count": pkg["count"],
}, ensure_ascii=False, separators=(",", ":"))


def render_expect_rows():
    out = []
    for row in expect["rows"]:
        sources = " · ".join(
            '<a href="%s" target="_blank" rel="noopener">%s</a>'
            % (s["url"], s["label"]) for s in row["sources"]
        )
        sources += " · " + row["date"]
        tag = ('<span class="tag tag-%s">%s</span>'
               % (row["tag"], row["tagText"])) if row.get("tagText") else ""
        out.append(
            "<tr><td>%s</td><td>%s</td><td>%s%s</td><td>%s</td></tr>"
            % (row["item"], row["value"], tag, row.get("desc", ""), sources)
        )
    return "\n    ".join(out)


html = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>隔夜 Hibor、最优惠利率 P 与美国利率（2006 年以来）</title>
<style>
:root{--bg:#f6f8fb;--card:#fff;--ink:#0f172a;--sub:#64748b;--line:#e2e8f0;--blue:#2563eb;--orange:#f59e0b;--purple:#7c3aed;--cyan:#0891b2}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;padding:20px}
.wrap{max-width:1240px;margin:auto}
h1{font-size:22px;margin:0 0 4px}
.meta{color:var(--sub);font-size:12px;line-height:1.7;margin-bottom:16px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin-bottom:14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.card .k{font-size:11px;color:var(--sub)}
.card .v{font-size:20px;font-weight:650;margin-top:3px;font-variant-numeric:tabular-nums}
.card .s{font-size:11px;color:var(--sub);margin-top:2px}
.panel{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px}
.bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:8px}
.bar span{font-size:12px;color:var(--sub);margin-right:2px}
button{border:1px solid var(--line);background:#fff;color:var(--ink);border-radius:7px;padding:5px 11px;font-size:12px;cursor:pointer}
button:hover{border-color:var(--blue);color:var(--blue)}
button.on{background:var(--blue);border-color:var(--blue);color:#fff}
#chart{width:100%;height:540px}
.exp{margin-top:14px;border-top:1px solid var(--line);padding-top:12px}
.exp h3{font-size:14px;margin:0 0 6px}
.exp table{width:100%;border-collapse:collapse;font-size:12px;margin-top:8px}
.exp th,.exp td{text-align:left;padding:5px 8px;border-bottom:1px solid #f1f5f9}
.exp th{color:var(--sub);font-weight:500;background:#f8fafc}
.exp .note{font-size:11px;color:var(--sub);line-height:1.7;margin-top:8px}
a{color:var(--blue);text-decoration:none}a:hover{text-decoration:underline}
.tag{display:inline-block;font-size:11px;padding:1px 7px;border-radius:5px;margin-right:5px}
.tag-up{background:#fef2f2;color:#dc2626}.tag-down{background:#f0fdf4;color:#16a34a}.tag-flat{background:#f1f5f9;color:#475569}
.foot{color:var(--sub);font-size:11px;line-height:1.8;margin-top:12px}
@media(max-width:640px){body{padding:12px}#chart{height:420px}h1{font-size:18px}}
</style>
</head>
<body>
<div class="wrap">
<h1>隔夜 Hibor、最优惠利率 P 与美国利率（2006 年以来）</h1>
<div class="meta" id="meta"></div>
<div class="cards" id="cards"></div>
<div class="panel">
  <div class="bar"><span>时间范围</span>
    <button data-y="1">1年</button><button data-y="3">3年</button>
    <button data-y="5">5年</button><button data-y="10">10年</button>
    <button data-y="0" class="on">全部</button>
    <span style="margin-left:auto">点击图例开关曲线（两条隔夜线默认隐藏）；悬停 / 长按查看数值</span>
  </div>
  <div id="chart"></div>
</div>
<div class="panel exp">
  <h3>美国利率预期 · 未来 12 个月（时点快照 __EXP_SNAPSHOT__）</h3>
  <div class="meta" style="margin-bottom:2px">预期为「当前时点的未来路径」，与上方历史实际值时间轴不同；不随图表数据自动更新。</div>
  <table>
    <tr><th>项目</th><th>数值</th><th>方向 / 说明</th><th>来源与时点</th></tr>
    __EXP_ROWS__
  </table>
  <div class="note">市场隐含概率来自 CME FedWatch（官方 API 需付费授权，此处采用公开报道的时点数据）；机构预测为各投行公开基准路径，非市场一致预期。更新时编辑 expectations.json 并重跑脚本。</div>
</div>
<div class="foot" id="foot"></div>
</div>
<script>__ECHARTS__</script>
<script>
const D = __DATA__;
const fmt = v => v == null ? '—' : Number(v).toFixed(v < 1 ? 4 : 3) + '%';
const bp = v => v == null ? '—' : (v > 0 ? '+' : '') + Number(v).toFixed(2) + ' bp';
const spreadColor = v => v > 0 ? '#64748b' : v < 0 ? '#dc2626' : '#64748b';

document.getElementById('meta').innerHTML =
  '数据区间：' + D.start + ' ~ ' + D.end + ' ｜ 共 ' + D.count.toLocaleString() + ' 个交易日 ｜ ' +
  '更新抓取：' + D.fetched + ' ｜ 单位：% p.a.（年化）';

const vals = D.vals;
const maxV = Math.max(...vals), minV = Math.min(...vals);
const maxI = vals.indexOf(maxV), minI = vals.indexOf(minV);
const avg = vals.reduce((a,b)=>a+b,0)/vals.length;
const lastI = vals.length - 1;
const cards = [
  ['最新隔夜 Hibor 定盘', fmt(vals[lastI]), D.dates[lastI] + ' · 11:15 定盘'],
  ['最新 1 个月 HIBOR', fmt(D.oneM[lastI]), D.dates[lastI]],
  ['最新最优惠利率 P', fmt(D.primes[lastI]), '生效 ' + D.primeDates[lastI]],
  ['美国联邦基金利率', fmt(D.usVals[lastI]), D.dates[lastI] + '（实际值）'],
  ['全区间最高', fmt(maxV), D.dates[maxI]],
  ['全区间最低', fmt(minV), D.dates[minI]],
  ['全区间均值', fmt(avg), '基于 ' + D.count.toLocaleString() + ' 个交易日'],
];
document.getElementById('cards').innerHTML = cards.map(c =>
  '<div class="card"><div class="k">'+c[0]+'</div><div class="v">'+c[1]+'</div><div class="s">'+c[2]+'</div></div>').join('');
document.getElementById('foot').innerHTML =
  '<b>隔夜 Hibor 两种口径</b>（均默认隐藏，点击图例显示）：' +
  '① 隔夜Hibor定盘 — HKMA hibor.fixing / ir_overnight，12–20 家银行报价、剔除最高与最低各 3 家后取中间均值，营业日 11:15 定盘，为合约与按揭定价基准；' +
  '② 隔夜Hibor当日值 — HKMA 每日流动资金接口 hibor_overnight，官方仅标 “Overnight HIBOR”、未披露报价机制，当日可见。两者非同一口径，同日可差 0.06–0.32pp，不宜混用。<br>' +
  '1 个月 HIBOR：HKMA hibor.fixing / ir_1m，HKAB 定盘价。<br>' +
  '最优惠利率 P：HKMA hkd-ir-effdates / best_lending_rate，汇丰报价，按生效日阶梯跳变。<br>' +
  '美国利率：FRED DFF（联邦基金有效利率），实际值。<br>' +
  '利差 =（P − 定盘价）×100 bp；负值标红。';

const chart = echarts.init(document.getElementById('chart'), null, {renderer:'canvas'});
const opt = {
  animation:false,
  grid:{left:52,right:22,top:52,bottom:86},
  legend:{data:['隔夜Hibor定盘','隔夜Hibor当日值','1 个月 HIBOR','最优惠利率 P','美国联邦基金利率'],top:6,
    selected:{'隔夜Hibor定盘':false,'隔夜Hibor当日值':false},textStyle:{fontSize:12}},
  tooltip:{
    trigger:'axis', confine:true,
    axisPointer:{type:'cross',lineStyle:{color:'#94a3b8',type:'dashed'}},
    formatter:function(ps){
      if(!ps || !ps.length) return '';
      const i = ps[0].dataIndex;
      let h = '<div style="font-size:12px;line-height:1.9;min-width:210px">';
      h += '<b>'+D.dates[i]+'</b><br>';
      const sel = (chart.getOption().legend[0].selected)||{};
      if(sel['隔夜Hibor定盘']!==false)
        h += '<span style="color:#64748b">隔夜Hibor定盘</span> <b style="color:#2563eb">'+fmt(D.vals[i])+'</b><br>';
      if(sel['隔夜Hibor当日值']!==false)
        h += '<span style="color:#64748b">隔夜Hibor当日值</span> <b style="color:#e11d48">'+fmt(D.dailyVals[i])+'</b><br>';
      h += '<span style="color:#64748b">1 个月 HIBOR</span> <b style="color:#0891b2">'+fmt(D.oneM[i])+'</b><br>';
      h += '<span style="color:#64748b">最优惠利率 P</span> <b style="color:#f59e0b">'+fmt(D.primes[i])+'</b><br>';
      h += '<span style="color:#64748b">P 生效日</span> '+D.primeDates[i]+'<br>';
      h += '<span style="color:#64748b">美国联邦基金利率</span> <b style="color:#7c3aed">'+fmt(D.usVals[i])+'</b><br>';
      const s = D.spreads[i];
      h += '<span style="color:#64748b">利差 P−HIBOR</span> <b style="color:'+spreadColor(s)+'">'+bp(s)+'</b>';
      return h+'</div>';
    }
  },
  xAxis:{type:'category',data:D.dates,boundaryGap:false,axisLabel:{fontSize:11,hideOverlap:true},axisLine:{lineStyle:{color:'#cbd5e1'}}},
  yAxis:{type:'value',name:'% p.a.',nameTextStyle:{color:'#64748b',fontSize:11},scale:true,
    axisLabel:{fontSize:11,formatter:v=>v.toFixed(v<1?2:1)+'%'},splitLine:{lineStyle:{color:'#eef2f7'}}},
  dataZoom:[
    {type:'inside',start:0,end:100,zoomOnMouseWheel:true,moveOnMouseMove:true},
    {type:'slider',start:0,end:100,height:22,bottom:18,borderColor:'#e2e8f0',
     fillerColor:'rgba(37,99,235,.12)',handleStyle:{color:'#2563eb'},
     dataBackground:{lineStyle:{color:'#93c5fd'},areaStyle:{color:'#dbeafe'}}}
  ],
  series:[
    {name:'隔夜Hibor定盘',type:'line',data:D.vals,showSymbol:false,sampling:'lttb',
     lineStyle:{width:1.5,color:'#2563eb'},itemStyle:{color:'#2563eb'},
     emphasis:{focus:'series'},z:4},
    {name:'隔夜Hibor当日值',type:'line',data:D.dailyVals,showSymbol:false,sampling:'lttb',
     lineStyle:{width:1.1,color:'#e11d48',type:'dashed',opacity:.85},itemStyle:{color:'#e11d48'},
     emphasis:{focus:'series'},z:5},
    {name:'1 个月 HIBOR',type:'line',data:D.oneM,showSymbol:false,sampling:'lttb',
     lineStyle:{width:1.2,color:'#0891b2'},itemStyle:{color:'#0891b2'},
     emphasis:{focus:'series'},z:3},
    {name:'最优惠利率 P',type:'line',data:D.primes,step:'end',showSymbol:false,
     lineStyle:{width:1.8,color:'#f59e0b'},itemStyle:{color:'#f59e0b'},
     emphasis:{focus:'series'},z:2},
    {name:'美国联邦基金利率',type:'line',data:D.usVals,showSymbol:false,sampling:'lttb',
     lineStyle:{width:1.2,color:'#7c3aed',opacity:.85},itemStyle:{color:'#7c3aed'},
     emphasis:{focus:'series'},z:1}
  ]
};
chart.setOption(opt);

function setRange(years){
  let startIdx = 0;
  if(years > 0){
    const cutoff = new Date(D.dates[D.dates.length-1]);
    cutoff.setFullYear(cutoff.getFullYear() - years);
    const cut = cutoff.toISOString().slice(0,10);
    startIdx = D.dates.findIndex(d=>d>=cut);
    if(startIdx < 0) startIdx = 0;
  }
  const pct = startIdx / (D.dates.length - 1) * 100;
  chart.dispatchAction({type:'dataZoom',start:pct,end:100});
}
document.querySelectorAll('.bar button').forEach(b=>b.addEventListener('click',()=>{
  document.querySelectorAll('.bar button').forEach(x=>x.classList.remove('on'));
  b.classList.add('on');
  setRange(Number(b.dataset.y));
}));
window.addEventListener('resize',()=>chart.resize());
</script>
</body>
</html>
"""

html = (html.replace("__ECHARTS__", echarts)
            .replace("__DATA__", payload)
            .replace("__EXP_SNAPSHOT__", expect["snapshot"])
            .replace("__EXP_ROWS__", render_expect_rows()))
for name in ("index.html", "hibor_overnight_20y.html"):
    (BASE / name).write_text(html, encoding="utf-8")
    print("written:", name, "size:", len(html))
