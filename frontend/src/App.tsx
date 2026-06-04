import { type FormEvent, type ReactNode, useEffect, useMemo, useState } from 'react';
import {
  Activity,
  BarChart3,
  CloudRain,
  Database,
  ExternalLink,
  Gauge,
  Play,
  RefreshCcw,
  Server,
  ShieldCheck,
  Sparkles,
  TerminalSquare
} from 'lucide-react';
import {
  DemoTrafficResult,
  Prediction,
  PredictionEvent,
  SystemStatus,
  type ServiceLinks as ServiceLinksType,
  generateDemoTraffic,
  getRecentPredictions,
  getSystemStatus,
  predictRealtime
} from './api';

type LoadState = 'idle' | 'loading' | 'success' | 'error';

const defaultLinks: ServiceLinksType = {
  api_docs: 'http://127.0.0.1:8010/docs',
  api_health: 'http://127.0.0.1:8010/health',
  grafana: 'http://127.0.0.1:3005',
  grafana_dashboard: 'http://127.0.0.1:3005/d/mlops-weather-overview/mlops-weather-overview',
  prometheus: 'http://127.0.0.1:9095',
  mlflow: 'http://127.0.0.1:5005'
};

function formatProbability(value: number | null): string {
  if (value === null || Number.isNaN(value)) {
    return 'n/a';
  }
  return `${Math.round(value * 100)}%`;
}

function StatusPill({ ok, label }: { ok: boolean; label: string }) {
  return <span className={`pill ${ok ? 'pillGood' : 'pillBad'}`}>{label}</span>;
}

function StatCard({
  title,
  value,
  detail,
  icon
}: {
  title: string;
  value: string;
  detail: string;
  icon: ReactNode;
}) {
  return (
    <section className="statCard">
      <div className="statIcon">{icon}</div>
      <div>
        <p className="label">{title}</p>
        <strong>{value}</strong>
        <span>{detail}</span>
      </div>
    </section>
  );
}

function ServiceLinksPanel({ links }: { links: ServiceLinksType }) {
  const items = [
    ['API Docs', links.api_docs],
    ['Grafana', links.grafana_dashboard],
    ['Prometheus', links.prometheus],
    ['MLflow', links.mlflow]
  ];

  return (
    <section className="panel">
      <div className="panelTitle">
        <ExternalLink size={18} />
        <h2>Service Links</h2>
      </div>
      <div className="linkGrid">
        {items.map(([label, href]) => (
          <a key={label} className="serviceLink" href={href} target="_blank" rel="noreferrer">
            <span>{label}</span>
            <ExternalLink size={16} />
          </a>
        ))}
      </div>
    </section>
  );
}

