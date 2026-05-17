import React, { useState, useCallback, useEffect } from "react";
import { 
  ScatterChart, Scatter, XAxis, YAxis, CartesianGrid, 
  Tooltip, ResponsiveContainer, Legend, RadarChart, 
  PolarGrid, PolarAngleAxis, Radar 
} from "recharts";
import { solveADOMC } from "./api/api.js"; // Assurez-vous que le chemin est correct

// ─── CONFIGURATION DU DESIGN (APPLE/MINIMAL STYLE) ──────────────────────────

const THEME = {
  bg: "#FFFFFF",
  bgSecondary: "#F9FAFB",
  border: "#E5E7EB",
  textPrimary: "#111827",
  textSecondary: "#4B5563",
  textTertiary: "#9CA3AF",
  accent: "#3B82F6",
  success: "#10B981",
  warning: "#F59E0B",
  danger: "#EF4444",
  purple: "#8B5CF6"
};

const CRITERIA = {
  cost:        { label: "Coût (k€)",    type: "min", color: THEME.danger, weight: 0.30 },
  impact:      { label: "Impact env.",  type: "min", color: THEME.warning, weight: 0.20 },
  access:      { label: "Accessibilité",type: "max", color: THEME.success, weight: 0.25 },
  duration:    { label: "Durée (mois)", type: "min", color: THEME.accent, weight: 0.10 },
  reliability: { label: "Fiabilité (%)",type: "max", color: THEME.purple, weight: 0.15 },
};

const CRIT_KEYS = Object.keys(CRITERIA);
const RAMP_RANK = [THEME.success, THEME.accent, THEME.purple, THEME.warning, THEME.danger];

// ─── COMPOSANTS UI RÉUTILISABLES ─────────────────────────────────────────────

function Badge({ label, color }) {
  return (
    <span style={{
      fontSize: 10, fontWeight: 700, padding: "2px 8px", borderRadius: 6,
      background: color + "15", color, border: `1px solid ${color}33`, textTransform: "uppercase"
    }}>{label}</span>
  );
}

function Card({ children, style = {} }) {
  return (
    <div style={{
      background: THEME.bg, border: `1px solid ${THEME.border}`,
      borderRadius: 16, padding: "1.5rem", boxShadow: "0 1px 2px rgba(0,0,0,0.05)", ...style,
    }}>{children}</div>
  );
}

// ─── COMPOSANT DASHBOARD PRINCIPAL ───────────────────────────────────────────

