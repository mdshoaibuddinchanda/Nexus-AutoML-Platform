import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { ArrowUpRight, BarChart3, Beaker, Database, Gauge, Plus } from 'lucide-react';
import { api } from '../api';
import { useProjectContext } from '../app/useProjectContext';
import type { Experiment, Run } from '../types';

function bestRun(experiment: Experiment): Run | undefined {
  return experiment.pipelines.flatMap((pipeline) => pipeline.runs).sort((a, b) => (b.mean_f1 ?? 0) - (a.mean_f1 ?? 0))[0];
}

function stateLabel(state: string): string {
  return state.replaceAll('_', ' ').toLowerCase().replace(/\b\w/g, (letter) => letter.toUpperCase());
}

export function OverviewPage() {
  const { projectId, projects } = useProjectContext();
  const datasets = useQuery({ queryKey: ['datasets', projectId], queryFn: () => api.getDatasets(projectId as number), enabled: projectId !== undefined });
  const experiments = useQuery({ queryKey: ['experiments', projectId], queryFn: () => api.getExperiments(projectId), enabled: projectId !== undefined, refetchInterval: 10_000 });
  const experimentRows = experiments.data ?? [];
  const completed = experimentRows.filter((experiment) => experiment.state === 'COMPLETED');
  const topAccuracy = completed.map(bestRun).filter((run): run is Run => Boolean(run)).sort((a, b) => (b.mean_accuracy ?? 0) - (a.mean_accuracy ?? 0))[0];
  const projectName = projects.find((project) => project.id === projectId)?.name;

  return <div className="page-stack">
    <section className="hero-panel">
      <div><p className="eyebrow">{projectName ?? 'Your workspace'}</p><h1>Project overview</h1><p className="hero-copy">A clear place to manage datasets, compare runs, and keep useful results together.</p></div>
      <div className="hero-actions"><Link className="secondary-button" to="/app/datasets"><Database size={16} /> Manage data</Link><Link className="primary-button compact" to="/app/experiments"><Plus size={16} /> New experiment</Link></div>
    </section>
    {projectId === undefined && <div className="empty-state large"><Gauge size={28} /><h3>Choose a project to begin</h3><p>Select a workspace and project from the sidebar. Your data never crosses that boundary.</p></div>}
    {projectId !== undefined && <>
      <section className="stat-grid">
        <div className="stat-card"><div className="stat-icon blue"><Database size={18} /></div><span className="stat-label">Dataset versions</span><strong>{datasets.data?.reduce((total, dataset) => total + dataset.versions.length, 0) ?? '—'}</strong><small>Immutable inputs tracked</small></div>
        <div className="stat-card"><div className="stat-icon violet"><Beaker size={18} /></div><span className="stat-label">Experiments</span><strong>{experiments.data?.length ?? '—'}</strong><small>{completed.length} completed runs</small></div>
        <div className="stat-card"><div className="stat-icon green"><BarChart3 size={18} /></div><span className="stat-label">Best accuracy</span><strong>{topAccuracy?.mean_accuracy != null ? `${(topAccuracy.mean_accuracy * 100).toFixed(1)}%` : '—'}</strong><small>Across completed pipelines</small></div>
        <div className="stat-card"><div className="stat-icon amber"><Gauge size={18} /></div><span className="stat-label">System status</span><strong className="status-text"><span className="status-dot" /> Ready</strong><small>Telemetry refreshes automatically</small></div>
      </section>
      <section className="content-grid">
        <div className="surface-card table-card"><div className="card-heading"><div><p className="eyebrow">Live ledger</p><h2>Recent experiments</h2></div><Link className="link-button" to="/app/experiments">View all <ArrowUpRight size={15} /></Link></div>{experiments.isLoading ? <div className="loading-lines" /> : experimentRows.length === 0 ? <div className="empty-state"><Beaker size={24} /><p>No experiments yet.</p><Link className="primary-button compact" to="/app/experiments">Create the first one</Link></div> : <div className="data-table-wrap"><table className="data-table"><thead><tr><th>Experiment</th><th>State</th><th>Best F1</th><th>Created</th></tr></thead><tbody>{experimentRows.slice(0, 8).map((experiment) => { const run = bestRun(experiment); return <tr key={experiment.id}><td><Link className="table-link" to={`/app/experiments/${experiment.id}`}>{experiment.name}</Link><span className="table-sub">#{experiment.id} · target {experiment.target_column}</span></td><td><span className={`state-pill ${experiment.state.toLowerCase()}`}>{stateLabel(experiment.state)}</span></td><td>{run?.mean_f1 != null ? `${(run.mean_f1 * 100).toFixed(1)}%` : '—'}</td><td>{new Date(experiment.created_at).toLocaleDateString()}</td></tr>; })}</tbody></table></div>}</div>
        <div className="surface-card insight-card"><p className="eyebrow">Workspace notes</p><h2>Keep the record clear.</h2><p>Each experiment records its dataset version, preprocessing path, fold metrics, and generated artifacts so results are easy to review later.</p><div className="insight-list"><div><span className="insight-number">01</span><span>Immutable dataset versions</span></div><div><span className="insight-number">02</span><span>Reproducible cross-validation</span></div><div><span className="insight-number">03</span><span>Private, owner-scoped artifacts</span></div></div></div>
      </section>
    </>}
  </div>;
}
