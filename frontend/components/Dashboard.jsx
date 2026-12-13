"use client";
// Tableau de bord commun à l'admin et au tuteur : chiffres réels, relus toutes les 10 s.
import { useRouter } from "next/navigation";
import { AreaChart, Bars, CountUp, HBars, Live, Ring, Spark } from "@/components/Charts";
import { roleLabel } from "@/lib/roles";

const H = Array.from({ length: 24 }, (_, i) => `${i}h`);
const ilya = (iso) => {
  const s = Math.max(0, (Date.now() - new Date(iso)) / 1000);
  return s < 60 ? "à l'instant" : s < 3600 ? `il y a ${Math.round(s / 60)} min` : s < 86400 ? `il y a ${Math.round(s / 3600)} h` : new Date(iso).toLocaleDateString("fr-FR");
};

function Kpi({ label, value, decimals, suffix, sub, spark, tone, onClick }) {
  const El = onClick ? "button" : "div";
  return (
    <El className={"kpi2 " + (tone || "") + (onClick ? " click" : "")} onClick={onClick}>
      <small>{label}</small>
      <b><CountUp value={value} decimals={decimals} suffix={suffix} /></b>
      <span className="ksub">{sub}</span>
      {spark && <Spark values={spark} />}
    </El>
  );
}

export default function Dashboard({ live, admin = false, title, intro }) {
  const router = useRouter();
  const heure = new Date().getHours();
  const t = live.data;
  const serie = t?.par_jour || [];
  const evo = t?.evolution_7j;
  const vide = t && t.questions_total === 0;
  const roles = Object.entries(t?.par_role_7j || {}).map(([k, v]) => ({ label: roleLabel(k), value: v }));

  return (
    <div className="col wide dash">
      <div className="dash-head">
        <div>
          <h1>{title}</h1>
          <p className="note">{intro}</p>
        </div>
        <Live ago={live.ago} error={live.error} onRefresh={live.refresh} />
      </div>

      {!t && !live.error && <div className="skeleton-grid">{Array.from({ length: 4 }, (_, i) => <div key={i} className="sk" />)}</div>}
      {live.error && !t && <div className="banner warn" role="alert">{live.error}</div>}

      {t && (
        <>
          {vide && (
            <div className="banner">Aucune question enregistrée pour l'instant : les chiffres apparaîtront ici dès la première question posée à l'assistant.</div>
          )}
          <div className="kpis2">
            <Kpi label="Questions aujourd'hui" value={t.questions_aujourdhui} sub={`${t.questions_total.toLocaleString("fr-FR")} depuis le début`} spark={serie.map((d) => d.questions)} tone="hero" />
            <Kpi label="Questions sur 7 jours" value={t.questions_7j}
              sub={evo == null ? "Pas de semaine précédente" : `${evo >= 0 ? "▲" : "▼"} ${Math.abs(evo)} % vs semaine d'avant`} tone={evo == null ? "" : evo >= 0 ? "up" : "down"} />
            <Kpi label="Refus à traiter" value={t.refus_a_traiter} sub="Questions sans réponse fiable" tone={t.refus_a_traiter ? "warn" : ""}
              onClick={() => router.push("/tuteur/questions?vue=refus")} />
            <Kpi label="Avis négatifs à traiter" value={t.avis_a_traiter} sub={`${t.avis_negatifs} 👎 · ${t.avis_positifs} 👍 au total`} tone={t.avis_a_traiter ? "warn" : ""}
              onClick={() => router.push("/tuteur/questions?vue=avis")} />
          </div>

          <div className="dgrid">
            <section className="panel span2">
              <div className="ph"><h3>Activité des 14 derniers jours</h3><span className="note">Survolez pour le détail</span></div>
              <AreaChart data={serie} />
            </section>
            <section className="panel rings">
              <h3>Qualité sur 7 jours</h3>
              <div className="ring-row">
                <Ring value={t.confiance_moyenne_7j} label="Confiance" />
                <Ring value={t.satisfaction} label="Satisfaction" tone="ok" />
                <Ring value={t.taux_refus_7j} label="Refus" tone="warn" />
              </div>
            </section>
          </div>

          <div className="dgrid">
            <section className="panel">
              <div className="ph"><h3>Aujourd'hui, heure par heure</h3></div>
              <Bars values={t.par_heure_aujourdhui} labels={H} highlight={heure} />
            </section>
            <section className="panel">
              <h3>Qui pose les questions (7 j)</h3>
              {roles.length ? <HBars items={roles} /> : <p className="note">Pas encore de question cette semaine.</p>}
            </section>
            <section className="panel">
              <h3>Sources les plus citées (7 j)</h3>
              {t.sources_citees.length ? <HBars items={t.sources_citees.map((s) => ({ label: s.document, value: s.citations }))} /> : <p className="note">Aucune source citée cette semaine.</p>}
            </section>
          </div>

          {admin && t.comptes && (
            <div className="kpis2 small">
              <Kpi label="Comptes" value={Object.values(t.comptes).reduce((a, b) => a + b, 0)} sub={Object.entries(t.comptes).map(([k, v]) => `${v} ${roleLabel(k).toLowerCase()}`).join(" · ")} onClick={() => router.push("/admin/utilisateurs")} />
              <Kpi label="Connectés sur 7 jours" value={t.connectes_7j} sub="Dernière connexion récente" />
              <Kpi label="Sources indexées" value={t.sources} sub={t.passages != null ? `${t.passages.toLocaleString("fr-FR")} passages` : "Catalogue du projet"} onClick={() => router.push("/sources")} />
              <Kpi label="Espaces projet" value={t.projets} sub="Équipes actives" />
            </div>
          )}

          <section className="panel">
            <div className="ph"><h3>Dernières questions</h3><span className="note">Anonymes : le rôle, jamais la personne</span></div>
            {t.activite.length === 0 ? <p className="note">Rien pour l'instant.</p> : (
              <ul className="feed">
                {t.activite.map((a) => (
                  <li key={a.id} className={a.refus ? "is-refus" : ""}>
                    <i className="fdot" aria-hidden="true" />
                    <div className="ft"><span>{a.question}</span><small>{roleLabel(a.role)} · {ilya(a.cree_le)}</small></div>
                    <span className={"badge " + (a.refus ? "warn" : a.pouces_bas ? "warn" : "ece")}>
                      {a.refus ? "Refus" : a.pouces_bas ? "👎 avis négatif" : `Confiance ${Math.round(a.confiance * 100)} %`}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </>
      )}
    </div>
  );
}
