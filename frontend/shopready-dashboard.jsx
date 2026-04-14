import { useState, useEffect, useCallback } from "react";

const API = "http://localhost:5000";

const C = {
  bg: "#0a0f1a", surface: "#111827", surfaceLight: "#1a2235",
  border: "#243049", borderLight: "#2d3b56",
  text: "#e8ecf4", textMuted: "#8899b3", textDim: "#5a6b85",
  accent: "#4f8eff", accentGlow: "rgba(79,142,255,0.12)",
  critical: "#ff4d6a", criticalBg: "rgba(255,77,106,0.08)",
  high: "#ff9f43", highBg: "rgba(255,159,67,0.08)",
  medium: "#ffd93d", mediumBg: "rgba(255,217,61,0.08)",
  low: "#6bcb77", lowBg: "rgba(107,203,119,0.08)",
  success: "#4ade80", warning: "#fbbf24",
};

const impactStyle = {
  critical: { bg: C.criticalBg, color: C.critical, border: "rgba(255,77,106,0.25)" },
  high: { bg: C.highBg, color: C.high, border: "rgba(255,159,67,0.25)" },
  medium: { bg: C.mediumBg, color: C.medium, border: "rgba(255,217,61,0.25)" },
  low: { bg: C.lowBg, color: C.low, border: "rgba(107,203,119,0.25)" },
};

function ScoreGauge({ score, size = 160 }) {
  const r = (size - 16) / 2, circ = 2 * Math.PI * r;
  const [anim, setAnim] = useState(0);
  useEffect(() => {
    let v = 0;
    const step = () => { v += 0.9; if (v >= score) { setAnim(score); return; } setAnim(Math.round(v * 10) / 10); requestAnimationFrame(step); };
    const t = setTimeout(step, 300); return () => clearTimeout(t);
  }, [score]);
  const color = score >= 70 ? C.success : score >= 45 ? C.warning : C.critical;
  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
      <circle cx={size/2} cy={size/2} r={r} fill="none" stroke={C.border} strokeWidth="5"/>
      <circle cx={size/2} cy={size/2} r={r} fill="none" stroke={color} strokeWidth="5"
        strokeDasharray={circ} strokeDashoffset={circ - (anim/100)*circ}
        strokeLinecap="round" transform={`rotate(-90 ${size/2} ${size/2})`}
        style={{transition:"stroke-dashoffset 0.3s ease"}}/>
      <text x={size/2} y={size/2-6} textAnchor="middle" dominantBaseline="central"
        fill={C.text} fontSize="32" fontWeight="600" fontFamily="'JetBrains Mono',monospace">{anim.toFixed(1)}</text>
      <text x={size/2} y={size/2+18} textAnchor="middle" fill={C.textMuted} fontSize="11"
        fontFamily="'DM Sans',sans-serif">out of 100</text>
    </svg>
  );
}

function Bar({ score, color, label, weight }) {
  const [w, setW] = useState(0);
  useEffect(() => { setTimeout(() => setW(score), 150); }, [score]);
  return (
    <div style={{marginBottom:12}}>
      <div style={{display:"flex",justifyContent:"space-between",marginBottom:3}}>
        <span style={{color:C.text,fontSize:13,fontWeight:500}}>{label}</span>
        <span style={{color:C.textMuted,fontSize:12}}>{score.toFixed(1)} <span style={{color:C.textDim,fontSize:11}}>({(weight*100).toFixed(0)}%)</span></span>
      </div>
      <div style={{height:5,background:C.border,borderRadius:3,overflow:"hidden"}}>
        <div style={{height:"100%",width:`${w}%`,background:color,borderRadius:3,transition:"width 0.8s cubic-bezier(0.4,0,0.2,1)"}}/>
      </div>
    </div>
  );
}

function Badge({ impact }) {
  const s = impactStyle[impact] || impactStyle.medium;
  return <span style={{padding:"2px 7px",borderRadius:4,fontSize:10,fontWeight:600,background:s.bg,color:s.color,border:`1px solid ${s.border}`,textTransform:"uppercase",letterSpacing:"0.5px"}}>{impact}</span>;
}

function Card({ children, style = {} }) {
  return <div style={{background:C.surface,borderRadius:10,border:`1px solid ${C.border}`,padding:18,marginBottom:16,...style}}>{children}</div>;
}