function PredictionTable({ predictions }: { predictions: PredictionEvent[] }) {
  return (
    <section className="panel tablePanel">
      <div className="panelTitle">
        <Database size={18} />
        <h2>Recent Predictions</h2>
      </div>
      <div className="tableWrap">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Time</th>
              <th>Source</th>
              <th>Location</th>
              <th>Prediction</th>
              <th>Probability</th>
            </tr>
          </thead>
          <tbody>
            {predictions.map((item) => (
              <tr key={item.id}>
                <td>{item.id}</td>
                <td>{new Date(item.created_at).toLocaleString()}</td>
                <td>{item.source}</td>
                <td>
                  {item.latitude?.toFixed(2) ?? 'n/a'}, {item.longitude?.toFixed(2) ?? 'n/a'}
                </td>
                <td>
                  <StatusPill
                    ok={item.prediction === 0}
                    label={item.prediction === 1 ? 'rain' : 'no rain'}
                  />
                </td>
                <td>{formatProbability(item.precipitation_probability)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

export function App() {
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [predictions, setPredictions] = useState<PredictionEvent[]>([]);
  const [prediction, setPrediction] = useState<Prediction | null>(null);
  const [demoResult, setDemoResult] = useState<DemoTrafficResult | null>(null);
  const [loadState, setLoadState] = useState<LoadState>('idle');
  const [actionState, setActionState] = useState<LoadState>('idle');
  const [error, setError] = useState<string | null>(null);
  const [latitude, setLatitude] = useState('40.7128');
  const [longitude, setLongitude] = useState('-74.0060');

  const links = status?.links ?? defaultLinks;

  const modelState = useMemo(() => {
    if (!status) {
      return 'unknown';
    }
    return status.model.exists ? 'ready' : 'missing';
  }, [status]);

  async function refresh() {
    setLoadState('loading');
    setError(null);
    try {
      const [nextStatus, recent] = await Promise.all([
        getSystemStatus(),
        getRecentPredictions(10)
      ]);
      setStatus(nextStatus);
      setPredictions(recent.predictions);
      setLoadState('success');
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Unable to load dashboard.');
      setLoadState('error');
    }
  }

  async function submitPrediction(event: FormEvent) {
    event.preventDefault();
    setActionState('loading');
    setError(null);
    try {
      const result = await predictRealtime(Number(latitude), Number(longitude));
      setPrediction(result);
      await refresh();
      setActionState('success');
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Prediction failed.');
      setActionState('error');
    }
  }

  async function runDemoTraffic() {
    setActionState('loading');
    setError(null);
    try {
      const result = await generateDemoTraffic();
      setDemoResult(result);
      await refresh();
      setActionState('success');
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Demo traffic failed.');
      setActionState('error');
    }
  }

  useEffect(() => {
    void refresh();
  }, []);

  return (
    <main className="shell">
      <header className="topbar">
        <div>
          <p className="eyebrow">Real-Time Weather MLOps</p>
          <h1>Operations Dashboard</h1>
        </div>
        <button className="iconButton" onClick={refresh} disabled={loadState === 'loading'} title="Refresh">
          <RefreshCcw size={18} />
          Refresh
        </button>
      </header>

      {error && (
        <section className="errorBox">
          <TerminalSquare size={18} />
          <span>{error}</span>
        </section>
      )}

      <section className="statsGrid">
        <StatCard
          title="API"
          value={status?.api.status ?? 'checking'}
          detail={status?.api.provider ?? 'Open-Meteo'}
          icon={<Server size={20} />}
        />
        <StatCard
          title="Model"
          value={modelState}
          detail={`${status?.model.features.length ?? 0} features`}
          icon={<Sparkles size={20} />}
        />
        <StatCard
          title="Database"
          value={`${status?.database.prediction_events ?? 0}`}
          detail="prediction events"
          icon={<Database size={20} />}
        />
        <StatCard
          title="Drift Data"
          value={`${status?.mlops.current_rows ?? 0}`}
          detail="current rows"
          icon={<Gauge size={20} />}
        />
      </section>

      <section className="layout">
        <section className="panel predictionPanel">
          <div className="panelTitle">
            <CloudRain size={18} />
            <h2>Realtime Prediction</h2>
          </div>
          <form onSubmit={submitPrediction} className="predictionForm">
            <label>
              Latitude
              <input value={latitude} onChange={(event) => setLatitude(event.target.value)} inputMode="decimal" />
            </label>
            <label>
              Longitude
              <input value={longitude} onChange={(event) => setLongitude(event.target.value)} inputMode="decimal" />
            </label>
            <button className="primaryButton" disabled={actionState === 'loading'}>
              <Play size={17} />
              Predict
            </button>
          </form>

          <div className="resultBox">
            {prediction ? (
              <>
                <div>
                  <p className="label">Latest Result</p>
                  <h3>{prediction.prediction_label.replace(/_/g, ' ')}</h3>
                </div>
                <strong>{formatProbability(prediction.precipitation_probability)}</strong>
              </>
            ) : (
              <span>Run a prediction to see the model result here.</span>
            )}
          </div>
        </section>

        <section className="panel">
          <div className="panelTitle">
            <Activity size={18} />
            <h2>MLOps Actions</h2>
          </div>
          <button className="secondaryButton" onClick={runDemoTraffic} disabled={actionState === 'loading'}>
            <BarChart3 size={17} />
            Generate Demo Traffic
          </button>
          <div className="artifactList">
            <div>
              <span>Reference data</span>
              <StatusPill ok={Boolean(status?.mlops.reference_data_exists)} label={status?.mlops.reference_data_exists ? 'ready' : 'missing'} />
            </div>
            <div>
              <span>Current data</span>
              <StatusPill ok={Boolean(status?.mlops.current_data_exists)} label={status?.mlops.current_data_exists ? 'ready' : 'missing'} />
            </div>
            <div>
              <span>Drift report</span>
              <StatusPill ok={Boolean(status?.mlops.drift_report_exists)} label={status?.mlops.drift_report_exists ? 'ready' : 'missing'} />
            </div>
          </div>
          {demoResult && (
            <p className="demoNote">
              Generated {demoResult.generated} predictions. Refresh Grafana to see the traffic.
            </p>
          )}
        </section>

        <ServiceLinksPanel links={links} />
      </section>

      <PredictionTable predictions={predictions} />

      <footer>
        <ShieldCheck size={16} />
        <span>Backend, model, database, metrics, monitoring, and experiment tracking are connected.</span>
      </footer>
    </main>
  );
}
