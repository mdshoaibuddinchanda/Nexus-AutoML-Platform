export type ExperimentState =
  | 'CREATED'
  | 'DATA_VALIDATION'
  | 'FEATURE_ENGINEERING'
  | 'QUEUED'
  | 'CROSS_VALIDATION'
  | 'MODEL_REGISTRY'
  | 'COMPLETED'
  | 'FAILED'
  | 'CANCELLED';

export interface User {
  id: number;
  username: string;
  is_active: boolean;
  is_admin: boolean;
  created_at: string;
}

export interface Workspace {
  id: number;
  name: string;
  owner_id: number;
  created_at: string;
}

export interface Project {
  id: number;
  name: string;
  workspace_id: number;
  created_at: string;
}

export interface DatasetProfile {
  id: number;
  general_stats: Record<string, number> | null;
  schema_stats: Record<string, number> | null;
  quality_stats: Record<string, unknown> | null;
  target_stats: Record<string, unknown> | null;
  descriptive_stats: Record<string, Record<string, number | null>> | null;
  warnings: string[] | null;
}

export interface DatasetVersion {
  id: number;
  version: number;
  original_name: string;
  sha256: string;
  media_type: string;
  size_bytes: number;
  row_count: number | null;
  column_count: number | null;
  target_column: string | null;
  created_at: string;
  profile: DatasetProfile | null;
}

export interface Dataset {
  id: number;
  name: string;
  project_id: number;
  created_at: string;
  versions: DatasetVersion[];
}

export interface Fold {
  id: number;
  fold_index: number;
  metrics: Record<string, number> | null;
}

export interface Run {
  id: number;
  hyperparameters: Record<string, unknown>;
  status: string;
  mean_accuracy: number | null;
  mean_f1: number | null;
  metrics: Record<string, number> | null;
  mlflow_run_id: string | null;
  created_at: string;
  completed_at: string | null;
  folds: Fold[];
}

export interface Pipeline {
  id: number;
  algorithm_name: string;
  preprocessing_steps: Record<string, unknown> | null;
  runs: Run[];
}

export interface TaskLog {
  id: number;
  name: string;
  status: string;
  retry_count: number;
  duration_sec: number | null;
  memory_peak_mb: number | null;
  logs: Record<string, unknown> | null;
  artifacts: unknown[] | null;
  started_at: string | null;
  completed_at: string | null;
}

export interface Experiment {
  id: number;
  name: string;
  project_id: number;
  dataset_version_id: number;
  target_column: string;
  state: ExperimentState;
  celery_task_id: string | null;
  error_message: string | null;
  best_run_id: number | null;
  created_at: string;
  completed_at: string | null;
  pipelines: Pipeline[];
  task_logs: TaskLog[];
}

export interface Artifact {
  id: number;
  type: string;
  filename: string;
  content_type: string;
  size_bytes: number;
  hash: string;
  version: number;
  created_at: string;
  download_url: string;
}

export interface Algorithm {
  name: string;
  display_name: string;
  family: string;
  description: string;
  default_parameters: Record<string, unknown>;
}