function Stat({ label, value, color }) {
  return (
    <div style={{background:C.surface,borderRadius:8,padding:"12px 14px",border:`1px solid ${C.border}`}}>
      <div style={{fontSize:22,fontWeight:700,color,fontFamily:"'JetBrains Mono',monospace"}}>{value}</div>
      <div style={{fontSize:11,color:C.textMuted,marginTop:2}}>{label}</div>
    </div>
  );
}

function LoadingScreen({ messages }) {
  const [idx, setIdx] = useState(0);
  useEffect(() => { const t = setInterval(() => setIdx(i => (i+1) % messages.length), 1200); return () => clearInterval(t); }, []);
  return (
    <div style={{display:"flex",flexDirection:"column",alignItems:"center",justifyContent:"center",minHeight:300,gap:20}}>
      <div style={{width:40,height:40,border:`3px solid ${C.border}`,borderTop:`3px solid ${C.accent}`,borderRadius:"50%",animation:"spin 0.8s linear infinite"}}/>
      <style>{`@keyframes spin{to{transform:rotate(360deg)}}`}</style>
      <span style={{color:C.textMuted,fontSize:14}}>{messages[idx]}</span>
    </div>
  );
}

function ErrorBox({ error, onRetry }) {
  return (
    <Card style={{borderColor:"rgba(255,77,106,0.3)"}}>
      <div style={{color:C.critical,fontSize:15,fontWeight:600,marginBottom:6}}>Analysis failed</div>
      <div style={{color:C.textMuted,fontSize:13,marginBottom:12}}>{error}</div>
      {onRetry && <button onClick={onRetry} style={{padding:"8px 16px",background:C.accent,color:"#fff",border:"none",borderRadius:6,fontSize:13,fontWeight:500,cursor:"pointer"}}>Try again</button>}
    </Card>
  );
}

function SimulateFixPanel({ report, onSimulate, simResult }) {
  const worstProduct = report?.completeness_report?.product_results
    ?.reduce((w, p) => (!w || p.completeness_score < w.completeness_score) ? p : w, null);
  if (!worstProduct || worstProduct.completeness_score > 60) return null;
  const [running, setRunning] = useState(false);
  const handleSimulate = async () => { setRunning(true); await onSimulate(worstProduct.product_id); setRunning(false); };

  return (
    <Card>
      <div style={{fontSize:14,fontWeight:600,marginBottom:6,color:C.text}}>What-if simulator</div>
      <div style={{fontSize:12,color:C.textMuted,marginBottom:12}}>
        See how much your score improves if you fix "{worstProduct.product_title}"
      </div>
      {!simResult && (
        <button onClick={handleSimulate} disabled={running}
          style={{padding:"10px 20px",background:running?C.border:C.accent,color:"#fff",border:"none",borderRadius:6,fontSize:13,fontWeight:500,cursor:running?"wait":"pointer",width:"100%"}}>
          {running ? "Simulating..." : `Simulate fixing "${worstProduct.product_title}"`}
        </button>
      )}
      {simResult && (
        <div style={{marginTop:8}}>
          <div style={{display:"flex",gap:12,marginBottom:12}}>
            <div style={{flex:1,padding:12,background:C.criticalBg,borderRadius:8,textAlign:"center"}}>
              <div style={{fontSize:11,color:C.textMuted,marginBottom:4}}>Before</div>
              <div style={{fontSize:22,fontWeight:700,color:C.critical,fontFamily:"'JetBrains Mono',monospace"}}>{simResult.before.overall_score}</div>
            </div>
            <div style={{display:"flex",alignItems:"center",color:C.accent,fontSize:18}}>→</div>
            <div style={{flex:1,padding:12,background:C.lowBg,borderRadius:8,textAlign:"center"}}>
              <div style={{fontSize:11,color:C.textMuted,marginBottom:4}}>After fix</div>
              <div style={{fontSize:22,fontWeight:700,color:C.success,fontFamily:"'JetBrains Mono',monospace"}}>{simResult.after.overall_score}</div>
            </div>
          </div>
          <div style={{fontSize:12,color:C.success,textAlign:"center"}}>
            +{simResult.improvement.score_change} points · {simResult.improvement.issues_resolved} issues resolved
          </div>
          <div style={{fontSize:11,color:C.textDim,textAlign:"center",marginTop:4}}>
            Product score: {simResult.before.product_score} → {simResult.after.product_score}
          </div>
        </div>
      )}
    </Card>
  );
}

