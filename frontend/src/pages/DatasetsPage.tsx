import { useRef, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { AlertTriangle, CheckCircle2, Database, FileUp, Hash, RefreshCw, UploadCloud } from 'lucide-react';
import { toast } from 'sonner';
import { api, ApiError } from '../api';
import { useProjectContext } from '../app/useProjectContext';
import type { Dataset } from '../types';

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function DatasetCard({ dataset }: { dataset: Dataset }) {
  const [open, setOpen] = useState(false);
  const latest = dataset.versions.at(-1);
  return <article className="dataset-card surface-card"><button className="dataset-card-top" onClick={() => setOpen((value) => !value)}><div className="dataset-icon"><Database size={20} /></div><div className="dataset-title"><h3>{dataset.name}</h3><span>{dataset.versions.length} version{dataset.versions.length === 1 ? '' : 's'} · added {new Date(dataset.created_at).toLocaleDateString()}</span></div><span className="chevron">{open ? '−' : '+'}</span></button>{latest && <div className="dataset-summary"><span><strong>{latest.row_count?.toLocaleString() ?? '—'}</strong> rows</span><span><strong>{latest.column_count ?? '—'}</strong> columns</span><span><strong>v{latest.version}</strong> current</span><span className="hash-short"><Hash size={13} /> {latest.sha256.slice(0, 10)}…</span></div>}{open && latest?.profile && <div className="profile-panel"><div className="profile-grid"><div><span className="label-caps">Missing</span><strong>{Number(latest.profile.quality_stats?.missing_pct ?? 0).toFixed(1)}%</strong></div><div><span className="label-caps">Duplicates</span><strong>{String(latest.profile.quality_stats?.duplicates ?? 0)}</strong></div><div><span className="label-caps">Numeric</span><strong>{String(latest.profile.schema_stats?.numeric ?? 0)}</strong></div><div><span className="label-caps">Categorical</span><strong>{String(latest.profile.schema_stats?.categorical ?? 0)}</strong></div></div>{latest.profile.warnings?.map((warning) => <div className="warning-line" key={warning}><AlertTriangle size={15} /> {warning}</div>)}<div className="version-line"><span><FileUp size={14} /> {latest.original_name}</span><span>{formatBytes(latest.size_bytes)} · target {latest.target_column ?? 'not set'}</span></div></div>}</article>;
}

export function DatasetsPage() {
  const { projectId } = useProjectContext();
  const queryClient = useQueryClient();
  const inputRef = useRef<HTMLInputElement>(null);
  const [name, setName] = useState('');
  const [targetColumn, setTargetColumn] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const datasets = useQuery({ queryKey: ['datasets', projectId], queryFn: () => api.getDatasets(projectId as number), enabled: projectId !== undefined });
  const upload = useMutation({ mutationFn: () => api.uploadDataset(projectId as number, name, targetColumn, file as File), onSuccess: () => { toast.success('Dataset version secured'); setName(''); setTargetColumn(''); setFile(null); if (inputRef.current) inputRef.current.value = ''; void queryClient.invalidateQueries({ queryKey: ['datasets', projectId] }); }, onError: (error: Error) => toast.error(error instanceof ApiError ? error.message : 'Dataset upload failed') });

  function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!projectId || !file) { toast.error('Choose a project and CSV file first'); return; }
    upload.mutate();
  }

  return <div className="page-stack"><section className="page-heading"><div><p className="eyebrow">Data foundation</p><h1>Datasets</h1><p>Upload immutable CSV versions and understand their quality before training.</p></div><button className="secondary-button" onClick={() => void datasets.refetch()}><RefreshCw size={16} /> Refresh</button></section>{projectId === undefined ? <div className="empty-state large"><Database size={28} /><h3>Select a project first</h3><p>Your datasets are private to the selected project.</p></div> : <section className="content-grid datasets-layout"><form className="surface-card upload-card" onSubmit={submit}><div className="card-heading"><div><p className="eyebrow">New version</p><h2>Bring your data</h2></div><UploadCloud size={22} className="muted-icon" /></div><label>Dataset name<input value={name} onChange={(event) => setName(event.target.value)} placeholder="e.g. churn-training" required maxLength={100} /></label><label>Target column <span className="label-hint">optional now, required to train</span><input value={targetColumn} onChange={(event) => setTargetColumn(event.target.value)} placeholder="e.g. churned" maxLength={100} /></label><button className={`drop-zone ${file ? 'has-file' : ''}`} type="button" onClick={() => inputRef.current?.click()}><input ref={inputRef} type="file" accept=".csv,text/csv" hidden onChange={(event) => setFile(event.target.files?.[0] ?? null)} />{file ? <><CheckCircle2 size={24} /><strong>{file.name}</strong><span>{formatBytes(file.size)} · ready to validate</span></> : <><FileUp size={24} /><strong>Choose a CSV file</strong><span>Maximum 100 MB · files stay private</span></>}</button><button className="primary-button full-width" disabled={upload.isPending || !file}>{upload.isPending ? 'Profiling dataset…' : 'Upload and profile'}</button><p className="form-footnote">Files are stored under a content hash. Original paths are never exposed through the API.</p></form><div className="dataset-list"><div className="section-heading"><div><p className="eyebrow">Tracked inputs</p><h2>{datasets.data?.length ?? 0} datasets</h2></div></div>{datasets.isLoading ? <div className="loading-lines" /> : datasets.data?.length ? datasets.data.map((dataset) => <DatasetCard dataset={dataset} key={dataset.id} />) : <div className="empty-state surface-card"><Database size={24} /><p>No datasets in this project yet.</p></div>}</div></section>}</div>;
}