export default function AdomcDashboard() {
  const [weights, setWeights] = useState(Object.fromEntries(CRIT_KEYS.map(c => [c, CRITERIA[c].weight])));
  const [tab, setTab] = useState("pareto");
  const [selected, setSelected] = useState(null);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Chargement initial des données
  useEffect(() => {
    fetchADOMC(60, weights);
  }, []);

  async function fetchADOMC(n, w) {
    setLoading(true);
    try {
      const res = await solveADOMC(w, n);
      setData({
        solutions: res.all_solutions.map(s => ({
          ...s,
          name: s.name.replace("SA-", "Variante "), // Nettoyage du nom pour le décideur
          isPareto: s.is_pareto,
          paretoRank: s.pareto_rank,
          dominates: s.dominates,
          dominatedBy: s.dominated_by,
          saw: s.saw,
          topsis: s.topsis
        })),
        matrix: res.dominance_matrix.matrix,
        layers: res.pareto_layers
      });
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  const handleRefresh = useCallback(() => {
    fetchADOMC(60, weights);
    setSelected(null);
  }, [weights]);

  if (loading && !data) return <div style={centerStyle}>Calcul de l'optimisation en cours...</div>;
  if (error) return <div style={centerStyle}>Erreur : {error} <button onClick={handleRefresh}>Réessayer</button></div>;

  const { solutions, matrix } = data;
  const pareto = solutions.filter(s => s.isPareto).sort((a, b) => b.topsis - a.topsis);
  const selSol = selected ? solutions.find(s => s.id === selected) : (pareto[0] || null);

  return (
    <div style={{ backgroundColor: "#FDFDFD", minHeight: "100vh", padding: "2.5rem", fontFamily: 'Inter, system-ui, sans-serif', color: THEME.textPrimary }}>
      
      {/* Header Professionnel */}
      <header style={{ marginBottom: "2.5rem", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <div>
          <h1 style={{ fontSize: 28, fontWeight: 800, margin: 0, letterSpacing: "-0.03em" }}>Infrastructure & Transport</h1>
          <p style={{ color: THEME.textSecondary, marginTop: 4, fontSize: 15 }}>Aide à la décision multicritère (ADOMC)</p>
        </div>
        <button onClick={handleRefresh} style={{
          backgroundColor: THEME.textPrimary, color: "white", border: "none", padding: "10px 20px", borderRadius: 10, cursor: "pointer", fontWeight: 600, fontSize: 14, transition: "opacity 0.2s"
        }}>Lancer l'analyse</button>
      </header>

      {/* Configuration des Poids */}
      <Card style={{ marginBottom: "2rem" }}>
        <h3 style={{ fontSize: 12, textTransform: "uppercase", color: THEME.textTertiary, marginBottom: "1.5rem", letterSpacing: "0.1em", fontWeight: 700 }}>Pondération Stratégique</h3>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: "2rem" }}>
          {CRIT_KEYS.map(c => (
            <div key={c}>
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: 13, marginBottom: 10 }}>
                <span style={{ fontWeight: 600 }}>{CRITERIA[c].label}</span>
                <span style={{ color: THEME.accent, fontWeight: 700 }}>{(weights[c]*100).toFixed(0)}%</span>
              </div>
              <input type="range" min="0" max="100" value={weights[c]*100} onChange={e => setWeights({...weights, [c]: e.target.value/100})} 
                style={{ width: "100%", accentColor: THEME.accent, cursor: "pointer" }} />
            </div>
          ))}
        </div>
      </Card>

      {/* Navigation Onglets */}
      <div style={{ display: "flex", gap: "2.5rem", marginBottom: "2rem", borderBottom: `1px solid ${THEME.border}` }}>
        {[{id:"pareto", label:"Front de Pareto"}, {id:"ranking", label:"Classement Décideur"}, {id:"matrix", label:"Analyse Dominance"}].map(t => (
          <button key={t.id} onClick={() => setTab(t.id)} style={{
            padding: "12px 4px", background: "none", border: "none", cursor: "pointer", fontSize: 15, fontWeight: 600,
            color: tab === t.id ? THEME.accent : THEME.textTertiary,
            borderBottom: tab === t.id ? `3px solid ${THEME.accent}` : "3px solid transparent",
            transition: "all 0.2s"
          }}>{t.label}</button>
        ))}
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1.6fr 1fr", gap: "2rem" }}>
        
        {/* Zone de contenu principale */}
        <div style={{ display: "flex", flexDirection: "column", gap: "2rem" }}>
          
          {tab === "pareto" && (
            <Card style={{ height: 450 }}>
              <h3 style={{ fontSize: 15, fontWeight: 700, marginBottom: "1.5rem" }}>Nuage de performance : Coût vs Accessibilité</h3>
              <ResponsiveContainer>
                <ScatterChart margin={{ top: 10, right: 20, bottom: 20, left: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={THEME.border} />
                  <XAxis dataKey="x" name="Coût" fontSize={11} stroke={THEME.textTertiary} axisLine={false} tickLine={false} />
                  <YAxis dataKey="y" name="Accès" fontSize={11} stroke={THEME.textTertiary} axisLine={false} tickLine={false} />
                  <Tooltip cursor={{ strokeDasharray: '3 3' }} />
                  <Scatter name="Solutions standards" data={solutions.filter(s=>!s.isPareto).map(s=>({x:s.metrics.cost, y:s.metrics.access, id:s.id}))} fill={THEME.textTertiary} opacity={0.2} />
                  <Scatter name="Solutions Pareto" data={pareto.map(s=>({x:s.metrics.cost, y:s.metrics.access, id:s.id}))} fill={THEME.accent} 
                    onClick={(d) => setSelected(d.id)} style={{ cursor: 'pointer' }} shape="circle" />
                </ScatterChart>
              </ResponsiveContainer>
            </Card>
          )}

          {tab === "ranking" && (
            <Card style={{ padding: 0, overflow: "hidden" }}>
              <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
                <thead>
                  <tr style={{ textAlign: "left", color: THEME.textSecondary, background: THEME.bgSecondary, borderBottom: `1px solid ${THEME.border}` }}>
                    <th style={{ padding: "18px 24px", fontWeight: 700 }}>Variante de Projet</th>
                    <th style={{ padding: "18px 24px", fontWeight: 700 }}>Score SAW</th>
                    <th style={{ padding: "18px 24px", fontWeight: 700 }}>Indice TOPSIS</th>
                    <th style={{ padding: "18px 24px", fontWeight: 700, textAlign: "right" }}>Domination</th>
                  </tr>
                </thead>
                <tbody>
                  {pareto.map((s, i) => (
                    <tr key={s.id} onClick={() => setSelected(s.id)} style={{ 
                      borderBottom: `1px solid ${THEME.border}`, cursor: "pointer", transition: "background 0.2s",
                      backgroundColor: selected === s.id ? "#F0F7FF" : "transparent" 
                    }}>
                      <td style={{ padding: "16px 24px", fontWeight: 600, display: "flex", alignItems: "center", gap: 12 }}>
                        {i === 0 ? <span style={{ fontSize: 18 }}>🏆</span> : <div style={{ width: 6, height: 6, borderRadius: "50%", background: THEME.border }} />}
                        {s.name}
                      </td>
                      <td style={{ padding: "16px 24px" }}>
                        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                          <div style={{ flex: 1, height: 6, background: THEME.border, borderRadius: 3, maxWidth: 50, overflow: "hidden" }}>
                            <div style={{ width: `${s.saw * 100}%`, height: "100%", background: THEME.textPrimary }} />
                          </div>
                          <span>{(s.saw * 100).toFixed(1)}%</span>
                        </div>
                      </td>
                      <td style={{ padding: "16px 24px" }}>
                        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                          <div style={{ flex: 1, height: 6, background: THEME.border, borderRadius: 3, maxWidth: 50, overflow: "hidden" }}>
                            <div style={{ width: `${s.topsis * 100}%`, height: "100%", background: THEME.accent }} />
                          </div>
                          <span style={{ fontWeight: 700, color: THEME.accent }}>{(s.topsis * 100).toFixed(1)}%</span>
                        </div>
                      </td>
                      <td style={{ padding: "16px 24px", textAlign: "right", fontWeight: 700, color: THEME.textTertiary }}>{s.dominates} pts</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Card>
          )}

          {tab === "matrix" && (
             <Card style={{ overflowX: "auto" }}>
                <h3 style={{ fontSize: 15, fontWeight: 700, marginBottom: "1.5rem" }}>Matrice de Dominance (Top 30)</h3>
                <div style={{ display: "flex", flexDirection: "column", gap: 3 }}>
                  {solutions.slice(0, 30).map((row, i) => (
                    <div key={i} style={{ display: "flex", gap: 3 }}>
                      {solutions.slice(0, 30).map((col, j) => (
                        <div key={j} style={{ 
                          width: 16, height: 16, borderRadius: 3,
                          backgroundColor: i === j ? THEME.border : matrix[i][j] ? (row.isPareto ? THEME.success : THEME.accent) : THEME.bgSecondary
                        }} title={`${row.name} vs ${col.name}`} />
                      ))}
                    </div>
                  ))}
                </div>
             </Card>
          )}
        </div>

        {/* Sidebar : Détails de la Variante */}
        <div style={{ display: "flex", flexDirection: "column", gap: "2rem" }}>
          {selSol && (
            <>
              <Card>
                <div style={{ marginBottom: "1.5rem" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 12 }}>
                    <h2 style={{ fontSize: 22, fontWeight: 800, margin: 0 }}>{selSol.name}</h2>
                    <Badge label={`Rang ${selSol.paretoRank}`} color={RAMP_RANK[selSol.paretoRank-1] || THEME.textTertiary} />
                  </div>
                  <p style={{ fontSize: 14, color: THEME.textSecondary }}>Profil multicritère normalisé</p>
                </div>

                <div style={{ height: 250, marginBottom: "1.5rem" }}>
                  <ResponsiveContainer>
                    <RadarChart data={CRIT_KEYS.map(c => ({
                      subject: CRITERIA[c].label,
                      A: selSol.metrics[c]
                    }))}>
                      <PolarGrid stroke={THEME.border} />
                      <PolarAngleAxis dataKey="subject" tick={{ fontSize: 10, fontWeight: 600, fill: THEME.textTertiary }} />
                      <Radar dataKey="A" stroke={THEME.accent} fill={THEME.accent} fillOpacity={0.1} />
                    </RadarChart>
                  </ResponsiveContainer>
                </div>

                <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                  {CRIT_KEYS.map(c => (
                    <div key={c} style={{ display: "flex", justifyContent: "space-between", fontSize: 13, padding: "8px 0", borderBottom: `1px solid ${THEME.bgSecondary}` }}>
                      <span style={{ color: THEME.textSecondary }}>{CRITERIA[c].label}</span>
                      <span style={{ fontWeight: 700 }}>{selSol.metrics[c].toFixed(1)}</span>
                    </div>
                  ))}
                </div>
              </Card>

              <Card style={{ backgroundColor: THEME.accent, border: "none", color: "white" }}>
                <h4 style={{ fontSize: 14, margin: "0 0 10px", textTransform: "uppercase", letterSpacing: "0.05em" }}>Analyse Experte</h4>
                <div style={{ fontSize: 13, lineHeight: 1.6, opacity: 0.9 }}>
                  Cette variante domine <strong>{selSol.dominates}</strong> configurations alternatives. Son score TOPSIS de 
                  <strong> {(selSol.topsis * 100).toFixed(1)}%</strong> indique une excellente résilience face aux critères de coût et d'impact environnemental.
                </div>
              </Card>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

const centerStyle = { minHeight: "100vh", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 16, fontWeight: 500 };