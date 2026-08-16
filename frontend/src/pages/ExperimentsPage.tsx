import { useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ArrowUpRight, Beaker, Check, ChevronDown, CircleDot, FlaskConical, Plus, X } from 'lucide-react';
import { Link, useNavigate } from 'react-router-dom';
import { toast } from 'sonner';
import { api, ApiError } from '../api';
import { useProjectContext } from '../app/useProjectContext';
import type { DatasetVersion, Experiment } from '../types';

function stateLabel(state: string): string { return state.replaceAll('_', ' ').toLowerCase().replace(/\b\w/g, (letter) => letter.toUpperCase()); }

function bestF1(experiment: Experiment): number | null {
  return experiment.pipelines.flatMap((pipeline) => pipeline.runs).reduce<number | null>((best, run) => Math.max(best ?? 0, run.mean_f1 ?? 0), null);
}

export function ExperimentsPage() {
  const { projectId } = useProjectContext();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [modalOpen, setModalOpen] = useState(false);
  const [name, setName] = useState('');
  const [datasetVersionId, setDatasetVersionId] = useState<number>();
  const [targetColumn, setTargetColumn] = useState('');
  const [algorithms, setAlgorithms] = useState<string[]>(['LogisticRegression', 'RandomForest']);
  const datasets = useQuery({ queryKey: ['datasets', projectId], queryFn: () => api.getDatasets(projectId as number), enabled: projectId !== undefined });
  const modelCatalog = useQuery({ queryKey: ['models'], queryFn: api.getModels });
  const experiments = useQuery({ queryKey: ['experiments', projectId], queryFn: () => api.getExperiments(projectId), enabled: projectId !== undefined, refetchInterval: 8_000 });
  const versions = useMemo(() => datasets.data?.flatMap((dataset) => dataset.versions.map((version) => ({ ...version, datasetName: dataset.name }))) ?? [], [datasets.data]);
  const selectedVersion: (DatasetVersion & { datasetName: string }) | undefined = versions.find((version) => version.id === datasetVersionId);
  const run = useMutation({ mutationFn: () => api.runExperiment({ name: name.trim(), project_id: projectId as number, dataset_version_id: datasetVersionId as number, target_column: targetColumn.trim(), algorithms }), onSuccess: (experiment) => { toast.success('Experiment queued'); setModalOpen(false); void queryClient.invalidateQueries({ queryKey: ['experiments', projectId] }); navigate(`/app/experiments/${experiment.id}`); }, onError: (error: Error) => toast.error(error instanceof ApiError ? error.message : 'Could not queue experiment') });

  function chooseVersion(versionId: number) {
    setDatasetVersionId(versionId);
    const version = versions.find((item) => item.id === versionId);
    if (version?.target_column) setTargetColumn(version.target_column);
  }

  function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!projectId || !datasetVersionId || !targetColumn || algorithms.length === 0) { toast.error('Select a dataset, target, and algorithm'); return; }
    run.mutate();
  }

  return <div className="page-stack"><section className="page-heading"><div><p className="eyebrow">Model evaluation</p><h1>Experiments</h1><p>Compare reproducible pipelines, follow their state, and keep the winning artifact.</p></div><button className="primary-button compact" onClick={() => setModalOpen(true)} disabled={projectId === undefined}><Plus size={16} /> New experiment</button></section>{projectId === undefined ? <div className="empty-state large"><FlaskConical size={28} /><h3>Select a project first</h3><p>Experiments are always scoped to one private project.</p></div> : <section className="surface-card table-card"><div className="card-heading"><div><p className="eyebrow">Run history</p><h2>Evaluation ledger</h2></div><span className="live-indicator"><CircleDot size={14} /> Auto-refreshing</span></div>{experiments.isLoading ? <div className="loading-lines" /> : experiments.data?.length ? <div className="data-table-wrap"><table className="data-table"><thead><tr><th>Name</th><th>State</th><th>Pipelines</th><th>Best F1</th><th /></tr></thead><tbody>{experiments.data.map((experiment) => <tr key={experiment.id}><td><Link className="table-link" to={`/app/experiments/${experiment.id}`}>{experiment.name}</Link><span className="table-sub">#{experiment.id} · {new Date(experiment.created_at).toLocaleString()}</span></td><td><span className={`state-pill ${experiment.state.toLowerCase()}`}>{stateLabel(experiment.state)}</span></td><td>{experiment.pipelines.length}</td><td>{bestF1(experiment) ? `${(bestF1(experiment)! * 100).toFixed(1)}%` : '—'}</td><td><Link className="icon-button" to={`/app/experiments/${experiment.id}`} aria-label={`Open ${experiment.name}`}><ArrowUpRight size={16} /></Link></td></tr>)}</tbody></table></div> : <div className="empty-state"><Beaker size={25} /><p>Your experiment ledger is empty.</p><button className="secondary-button" onClick={() => setModalOpen(true)}>Start a comparison</button></div>}</section>}{modalOpen && <div className="modal-backdrop" role="presentation"><div className="modal-card" role="dialog" aria-modal="true" aria-labelledby="experiment-title"><div className="modal-header"><div><p className="eyebrow">New run</p><h2 id="experiment-title">Configure evaluation</h2></div><button className="icon-button" onClick={() => setModalOpen(false)} aria-label="Close"><X size={18} /></button></div><form className="stack-form" onSubmit={submit}><label>Experiment name<input value={name} onChange={(event) => setName(event.target.value)} placeholder="e.g. Baseline comparison" required maxLength={100} /></label><label>Dataset version<div className="select-wrap"><select value={datasetVersionId ?? ''} onChange={(event) => chooseVersion(Number(event.target.value))} required><option value="">Choose a version</option>{versions.map((version) => <option value={version.id} key={version.id}>{version.datasetName} · v{version.version} · {version.row_count ?? '?'} rows</option>)}</select><ChevronDown size={15} /></div></label><label>Target column<input value={targetColumn} onChange={(event) => setTargetColumn(event.target.value)} placeholder={selectedVersion?.target_column ?? 'e.g. target'} required /></label><div><span className="field-label">Algorithms</span><div className="algorithm-grid">{modelCatalog.data?.map((algorithm) => <button key={algorithm.name} type="button" title={algorithm.description} className={`algorithm-option ${algorithms.includes(algorithm.name) ? 'selected' : ''}`} onClick={() => setAlgorithms((current) => current.includes(algorithm.name) ? current.filter((item) => item !== algorithm.name) : [...current, algorithm.name])}>{algorithms.includes(algorithm.name) && <Check size={14} />}{algorithm.display_name}</button>)}</div>{modelCatalog.isError && <small className="field-error">The model catalog could not be loaded.</small>}</div><button className="primary-button full-width" disabled={run.isPending || modelCatalog.isLoading}>{run.isPending ? 'Queueing run…' : 'Queue experiment'} <ArrowUpRight size={16} /></button></form></div></div>}</div>;
}
