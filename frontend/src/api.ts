const API_URL = 'http://localhost:8001/api/v1';
const HEADERS = {
  'Authorization': 'Bearer demo_token',
  'Content-Type': 'application/json'
};

export const api = {
  async getExperiments() {
    const res = await fetch(`${API_URL}/experiments`, { headers: HEADERS });
    if (!res.ok) return [];
    return res.json();
  },
  
  async getDatasets() {
    // We assume project_id=1 for demo
    const res = await fetch(`${API_URL}/datasets/project/1`, { headers: HEADERS });
    if (!res.ok) return [];
    return res.json();
  },
  
  async runExperiment(datasetVersionId: number, algorithms: string[]) {
    const res = await fetch(`${API_URL}/experiments/run`, {
      method: 'POST',
      headers: HEADERS,
      body: JSON.stringify({
        name: `Experiment-${Date.now()}`,
        project_id: 1,
        dataset_version_id: datasetVersionId,
        target_column: 'species', // Harcoded for Iris demo, can be dynamic
        algorithms: algorithms
      })
    });
    return res.json();
  },
  
  async getTimeline(experimentId: number) {
    const res = await fetch(`${API_URL}/timeline/${experimentId}`, { headers: HEADERS });
    if (!res.ok) return [];
    return res.json();
  }
};