const TABS = ["overview", "products", "perception", "actions"];

export default function ShopReadyDashboard() {
  const [tab, setTab] = useState("overview");
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [storeUrl, setStoreUrl] = useState("");
  const [accessToken, setAccessToken] = useState("");
  const [simResult, setSimResult] = useState(null);
  const [mode, setMode] = useState(null);

  const runAnalysis = useCallback(async (useSynthetic = true) => {
    setLoading(true); setError(null); setSimResult(null);
    try {
      let resp;
      if (useSynthetic) {
        resp = await fetch(`${API}/api/analyze/synthetic`);
      } else {
        resp = await fetch(`${API}/api/analyze`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ shop_url: storeUrl, access_token: accessToken }),
        });
      }
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.message || "Analysis failed");
      setReport(data);
    } catch (e) { setError(e.message); } finally { setLoading(false); }
  }, [storeUrl, accessToken]);

  const simulateFix = async (productId) => {
    try {
      const resp = await fetch(`${API}/api/simulate-fix`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          product_id: productId,
          fixes: {
            title: "Recycled Wool Field Jacket",
            description: "A warm, weather-resistant field jacket crafted from 70% recycled wool and 30% organic cotton. Features four front pockets with brass snap closures, an adjustable waist drawcord, and a cotton flannel lining. Mid-weight construction ideal for autumn layering. Relaxed fit works over sweaters without bulk.",
            product_type: "Jackets",
            tags: ["jacket", "wool", "recycled", "sustainable", "outerwear", "field-jacket"],
            images: [{ src: "field-jacket-front.jpg", alt: "Recycled wool field jacket in olive, front view" }, { src: "field-jacket-detail.jpg", alt: "Brass snap closure detail" }],
            metafields: { material: "70% Recycled Wool, 30% Organic Cotton", care_instructions: "Dry clean recommended." },
          }
        }),
      });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.message || "Simulation failed");
      setSimResult(data);
    } catch (e) { console.error("Sim error:", e); }
  };

  if (!mode) {
    return (
      <div style={{minHeight:"100vh",background:C.bg,color:C.text,fontFamily:"'DM Sans',sans-serif",display:"flex",flexDirection:"column",alignItems:"center",justifyContent:"center",padding:24}}>
        <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet"/>
        <div style={{display:"flex",alignItems:"center",gap:10,marginBottom:8}}>
          <div style={{width:10,height:10,borderRadius:"50%",background:C.accent,boxShadow:`0 0 14px ${C.accent}`}}/>
          <span style={{fontSize:26,fontWeight:700,letterSpacing:"-0.5px"}}>ShopReady AI</span>
        </div>
        <p style={{color:C.textMuted,fontSize:14,marginBottom:32,textAlign:"center",maxWidth:400}}>
          See how AI shopping agents perceive your Shopify store — and what to fix for better representation.
        </p>
        <Card style={{width:"100%",maxWidth:420}}>
          <div style={{fontSize:14,fontWeight:600,marginBottom:14}}>Connect your Shopify store</div>
          <input placeholder="store.myshopify.com" value={storeUrl} onChange={e => setStoreUrl(e.target.value)}
            style={{width:"100%",padding:"10px 12px",background:C.surfaceLight,border:`1px solid ${C.border}`,borderRadius:6,color:C.text,fontSize:13,marginBottom:10,outline:"none",boxSizing:"border-box"}}/>
          <input placeholder="Admin API access token (shpat_...)" value={accessToken} onChange={e => setAccessToken(e.target.value)} type="password"
            style={{width:"100%",padding:"10px 12px",background:C.surfaceLight,border:`1px solid ${C.border}`,borderRadius:6,color:C.text,fontSize:13,marginBottom:14,outline:"none",boxSizing:"border-box"}}/>
          <button onClick={() => { setMode("live"); runAnalysis(false); }}
            disabled={!storeUrl || !accessToken}
            style={{width:"100%",padding:"11px",background:(!storeUrl||!accessToken)?C.border:C.accent,color:"#fff",border:"none",borderRadius:6,fontSize:13,fontWeight:600,cursor:(!storeUrl||!accessToken)?"not-allowed":"pointer"}}>
            Scan my store
          </button>
        </Card>
        <div style={{display:"flex",alignItems:"center",gap:12,margin:"20px 0",width:"100%",maxWidth:420}}>
          <div style={{flex:1,height:1,background:C.border}}/><span style={{color:C.textDim,fontSize:12}}>or</span><div style={{flex:1,height:1,background:C.border}}/>
        </div>
        <button onClick={() => { setMode("demo"); runAnalysis(true); }}
          style={{padding:"11px 28px",background:"transparent",color:C.accent,border:`1px solid ${C.accent}`,borderRadius:6,fontSize:13,fontWeight:500,cursor:"pointer"}}>
          Try with demo store
        </button>
        <p style={{color:C.textDim,fontSize:11,marginTop:24,textAlign:"center",maxWidth:360}}>
          Demo uses synthetic data from "Urban Threads Co." — a fashion store with deliberately varied product quality to showcase analysis capabilities.
        </p>
      </div>
    );
  }

  if (loading) {
    return (
      <div style={{minHeight:"100vh",background:C.bg,fontFamily:"'DM Sans',sans-serif"}}>
        <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet"/>
        <LoadingScreen messages={["Connecting to store...","Scanning products...","Analyzing descriptions...","Checking trust signals...","Simulating AI perception...","Ranking action items...","Generating report..."]}/>
      </div>
    );
  }

  if (error) {
    return (
      <div style={{minHeight:"100vh",background:C.bg,fontFamily:"'DM Sans',sans-serif",padding:24}}>
        <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet"/>
        <ErrorBox error={error} onRetry={() => { setError(null); setMode(null); }}/>
      </div>
    );
  }

  if (!report) return null;

  const d = report;
  const cs = d.component_scores || {};
  const productResults = d.completeness_report?.product_results || [];
  const perceptionData = d.perception_report?.product_perceptions || [];
  const actions = d.action_plan || [];

  return (
    <div style={{minHeight:"100vh",background:C.bg,color:C.text,fontFamily:"'DM Sans',sans-serif",paddingBottom:40}}>
      <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet"/>

      <div style={{padding:"20px 20px 16px",borderBottom:`1px solid ${C.border}`}}>
        <div style={{display:"flex",alignItems:"center",justifyContent:"space-between"}}>
          <div style={{display:"flex",alignItems:"center",gap:8}}>
            <div style={{width:8,height:8,borderRadius:"50%",background:C.accent,boxShadow:`0 0 10px ${C.accent}`}}/>
            <span style={{fontSize:18,fontWeight:700,letterSpacing:"-0.3px"}}>ShopReady AI</span>
          </div>
          <button onClick={() => { setMode(null); setReport(null); setSimResult(null); }}
            style={{padding:"5px 12px",background:"transparent",color:C.textMuted,border:`1px solid ${C.border}`,borderRadius:5,fontSize:12,cursor:"pointer"}}>
            New scan
          </button>
        </div>
        <div style={{display:"flex",alignItems:"center",gap:6,marginTop:4}}>
          <span style={{color:C.textMuted,fontSize:12}}>{d.store_name}</span>
          <span style={{padding:"1px 6px",borderRadius:3,fontSize:10,background:d.meta?.source==="synthetic"?C.mediumBg:C.lowBg,
            color:d.meta?.source==="synthetic"?C.medium:C.success}}>
            {d.meta?.source === "synthetic" ? "demo" : "live"}
          </span>
        </div>
      </div>

      <div style={{display:"flex",borderBottom:`1px solid ${C.border}`,padding:"0 20px",overflowX:"auto"}}>
        {TABS.map(t => (
          <button key={t} onClick={() => setTab(t)}
            style={{padding:"11px 14px",fontSize:12,fontWeight:500,cursor:"pointer",background:"none",border:"none",
              color:tab===t?C.accent:C.textMuted,borderBottom:tab===t?`2px solid ${C.accent}`:"2px solid transparent",
              textTransform:"capitalize",transition:"all 0.15s",whiteSpace:"nowrap"}}>{t}</button>
        ))}
      </div>

      <div style={{padding:20}}>

        {tab === "overview" && <>
          <Card style={{display:"flex",flexDirection:"column",alignItems:"center",padding:24}}>
            <ScoreGauge score={d.ai_readiness_score} size={160}/>
            <div style={{marginTop:10,textAlign:"center"}}>
              <div style={{fontSize:17,fontWeight:700,color:d.ai_readiness_score>=70?C.success:d.ai_readiness_score>=45?C.warning:C.critical,marginBottom:3}}>
                {d.readiness_level}
              </div>
              <div style={{fontSize:12,color:C.textMuted,maxWidth:340}}>{d.readiness_description}</div>
            </div>
          </Card>
          <Card>
            <div style={{fontSize:13,fontWeight:600,marginBottom:14}}>Score breakdown</div>
            <Bar score={cs.perception||0} color={(cs.perception||0)>=70?C.success:C.warning} label="AI perception quality" weight={0.30}/>
            <Bar score={cs.completeness||0} color={(cs.completeness||0)>=70?C.success:C.warning} label="Data completeness" weight={0.30}/>
            <Bar score={cs.trust||0} color={(cs.trust||0)>=70?C.success:C.warning} label="Trust signals" weight={0.25}/>
            <Bar score={cs.structured||0} color={(cs.structured||0)>=70?C.success:C.warning} label="Structured data" weight={0.15}/>
          </Card>
          <div style={{display:"grid",gridTemplateColumns:"1fr 1fr",gap:10}}>
            <Stat label="Products analyzed" value={d.products_analyzed||productResults.length} color={C.accent}/>
            <Stat label="Issues found" value={d.summary?.total_issues||actions.length} color={C.critical}/>
            <Stat label="Critical actions" value={d.summary?.critical_actions||0} color={C.critical}/>
            <Stat label="Avg product score" value={`${Math.round(d.completeness_report?.average_product_score||0)}%`} color={C.warning}/>
          </div>
          <div style={{marginTop:16}}/>
          <SimulateFixPanel report={report} onSimulate={simulateFix} simResult={simResult}/>
        </>}

        {tab === "products" && <>
          <Card>
            <div style={{fontSize:13,fontWeight:600,marginBottom:14}}>Product completeness scores</div>
            {[...productResults].sort((a,b) => a.completeness_score - b.completeness_score).map((p, i) => {
              const barColor = p.completeness_score >= 70 ? C.success : p.completeness_score >= 45 ? C.warning : C.critical;
              return (
                <div key={i} style={{display:"flex",alignItems:"center",gap:10,padding:"9px 0",borderBottom:i<productResults.length-1?`1px solid ${C.border}`:"none"}}>
                  <div style={{flex:1,minWidth:0}}>
                    <div style={{color:C.text,fontSize:13,fontWeight:500,whiteSpace:"nowrap",overflow:"hidden",textOverflow:"ellipsis"}}>{p.product_title}</div>
                  </div>
                  <div style={{width:100}}>
                    <div style={{height:4,background:C.border,borderRadius:2,overflow:"hidden"}}>
                      <div style={{height:"100%",width:`${p.completeness_score}%`,background:barColor,borderRadius:2}}/>
                    </div>
                  </div>
                  <span style={{color:C.textMuted,fontSize:12,width:38,textAlign:"right"}}>{p.completeness_score.toFixed(0)}%</span>
                  <span style={{color:C.textDim,fontSize:11,width:55,textAlign:"right"}}>{p.issues?.length||0} issues</span>
                </div>
              );
            })}
          </Card>
          {productResults.filter(p => p.completeness_score < 30).map((p, i) => (
            <Card key={i} style={{borderColor:"rgba(255,77,106,0.2)"}}>
              <div style={{fontSize:13,fontWeight:600,color:C.critical,marginBottom:8}}>Worst performer: "{p.product_title}"</div>
              {(p.issues||[]).slice(0,5).map((issue, j) => (
                <div key={j} style={{display:"flex",alignItems:"flex-start",gap:8,padding:"6px 0",fontSize:12}}>
                  <Badge impact={issue.impact}/>
                  <div>
                    <div style={{color:C.textMuted}}>{issue.issue}</div>
                    <div style={{color:C.accent,marginTop:2}}>→ {issue.fix}</div>
                  </div>
                </div>
              ))}
              {(p.issues||[]).length > 5 && <div style={{fontSize:11,color:C.textDim,marginTop:6}}>+ {p.issues.length - 5} more issues</div>}
            </Card>
          ))}
        </>}

        {tab === "perception" && <>
          <div style={{fontSize:13,fontWeight:600,marginBottom:4}}>AI perception analysis</div>
          <div style={{fontSize:12,color:C.textMuted,marginBottom:16}}>How AI shopping agents would represent your products — and what they'd miss</div>
          {perceptionData.map((pp, i) => {
            const confColor = pp.confidence >= 70 ? C.success : pp.confidence >= 40 ? C.warning : C.critical;
            const perc = pp.perception || {};
            return (
              <Card key={i}>
                <div style={{display:"flex",justifyContent:"space-between",alignItems:"center",marginBottom:10}}>
                  <span style={{color:C.text,fontSize:14,fontWeight:600}}>{pp.product_title}</span>
                  <span style={{color:confColor,fontSize:12,fontWeight:600}}>{pp.confidence}% confidence</span>
                </div>
                <div style={{marginBottom:10}}>
                  <div style={{color:C.accent,fontSize:10,fontWeight:600,marginBottom:4,textTransform:"uppercase",letterSpacing:"0.5px"}}>What AI agents would say</div>
                  <div style={{color:C.text,fontSize:12,lineHeight:1.6,padding:"8px 10px",background:C.accentGlow,borderRadius:6,borderLeft:`3px solid ${C.accent}`}}>
                    {(perc.can_describe||[]).map(d => d.statement).join(" · ") || "Insufficient data to represent this product."}
                  </div>
                </div>
                {(perc.cannot_describe||[]).length > 0 && (
                  <div style={{marginBottom:10}}>
                    <div style={{color:C.critical,fontSize:10,fontWeight:600,marginBottom:4,textTransform:"uppercase",letterSpacing:"0.5px"}}>Information gaps</div>
                    {perc.cannot_describe.map((g,j) => (
                      <div key={j} style={{color:C.textMuted,fontSize:12,padding:"4px 10px",borderLeft:`2px solid ${C.critical}`,marginBottom:4,marginLeft:2}}>{g.gap}</div>
                    ))}
                  </div>
                )}
                {(perc.might_hallucinate||[]).length > 0 && (
                  <div>
                    <div style={{color:C.high,fontSize:10,fontWeight:600,marginBottom:4,textTransform:"uppercase",letterSpacing:"0.5px"}}>Hallucination risks</div>
                    {perc.might_hallucinate.map((h,j) => (
                      <div key={j} style={{color:C.textMuted,fontSize:12,padding:"4px 10px",borderLeft:`2px solid ${C.high}`,marginBottom:4,marginLeft:2}}>{h.example}</div>
                    ))}
                  </div>
                )}
              </Card>
            );
          })}
          {(d.perception_report?.common_gaps||[]).length > 0 && (
            <Card>
              <div style={{fontSize:13,fontWeight:600,marginBottom:10}}>Most common gaps across store</div>
              {d.perception_report.common_gaps.map((g,i) => (
                <div key={i} style={{display:"flex",justifyContent:"space-between",padding:"6px 0",
                  borderBottom:i<d.perception_report.common_gaps.length-1?`1px solid ${C.border}`:"none",fontSize:12}}>
                  <span style={{color:C.text,textTransform:"capitalize"}}>{g.aspect.replace(/_/g, " ")}</span>
                  <span style={{color:C.textMuted}}>{g.affected_products} products</span>
                </div>
              ))}
            </Card>
          )}
        </>}

        {tab === "actions" && <>
          <div style={{fontSize:13,fontWeight:600,marginBottom:4}}>Prioritized action plan</div>
          <div style={{fontSize:12,color:C.textMuted,marginBottom:16}}>
            Fix in order — highest impact first. {actions.length} total actions, {actions.filter(a=>a.impact==="critical").length} critical.
          </div>
          {actions.slice(0, 15).map((action, i) => (
            <Card key={i} style={{padding:14}}>
              <div style={{display:"flex",alignItems:"center",gap:8,marginBottom:6}}>
                <span style={{color:C.textDim,fontSize:11,fontWeight:600,fontFamily:"'JetBrains Mono',monospace",minWidth:22}}>#{action.rank}</span>
                <Badge impact={action.impact}/>
                <span style={{color:C.textDim,fontSize:10,textTransform:"uppercase",letterSpacing:"0.5px"}}>{action.scope}</span>
              </div>
              <div style={{color:C.text,fontSize:12,lineHeight:1.5,marginBottom:4,paddingLeft:30}}>{action.issue}</div>
              {action.fix && <div style={{color:C.accent,fontSize:11,paddingLeft:30}}>→ {action.fix}</div>}
            </Card>
          ))}
          {actions.length > 15 && <div style={{textAlign:"center",color:C.textDim,fontSize:12,padding:12}}>+ {actions.length - 15} more actions</div>}
        </>}
      </div>
    </div>
  );
}
