import { useMemo } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Activity, ArrowLeft, Ban, CheckCircle2, Clock3, Download, FileBarChart2, Loader2, ShieldCheck, XCircle } from 'lucide-react';
import { Link, useParams } from 'react-router-dom';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { toast } from 'sonner';
import { api, ApiError } from '../api';
import type { TaskLog } from '../types';

const terminalStates = new Set(['COMPLETED', 'FAILED', 'CANCELLED']);

function stateLabel(state: string): string { return state.replaceAll('_', ' ').toLowerCase().replace(/\b\w/g, (letter) => letter.toUpperCase()); }

function iconFor(status: string) {
  if (status === 'COMPLETED') return <CheckCircle2 size={18} />;
  if (status === 'FAILED') return <XCircle size={18} />;
  if (status === 'RUNNING') return <Loader2 size={18} className="spin" />;
  return <Clock3 size={18} />;
}

export function ExperimentDetailPage() {
  const { experimentId } = useParams();
  const queryClient = useQueryClient();
  const id = Number(experimentId);
  const experiment = useQuery({ queryKey: ['experiment', id], queryFn: () => api.getExperiment(id), enabled: Number.isFinite(id), refetchInterval: (query) => query.state.data && terminalStates.has(query.state.data.state) ? false : 2_000 });
  const timeline = useQuery({ queryKey: ['timeline', id], queryFn: () => api.getTimeline(id), enabled: Number.isFinite(id), refetchInterval: (query) => query.state.data?.some((log) => log.status === 'RUNNING') ? 2_000 : false });
  const artifacts = useQuery({ queryKey: ['artifacts', id], queryFn: () => api.getArtifacts(id), enabled: Number.isFinite(id) });
  const cancel = useMutation({ mutationFn: () => api.cancelExperiment(id), onSuccess: () => { toast.success('Experiment cancelled'); void queryClient.invalidateQueries({ queryKey: ['experiment', id] }); }, onError: (error: Error) => toast.error(error instanceof ApiError ? error.message : 'Could not cancel experiment') });
  const data = experiment.data;
  const chartData = useMemo(() => data?.pipelines.flatMap((pipeline) => pipeline.runs.map((run) => ({ name: pipeline.algorithm_name, Accuracy: Number(((run.mean_accuracy ?? 0) * 100).toFixed(1)), F1: Number(((run.mean_f1 ?? 0) * 100).toFixed(1)) }))) ?? [], [data]);

  if (experiment.isLoading) return <div className="loading-page"><Loader2 className="spin" size={25} /> Loading experiment…</div>;
  if (experiment.isError || !data) return <div className="empty-state large"><XCircle size={28} /><h3>Experiment unavailable</h3><p>It may have been deleted or you may not have access.</p><Link className="secondary-button" to="/app/experiments">Back to experiments</Link></div>;
  const canCancel = !terminalStates.has(data.state);
  return <div className="page-stack"><Link className="back-link" to="/app/experiments"><ArrowLeft size={15} /> Back to experiments</Link><section className="detail-header"><div><p className="eyebrow">Experiment #{data.id}</p><h1>{data.name}</h1><p>Target <strong>{data.target_column}</strong> · dataset version #{data.dataset_version_id} · created {new Date(data.created_at).toLocaleString()}</p></div><div className="detail-actions"><span className={`state-pill large ${data.state.toLowerCase()}`}>{stateLabel(data.state)}</span>{canCancel && <button className="secondary-button danger-button" onClick={() => cancel.mutate()} disabled={cancel.isPending}><Ban size={15} /> Cancel</button>}</div></section>{data.error_message && <div className="error-banner"><XCircle size={18} /><div><strong>Run failed</strong><span>{data.error_message}</span></div></div>}<section className="content-grid detail-grid"><div className="surface-card chart-card"><div className="card-heading"><div><p className="eyebrow">Model comparison</p><h2>Cross-validation metrics</h2></div><Activity size={20} className="muted-icon" /></div>{chartData.length ? <ResponsiveContainer width="100%" height={280}><BarChart data={chartData} margin={{ top: 10, right: 8, left: -20, bottom: 0 }}><CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" vertical={false} /><XAxis dataKey="name" stroke="#6b7280" tick={{ fontSize: 11 }} tickLine={false} axisLine={false} /><YAxis domain={[0, 100]} stroke="#6b7280" tick={{ fontSize: 11 }} tickLine={false} axisLine={false} /><Tooltip cursor={{ fill: '#f9fafb' }} contentStyle={{ background: '#ffffff', border: '1px solid #e5e7eb', borderRadius: 8, color: '#1f2937' }} /><Bar dataKey="Accuracy" fill="#2563eb" radius={[4, 4, 0, 0]} /><Bar dataKey="F1" fill="#16a34a" radius={[4, 4, 0, 0]} /></BarChart></ResponsiveContainer> : <div className="empty-state chart-empty"><Activity size={24} /><p>Metrics will appear as folds complete.</p></div>}</div><div className="surface-card timeline-card"><div className="card-heading"><div><p className="eyebrow">Execution trace</p><h2>Timeline</h2></div><ShieldCheck size={20} className="muted-icon" /></div><div className="timeline-list">{(timeline.data ?? data.task_logs).length ? (timeline.data ?? data.task_logs).map((log: TaskLog) => <div className={`timeline-item ${log.status.toLowerCase()}`} key={log.id}><div className="timeline-icon">{iconFor(log.status)}</div><div><strong>{log.name.replaceAll('_', ' ')}</strong><span>{log.status.toLowerCase()} {log.duration_sec ? `· ${log.duration_sec.toFixed(1)}s` : ''}</span>{typeof log.logs?.error === 'string' && <small>{log.logs.error}</small>}</div></div>) : <div className="empty-state"><Clock3 size={23} /><p>Waiting for the worker to report.</p></div>}</div></div></section><section className="surface-card artifacts-card"><div className="card-heading"><div><p className="eyebrow">Traceable outputs</p><h2>Artifacts</h2></div><FileBarChart2 size={20} className="muted-icon" /></div>{artifacts.data?.length ? <div className="artifact-list">{artifacts.data.map((artifact) => <div className="artifact-row" key={artifact.id}><div className="artifact-icon"><FileBarChart2 size={18} /></div><div><strong>{artifact.filename}</strong><span>{artifact.type} · {(artifact.size_bytes / 1024).toFixed(1)} KB · SHA {artifact.hash.slice(0, 12)}…</span></div><button className="icon-button" onClick={() => api.downloadArtifact(artifact).catch((error: unknown) => toast.error(error instanceof ApiError ? error.message : 'Download failed'))} aria-label={`Download ${artifact.filename}`}><Download size={17} /></button></div>)}</div> : <div className="empty-state"><FileBarChart2 size={23} /><p>Artifacts will be attached when the run completes.</p></div>}</section></div>;
}
